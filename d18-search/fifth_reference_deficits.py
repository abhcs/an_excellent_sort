"""Verify fifth-matching families by repairing missing rows of a hard reference."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import lru_cache
import gzip
from itertools import chain
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from d17_cut_four import D17CutBank, EDGE_WIRES, edges_incident_to, shared_track_fifths, unordered_pairs
from diamond_block_replay import compile_token
from fastcore import apply_layer, automorphisms, outputs
from fifth_matching_screen import baseline
from fifth_slice_families import (
    DEFAULT_PROOFS, EDGES, EDGE_INDICES, checked_layers, placed_rules, preimage_rules,
    read_journal_fourths, signed_rules,
)
from r0381_obligation_cover import map_image
from r0381_sparse_thirds import HERE, WIDTH, image_lookup
from signed_branch_replay import (
    CERTIFICATE, compile_fiber_counter, enumerate_shifted_fifths_batch, merge_catalogue,
    prepare_fifth_problems, read_fixed_third, replay_catalogues, shifted_edges,
)
from signed_fourth_cover import BITS, edge_bits, edges_in


RESULTS = HERE / 'results'
PREFIX = RESULTS / 'r0169-fixed-size-nine-rep4667.json'
FAMILIES = RESULTS / 'r0169-4667-fifth-reference-deficits.json.gz'
DOUBLE_FAMILIES = RESULTS / 'r0169-4667-double-reference-deficits.json.gz'
ADAPTIVE_FAMILIES = RESULTS / 'r0169-4047-adaptive-reference-deficits.json.gz'
ADAPTIVE_PREFIX = RESULTS / 'r0169-4047-sparse-deadlines.json'


def indexed_repairs(parent, fourths, placements, *, two_comparisons=False):
    """Yield (placed image, trigger, bitset of fourth indices) for the same tests in bulk."""
    scopes = []
    for hard in placements:
        mixed = unordered_pairs(WIDTH, hard)
        scopes.append((hard, tuple(i for i, edge in enumerate(EDGES) if edge not in mixed)))
    pairs = tuple(EDGE_WIRES[e] for e in EDGES)
    targets = None
    if not two_comparisons:
        targets = set(chain.from_iterable(placements))
        for hard, ordinals in scopes:
            targets.update(row ^ pairs[i] for row in hard for i in ordinals
                           if (row & pairs[i]).bit_count() == 1)

    byte_count = (len(fourths) + 7) // 8
    presence = {}
    active = [bytearray(byte_count) for _ in EDGES]
    for index, fourth in enumerate(fourths):
        byte, offset = divmod(index, 8)
        bit = 1 << offset
        child = apply_layer(WIDTH, parent, fourth)
        indexed_rows = child if targets is None else child & targets
        for row in indexed_rows:
            if row not in presence:
                presence[row] = bytearray(byte_count)
            presence[row][byte] |= bit
        for edge in shifted_edges(child, fourth):
            active[EDGE_INDICES[edge]][byte] |= bit

    for row in presence:
        presence[row] = int.from_bytes(presence[row], 'little')
    edge_support = [int.from_bytes(bits, 'little') for bits in active]
    all_fourths = (1 << len(fourths)) - 1
    for hard, ordinals in scopes:
        ordinals = tuple(i for i in ordinals if edge_support[i])
        ordered = sorted(hard, key=lambda row: presence.get(row, 0).bit_count())
        zero_repairs = all_fourths
        for row in ordered:
            zero_repairs &= presence.get(row, 0)
            if not zero_repairs:
                break
        if zero_repairs:
            yield hard, 0, zero_repairs
        one_repairs = {}
        swapped_rows = {}
        as_is = tuple(presence.get(row, 0) for row in ordered)
        for i in ordinals:
            candidates = edge_support[i] & ~zero_repairs
            wires = pairs[i]
            swapped = tuple(row ^ wires if (row & wires).bit_count() == 1 else row for row in ordered)
            for unchanged, other in zip(as_is, swapped):
                candidates &= unchanged | presence.get(other, 0)
                if not candidates:
                    break
            if candidates:
                yield hard, 1 << i, candidates
            one_repairs[i] = candidates | zero_repairs
            swapped_rows[i] = swapped

        if not two_comparisons:
            continue
        for offset, i in enumerate(ordinals):
            left = tuple(unchanged | presence.get(other, 0) for unchanged, other in zip(as_is, swapped_rows[i]))
            for j in ordinals[offset + 1:]:
                if pairs[i] & pairs[j]:
                    continue
                candidates = edge_support[i] & edge_support[j] & ~(one_repairs[i] | one_repairs[j])
                if not candidates:
                    continue
                for row, first, second, source in zip(ordered, swapped_rows[i], swapped_rows[j], left):
                    source |= presence.get(second, 0)
                    if first != row and second != row:
                        source |= presence.get(first ^ pairs[j], 0)
                    candidates &= source
                    if not candidates:
                        break
                if candidates:
                    yield hard, (1 << i) | (1 << j), candidates


def rank_references(prefix):
    references = []
    old_supports = set()
    for path in DEFAULT_PROOFS:
        record = json.loads(path.read_bytes())
        layers = checked_layers(WIDTH, [*prefix, *record['layers']], 5)
        parent = outputs(WIDTH, layers[:3])
        narrow = checked_layers(record['width'], record['reference'], 5)
        words = outputs(record['width'], narrow)
        if len(words) != record['image_size']:
            raise ValueError('The checked narrow image changed')
        order, fixed = tuple(record['output_wires']), record['fixed_ones']
        if (len(order) != record['width'] or len(set(order)) != len(order)
                or any(type(wire) is not int or not 0 <= wire < WIDTH for wire in order)
                or type(fixed) is not int or not 0 <= fixed < 1 << WIDTH):
            raise ValueError('Invalid signed placement for the narrow image')
        real = sum(1 << wire for wire in order)
        if real & fixed:
            raise ValueError('A real wire is fixed in the narrow image')
        hard = frozenset(word | fixed for word in map_image(words, order, False))
        references.append((record['width'], words, hard))
        base = preimage_rules(outputs(WIDTH, layers[:4]), layers[4], hard, real, fixed)
        old_supports.update(signed_rules(parent, tuple(base)))
    return references, old_supports


def placed_reference(row, references):
    reference = row['reference']
    if type(reference) is not int or not 0 <= reference < len(references):
        raise ValueError('Invalid hard image reference')
    width, words, hard = references[reference]
    order, dual = tuple(row['order']), row['complement']
    if (len(set(order)) != len(order) or type(dual) is not bool
            or any(type(wire) is not int or not 0 <= wire < WIDTH for wire in order)):
        raise ValueError('Invalid signed placement')
    if 'fixed_ones' not in row:
        if len(order) != WIDTH:
            raise ValueError('A signed permutation needs all the ambient wires')
        return map_image(hard, order, dual)
    fixed = row['fixed_ones']
    if (len(order) != width or type(fixed) is not int or not 0 <= fixed < 1 << WIDTH
            or any(fixed >> wire & 1 for wire in order)):
        raise ValueError('Invalid placement of the narrow image')
    flip = (1 << width) - 1 if dual else 0
    return {word | fixed for word in map_image((word ^ flip for word in words), order, False)}


def check_families(rows, prefix, third, *, earlier_families=None, trigger_size=1, unique_fourths=True):
    parent = outputs(WIDTH, (*prefix, third))
    references, old_supports = rank_references(prefix)

    @lru_cache(maxsize=32)
    def fourth_scope(fourth):
        image = apply_layer(WIDTH, parent, fourth)
        active = sum(BITS[e] for e in shifted_edges(image, fourth))
        prior = tuple((scope, pattern) for scope, patterns in placed_rules(image, old_supports)
                      for pattern in patterns)
        if earlier_families is not None and fourth in earlier_families:
            older = earlier_families[fourth]
            prior += ((active & ~older['allowed'], older['required']),)
        return image, active, prior

    largest = Counter()
    for row in rows:
        fourth, = checked_layers(WIDTH, (row['fourth'],), 1)
        if unique_fourths and fourth in largest:
            raise ValueError('Repeated fourth in the matching cover')
        image, active, prior = fourth_scope(fourth)
        hard = placed_reference(row, references)
        trigger, fixed, free = row['trigger'], row['required'], row['allowed']
        if any(type(mask) is not int or mask < 0 or mask & ~active for mask in (trigger, fixed, free)):
            raise ValueError('The family uses an invalid fifth comparison mask')
        if trigger.bit_count() > trigger_size or trigger & ~fixed:
            raise ValueError('The fifth family has an invalid repair matching')
        used = 0
        for i in edges_in(fixed):
            wires = EDGE_WIRES[EDGES[i]]
            if used & wires:
                raise ValueError('The prescribed fifth comparisons overlap')
            used |= wires
        if free & edges_incident_to(used):
            raise ValueError('A free fifth comparison touches a prescribed one')
        selected = tuple(EDGES[i] for i in edges_in(trigger))
        mixed = sum(BITS[e] for e in unordered_pairs(WIDTH, hard))
        if (fixed | free) & mixed or not apply_layer(WIDTH, hard, selected) <= apply_layer(WIDTH, image, selected):
            raise ValueError('The fifth family does not repair the hard image')
        if any(not (fixed & scope & ~pattern or pattern & ~(fixed | free)) for scope, pattern in prior):
            raise ValueError('A fifth family overlaps an earlier support')
        count = baseline(free)
        if count != row['count']:
            raise ValueError('The size of the fifth family changed')
        largest[fourth] = max(count, largest[fourth])
        yield fourth, prior, row
    print(f'At least {largest.total():,} additional active fifth matchings across {len(largest):,} fourths.',
          flush=True)


def trigger_view(required, reference):
    edges = tuple(EDGES[i] for i in edges_in(required))
    used = sorted({v for edge in edges for v in edge})
    if len(used) > 9:
        raise ValueError('Prescribed comparisons do not fit one nine-wire view')
    wires = tuple((used + [v for v in range(WIDTH) if v not in used])[:9])
    position = {v: i for i, v in enumerate(wires)}
    mask = sum(edge_bits(9)[tuple(sorted((position[a], position[b])))] for a, b in edges)
    return (reference, wires), (mask, (mask,))


def replay_projections(rows, prefix, third, directory, checkpoints):
    from rank_tail_replay import rank_tail

    @lru_cache(maxsize=2048)
    def excluded_tail(image):
        return rank_tail(WIDTH, image, 5).excludes

    narrow_cache = None if checkpoints is None else checkpoints / 'narrow-replays'
    token = compile_token(directory, replay_cache=narrow_cache)
    counter = compile_fiber_counter(directory)
    screen = directory / 'matching_atlas_screen'
    subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / f'{screen.name}.cpp'), '-o', str(screen)], check=True)
    proof = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    templates, atlas = replay_catalogues(token, proof['templates'], 2, 1)
    mergers = {k: merge_catalogue(token, k, 1)[:2] for k in (3, 4)}
    refs = {k: len(atlas) + i for i, k in enumerate(mergers)}
    signed_atlas = [*atlas, *mergers.values()]
    family_atlas = signed_atlas.copy()
    parent = outputs(WIDTH, (*prefix, third))
    hard_slices = D17CutBank(directory).hard_slices(counter, parent)
    by_fourth = defaultdict(list)
    for fourth, prior, row in rows:
        by_fourth[fourth].append((prior, row))
    prepared = prepare_fifth_problems(prefix, [(third, fourth) for fourth in by_fourth], counter,
                                      image_lookup(templates, allow_missing=True), refs, rich_slices=True,
                                      fixed_sixth_products=None, saved_fibers=None)
    jobs = []
    exact = []
    for _, fourth, _, _, _, views, active in prepared:
        families = by_fourth.pop(fourth)
        for prior, row in families:
            fixed, free = row['required'], row['allowed']
            ordinals = list(edges_in(fixed))
            chunks = [ordinals[start:start + 4] for start in range(0, len(ordinals), 4)]
            if not chunks and not views:
                chunks.append([])
            triggers = []
            for chunk in chunks:
                mask = sum(1 << i for i in chunk)
                trigger, atlas_row = trigger_view(mask, len(family_atlas))
                family_atlas.append(atlas_row)
                triggers.append(trigger)
            family = ((*views, *triggers), [EDGES[i] for i in edges_in(fixed | free)])
            jobs.append((fourth, row, family))
        prior, row = families[0]
        if 'all_shared_track' in row or 0 < row.get('all_projected', 0) <= 1000:
            exact.append((fourth, prior, row, (views, active)))
    if any(row.get('projected', 0) for families in by_fourth.values() for _, row in families):
        raise ValueError('A recorded family with projected fifths is missing from the join')

    projected = defaultdict(set)
    shared = defaultdict(set)
    for offset in range(0, len(jobs), 16):
        batch = jobs[offset:offset + 16]
        family_rows = enumerate_shifted_fifths_batch(screen, family_atlas, [job[2] for job in batch])
        for (fourth, row, _), fifths in zip(batch, family_rows, strict=True):
            if 'projected' in row and len(fifths) != row['projected']:
                raise ValueError('The fifth family projection count changed')
            retained = shared_track_fifths(fourth, fifths, hard_slices)
            if 'shared_track' in row and len(retained) != row['shared_track']:
                raise ValueError('The fifth family shared-track count changed')
            projected[fourth].update(fifths)
            shared[fourth].update(retained)

    totals = Counter(projected=sum(map(len, projected.values())), shared_track=sum(map(len, shared.values())))
    rank_closed = set()
    for offset in range(0, len(exact), 16):
        batch = exact[offset:offset + 16]
        exact_rows = enumerate_shifted_fifths_batch(screen, signed_atlas, [job[3] for job in batch])
        for (fourth, prior, row, _), fifths in zip(batch, exact_rows, strict=True):
            if len(fifths) != row['all_projected']:
                raise ValueError('The complete fifth projection count changed')
            retained = shared_track_fifths(fourth, fifths, hard_slices)
            if 'all_shared_track' in row and len(retained) != row['all_shared_track']:
                raise ValueError('The complete shared-track count changed')
            remaining = set()
            for fifth in retained:
                mask = sum(BITS[e] for e in fifth)
                if all(mask & scope != pattern for scope, pattern in prior):
                    remaining.add(fifth)
            totals['checked_fourths'] += 1
            if remaining and remaining <= shared[fourth]:
                totals['closed_fourths'] += 1
                print(f'Closed normalized fourth {fourth} with {len(remaining):,} fifths.', flush=True)
            if 'rank_tails' in row:
                unresolved = remaining - shared[fourth]
                if len(unresolved) != row['rank_tails']:
                    raise ValueError('The number of outstanding rank tails changed')
                image = apply_layer(WIDTH, parent, fourth)
                if any(not excluded_tail(apply_layer(WIDTH, image, fifth)) for fifth in sorted(unresolved)):
                    raise ValueError('A rank tail still permits a five-layer completion')
                totals['rank_leaves'] += len(unresolved)
                totals['rank_closed_fourths'] += 1
                rank_closed.add(fourth)
                print(f'Closed normalized fourth {fourth} with {len(unresolved):,} rank tails.', flush=True)
    print(dict(totals), flush=True)
    return rank_closed


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--projections', action='store_true', help='also check the signed catalogue and shared-track counts')
    parser.add_argument('--fourth-checkpoints', type=Path, help='reuse checked narrow catalogues')
    parser.add_argument('--fourth-journal', type=Path, help='find short repairs on this journal')
    archives = parser.add_mutually_exclusive_group()
    archives.add_argument('--two-comparisons', action='store_true', help='check the additional two-comparison repairs')
    archives.add_argument('--adaptive', action='store_true', help='check the learned placements on fixed third 4047')
    args = parser.parse_args()
    prefix, third = read_fixed_third(PREFIX)
    if args.adaptive:
        record = json.loads(ADAPTIVE_PREFIX.read_bytes())
        third, = checked_layers(WIDTH, (record['third'],), 1)
        proofs = json.loads(gzip.decompress(ADAPTIVE_FAMILIES.read_bytes()))
        rows = list(check_families(proofs, prefix, third, trigger_size=5, unique_fourths=False))
    else:
        rows = list(check_families(json.loads(gzip.decompress(FAMILIES.read_bytes())), prefix, third))
    if args.two_comparisons:
        earlier = {fourth: row for fourth, _, row in rows}
        rows = list(check_families(json.loads(gzip.decompress(DOUBLE_FAMILIES.read_bytes())), prefix, third,
                                   earlier_families=earlier, trigger_size=2))
    if args.fourth_journal:
        fourths = sorted(read_journal_fourths(args.fourth_journal))
        parent = outputs(WIDTH, (*prefix, third))
        references, _ = rank_references(prefix)
        if args.adaptive:
            placements = {frozenset(placed_reference(row, references)) for _, _, row in rows}
        else:
            orders, complete = automorphisms(parent, WIDTH, maxg=512, budget=200_000)
            if not complete:
                raise ValueError('Could not compute the signed symmetries of the cut-three image')
            placements = {frozenset(map_image(hard, order, dual))
                          for _, _, hard in references for order, dual in orders}
        found = Counter()
        cases = [0, 0, 0]
        try_two = args.two_comparisons or args.adaptive
        for _, trigger, matches in indexed_repairs(parent, fourths, placements, two_comparisons=try_two):
            size = trigger.bit_count()
            found[size] += matches.bit_count()
            cases[size] |= matches
        covered = cases[0] | cases[1] | cases[2]
        print(f'{found.total():,} repairs across {covered.bit_count():,} of {len(fourths):,} fourths '
              f'using {len(placements):,} signed placements.', flush=True)
        if try_two:
            only_two = cases[2] & ~(cases[0] | cases[1])
            print(f'{found[2]:,} two-comparison repairs, with {only_two.bit_count():,} fourths '
                  'outside the zero- and one-comparison coverage.', flush=True)
    if args.projections:
        with TemporaryDirectory(prefix='d18-fifth-deficits-') as temp:
            replay_projections(rows, prefix, third, Path(temp), args.fourth_checkpoints)


if __name__ == '__main__':
    main()
