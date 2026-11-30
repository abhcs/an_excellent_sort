#!/usr/bin/env python3
"""Replay signed matching exclusions for the r0381 sorted-block merger."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import cache, reduce
import gzip
from hashlib import sha256
from itertools import combinations, product
import json
from multiprocessing import get_all_start_methods, get_context
from operator import and_
import os
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory

from r0381_sparse_thirds import (
    CASE, CERTIFICATE, COVER, HAND, HERE, WIDTH, burnside, checked_prefix, count_tests, edge_bits,
    enumerate_fifths, fastcore, fourth_group, generators, has_shared_matching, image_lookup,
    mapped_image, mate_constraints, regenerate_catalogue, signed_prefix_view, signed_views,
    symmetry_group, trace_cut, trace_third, validate_generators, verify_signed_image, write_atlas,
    write_views,
)
from r0381_third_cover import FULL, augmentable_pairs
from half_blind_fifth import shared_orbit_catalogues
from d17_fifth_intersection import nonredundant_mask
from diamond_block_replay import PrefixReplayCache, compile_token
from two_run_connectivity import possible_next_connection


BLOCKS = tuple(tuple(range(i, min(i + 4, WIDTH))) for i in range(0, WIDTH, 4))
THIRD = tuple((a, a + 1) for a in range(0, 16, 2))
STAGE_SIZES = (32, 96, 594)
SINGLETON_PREFIX = (((0, 1), (2, 3), (4, 5), (7, 8)), ((0, 3), (5, 6)), ((1, 2), (4, 7)))
SINGLETON_MATCHING = ((0, 1), (2, 3), (5, 7), (6, 8))
EIGHT_WIRE_TRANSFERS = HERE / 'results' / 'r0381-merger-eight-wire-transfers.json'
CLOSED_MERGER_IDLES = ((0, 1), (0, 2), (0, 3), (0, 4), (1, 2), (1, 5), (2, 5),
                       (0, 16), (1, 16), (2, 16), (16, 17))
MERGER_FOURTH_CHECKS = ('d17_fourth', 'mixed', 'cut_four')
MERGER_FIFTH_CHECKS = ('cycle', 'path', 'ten', 'mates', 'rank', 'd17_fifth')


def chain_product():
    return {sum(words) for words in product(*(
        [sum(1 << v for v in block[k:]) for k in range(len(block) + 1)] for block in BLOCKS
    ))}


def eight_wire_transfer_masks(image, idle):
    """Check the local transfers into the closed perfect-first merger."""
    from diamond_slice_replay import check_layers
    from r0381_obligation_cover import map_image

    proofs = {tuple(pair): rows for pair, rows in json.loads(EIGHT_WIRE_TRANSFERS.read_bytes())}.get(idle)
    if not proofs:
        return set()
    bits = edge_bits(WIDTH)
    active = set(fastcore.nonredundant(WIDTH, image))
    masks = set()
    for old, new, order in proofs:
        check_layers([old, new], set(range(WIDTH)))
        required = set(map(tuple, old))
        enlarged = set(map(tuple, new))
        old_wires = {wire for edge in old for wire in edge}
        support = old_wires | set(idle)
        if (len(old) != 3 or len(new) != 4 or old_wires.intersection(idle)
                or {wire for edge in new for wire in edge} != support
                or not (required | enlarged) <= active
                or sorted(order) != list(range(WIDTH))
                or any(order[wire] != wire for wire in range(WIDTH) if wire not in support)):
            raise ValueError(f'Invalid eight-wire merger transfer for idle pair {idle}')
        original = fastcore.apply_layer(WIDTH, image, old)
        replacement = fastcore.apply_layer(WIDTH, image, new)
        if not map_image(replacement, tuple(order), False) <= original:
            raise ValueError(f'Eight-wire merger image inclusion failed for idle pair {idle}')
        masks.add(sum(bits[edge] for edge in required))
    return masks


def maximal_census(image, active, gens, group):
    pairs = augmentable_pairs(image, active)
    expected = {tuple(sorted((A[0], B[-1]))) for A in BLOCKS for B in BLOCKS if A != B}
    if pairs != expected or any({tuple(sorted((p[a], p[b]))) for a, b in pairs} != pairs for p, _ in gens):
        raise ValueError('The augmentable pairs changed or are not preserved by the symmetry group')
    masks = [(1 << a) | (1 << b) for a, b in pairs]
    idle_sets = [idle for idle in range(FULL + 1)
                 if idle.bit_count() % 2 == 0 and all(idle & mask != mask for mask in masks)]
    sizes = burnside(active, gens, group, idle_sets=idle_sets)
    if sizes != [0, 0, 0, 10, 827, 24_987, 299_160, 1_264_579, 1_399_268, 151_832]:
        raise ValueError('The augmentation-reduced merger census changed')
    return pairs, sizes


def pair_slices(prefix, image):
    """Keep a contiguous sorted pair in four runs and a singleton in the other."""
    patterns = {}
    narrow = fastcore.outputs(9, [tuple((a, a + 1) for a in range(0, 8, 2))])
    for singleton in range(len(BLOCKS)):
        sizes = [1 if k == singleton else 2 for k in range(len(BLOCKS))]
        for starts in product(*(range(len(block) - size + 1) for block, size in zip(BLOCKS, sizes))):
            signs = [-1] * WIDTH
            pairs = set()
            for block, start, size in zip(BLOCKS, starts, sizes):
                for v in block[start:start + size]:
                    signs[v] = 0
                for v in block[start + size:]:
                    signs[v] = 1
                if size == 2:
                    pairs.add(block[start:start + size])
            signs = tuple(signs)
            view = trace_cut(signs, pairs)
            fixed = sum(1 << v for v, sign in enumerate(signs) if sign == 1)
            if not all((fixed | word) in image for word in mapped_image(narrow, view[2], False)):
                raise ValueError('A sorted-pair slice is absent from the wide image')
            patterns[signs] = view
    baseline = [patterns.pop(view[0]) for view in trace_third(prefix, THIRD)]
    extra = list(patterns.values())
    Random(18).shuffle(extra)
    if len(baseline) != STAGE_SIZES[0] or len(baseline) + len(extra) != STAGE_SIZES[-1]:
        raise ValueError('The sorted-pair slice census changed')
    return baseline + extra


def prepare(directory, screen, states, templates, atlas):
    global worker_state
    worker_state = directory, screen, states, atlas, image_lookup(templates)


def check_batch(batch):
    offset, fourths = batch
    directory, screen, states, atlas, lookup = worker_state
    path = directory / f'batch-{offset}.txt'
    survivors = []
    for size in STAGE_SIZES:
        if fourths:
            with path.open('w') as stream:
                write_atlas(stream, atlas)
                for i, fourth in enumerate(fourths):
                    write_views(stream, i, signed_views(fourth, states[:size], lookup), atlas)
            flags = has_shared_matching(screen, path, len(fourths), catalogue_choice=True)
            fourths = [fourth for fourth, flag in zip(fourths, flags, strict=True) if flag]
            path.unlink()
        survivors.append(len(fourths))
    return survivors, fourths


def prepare_native(screen, states, header, omissions=True, checkpoint_dir=None, snapshot=False, fourth_families=None):
    from signed_fourth_cover import prepare_fourth_list

    global native_check
    native_check = prepare_fourth_list(screen, header, states, omissions=omissions,
                                       checkpoint_dir=checkpoint_dir, snapshot=snapshot, fourth_families=fourth_families)


def check_native_batch(batch):
    _, fourths = batch
    flags = native_check(fourths)
    if flags is None:
        return None
    remaining = [fourth for fourth, flag in zip(fourths, flags, strict=True) if flag]
    return [len(remaining)], remaining


def prepare_sixths(directory, screen, prefix, states, templates, atlas, sixth_templates, sixth_atlas,
                  counter=None, mergers=None, cycle_rewrites=False, pairwise=False):
    prepare(directory, screen, states, templates, atlas)
    global sixth_state
    cuts = [(signs, tuple(sorted(pairs))) for signs, pairs, _, _ in states]
    sixth_state = (prefix, cuts, sixth_atlas, image_lookup(sixth_templates, allow_missing=True),
                   mate_constraints(sixth_atlas, pairwise=pairwise))
    global rich_sixth_state
    rich_sixth_state = None if counter is None else (counter, chain_product(), mergers, cycle_rewrites)


def merger_cycle_conflicts(image, fourth):
    """Identify crossed first comparisons whose following cycle can be uncrossed."""
    run = {wire: i for i, block in enumerate(BLOCKS) for wire in block}
    size = len(fastcore.apply_layer(WIDTH, image, fourth))
    conflicts = []
    for outer, inner in combinations(sorted(fourth), 2):
        a, d = outer
        b, c = inner
        if not (a < b < c < d and run[a] == run[b] and run[c] == run[d] and run[b] != run[c]):
            continue
        # The two local networks both sort the two pairs. Keep the cut-four size priority.
        unchanged = [edge for edge in fourth if edge not in (outer, inner)]
        revised = tuple(sorted([*unchanged, (a, c), (b, d)]))
        if len(fastcore.apply_layer(WIDTH, image, revised)) <= size:
            conflicts.append(frozenset(((a, b), (c, d))))
    return conflicts


@cache
def merger_proved_idles():
    _, root = symmetry_group()
    closed = {frozenset((order[a], order[b])) for order, _ in fourth_group(THIRD, root)
              for a, b in CLOSED_MERGER_IDLES}
    augmentable = {frozenset((A[0], B[-1])) for A in BLOCKS for B in BLOCKS if A != B}
    return frozenset(closed | augmentable)


@cache
def merger_last_idle_orbits():
    _, root = symmetry_group()
    group = fourth_group(THIRD, root)
    return tuple(frozenset(frozenset((order[a], order[b])) for order, _ in group)
                 for a, b in ((1, 4), (2, 4)))


def merger_path_conflicts(fourth):
    """An isolated sorting path can move a fourth-idle wire into a proved orbit."""
    idle = frozenset(range(WIDTH)) - {wire for edge in fourth for wire in edge}
    proved = merger_proved_idles()
    if len(idle) != 2 or idle in proved:
        return ()
    last, closed = merger_last_idle_orbits()
    both_directions = idle in last
    if both_directions:
        proved |= closed
    conflicts = []
    for a, c in fourth:
        if a // 4 == c // 4:
            continue
        for b in idle:
            other, = idle - {b}
            if a < b < c:
                if a // 4 == b // 4 and frozenset((a, other)) in proved:
                    conflicts.append(((b, c), a))
                if b // 4 == c // 4 and frozenset((c, other)) in proved:
                    conflicts.append(((a, b), c))
            elif both_directions:
                # Reverse the other realization of the same three-wire sort.
                if b < a and b // 4 == a // 4 and frozenset((a, other)) in proved:
                    conflicts.append(((b, a), c))
                if c < b and c // 4 == b // 4 and frozenset((c, other)) in proved:
                    conflicts.append(((c, b), a))
    return conflicts


def rank_tail_excludes(fourth, fifth):
    from d17_fourth_compatibility import lift
    from signed_branch_replay import sorted_pair_views
    from signed_fourth_cover import matching_slices

    _, _, _, fifth_atlas, _ = worker_state
    _, cuts, sixth_atlas, locate, mates = sixth_state
    counter, image, mergers, _ = rich_sixth_state
    bits = edge_bits(WIDTH)
    cut_four = fastcore.apply_layer(WIDTH, image, fourth)
    products = list(matching_slices(counter, cut_four, 4, oriented=True))
    fifth_views = sorted_pair_views(products, {3: len(fifth_atlas), 4: len(fifth_atlas) + 1})
    atlas = [*fifth_atlas, *mergers]
    mask = sum(bits[e] for e in fifth)
    for view in fifth_views:
        if view is None:
            return True
        ref, destinations = view
        scope, rows = lift(*atlas[ref], destinations, ambient=WIDTH)
        if not any(mask & scope == edges for edges, _ in rows):
            return True

    cut_five = fastcore.apply_layer(WIDTH, cut_four, fifth)
    old = (signed_prefix_view((pairs, fourth, fifth), signs, locate) for signs, pairs in cuts)
    new = []
    for real, high, pairs in products:
        signs = tuple(0 if real >> v & 1 else 1 if high >> v & 1 else -1 for v in range(WIDTH))
        new.append(signed_prefix_view((pairs, fifth, ()), signs, locate))
    constraints = mates((view for view in (*old, *new) if view is not None), include_bans=True)
    if constraints is None:
        return True
    return rank_sixth_excludes(cut_five, fifth, sixth_atlas, *constraints)


def rank_sixth_excludes(cut_five, fifth, sixth_atlas, views, banned):
    from d17_fourth_compatibility import lift
    from rank_activity import (
        matching_final_support, rank_activity_filter, rank_columns, rank_next_layer, required_matchings,
        shared_final_activity,
    )
    from signed_branch_replay import shifted_edges

    bits = edge_bits(WIDTH)
    projections = []
    required = 0
    for ref, destinations in views:
        scope, rows = lift(*sixth_atlas[ref], destinations, ambient=WIDTH)
        required |= reduce(and_, (wires for _, wires in rows), FULL)
        projections.append((scope, {edges for edges, _ in rows}))
    active = [e for e in shifted_edges(cut_five, fifth) if not bits[e] & banned]
    edges, need, _, isolated = rank_activity_filter(
        WIDTH, cut_five, active, remaining=3, required={v for v in range(WIDTH) if required >> v & 1},
        maximal_first=True)
    if isolated is not None:
        return True

    last, activity = shared_final_activity(WIDTH, cut_five, edges, remaining=3, required=need,
                                           maximal_first=True, matching_check=not views)
    if not last:
        return True
    edges = [(a, b) for a, b in edges if activity[a].get(b, 0) & last]
    need = {v for v, choices in enumerate(activity) if not choices.get(None, 0) & last}
    columns = rank_columns(WIDTH, cut_five)
    for index, sixth in enumerate(required_matchings(WIDTH, edges, need)):
        if index == 2_000:
            return False
        final = matching_final_support(sixth, activity, last)
        if not final:
            continue
        mask = sum(bits[e] for e in sixth)
        if any(mask & scope not in rows for scope, rows in projections):
            continue
        if rank_next_layer(*columns, remaining=3, previous=sixth, maximal_previous=True,
                           final_candidates=final) is not None:
            return False
    return True


def check_sixth_batch(batch):
    offset, fourths = batch
    directory, screen, states, atlas, lookup = worker_state
    prefix, cuts, sixth_atlas, sixth_lookup, check_mates = sixth_state
    scratch = directory / f'sixths-{offset}'
    scratch.mkdir()
    fifths = enumerate_fifths(scratch, screen, prefix, fourths, states, atlas, lookup,
                              catalogue_choice=True)
    if rich_sixth_state is not None:
        _, image, _, cycle_rewrites = rich_sixth_state
        if cycle_rewrites:
            for i, fourth in enumerate(fourths):
                if len(fourth) == 8 and (conflicts := merger_cycle_conflicts(image, fourth)):
                    fifths[i] = [fifth for fifth in fifths[i]
                                 if not any(pair.issubset(fifth) for pair in conflicts)]
    pending, open_without_views = [], []
    isolated = disconnected = 0
    path = scratch / 'sixth-catalogues.txt'
    with path.open('w') as stream:
        write_atlas(stream, sixth_atlas)
        for fourth, matchings in zip(fourths, fifths, strict=True):
            for fifth in matchings:
                views = (signed_prefix_view([pairs, fourth, fifth], signs, sixth_lookup)
                         for signs, pairs in cuts)
                constraints = check_mates((view for view in views if view is not None), include_bans=True)
                if constraints is None:
                    isolated += 1
                    continue
                checked, banned = constraints
                if banned and not possible_next_connection([*prefix, fourth, fifth], banned):
                    disconnected += 1
                elif checked:
                    write_views(stream, len(pending), checked, sixth_atlas)
                    pending.append((fourth, fifth))
                else:
                    open_without_views.append((fourth, fifth))
    flags = has_shared_matching(screen, path, len(pending), catalogue_choice=True)
    remaining = open_without_views + [row for row, flag in zip(pending, flags, strict=True) if flag]
    if rich_sixth_state is not None:
        remaining = [row for row in remaining if not rank_tail_excludes(*row)]
    return sum(map(len, fifths)), isolated, disconnected, len(remaining), remaining[:1]


def sample_perfect_fourths(active, requirements):
    rng = Random(918)
    sample = {}
    while len(sample) < 256:
        wires = list(range(WIDTH))
        rng.shuffle(wires)
        layer = tuple(sorted(tuple(sorted(pair)) for pair in zip(wires[::2], wires[1::2], strict=True)))
        edges = set(layer)
        if edges <= active and all(len(edges & scope) >= minimum for scope, minimum in requirements):
            sample[layer] = None
    return list(sample)


def verify_rank_samples():
    from rank_activity import (
        final_matchings, final_support, matching_final_support, rank_activity_filter, rank_columns,
        rank_next_layer, required_matchings, shared_final_activity,
    )

    left, middle, right = (final_support(WIDTH, 3, lo, hi) for lo, hi in ((0, 7), (3, 9), (9, 16)))
    if not (left & middle and left & right and middle & right) or left & middle & right:
        raise ValueError('The three-interval rank obstruction changed')
    initial = chain_product()
    crossed = ((1, 4), (2, 7), (5, 8), (6, 10), (9, 15), (11, 12), (13, 16), (14, 17))
    fifth = ((0, 17), (1, 13), (2, 4), (3, 7), (6, 8), (9, 11), (12, 15), (14, 16))
    cycle = frozenset(((9, 11), (12, 15)))
    aligned = tuple(sorted(((9, 12), (11, 15), *(e for e in crossed if e not in ((9, 15), (11, 12))))))
    shorter = tuple(sorted(((11, 12), *(e for e in fifth if e not in cycle))))
    before = fastcore.apply_layer(WIDTH, fastcore.apply_layer(WIDTH, initial, crossed), fifth)
    after = fastcore.apply_layer(WIDTH, fastcore.apply_layer(WIDTH, initial, aligned), shorter)
    if cycle not in merger_cycle_conflicts(initial, crossed) or before != after:
        raise ValueError('The crossed-pair merger replacement changed')
    examples = (
        (((0, 5), (1, 4), (2, 7), (3, 6), (8, 13), (9, 14), (10, 15), (11, 16), (12, 17)),
         ((2, 5), (3, 4), (9, 11), (10, 13), (14, 17)), 481, 12, None),
        (((0, 4), (1, 7), (2, 6), (3, 5), (8, 15), (9, 14), (10, 13), (11, 16), (12, 17)),
         ((1, 3), (2, 4), (5, 7), (8, 10), (9, 11), (13, 15), (14, 17)), 444, None, 844),
        (((0, 5), (1, 6), (2, 7), (3, 16), (4, 17), (8, 14), (9, 15), (10, 12), (11, 13)),
         ((1, 3), (2, 5), (6, 17), (8, 10), (9, 11), (12, 14), (13, 15)), 444, None, 844),
    )
    for fourth, fifth, size, pivot, expected in examples:
        image = fastcore.apply_layer(WIDTH, fastcore.apply_layer(WIDTH, initial, fourth), fifth)
        active = fastcore.nonredundant(WIDTH, image)
        edges, required, rounds, isolated = rank_activity_filter(
            WIDTH, image, active, remaining=3, maximal_first=True)
        if len(image) != size or isolated != pivot:
            raise ValueError('A rank activity sample changed')
        if pivot is not None:
            print(f'Wire {pivot} loses every sixth activity. Rank-pruning rounds {len(rounds)}.', flush=True)
            continue
        if (len(edges), len(required)) != (64, 10):
            raise ValueError('A rank activity sample changed its sixth matching constraints')
        columns = rank_columns(WIDTH, image)
        last, support = shared_final_activity(WIDTH, image, edges, remaining=3,
                                             required=required, maximal_first=True)
        perfect = sum(1 << a for a in range(0, WIDTH, 2))
        if last != 1 << final_matchings(WIDTH).index(perfect):
            raise ValueError('A shared rank sample admits a different final matching')
        checked = compatible = 0
        for sixth in required_matchings(WIDTH, edges, required):
            checked += 1
            if final := matching_final_support(sixth, support, last):
                compatible += 1
                if rank_next_layer(*columns, remaining=3, previous=sixth, maximal_previous=True,
                                   final_candidates=final) is not None:
                    raise ValueError('A rank activity sample retains a seventh matching')
        if (checked, compatible) != (expected, 216):
            raise ValueError(f'A rank activity sample now leaves {compatible} of {checked} candidates')
        print(f'The common final matching leaves {compatible} of {checked:,} candidate sixth matchings. '
              'None has a compatible seventh.', flush=True)

    control = json.loads((HERE / 'results/prefix-parity-crosschecks.json').read_text())[1]['network']
    prefix = tuple(tuple(map(tuple, layer)) for layer in control)
    if len(prefix) != 11 or len(fastcore.outputs(WIDTH, prefix)) != WIDTH + 1:
        raise ValueError('The positive rank control no longer sorts')
    image = fastcore.outputs(WIDTH, prefix[:6])
    first = prefix[6]
    edges, required, _, isolated = rank_activity_filter(
        WIDTH, image, fastcore.nonredundant(WIDTH, image), remaining=3)
    if (isolated is not None or not set(first) <= set(edges)
            or not required <= {v for edge in first for v in edge}
            or rank_next_layer(*rank_columns(WIDTH, image), remaining=3, previous=first) is None):
        raise ValueError('The rank activity checks rejected the sorting control')
    last, support = shared_final_activity(WIDTH, image, edges, remaining=3, required=required)
    known_final = sum(1 << a for a, _ in prefix[-1])
    if not matching_final_support(first, support, last) & (1 << final_matchings(WIDTH).index(known_final)):
        raise ValueError('The shared rank activity checks rejected the sorting control')
    print('The verified eleven-layer sorting network passes the rank checks.', flush=True)


def replay_catalogues(token, records, depth, jobs, *, selection=None):
    """Check exact catalogue rows, with optional reuse of earlier atlas representatives."""
    full_records = records
    if selection is not None:
        selection = tuple(selection)
        if (depth != 2 or not selection or any(type(i) is not int for i in selection)
                or selection != tuple(sorted(set(selection)))
                or selection[0] < 0 or selection[-1] >= len(records)):
            raise ValueError('Expected increasing indices in the two-layer catalogue')
        records = records[:selection[-1] + 1]
    templates = [checked_prefix(9, layers, depth=depth) for layers, _ in records]
    if not isinstance(token, PrefixReplayCache) or not templates:
        return check_catalogue_rows(token, records, templates, depth, jobs, selection)

    # The row lists already live in the proof. Remember that the whole
    # catalogue was checked so a restart can skip grouping its child images.
    from fcntl import LOCK_EX, flock

    directory = token.directory / 'checked-catalogues'
    directory.mkdir(exist_ok=True)
    identity = token.digest.copy()
    identity.update(catalogue_checker_digest(depth))
    options = sorted((name, value) for name, value in os.environ.items() if name.startswith('TOK_'))

    def receipt_path(rows, indices):
        key = identity.copy()
        key.update(json.dumps((depth, indices, rows, options)).encode())
        return directory / (key.hexdigest() + '.receipt')

    def restore_catalogues():
        indices = range(len(records)) if selection is None else selection
        chosen = [templates[i] for i in indices]
        atlas = [(nonredundant_mask(9, fastcore.outputs(9, templates[i])), records[i][1])
                 for i in indices]
        print(f'{len(atlas):,} checked nine-wire catalogues reused.', flush=True)
        return chosen, atlas

    if selection is not None:
        try:
            if receipt_path(full_records, None).read_bytes() == b'checked\n':
                return restore_catalogues()
        except FileNotFoundError:
            pass

    path = receipt_path(records, selection)
    with path.open('a+b') as receipt:
        flock(receipt, LOCK_EX)
        receipt.seek(0)
        if receipt.read() == b'checked\n':
            return restore_catalogues()
        result = check_catalogue_rows(token, records, templates, depth, jobs, selection)
        receipt.truncate(0)
        receipt.write(b'checked\n')
        return result


@cache
def catalogue_checker_digest(depth):
    sources = [
        Path(__file__), HERE / 'r0381_sparse_thirds.py', HAND / 'diamond_block_replay.py',
        HAND / 'component_clauses.py', HAND / 'd17_fifth_intersection.py', HAND / 'diamond_classes.py',
        HAND / 'diamond_slice_replay.py', HAND / 'prefix_compression.py', HAND / 'late_layer_rules.py',
        HAND.parent / 'fastcore.py', HAND.parent / 'fastcore.c',
    ]
    if depth == 2:
        from d17_cut_four import ALTERNATE_CUTS, CUTS, EXCEPTIONAL_COVER, EXTRA_CUTS, FOURTH_COMPATIBILITY

        sources += [
            HERE / 'half_blind_fifth.py', HERE / 'nine_wire_two_layer.py', HERE / 'd17_cut_four.py',
            HAND / 'd17_residual_replay.py', CUTS, EXTRA_CUTS, ALTERNATE_CUTS, FOURTH_COMPATIBILITY,
            EXCEPTIONAL_COVER,
        ]
    digest = sha256(b'd18-checked-nine-wire-catalogue-v1')
    for path in sources:
        digest.update(sha256(path.read_bytes()).digest())
    return digest.digest()


def check_catalogue_rows(token, records, templates, depth, jobs, selection):
    if depth == 2 and templates:
        from d17_cut_four import archived_five_layer_templates

        excluded = (*archived_five_layer_templates()[9].values(),
                    *archived_five_layer_templates(supplemental=True)[9].values())
        catalogues = shared_orbit_catalogues(token, 9, templates, jobs,
                                             excluded_prefixes=excluded, selection=selection)
        if selection is not None:
            templates = [templates[i] for i in selection]
            records = [records[i] for i in selection]
        atlas = []
        for prefix, actual, (_, expected) in zip(templates, catalogues, records, strict=True):
            if actual != expected or not actual:
                raise ValueError(f'The catalogue changed for {prefix}')
            atlas.append((nonredundant_mask(9, fastcore.outputs(9, prefix)), actual))
        return templates, atlas

    def catalogue(row):
        return regenerate_catalogue(token, *row)

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        atlas = list(pool.map(catalogue, zip(templates, (row[1] for row in records), strict=True)))
    return templates, atlas


def verify_singleton_sixth(token, prefix, image):
    mask = sum(edge_bits(9)[edge] for edge in SINGLETON_MATCHING)
    templates, atlas = replay_catalogues(token, [(SINGLETON_PREFIX, [mask])], 3, 1)
    lookup = image_lookup(templates, allow_missing=True)
    fourth = ((0, 4), (1, 5), (2, 6), (3, 7), (8, 12), (9, 14), (10, 16), (11, 15), (13, 17))
    fifth = ((2, 4), (3, 5), (9, 13), (10, 12), (11, 17), (14, 16))
    views = {view for signs, pairs, _, _ in pair_slices(prefix, image)
             if (view := signed_prefix_view((pairs, fourth, fifth), signs, lookup)) is not None}
    conflict = ((0, (1, 2, 4, 3, 9, 12, 11, 13, 14)), (0, (1, 2, 4, 3, 10, 11, 17, 12, 14)))
    if not set(conflict) <= views or mate_constraints(atlas)(conflict) is not None:
        raise ValueError('The two-view singleton-catalogue witness changed')
    print(f'The singleton catalogue has {len(views)} placements in the sample. '
          'Two of them force different mates for wire 12.', flush=True)
    return templates, atlas


def compile_fiber_counter(directory, *, name='nine-real-fibers'):
    from signed_fourth_cover import fiber_visitor_path

    counter = directory / name
    source = HERE / 'nine_real_fibers.cpp'
    compiler = ['c++', '-O3', '-std=c++17']
    subprocess.run([*compiler, str(source), '-o', str(counter)], check=True)
    subprocess.run([*compiler, '-shared', '-fPIC', '-DD18_FIBER_VISITOR', str(source),
                    '-o', str(fiber_visitor_path(counter))], check=True)
    return counter


def verify_idle_final_pair_tail(counter, screen, image, fourth, states, locate, atlas, mergers, ten_atlas):
    from d17_fourth_compatibility import lift
    from merger_ten_views import blind_ten_views
    from rank_activity import rank_activity_filter
    from signed_branch_replay import enumerate_shifted_fifths, shifted_edges, sorted_pair_views
    from signed_fourth_cover import matching_slices

    cut_four = fastcore.apply_layer(WIDTH, image, fourth)
    products = matching_slices(counter, cut_four, 4, oriented=True)
    extra = set(sorted_pair_views(products, {3: len(atlas), 4: len(atlas) + 1}))
    if None in extra:
        raise ValueError('The last first matching now has an immediate cut-four exclusion')
    views = extra | set(signed_views(fourth, states, locate))
    fifths = enumerate_shifted_fifths(screen, [*atlas, *mergers], views, shifted_edges(cut_four, fourth))
    ten_domains = []
    for dest in sorted({dest for dest, _ in blind_ten_views(BLOCKS, fourth)}):
        scope, rows = lift(*ten_atlas, dest, ambient=WIDTH)
        ten_domains.append((scope, {row for row, _ in rows}))
    bits = edge_bits(WIDTH)
    remaining = []
    for fifth in fifths:
        mask = sum(bits[e] for e in fifth)
        if all(mask & scope in rows for scope, rows in ten_domains):
            remaining.append(fifth)
    if (len(fifths), len(ten_domains), len(remaining)) != (140, 3, 8):
        raise ValueError('The last first matching has a different fifth-layer census')
    isolated_wires = []
    for fifth in remaining:
        cut_five = fastcore.apply_layer(WIDTH, cut_four, fifth)
        _, _, _, isolated = rank_activity_filter(
            WIDTH, cut_five, shifted_edges(cut_five, fifth), remaining=3, maximal_first=True)
        if isolated is None:
            raise ValueError('A fifth matching with the final pair idle in layer four remains')
        isolated_wires.append(isolated)
    print(f'The last first matching admits {len(fifths)} projected fifths and {len(remaining)} '
          f'after the ten-wire views. Rank activity excludes all eight on wires {isolated_wires}.', flush=True)


def prepare_idle_pair_tail(screen, counter, image, states, templates, atlas, mergers, ten_atlas,
                           sixth_templates, sixth_atlas, d17_search=None, receipts=None):
    global idle_pair_tail
    bank = None
    if d17_search is not None:
        from d17_cut_four import D17CutBank

        bank = D17CutBank(counter.parent, search_binary=d17_search)
    idle_pair_tail = (screen, counter, image, states, image_lookup(templates), atlas, mergers, ten_atlas,
                      image_lookup(sixth_templates, allow_missing=True), sixth_atlas, mate_constraints(sixth_atlas),
                      bank)
    global idle_pair_receipts
    idle_pair_receipts = receipts


def check_idle_pair_tail(fourth):
    from d17_fourth_compatibility import lift
    from merger_ten_views import blind_ten_views, mixed_fifth_excludes
    from signed_branch_replay import enumerate_shifted_fifths, shifted_edges, sorted_pair_views
    from signed_fourth_cover import matching_slices

    screen, counter, image, states, locate, atlas, mergers, ten_atlas, sixth_lookup, sixth_atlas, mates, bank = idle_pair_tail
    cut_four = None
    if bank is not None:
        cut_four = fastcore.apply_layer(WIDTH, image, fourth)
        if bank.witness(counter, cut_four) is not None:
            return Counter(d17_fourth=1), []
    if mixed_fifth_excludes(BLOCKS, image, fourth, states, locate, atlas, ten_atlas):
        return Counter(mixed=1), []
    if cut_four is None:
        cut_four = fastcore.apply_layer(WIDTH, image, fourth)
    products = list(matching_slices(counter, cut_four, 4, oriented=True))
    refs = {3: len(atlas), 4: len(atlas) + 1}
    extra = set(sorted_pair_views(products, refs))
    if None in extra:
        return Counter(cut_four=1), []
    views = extra | set(signed_views(fourth, states, locate))
    fifths = enumerate_shifted_fifths(screen, [*atlas, *mergers], views, shifted_edges(cut_four, fourth))
    if not fifths:
        return Counter(cut_four=1), []
    counts = Counter(fifths=len(fifths))
    conflicts = merger_cycle_conflicts(image, fourth)
    paths = merger_path_conflicts(fourth)
    ten_domains = []
    for dest in {dest for dest, _ in blind_ten_views(BLOCKS, fourth)}:
        scope, rows = lift(*ten_atlas, dest, ambient=WIDTH)
        ten_domains.append((scope, {mask for mask, _ in rows}))
    cuts = [(tuple(0 if real >> v & 1 else 1 if high >> v & 1 else -1 for v in range(WIDTH)), pairs)
            for real, high, pairs in products]
    bits = edge_bits(WIDTH)
    remaining = []
    for fifth in fifths:
        if any(pair.issubset(fifth) for pair in conflicts):
            counts['cycle'] += 1
            continue
        if any(edge in fifth and all(idle not in comparison for comparison in fifth) for edge, idle in paths):
            counts['path'] += 1
            continue
        mask = sum(bits[e] for e in fifth)
        if any(mask & scope not in rows for scope, rows in ten_domains):
            counts['ten'] += 1
            continue
        old = (signed_prefix_view((pairs, fourth, fifth), signs, sixth_lookup) for signs, pairs, _, _ in states)
        new = (signed_prefix_view((pairs, fifth, ()), signs, sixth_lookup) for signs, pairs in cuts)
        constraints = mates((view for view in (*old, *new) if view is not None), include_bans=True)
        if constraints is None:
            counts['mates'] += 1
            continue
        cut_five = fastcore.apply_layer(WIDTH, cut_four, fifth)
        if rank_sixth_excludes(cut_five, fifth, sixth_atlas, *constraints):
            counts['rank'] += 1
        elif bank is not None and bank.fifth_tail_witness(counter, cut_five) is not None:
            counts['d17_fifth'] += 1
        else:
            remaining.append(fifth)
    return counts, remaining


def merger_tail_context(screen, counter, image, states, templates, atlas, mergers, ten_atlas,
                        sixth_templates, sixth_atlas, d17_search):
    inputs = [screen, counter]
    if d17_search is not None:
        from d17_cut_four import ALTERNATE_CUTS, ARCHIVE, CUTS, EXCEPTIONAL_COVER, EXTRA_CUTS, FOURTH_COMPATIBILITY

        inputs += [HAND / 'diamond_slice_search.c', ARCHIVE, CUTS, ALTERNATE_CUTS, EXTRA_CUTS,
                   EXCEPTIONAL_COVER, FOURTH_COMPATIBILITY]
    views = [(signs, sorted(pairs), dest, sorted(effects.items())) for signs, pairs, dest, effects in states]
    data = ('d18-merger-idle-tail-v1', sorted(image), views, templates, atlas, mergers, ten_atlas,
            sixth_templates, sixth_atlas, [sha256(Path(path).read_bytes()).hexdigest() for path in inputs])
    return sha256(json.dumps(data).encode()).hexdigest()


def checked_merger_tail_counts(counts):
    if not isinstance(counts, dict) or counts.keys() - {*MERGER_FOURTH_CHECKS, *MERGER_FIFTH_CHECKS, 'fifths'}:
        raise ValueError('Invalid merger suffix proof counts')
    if any(type(count) is not int or count < 0 for count in counts.values()):
        raise ValueError('Invalid merger suffix proof counts')
    counts = Counter(counts)
    fourths = sum(counts[key] for key in MERGER_FOURTH_CHECKS)
    if (fourths + bool(counts['fifths']) != 1
            or counts['fifths'] != sum(counts[key] for key in MERGER_FIFTH_CHECKS)):
        raise ValueError('Invalid merger suffix proof counts')
    return counts


def replay_merger_tail(fourth):
    if idle_pair_receipts is None:
        counts, remaining = check_idle_pair_tail(fourth)
        return counts, remaining, False
    from fcntl import LOCK_EX, flock

    directory, context = idle_pair_receipts
    digest = sha256(json.dumps((context, fourth)).encode()).hexdigest()
    path = directory / (digest + '.jsonl')
    with path.open('a+b') as receipt:
        flock(receipt, LOCK_EX)
        receipt.seek(0)
        saved = receipt.read()
        if saved.endswith(b'\n'):
            return checked_merger_tail_counts(json.loads(saved)), [], True
        counts, remaining = check_idle_pair_tail(fourth)
        if not remaining:
            counts = checked_merger_tail_counts(counts)
            receipt.truncate(0)
            receipt.write((json.dumps(counts) + '\n').encode())
        return counts, remaining, False


def replay_idle_pair_tail(token, screen, counter, image, states, templates, atlas, proof, fourths, jobs, method,
                          *, d17_search=None, checkpoints=None):
    from nine_wire_merge_atlas import merge_catalogue
    from ten_wire_pair_catalogue import five_pair_catalogue

    mergers = [merge_catalogue(token, k, jobs)[:2] for k in (3, 4)]
    ten_atlas = five_pair_catalogue(token, mergers[1], jobs)
    singleton = sum(edge_bits(9)[edge] for edge in SINGLETON_MATCHING)
    sixth_templates, sixth_atlas = replay_catalogues(token, [*proof['sixth_templates'], (SINGLETON_PREFIX, [singleton])],
                                                     3, jobs)
    setup = (screen, counter, image, states, templates, atlas, mergers, ten_atlas,
             sixth_templates, sixth_atlas, d17_search)
    receipts = None
    if checkpoints is not None:
        directory = checkpoints / 'merger-tails'
        directory.mkdir(parents=True, exist_ok=True)
        receipts = directory, merger_tail_context(*setup)
    counts = Counter()
    reused = 0
    with ProcessPoolExecutor(max_workers=jobs, mp_context=get_context(method), initializer=prepare_idle_pair_tail,
                             initargs=(*setup, receipts)) as pool:
        for fourth, (result, remaining, saved) in zip(fourths, pool.map(replay_merger_tail, fourths), strict=True):
            if remaining:
                raise ValueError(f'A first matching {fourth} retains the fifth matching {remaining[0]}')
            counts.update(result)
            reused += saved
    if counts['fifths'] != sum(counts[key] for key in MERGER_FIFTH_CHECKS):
        raise ValueError('The size-eight suffix replay failed to account for a fifth matching')
    if receipts is not None:
        print(f'Checked {len(fourths) - reused:,} suffix proofs and reused {reused:,}.', flush=True)
    print(f'{counts["mixed"]:,} first matchings fail the mixed screen and '
          f'{counts["cut_four"]:,} fail the cut-four signed screen.', flush=True)
    if d17_search is not None:
        print(f'The D(17) archive excludes {counts["d17_fourth"]:,} first matchings and '
              f'{counts["d17_fifth"]:,} fifth matchings.', flush=True)
    print(f'{counts["fifths"]:,} fifth matchings. Cycle replacements exclude {counts["cycle"]:,}, '
          f'path transfers exclude {counts["path"]:,}, '
          f'ten-wire views exclude {counts["ten"]:,}, mate tests exclude {counts["mates"]:,}, '
          f'and rank tests exclude {counts["rank"]:,}.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--cap', type=int, choices=range(1, 10), default=4)
    scope.add_argument('--perfect-sample', action='store_true')
    scope.add_argument('--rank-sample', action='store_true', help='replay three merger prefixes using rank bounds')
    scope.add_argument('--singleton-sample', action='store_true', help='check a two-view sixth obstruction')
    scope.add_argument('--mixed-sample', action='store_true', help='check a mixed nine- and ten-wire obstruction')
    scope.add_argument('--eight-wire-transfers', action='store_true',
                       help='check the eight-wire transfers to the closed perfect-first merger')
    scope.add_argument('--size-seven', action='store_true', help='exclude all maximal size-seven first matchings')
    scope.add_argument('--idle-final-pair', action='store_true', help='replay size eight with wires 16 and 17 idle')
    scope.add_argument('--idle-pair', nargs=2, type=int, choices=range(WIDTH), metavar='WIRE',
                       help='replay size eight for the given idle pair and its symmetric choices')
    parser.add_argument('--minimum', type=int, choices=range(10), default=0)
    parser.add_argument('--maximal', action='store_true', help='require maximal augmentation on the idle wires')
    parser.add_argument('--first-replacements', action='store_true',
                        help='prune first matchings by local and isolated-run image inclusion')
    parser.add_argument('--count-only', action='store_true', help='count first-matching orbits without the suffix replay')
    parser.add_argument('--native-projected', action='store_true',
                        help='apply the shifted mate, omission and projected join checks in one pass')
    parser.add_argument('--singleton-sixth', action='store_true', help='include the extra singleton sixth catalogue')
    parser.add_argument('--mixed-ten', action='store_true', help='apply blind ten-wire views after the fifth screen')
    parser.add_argument('--rank-tail', action='store_true', help='apply cut-four views and rank tests to remaining fifths')
    parser.add_argument('--d17-cut-bank', action=argparse.BooleanOptionalAction,
                        help='use the archived D(17) signed cuts for --idle-pair (default: enabled)')
    parser.add_argument('--narrow-replay-cache', type=Path, metavar='DIR',
                        help='reuse completed narrow proofs from this directory')
    parser.add_argument('--fourth-checkpoints', type=Path, metavar='DIR',
                        help='save and reuse narrow proofs, native fourth-matching batches and idle-pair suffixes')
    parser.add_argument('--fourth-snapshot', action='store_true',
                        help='check suffixes from already saved fourth-matching batches of an idle pair')
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    if args.minimum > args.cap or (args.perfect_sample and args.minimum):
        parser.error('--minimum is only available within the selected census range')
    if args.perfect_sample and (args.maximal or args.count_only or args.first_replacements):
        parser.error('--perfect-sample runs the complete replay on a sample')
    if args.idle_pair is not None and args.idle_pair[0] == args.idle_pair[1]:
        parser.error('--idle-pair requires distinct wires')
    if args.d17_cut_bank is not None and args.idle_pair is None:
        parser.error('--d17-cut-bank and --no-d17-cut-bank apply to --idle-pair')
    idle_scope = args.idle_final_pair or args.idle_pair is not None
    native_projected = args.native_projected or idle_scope or args.size_seven
    if args.fourth_checkpoints is not None and not native_projected:
        parser.error('--fourth-checkpoints requires a native projected fourth-matching replay')
    if args.fourth_snapshot and (args.fourth_checkpoints is None or args.idle_pair is None or args.count_only):
        parser.error('--fourth-snapshot requires --idle-pair and --fourth-checkpoints for a suffix replay')
    replay_cache = args.narrow_replay_cache
    if replay_cache is None and args.fourth_checkpoints is not None:
        replay_cache = args.fourth_checkpoints / 'narrow-replays'
    four_wire_only = args.size_seven or (args.idle_pair is not None and not args.first_replacements)
    use_d17_cut_bank = args.idle_pair is not None and args.d17_cut_bank is not False
    if args.rank_sample:
        verify_rank_samples()
        return
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    source = COVER.read_bytes()
    if sha256(source).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    prefix = json.loads(source.splitlines()[CASE])['layers']
    initial = verify_signed_image(prefix)
    image = set(fastcore.apply_layer(WIDTH, initial, THIRD))
    if image != chain_product() or not image <= initial:
        raise ValueError('The saturated internal third layer does not produce the claimed chain product')
    if args.eight_wire_transfers:
        for idle in ((0, 4), (1, 4), (2, 4)):
            masks = eight_wire_transfer_masks(image, idle)
            print(f'Idle pair {idle} has {len(masks)} checked eight-wire transfers.')
        return
    if args.singleton_sample:
        with TemporaryDirectory(prefix='d18-block-singleton-') as temporary:
            verify_singleton_sixth(compile_token(Path(temporary), replay_cache=replay_cache),
                                   prefix, image)
        return
    if args.mixed_sample:
        from merger_ten_views import verify_mixed_sample

        with TemporaryDirectory(prefix='d18-block-mixed-') as temporary:
            verify_mixed_sample(compile_token(Path(temporary), replay_cache=replay_cache),
                                proof['templates'], BLOCKS, image,
                                pair_slices(prefix, image), jobs=args.jobs)
        return
    _, root_group = symmetry_group()
    group = fourth_group(THIRD, root_group)
    gens = generators(group)
    validate_generators(image, gens, group)
    active = fastcore.nonredundant(WIDTH, image)
    sizes = burnside(active, gens, group)
    if sum(sizes) != 6_121_273:
        raise ValueError('The first-matching census of the merger changed')
    pairs = set()
    if args.maximal or args.first_replacements or idle_scope or args.size_seven:
        pairs, sizes = maximal_census(image, active, gens, group)
    before_counts = sum(sizes[args.minimum:args.cap + 1])
    jobs = None
    if args.first_replacements or idle_scope or args.size_seven:
        from merger_first_layers import first_matching_jobs

        selected = [size for size in range(args.minimum, args.cap + 1) if sizes[size]]
        idle = None
        if idle_scope:
            selected = [8]
            a, b = args.idle_pair or (16, 17)
            if tuple(sorted((a, b))) in pairs:
                parser.error('The idle pair admits another comparison and needs no replay')
            idle = min((1 << order[a]) | (1 << order[b]) for order, _ in group)
        if args.size_seven:
            selected = [7]
            before_counts = sizes[7]
        jobs, totals = first_matching_jobs([*prefix, THIRD], image, BLOCKS, group, selected, idle_set=idle,
                                           four_wire_only=four_wire_only)
        if idle_scope and len(jobs) != 1:
            raise ValueError('The idle-pair orbit is missing from the first-matching census')
        if args.idle_final_pair and totals != {8: (8_248, 8_248, 8_223, 8_223)}:
            raise ValueError('The census with the final pair idle changed')
        if args.size_seven and totals != {7: (1_264_579, 1_045_451, 1_045_451, 1_045_451)}:
            raise ValueError('The size-seven merger census changed')
        for size, (base, local, isolated, six) in totals.items():
            if idle_scope:
                before_counts = base
            elif base != sizes[size]:
                raise ValueError('The maximal merger census changed before the local replacements')
            if four_wire_only:
                print(f'{size} comparisons. {base:,} orbits, {local:,} after four-wire replacements.', flush=True)
                continue
            print(f'{size} comparisons. {base:,} orbits, {local:,} after four-wire replacements '
                  f'and {isolated:,} after isolated-run replacements.', flush=True)
            if size == 8:
                print(f'{six:,} remain after replacing two comparisons with three.', flush=True)
        if args.count_only:
            return
    if args.count_only:
        print(f'{before_counts:,} first-matching orbits in the selected range')
        print('Orbits by size', sizes)
        return

    states = pair_slices(prefix, image)
    bits = edge_bits(WIDTH)
    rules = []
    if not four_wire_only:
        rules = [({edge for edge, bit in bits.items() if bit & mask}, minimum)
                 for mask, minimum in count_tests(prefix, THIRD, trace_third(prefix, THIRD))]
    if args.perfect_sample:
        fourths = sample_perfect_fourths(set(active), rules)
        print(f'{len(fourths):,} sampled perfect matchings pass the count rules', flush=True)
    elif jobs is not None:
        fourths = []
        for size, allowed, stabilizer, forbidden in jobs:
            requirements = [(scope & allowed, minimum) for scope, minimum in rules]
            requirements.append((set(allowed), size))
            for layer in fastcore.canonical_layers(
                    WIDTH, allowed, size, [(order, False) for order in stabilizer], requirements=requirements):
                if not any(pattern.issubset(layer) for pattern in forbidden):
                    fourths.append(layer)
        if four_wire_only and len(fourths) != sum(census[1] for census in totals.values()):
            raise ValueError('The enumeration changed the four-wire matching census')
        rule_name = 'four-wire replacements' if four_wire_only else 'replacements and count rules'
        print(f'{before_counts:,} first-matching orbits, {len(fourths):,} pass {rule_name}', flush=True)
    else:
        others = sorted(group - set(gens))
        Random(18).shuffle(others)
        if args.minimum:
            rules.append((set(active), args.minimum))
        for a, b in sorted(pairs):
            rules.append(({edge for edge in active if a in edge or b in edge}, 1))
        fourths = fastcore.canonical_layers(WIDTH, active, args.cap, gens + others, requirements=rules)
        print(f'{before_counts:,} first-matching orbits, {len(fourths):,} pass the count rules', flush=True)

    with TemporaryDirectory(prefix='d18-block-merger-') as temporary:
        directory = Path(temporary)
        idle_counter = compile_fiber_counter(directory) if args.idle_pair is not None else None
        d17_search = None
        fourth_families = None
        if use_d17_cut_bank:
            from d17_cut_four import D17CutBank
            from diamond_slice_discover import compile_search

            d17_search = compile_search(directory)
            bank = D17CutBank(directory, search_binary=d17_search)
            scopes = bank.fourth_scopes(idle_counter, image, jobs[0].allowed)
            retained = []
            for fourth in fourths:
                mask = sum(bits[edge] for edge in fourth)
                if all(mask & scope for scope in scopes):
                    retained.append(fourth)
            print(f'{len(scopes):,} D(17) cut-three scopes leave {len(retained):,} of {len(fourths):,} '
                  'first matchings.', flush=True)
            if not retained:
                print(f'The idle-pair orbit of {tuple(sorted(args.idle_pair))} is excluded.', flush=True)
                return
            fourths = retained
        if args.idle_pair is not None:
            from joint_third_augmentation import fourth_augmentation_rules
            from d17_fourth_compatibility import edges_in

            pair = tuple(edges_in(idle))
            if pair == (1, 4) and use_d17_cut_bank:
                fourth_families = bank.checked_fourth_families(frozenset(image), (*prefix, THIRD))
                print(f'{sum(len(patterns) for _, patterns in fourth_families):,} verified D(17) preimage '
                      'projections precede the fourth-matching join.', flush=True)
            additions = fourth_augmentation_rules(image, jobs[0].allowed, (), targets={pair})
            if additions:
                triggers = [sum(bits[edge] for edge in comparisons) for _, comparisons in additions]
                retained = []
                for fourth in fourths:
                    mask = sum(bits[edge] for edge in fourth)
                    if not any(mask & trigger == trigger for trigger in triggers):
                        retained.append(fourth)
                print(f'Conditional augmentation transfers {len(fourths) - len(retained):,} first matchings '
                      'to the closed perfect merger case.', flush=True)
                if not retained:
                    print(f'The idle-pair orbit of {tuple(sorted(args.idle_pair))} is excluded.', flush=True)
                    return
                fourths = retained
            if masks := eight_wire_transfer_masks(image, pair):
                retained = []
                for fourth in fourths:
                    mask = sum(bits[edge] for edge in fourth)
                    if not any(mask & required == required for required in masks):
                        retained.append(fourth)
                print(f'Eight-wire transfers exclude {len(fourths) - len(retained):,} first matchings '
                      'using the perfect merger case.', flush=True)
                if not retained:
                    print(f'The idle-pair orbit of {tuple(sorted(args.idle_pair))} is excluded.', flush=True)
                    return
                fourths = retained
        token = compile_token(directory, replay_cache=replay_cache)
        screen = directory / 'matching-atlas-screen'
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'matching_atlas_screen.cpp'),
                        '-o', str(screen)], check=True)

        templates, atlas = replay_catalogues(token, proof['templates'], 2, args.jobs)
        print(f'{len(atlas)} fifth-layer catalogues replayed', flush=True)
        batch_size = 64
        stages = STAGE_SIZES
        worker = check_batch
        initialize = prepare
        setup = directory, screen, states, templates, atlas
        if native_projected:
            from signed_fourth_cover import projection_input

            native = directory / 'signed-mate-screen'
            subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'signed_mate_screen.cpp'),
                            '-o', str(native)], check=True)
            batch_size = 1024
            stages = STAGE_SIZES[-1:]
            worker = check_native_batch
            initialize = prepare_native
            omissions = not (idle_scope or args.size_seven)
            checkpoints = None if args.fourth_checkpoints is None else args.fourth_checkpoints / 'preset-fourths'
            setup = (native, states, projection_input(templates, atlas, require_complete=True), omissions,
                     checkpoints, args.fourth_snapshot, fourth_families)
        batches = ((i, fourths[i:i + batch_size]) for i in range(0, len(fourths), batch_size))
        totals = [0] * len(stages)
        shared_fifths = []
        checked = 0
        method = 'fork' if 'fork' in get_all_start_methods() else 'spawn'
        with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context(method), initializer=initialize,
                                 initargs=setup) as pool:
            for number, result in enumerate(pool.map(worker, batches)):
                if result is None:
                    continue
                counts, live = result
                checked += min(batch_size, len(fourths) - number * batch_size)
                totals = [a + b for a, b in zip(totals, counts, strict=True)]
                shared_fifths.extend(live)
                if not args.fourth_snapshot and (number + 1) * batch_size % 4096 == 0:
                    print(f'Checked {checked:,} first matchings. '
                          f'{len(shared_fifths):,} have a common next matching', flush=True)
        if args.fourth_snapshot:
            print(f'Loaded projected checks for {checked:,} of {len(fourths):,} first matchings.', flush=True)
        kind = ('first matchings in the snapshot' if args.fourth_snapshot else
                'sampled first matchings' if args.perfect_sample else 'first-matching orbits')
        for size, remaining in zip(stages, totals, strict=True):
            print(f'{remaining:,} {kind} have a common next matching across {size} slices', flush=True)
        if args.idle_final_pair and (len(fourths), len(shared_fifths)) != (8_223, 16):
            raise ValueError('The nine-wire replay with the final pair idle changed')
        if args.idle_pair is not None:
            if shared_fifths:
                replay_idle_pair_tail(token, screen, idle_counter, image, states, templates, atlas, proof,
                                      shared_fifths, args.jobs, method, d17_search=d17_search,
                                      checkpoints=args.fourth_checkpoints)
            if checked == len(fourths):
                print(f'The idle-pair orbit of {tuple(sorted(args.idle_pair))} is excluded.', flush=True)
            return
        if args.size_seven:
            if (len(fourths), len(shared_fifths)) != (1_045_451, 11):
                raise ValueError('The size-seven projected fifth census changed')
            refs = (0, 8, 14, 78)
            records = [proof['sixth_templates'][ref] for ref in refs]
            sixth_templates, sixth_atlas = replay_catalogues(token, records, 3, args.jobs)
            prepare_sixths(directory, screen, [*prefix, THIRD], states, templates, atlas,
                           sixth_templates, sixth_atlas, pairwise=True)
            if check_sixth_batch((0, shared_fifths)) != (62, 62, 0, 0, []):
                raise ValueError('The size-seven sixth mate replay changed')
            print('Four sixth-layer catalogues exclude all 62 fifth matchings by two-view mate contradictions.',
                  flush=True)
            return
        if shared_fifths and (args.mixed_ten or args.idle_final_pair):
            from merger_ten_views import mixed_fifth_excludes
            from nine_wire_merge_atlas import merge_catalogue
            from ten_wire_pair_catalogue import five_pair_catalogue

            four_pair_atlas = merge_catalogue(token, 4, args.jobs)[:2]
            ten_atlas = five_pair_catalogue(token, four_pair_atlas, args.jobs)
            locate = image_lookup(templates)
            remaining = [fourth for fourth in shared_fifths
                         if not mixed_fifth_excludes(BLOCKS, image, fourth, states, locate, atlas, ten_atlas)]
            print(f'Mixed nine- and ten-wire views exclude {len(shared_fifths) - len(remaining):,} '
                  f'of the surviving first matchings. {len(remaining):,} remain.', flush=True)
            shared_fifths = remaining
            if args.idle_final_pair:
                if len(shared_fifths) != 1:
                    raise ValueError('The mixed replay with the final pair idle changed')
                mergers = [merge_catalogue(token, 3, args.jobs)[:2], four_pair_atlas]
                verify_idle_final_pair_tail(compile_fiber_counter(directory), screen, image, shared_fifths[0],
                                            states, locate, atlas, mergers, ten_atlas)
                return
        if shared_fifths:
            sixth_records = proof['sixth_templates']
            if args.perfect_sample and 'block_merger_sample_sixth_refs' in proof:
                refs = proof['block_merger_sample_sixth_refs']
                if len(set(refs)) != len(refs) or any(not 0 <= i < len(sixth_records) for i in refs):
                    raise ValueError('Invalid sixth catalogue references for the perfect-matching sample')
                sixth_records = [sixth_records[i] for i in refs]
            sixth_templates, sixth_atlas = replay_catalogues(token, sixth_records, 3, args.jobs)
            if args.singleton_sixth:
                extra_templates, extra_atlas = verify_singleton_sixth(token, prefix, image)
                sixth_templates.extend(extra_templates)
                sixth_atlas.extend(extra_atlas)
            print(f'{len(sixth_atlas)} sixth-layer catalogues replayed', flush=True)
            rank_setup = ()
            if args.rank_tail:
                from nine_wire_merge_atlas import merge_catalogue

                rank_setup = (compile_fiber_counter(directory),
                              [merge_catalogue(token, k, args.jobs)[:2] for k in (3, 4)], args.first_replacements)
            batches = ((i, shared_fifths[i:i + 64]) for i in range(0, len(shared_fifths), 64))
            fifth_count = isolated = disconnected = open_count = 0
            witness = []
            with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context(method),
                                     initializer=prepare_sixths,
                                     initargs=(directory, screen, [*prefix, THIRD], states, templates, atlas,
                                               sixth_templates, sixth_atlas, *rank_setup)) as pool:
                for fifths, rejected, cannot_connect, remaining, example in pool.map(check_sixth_batch, batches):
                    fifth_count += fifths
                    isolated += rejected
                    disconnected += cannot_connect
                    open_count += remaining
                    if example and not witness:
                        witness = example
            check = 'sixth-layer and rank checks' if args.rank_tail else 'shared sixth check'
            normalized = ' after cycle replacements' if args.rank_tail and args.first_replacements else ''
            print(f'{fifth_count:,} fifth matchings{normalized}, {isolated:,} fail the mandatory-wire test, '
                  f'{disconnected:,} fail the connectivity test, {open_count:,} remain after the {check}')
            if witness:
                print(f'Example continuation with a fifth matching {witness[0]}')
                raise SystemExit(1)


if __name__ == '__main__':
    main()
