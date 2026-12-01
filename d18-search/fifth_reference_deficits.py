"""Verify fifth-matching families by repairing missing rows of a hard reference."""

from argparse import ArgumentParser
from collections import Counter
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


def repair_families(image, hard, active):
    """Yield a required mask and disjoint free graph for each repair of size at most one."""
    mixed = sum(BITS[e] for e in unordered_pairs(WIDTH, hard))
    legal = active & ~mixed
    missing = hard - image
    if not missing:
        yield 0, legal
        return
    choices = [(1 << i, EDGE_WIRES[EDGES[i]]) for i in edges_in(legal)]
    for row in missing:
        choices = [(bit, wires) for bit, wires in choices
                   if (row & wires).bit_count() == 1 and (row ^ wires) in image]
        if not choices:
            return
    for bit, wires in choices:
        yield bit, legal & ~edges_incident_to(wires)


def indexed_repairs(parent, fourths, placements):
    """Yield (placed image, trigger, bitset of fourth indices) for the same tests in bulk."""
    scopes = []
    for hard in placements:
        mixed = unordered_pairs(WIDTH, hard)
        scopes.append((hard, tuple(i for i, edge in enumerate(EDGES) if edge not in mixed)))
    pairs = tuple(EDGE_WIRES[e] for e in EDGES)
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
        for row in child & targets:
            if row not in presence:
                presence[row] = bytearray(byte_count)
            presence[row][byte] |= bit
        for edge in shifted_edges(child, fourth):
            active[EDGE_INDICES[edge]][byte] |= bit

    rows = {row: int.from_bytes(bits, 'little') for row, bits in presence.items()}
    edge_support = [int.from_bytes(bits, 'little') for bits in active]
    all_fourths = (1 << len(fourths)) - 1
    for hard, ordinals in scopes:
        ordered = sorted(hard, key=lambda row: rows.get(row, 0).bit_count())
        zero_repairs = all_fourths
        for row in ordered:
            zero_repairs &= rows.get(row, 0)
            if not zero_repairs:
                break
        if zero_repairs:
            yield hard, 0, zero_repairs
        for i in ordinals:
            candidates = edge_support[i] & ~zero_repairs
            wires = pairs[i]
            for row in ordered:
                reachable = rows.get(row, 0)
                if (row & wires).bit_count() == 1:
                    reachable |= rows.get(row ^ wires, 0)
                candidates &= reachable
                if not candidates:
                    break
            if candidates:
                yield hard, 1 << i, candidates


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
        references.append(hard)
        base = preimage_rules(outputs(WIDTH, layers[:4]), layers[4], hard, real, fixed)
        old_supports.update(signed_rules(parent, tuple(base)))
    return references, old_supports


def check_families(rows, prefix, third):
    parent = outputs(WIDTH, (*prefix, third))
    references, old_supports = rank_references(prefix)
    seen = set()
    total = 0
    for row in rows:
        fourth, = checked_layers(WIDTH, (row['fourth'],), 1)
        order, dual = tuple(row['order']), row['complement']
        if fourth in seen or sorted(order) != list(range(WIDTH)) or type(dual) is not bool:
            raise ValueError('Invalid signed family in the fourth-matching cover')
        image = apply_layer(WIDTH, parent, fourth)
        reference = row['reference']
        if type(reference) is not int or not 0 <= reference < len(references):
            raise ValueError('Invalid hard image reference')
        hard = map_image(references[reference], order, dual)
        active = sum(BITS[e] for e in shifted_edges(image, fourth))
        trigger, fixed, free = row['trigger'], row['required'], row['allowed']
        if any(type(mask) is not int or mask < 0 or mask & ~active for mask in (trigger, fixed, free)):
            raise ValueError('The family uses an invalid fifth comparison mask')
        maximal = dict(repair_families(image, hard, active)).get(trigger)
        if maximal is None or trigger & ~fixed or ((fixed & ~trigger) | free) & ~maximal:
            raise ValueError('The fifth family does not repair the hard image')
        used = 0
        for i in edges_in(fixed):
            wires = EDGE_WIRES[EDGES[i]]
            if used & wires:
                raise ValueError('The prescribed fifth comparisons overlap')
            used |= wires
        if free & edges_incident_to(used):
            raise ValueError('A free fifth comparison touches a prescribed one')
        prior = tuple((scope, pattern) for scope, patterns in placed_rules(image, old_supports)
                      for pattern in patterns)
        if any(not (fixed & scope & ~pattern or pattern & ~(fixed | free)) for scope, pattern in prior):
            raise ValueError('A fifth family overlaps an earlier support')
        count = baseline(free)
        if count != row['count']:
            raise ValueError('The size of the fifth family changed')
        total += count
        seen.add(fourth)
        yield fourth, prior, row
    print(f'{total:,} additional active fifth matchings across {len(seen):,} fourths.', flush=True)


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
    by_fourth = {fourth: (prior, row) for fourth, prior, row in rows}
    prepared = prepare_fifth_problems(prefix, [(third, fourth) for fourth in by_fourth], counter,
                                      image_lookup(templates, allow_missing=True), refs, rich_slices=True,
                                      fixed_sixth_products=None, saved_fibers=None)
    jobs = []
    for _, fourth, _, _, _, views, active in prepared:
        prior, row = by_fourth.pop(fourth)
        fixed, free = row['required'], row['allowed']
        trigger, atlas_row = trigger_view(fixed, len(family_atlas))
        family_atlas.append(atlas_row)
        family = ((*views, trigger), [EDGES[i] for i in edges_in(fixed | free)])
        jobs.append((fourth, prior, row, family, (views, active)))
    if any(row.get('projected', 0) for _, row in by_fourth.values()):
        raise ValueError('A recorded family with projected fifths is missing from the join')

    totals = Counter()
    for offset in range(0, len(jobs), 16):
        batch = jobs[offset:offset + 16]
        family_rows = enumerate_shifted_fifths_batch(screen, family_atlas, [job[3] for job in batch])
        small = []
        for job, fifths in zip(batch, family_rows, strict=True):
            fourth, _, row, _, _ = job
            if 'projected' in row and len(fifths) != row['projected']:
                raise ValueError('The fifth family projection count changed')
            totals['projected'] += len(fifths)
            totals['shared_track'] += len(shared_track_fifths(fourth, fifths, hard_slices))
            if 0 < row.get('all_projected', 0) <= 1000:
                small.append(job)
        exact_rows = enumerate_shifted_fifths_batch(screen, signed_atlas, [job[4] for job in small])
        for (fourth, prior, row, _, _), fifths in zip(small, exact_rows, strict=True):
            if len(fifths) != row['all_projected']:
                raise ValueError('The complete fifth projection count changed')
            remaining = [sum(BITS[e] for e in fifth)
                         for fifth in shared_track_fifths(fourth, fifths, hard_slices)]
            remaining = [mask for mask in remaining if all(mask & scope != pattern for scope, pattern in prior)]
            totals['checked_fourths'] += 1
            if remaining and all(mask & row['required'] == row['required']
                                 and not mask & ~(row['required'] | row['allowed']) for mask in remaining):
                totals['closed_fourths'] += 1
                print(f'Closed normalized fourth {fourth} with {len(remaining):,} fifths.', flush=True)
    print(dict(totals), flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--projections', action='store_true', help='also check the signed catalogue and shared-track counts')
    parser.add_argument('--fourth-checkpoints', type=Path, help='reuse checked narrow catalogues')
    parser.add_argument('--fourth-journal', type=Path, help='find all zero- and one-comparison repairs on this journal')
    args = parser.parse_args()
    prefix, third = read_fixed_third(PREFIX)
    rows = list(check_families(json.loads(gzip.decompress(FAMILIES.read_bytes())), prefix, third))
    if args.fourth_journal:
        fourths = sorted(read_journal_fourths(args.fourth_journal))
        parent = outputs(WIDTH, (*prefix, third))
        orders, complete = automorphisms(parent, WIDTH, maxg=512, budget=200_000)
        if not complete:
            raise ValueError('Could not compute the signed symmetries of the cut-three image')
        references, _ = rank_references(prefix)
        placements = {frozenset(map_image(hard, order, dual)) for hard in references for order, dual in orders}
        found = cases = 0
        for _, _, matches in indexed_repairs(parent, fourths, placements):
            found += matches.bit_count()
            cases |= matches
        print(f'{found:,} repairs across {cases.bit_count():,} of {len(fourths):,} fourths '
              f'using {len(placements):,} signed placements.', flush=True)
    if args.projections:
        with TemporaryDirectory(prefix='d18-fifth-deficits-') as temp:
            replay_projections(rows, prefix, third, Path(temp), args.fourth_checkpoints)


if __name__ == '__main__':
    main()
