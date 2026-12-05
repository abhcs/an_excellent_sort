#!/usr/bin/env python3
"""Count larger third matchings after static augmentation and sentinel screening."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import cache, partial
from hashlib import sha256
from itertools import combinations
import json
from multiprocessing import get_all_start_methods, get_context
from pathlib import Path
from statistics import median

from augmentation_cover import adjacency, independent_sets, third_representatives, third_symmetries
from joint_third_augmentation import joint_third_augmentation
from perfect_third_transfers import isolated_pair_transfers, symmetry_patterns
from r0381_sparse_thirds import COVER, WIDTH, edge_bits, edges_in, fastcore, single_sentinel_scopes
from r0381_third_cover import FULL, augmentable_after_layer, augmentable_pairs, pack_image
from two_layer_path_shift import (
    equivalent_component_prefixes, local_third_replacement, shared_second_transfers,
    third_replacement, transfer_thirds,
)


EXPECTED = (172_335_832, 6_853_847_263, 31_964_182_782, 4_838_237_579)
NO_SIX = {'n18-r0170', 'n18-r0381', 'n18-r0382'}
SIZES = (6, 7, 8, 9)


def census(case, *, sizes=SIZES):
    image = fastcore.outputs(WIDTH, case['layers'])
    active = set(fastcore.nonredundant(WIDTH, image))
    neighbours = adjacency(active)
    safe = adjacency(augmentable_pairs(image, active))
    scopes = sorted(single_sentinel_scopes(case['layers']))
    bits = edge_bits(WIDTH)
    hits = {edge: sum(1 << i for i, scope in enumerate(scopes) if scope & bits[edge])
            for edge in active}
    unmet = (1 << len(scopes)) - 1

    @cache
    def count(free, needed):
        if not free:
            return int(needed == 0)
        a = (free & -free).bit_length() - 1
        rest = free ^ (1 << a)
        return sum(count(rest ^ (1 << b), needed & ~hits[a, b]) for b in edges_in(neighbours[a] & rest))

    results = []
    for size in sizes:
        before = after = 0
        for idle in independent_sets(FULL, safe, WIDTH - 2 * size):
            free = FULL ^ idle
            before += count(free, 0)
            after += count(free, unmet)
        results.append((before, after))
    return case['case_id'], tuple(results)


def replacement_graph(active, idle, witness):
    free = FULL ^ idle
    pairs = tuple(combinations(edges_in(idle), 2))
    return tuple(adjacency(edge for edge in active
                           if all(free >> v & 1 for v in edge)
                           and all(witness(edge, pair) is None for pair in pairs)))


def replacement_counts(case, *, sizes=SIZES):
    prefix = case['layers']
    image = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    static = tuple(adjacency(active))
    safe = adjacency(augmentable_pairs(image, active))
    witness = local_third_replacement(prefix, image)

    @cache
    def count(free, neighbours):
        if not free:
            return 1
        a = (free & -free).bit_length() - 1
        rest = free ^ (1 << a)
        return sum(count(rest ^ (1 << b), neighbours) for b in edges_in(neighbours[a] & rest))

    results = []
    for size in sizes:
        before = after = 0
        for idle in independent_sets(FULL, safe, WIDTH - 2 * size):
            free = FULL ^ idle
            before += count(free, static)
            if not idle:
                after = before
                continue
            neighbours = replacement_graph(active, idle, witness)
            after += count(free, neighbours)
        results.append((before, after))
        count.cache_clear()
    return case['case_id'], tuple(results)


def six_replacements(case):
    prefix = case['layers']
    image = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    neighbours = adjacency(active)
    safe = adjacency(augmentable_pairs(image, active))
    scopes = single_sentinel_scopes(prefix)
    bits = edge_bits(WIDTH)
    packed = pack_image(image)

    def sixes(free, layer, mask):
        if not free:
            if all(mask & scope for scope in scopes):
                yield layer
            return
        a = (free & -free).bit_length() - 1
        rest = free ^ (1 << a)
        for b in edges_in(neighbours[a] & rest):
            yield from sixes(rest ^ (1 << b), (*layer, (a, b)), mask | bits[a, b])

    labelled = 0
    candidates = []
    for idle in independent_sets(FULL, safe, WIDTH - 12):
        for layer in sixes(FULL ^ idle, (), 0):
            labelled += 1
            if not augmentable_after_layer(packed, active, layer):
                candidates.append(layer)
    witness = third_replacement(prefix, image)
    representatives = list(third_representatives(image, candidates))
    remaining = [layer for layer in representatives if witness(layer) is None]
    return case['case_id'], labelled, len(candidates), len(representatives), len(remaining)


def perfect_masks(free, neighbours, bits, scopes=(), selected=0, *, conflicts=None):
    if not free:
        if all(selected & scope for scope in scopes):
            yield selected
        return
    a = (free & -free).bit_length() - 1
    rest = free ^ (1 << a)
    for b in edges_in(neighbours[a] & rest):
        edge = bits[a, b]
        if conflicts is not None and selected & conflicts.get(edge, 0):
            continue
        yield from perfect_masks(rest ^ (1 << b), neighbours, bits, scopes, selected | edge,
                                 conflicts=conflicts)


def scoped_perfect_masks(free, neighbours, bits, hits, unmet, conflicts):
    """Generate only matchings that can still meet every checked edge-hit requirement."""
    @cache
    def reachable(remaining):
        if not remaining:
            return 0
        a = (remaining & -remaining).bit_length() - 1
        rest = remaining ^ (1 << a)
        possible = reachable(rest)
        for b in edges_in(neighbours[a] & rest):
            possible |= hits[a, b]
        return possible

    def match(remaining, selected, unmet):
        if unmet & ~reachable(remaining):
            return
        if not remaining:
            yield selected
            return
        a = (remaining & -remaining).bit_length() - 1
        rest = remaining ^ (1 << a)
        for b in edges_in(neighbours[a] & rest):
            bit = bits[a, b]
            if conflicts is None or not selected & conflicts.get(bit, 0):
                yield from match(rest ^ (1 << b), selected | bit, unmet & ~hits[a, b])

    yield from match(free, 0, unmet)


def matching_orbits(labels, bits, group):
    """Yield the least matching in each orbit, consuming the labelled set."""
    edges = tuple(bits)
    maps = [tuple(bits[tuple(sorted((order[a], order[b])))] for a, b in edges) for order in group]
    for mask in sorted(labels):
        if mask not in labels:
            continue
        indices = tuple(edges_in(mask))
        labels.difference_update(sum(order[i] for i in indices) for order in maps)
        yield tuple(edges[i] for i in indices)


def six_frontier(case):
    """Reduce the six-comparison candidates before replaying fourth matchings."""
    prefix = case['layers']
    image = fastcore.outputs(WIDTH, prefix)
    packed = pack_image(image)
    active = set(fastcore.nonredundant(WIDTH, image))
    safe = adjacency(augmentable_pairs(image, active))
    witness = local_third_replacement(prefix, image)
    joint = joint_third_augmentation(image)
    bits = edge_bits(WIDTH)
    scopes = single_sentinel_scopes(prefix)
    labels = set()
    for idle in independent_sets(FULL, safe, WIDTH - 12):
        labels.update(perfect_masks(FULL ^ idle, replacement_graph(active, idle, witness), bits, scopes))
    labelled = len(labels)
    orders = [order for order, _ in third_symmetries(image)]
    orbits = maximal = 0
    surviving = []
    for third in matching_orbits(labels, bits, orders):
        orbits += 1
        if augmentable_after_layer(packed, active, third):
            continue
        maximal += 1
        if joint(third) is None:
            surviving.append(third)
    return case['case_id'], labelled, orbits, maximal, surviving


def earlier_six_frontier(case, *, wide=False, shared_second=False):
    """Transfer size-six thirds to earlier cover cases through equivalent prefixes."""
    name, _, _, _, remaining = six_frontier(case)
    start = len(remaining)
    image = fastcore.outputs(WIDTH, case['layers'])
    transferred = Counter()
    wide_counts = {8: Counter(), 10: Counter()}
    shared_counts = Counter()
    checked = 0
    first = last = None
    for prefix in equivalent_component_prefixes(case['layers']):
        if not remaining:
            break
        if fastcore.outputs(WIDTH, prefix) != image:
            raise ValueError('A component realization changed the two-layer image')
        if first is None:
            first = prefix
        last = prefix
        checked += 1
        counts, remaining = transfer_thirds(prefix, name, remaining, widths=(4, 6))
        for size_and_target, count in (counts[0] + counts[1]).items():
            transferred[size_and_target[1]] += count
    if wide and remaining:
        for width, totals in wide_counts.items():
            for prefix in dict.fromkeys((first, last)):
                (counts,), remaining = transfer_thirds(prefix, name, remaining, widths=(width,))
                for (_, target), count in counts.items():
                    totals[target] += count
    if shared_second and remaining:
        for prefix in dict.fromkeys((first, last)):
            counts, remaining = shared_second_transfers(prefix, name, remaining)
            for (_, target), count in counts.items():
                shared_counts[target] += count
    return name, start, checked, transferred, wide_counts, shared_counts, remaining


def idle_orbit_jobs(image, prefix, size, *, allowed=None, group=None):
    """Build one perfect-matching problem per orbit of admissible idle sets."""
    active = set(fastcore.nonredundant(WIDTH, image))
    safe = adjacency(augmentable_pairs(image, active))
    witness = local_third_replacement(prefix, image)
    if group is None:
        group = third_symmetries(image)
    if allowed is not None:
        active.intersection_update(allowed)
    orders = [order for order, _ in group]
    idle_sets = set(independent_sets(FULL, safe, WIDTH - 2 * size))
    while idle_sets:
        idle = min(idle_sets)
        vertices = tuple(edges_in(idle))
        graph = replacement_graph(active, idle, witness)
        graphs = {idle: graph}
        stabilizer = []
        for order in orders:
            target = sum(1 << order[v] for v in vertices)
            if target not in idle_sets:
                raise ValueError('A symmetry left the independent idle-set orbit')
            if target not in graphs:
                graphs[target] = replacement_graph(active, target, witness)
            if target == idle:
                stabilizer.append(order)
            if any(sum(1 << order[u] for u in edges_in(graph[v])) != graphs[target][order[v]]
                   for v in range(WIDTH)):
                raise ValueError('A symmetry changed the replacement graph')
        if len(graphs) * len(stabilizer) != len(orders):
            raise ValueError('The idle-set orbit has an inconsistent stabilizer')
        idle_sets.difference_update(graphs)
        yield idle, len(graphs), graph, stabilizer


def count_idle_orbit(job, *, image, packed, active, collect=False, conflicts=None, early_hits=None):
    idle, multiplicity, graph, stabilizer = job
    bits = edge_bits(WIDTH)
    if early_hits is not None:
        hits, unmet = early_hits
        labels = set(scoped_perfect_masks(FULL ^ idle, graph, bits, hits, unmet, conflicts))
    else:
        labels = set(perfect_masks(FULL ^ idle, graph, bits, conflicts=conflicts))
    labelled = multiplicity * len(labels)
    orbits = maximal = 0
    retained = []
    joint = joint_third_augmentation(image)
    surviving = 0
    for third in matching_orbits(labels, bits, stabilizer):
        orbits += 1
        if augmentable_after_layer(packed, active, third):
            continue
        maximal += 1
        if joint(third) is None:
            surviving += 1
            if collect:
                retained.append(third)
    if collect:
        return labelled, orbits, maximal, surviving, retained
    return labelled, orbits, maximal, surviving


def checked_early_scopes(path, case, image, active, group):
    """Close checked zero-comparison families under the cut-two symmetries."""
    from sparse_third_projections import checked_families, read_records, symmetric_patterns

    saved = read_records(path)
    if saved['start'] != case:
        raise ValueError('The signed families belong to another start')
    rules = (rule for rule in checked_families(saved['rules'], image) if not rule.required)
    return tuple(scope for scope, _ in symmetric_patterns(rules, active, group))


def idle_orbit_frontier(row, size, pool, *, isolated_pairs=False, output=None, family_path=None):
    prefix = row['layers']
    image = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    allowed = group = conflicts = None
    if isolated_pairs:
        case = row['case_id']
        group = third_symmetries(image)
        transfers = dict(isolated_pair_transfers(prefix, case, image, active))
        crossed = dict(isolated_pair_transfers(prefix, case, image, active, crossed=True))
        allowed = active - {edge for (edge,) in symmetry_patterns(transfers, group)}
        if crossed:
            bits = edge_bits(WIDTH)
            conflicts = {}
            for a, b in symmetry_patterns(crossed, group):
                conflicts[bits[a]] = conflicts.get(bits[a], 0) | bits[b]
                conflicts[bits[b]] = conflicts.get(bits[b], 0) | bits[a]
    early_hits = None
    if family_path is not None:
        if group is None:
            group = third_symmetries(image)
        early_scopes = checked_early_scopes(family_path, row['case_id'], image, active, group)
        hits = {edge: sum(1 << i for i, scope in enumerate(early_scopes) if bit & scope)
                for edge, bit in edge_bits(WIDTH).items()}
        early_hits = hits, (1 << len(early_scopes)) - 1
        print(f'{row["case_id"]}. {len(early_scopes):,} checked early third-layer scopes.', flush=True)
    count = partial(count_idle_orbit, image=image, packed=pack_image(image),
                    active=active, conflicts=conflicts, collect=output is not None, early_hits=early_hits)
    jobs = list(idle_orbit_jobs(image, prefix, size, allowed=allowed, group=group))
    totals = [0, 0, 0, 0]
    thirds = []
    for result in pool.map(count, jobs):
        if output is not None:
            *result, retained = result
            thirds.extend(retained)
        totals = [a + b for a, b in zip(totals, result, strict=True)]
    if output is not None:
        if not len(set(thirds)) == len(thirds) == totals[-1]:
            raise ValueError('The idle-orbit frontier has an inconsistent third matching census')
        order = list(range(WIDTH))
        cover = dict(start=row['case_id'], width=WIDTH, remaining_layers=7,
                     targets=[(*prefix, third) for third in thirds], fixed_lemmas={},
                     counts=dict(source_thirds=len(thirds), proof_targets=len(thirds),
                                 reused_targets=0, reused_thirds=0),
                     coverage=[dict(third=third, target=i, output_permutation=order, complement=False)
                               for i, third in enumerate(thirds)])
        if family_path is not None:
            cover['early_family_sha256'] = sha256(family_path.read_bytes()).hexdigest()
        output.write_text(json.dumps(cover) + '\n')
    return totals


def earlier_seven_frontier(row, pool):
    case, prefix = row['case_id'], row['layers']
    image = fastcore.outputs(WIDTH, prefix)
    count = partial(count_idle_orbit, image=image, packed=pack_image(image),
                    active=set(fastcore.nonredundant(WIDTH, image)), collect=True)
    retained = [third for *_, layers in pool.map(count, idle_orbit_jobs(image, prefix, 7))
                for third in layers]
    if len(retained) != len(set(retained)):
        raise ValueError('Two idle-set orbits produced the same representative')
    print(f'{case}. {len(retained):,} size-seven third representatives.', flush=True)
    realizations = tuple(equivalent_component_prefixes(prefix))
    for source in dict.fromkeys((realizations[0], realizations[-1])):
        if fastcore.outputs(WIDTH, source) != image:
            raise ValueError('A component realization changed the two-layer image')
        counts, retained = shared_second_transfers(source, case, retained)
        print(f'{case}. {counts.total():,} transfers to earlier cases. {len(retained):,} thirds remain.',
              flush=True)
        print({target: count for (_, target), count in sorted(counts.items())}, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', action='append')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--replace-six', action='store_true',
                      help='replay the six-comparison representatives of the selected cases')
    mode.add_argument('--six-frontier', action='store_true',
                      help='count the six-comparison frontier after replacements and paired augmentations')
    mode.add_argument('--earlier-six-frontier', action='store_true',
                      help='transfer six-comparison thirds through equivalent two-layer prefixes')
    mode.add_argument('--earlier-seven-frontier', action='store_true',
                      help='transfer seven-comparison thirds with shared second comparisons')
    mode.add_argument('--idle-orbit-frontier', action='store_true',
                      help='count dense third representatives one idle-set orbit at a time')
    mode.add_argument('--count-replacements', action='store_true',
                      help='count labelled thirds after one-layer replacements')
    parser.add_argument('--size', action='append', type=int, choices=SIZES,
                        help='limit the replacement count to the given third-layer sizes')
    parser.add_argument('--wide', action='store_true',
                        help='also try eight- and ten-wire transfers on the first and last realization')
    parser.add_argument('--shared-second', action='store_true',
                        help='also try edits that apply the shared second comparisons before the rewrite')
    parser.add_argument('--isolated-pairs', action='store_true',
                        help='transfer isolated-pair families to earlier starts before enumerating thirds')
    parser.add_argument('--cut-two-families', type=Path,
                        help='apply checked zero-comparison families while generating thirds')
    parser.add_argument('--output', type=Path, help='save one idle-orbit frontier as an image cover')
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    if args.size and (args.replace_six or args.six_frontier or args.earlier_six_frontier
                      or args.earlier_seven_frontier):
        parser.error('--size applies to the labelled census or --idle-orbit-frontier')
    if args.wide and not args.earlier_six_frontier:
        parser.error('--wide applies to --earlier-six-frontier')
    if args.shared_second and not args.earlier_six_frontier:
        parser.error('--shared-second applies to --earlier-six-frontier')
    if args.isolated_pairs and not args.idle_orbit_frontier:
        parser.error('--isolated-pairs applies to --idle-orbit-frontier')
    if args.cut_two_families and (not args.idle_orbit_frontier or len(args.case or ()) != 1):
        parser.error('--cut-two-families requires one idle-orbit start')
    sizes = (7,) if args.idle_orbit_frontier else SIZES
    if args.size:
        sizes = tuple(sorted(set(args.size)))
    if args.output is not None and (not args.idle_orbit_frontier or len(sizes) != 1 or len(args.case or ()) != 1):
        parser.error('--output requires --idle-orbit-frontier, one case and one size')
    rows = list(map(json.loads, COVER.read_text().splitlines()))
    if args.case:
        wanted = set(args.case)
        rows = [row for row in rows if row['case_id'] in wanted]
        if len(rows) != len(wanted):
            parser.error('unknown case ID')
    method = 'fork' if 'fork' in get_all_start_methods() else 'spawn'
    with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context(method)) as pool:
        if args.replace_six:
            for case, labelled, maximal, representatives, remaining in pool.map(six_replacements, rows):
                print(f'{case}. {labelled:,} labelled six-comparison thirds pass the static tests, '
                      f'{maximal:,} pass actual-image augmentation, and {representatives:,} are '
                      f'symmetry representatives. {remaining:,} survive one-layer replacements.')
            return
        if args.six_frontier:
            for case, labelled, orbits, maximal, surviving in pool.map(six_frontier, rows):
                print(f'{case}. {labelled:,} labelled thirds after local replacements give {orbits:,} orbits. '
                      f'{maximal:,} survive actual-image augmentation and {len(surviving):,} remain after '
                      'paired augmentation.', flush=True)
            return
        if args.earlier_six_frontier:
            replay = partial(earlier_six_frontier, wide=args.wide, shared_second=args.shared_second)
            for case, start, checked, transferred, wide_counts, shared_counts, remaining in pool.map(replay, rows):
                print(f'{case}. {checked:,} equivalent prefixes transfer {transferred.total():,} of '
                      f'{start:,} thirds to earlier cases.', flush=True)
                print(dict(sorted(transferred.items())), flush=True)
                if args.wide:
                    for width, counts in wide_counts.items():
                        print(f'{width} wires transfer {counts.total():,} additional thirds. '
                              f'{dict(sorted(counts.items()))}', flush=True)
                if args.shared_second:
                    print(f'Applying shared second comparisons first transfers {shared_counts.total():,} '
                          f'additional thirds. {dict(sorted(shared_counts.items()))}', flush=True)
                print(f'{len(remaining):,} thirds remain.', flush=True)
            return
        if args.idle_orbit_frontier:
            for row in rows:
                for size in sizes:
                    labelled, orbits, maximal, surviving = idle_orbit_frontier(
                        row, size, pool, isolated_pairs=args.isolated_pairs, output=args.output,
                        family_path=args.cut_two_families,
                    )
                    print(f'{row["case_id"]}. Size {size}. {labelled:,} labelled thirds give {orbits:,} orbits. '
                          f'{maximal:,} survive actual-image augmentation and {surviving:,} remain after '
                          'paired augmentation.', flush=True)
            return
        if args.earlier_seven_frontier:
            for row in rows:
                earlier_seven_frontier(row, pool)
            return
        if args.count_replacements:
            by_case = {}
            count = partial(replacement_counts, sizes=sizes)
            for case, counts in pool.map(count, rows):
                by_case[case] = counts
                print(f'{case}. Labelled counts before and after replacements {counts}.', flush=True)
        else:
            by_case = dict(pool.map(partial(census, sizes=sizes), rows))
    totals = tuple(tuple(map(sum, zip(*(row[i] for row in by_case.values())))) for i in range(len(sizes)))
    expected = tuple(EXPECTED[size - 6] for size in sizes)
    no_six = set()
    if 6 in sizes:
        index = sizes.index(6)
        no_six = {case for case, counts in by_case.items() if counts[index][1] == 0}
    if not args.case and tuple(before for before, _ in totals) != expected:
        raise ValueError('The static larger third-layer census changed')
    if not args.case and not args.count_replacements:
        if tuple(after for _, after in totals) != expected or (6 in sizes and no_six != NO_SIX):
            raise ValueError('The single-sentinel larger third-layer census changed')
    test = 'one-layer replacements' if args.count_replacements else 'the single-sentinel test'
    for size, (augmented, screened) in zip(sizes, totals, strict=True):
        print(f'{size} comparisons. {augmented:,} labelled candidates after static augmentation. '
              f'{screened:,} survive {test}.')
    if args.size and not args.count_replacements:
        for i, size in enumerate(sizes):
            counts = [entry[i][1] for entry in by_case.values()]
            changed = sum(entry[i][0] != entry[i][1] for entry in by_case.values())
            print(f'Size {size}. {changed:,} starts affected, {counts.count(0):,} empty. '
                  f'Minimum {min(counts):,}, median {median(counts):,}, maximum {max(counts):,}.')
    if no_six:
        print('Cases with zero size-six candidates', ', '.join(sorted(no_six)))


if __name__ == '__main__':
    main()
