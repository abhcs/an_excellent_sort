"""Compress the comparisons that actually change a hard prefix image."""

import argparse
import json
from dataclasses import dataclass
from functools import cache
from itertools import combinations, permutations
from pathlib import Path

from extreme_wire_prefix import apply_image, ending_rank_obstruction
from merger_interval_descent import run_image
from merger_rank_capacity import minimum_first_crossings
from netsat import apply_layers, is_sorted, named_prefix, prefix_images
from rank_activity import bit_positions, filter_rank_columns, nonredundant_columns, rank_columns
from stationary_rank_prefix import deterministic_transport, ordinary_relations, stationary_edges, stationary_rows
from two_run_connectivity import component_masks


@dataclass(frozen=True)
class Trace:
    columns: tuple
    tracks: tuple
    heights: tuple
    active: tuple


def row_columns(width, rows):
    rows = tuple(rows)
    return tuple(sum(1 << i for i, row in enumerate(rows) if row >> wire & 1)
                 for wire in range(width))


def effective_trace(columns, layers, placement):
    """Standardize the comparisons on the labels and schedule the active ones."""
    columns = list(columns)
    tracks = list(placement)
    heights = [0] * len(tracks)
    active = []
    for layer in layers:
        for a, b in layer:
            left, right = sorted((tracks[a], tracks[b]))
            tracks[a], tracks[b] = left, right
            x, y = columns[left], columns[right]
            if x & ~y:
                level = max(heights[left], heights[right]) + 1
                heights[left] = heights[right] = level
                columns[left], columns[right] = x & y, x | y
                active.append((level, left, right))
    return Trace(tuple(columns), tuple(tracks), tuple(heights), tuple(active))


def height_extension_scope(trace, height):
    """A matching raises the given height exactly when it hits this scope."""
    edges = []
    for a, b in combinations(range(len(trace.tracks)), 2):
        left, right = sorted((trace.tracks[a], trace.tracks[b]))
        if max(trace.heights[left], trace.heights[right]) == height:
            if trace.columns[left] & ~trace.columns[right]:
                edges.append((a, b))
    return frozenset(edges)


def two_run_placements(width, prefix, remaining):
    """Place two-run products whose one-comparison images need more depth."""
    groups = component_masks(prefix, (0,) * width)
    if len(groups) < 2:
        return
    full = (1 << width) - 1
    for choice in range(1 << (len(groups) - 1)):
        left = groups[0] | sum(groups[i + 1] for i in bit_positions(choice))
        right = full ^ left
        a, b = left.bit_count(), right.bit_count()
        if min(a, b) < 2 or minimum_first_crossings(a, b, remaining) < 2:
            continue
        placement = [0] * width
        for label, wire in enumerate((*bit_positions(left), *bit_positions(right))):
            placement[wire] = label
        yield a, b, tuple(placement)


@cache
def _two_run_columns(a, b):
    return row_columns(a + b, sorted(run_image((a, b))))


def _forbidden_two_run_triple(a, b, remaining, triple):
    first_run = [label for label in triple if label < a]
    if len(first_run) in (0, 3):
        return False
    capacity = 1 << (remaining - 1)
    if a == b == capacity + 1:
        return True
    if min(a, b) != capacity or max(a, b) != capacity + 2:
        return False
    longer = first_run if a > b else [label - a for label in triple if label >= a]
    return len(longer) == 2 or longer[0] not in (1, capacity)


@cache
def _required_run_intervals(a, b, remaining):
    """Minimal consecutive rank intervals that cannot stay entirely untouched."""
    capacity = 1 << (remaining - 1)
    intervals = []
    for opposite, size, offset in ((b, a, 0), (a, b, a)):
        if opposite >= capacity:
            span = max(0, 2 * capacity - opposite) + 1
            intervals.extend(frozenset(range(start, start + span))
                             for start in range(offset, offset + size - span + 1))
    return tuple(intervals)


def _run_partner_deficits(a, b, remaining, trace, used):
    """Bound the partner supply of untouched run entries by forward reachability."""
    capacity = 1 << (remaining - 1)
    for opposite, offset, size, opposite_offset in ((b, 0, a, a), (a, a, b, 0)):
        if opposite < capacity:
            continue
        untouched = frozenset(range(offset, offset + size)) - used
        reachable = set(range(opposite_offset + opposite - capacity, opposite_offset + capacity))
        if len(untouched) <= len(reachable):
            continue
        for _, x, y in trace.active:
            if x in reachable or y in reachable:
                reachable.update((x, y))
        deficit = len(untouched) - len(reachable)
        if deficit > 0:
            yield untouched, reachable, deficit


def two_run_effective_scopes(width, prefix, continuation, remaining):
    """Return effective comparison quotas for the next matching before the suffix."""
    scopes = {}
    for a, b, placement in two_run_placements(width, prefix, remaining):
        trace = effective_trace(_two_run_columns(a, b), continuation, placement)
        needed = 2 - len(trace.active)
        used = {label for _, x, y in trace.active for label in (x, y)}
        if len(trace.active) == 2 and len(used) == 4:
            from two_run_rank_projection import disjoint_rank_obstruction

            comparisons = tuple(sorted((x, y) for _, x, y in trace.active))
            if disjoint_rank_obstruction(a, b, remaining, comparisons):
                needed = 1
        intervals = [window for window in _required_run_intervals(a, b, remaining)
                     if not used & window]
        deficits = tuple(_run_partner_deficits(a, b, remaining, trace, used))
        if needed <= 0 and not intervals and not deficits and not 2 <= len(used) <= 3:
            continue
        active = tuple((x, y) for x, y in combinations(range(width), 2)
                       if not _ordered_pair(trace, x, y))
        if needed > 0:
            scope = frozenset(active)
            scopes[scope] = max(needed, scopes.get(scope, 0))
        for window in intervals:
            scope = frozenset((x, y) for x, y in active
                              if trace.tracks[x] in window or trace.tracks[y] in window)
            scopes[scope] = max(1, scopes.get(scope, 0))
        for untouched, reachable, deficit in deficits:
            gains = {}
            for x, y in active:
                u, v = trace.tracks[x], trace.tracks[y]
                gain = (u in untouched) + (v in untouched) + ((u in reachable) != (v in reachable))
                if gain:
                    gains[x, y] = gain
            largest = max(gains.values(), default=1)
            minimum = (deficit + largest - 1) // largest
            scope = frozenset(gains)
            scopes[scope] = max(minimum, scopes.get(scope, 0))
        if not 2 <= len(used) <= 3:
            continue
        triples = (used,) if len(used) == 3 else (
            used | {extra} for extra in range(width) if extra not in used
        )
        for triple in triples:
            if not _forbidden_two_run_triple(a, b, remaining, triple):
                continue
            scope = frozenset((x, y) for x, y in active
                              if trace.tracks[x] not in triple or trace.tracks[y] not in triple)
            scopes[scope] = max(1, scopes.get(scope, 0))
    return scopes


def _ordered_pair(trace, x, y):
    a, b = sorted((trace.tracks[x], trace.tracks[y]))
    return not trace.columns[a] & ~trace.columns[b]


@cache
def green_support():
    width, reference = named_prefix('e18_4')
    rows = stationary_rows(width, ordinary_relations(reference, len(reference)))
    return rows, row_columns(width, sorted(rows))


def first_alignment(width, actual, reference):
    """Pair the first layer's comparators with those of the reference."""
    placement = [None] * width
    for (a, b), (left, right) in zip(sorted(actual), sorted(reference), strict=True):
        placement[a], placement[b] = left, right
    if None in placement or sorted(placement) != list(range(width)):
        raise ValueError('Both first matchings must be perfect')
    return tuple(placement)


def green_start_cover(starts):
    width, reference = named_prefix('e18_4')
    _, columns = green_support()
    output = {}
    for row in starts:
        placement = first_alignment(width, row['layers'][0], reference[0])
        after_first = effective_trace(columns, row['layers'][:1], placement)
        after_second = effective_trace(columns, row['layers'], placement)
        if after_first.active or max(after_second.heights) > 1:
            raise ValueError(f"Invalid Green placement at {row['case_id']}")
        output[row['case_id']] = len(after_second.active)
    return output


def three_cube_placements():
    """Align the two eight-wire cubes along any axis permutation and half order."""
    for order in permutations(range(3)):
        indices = tuple(sum((i >> bit & 1) << axis for bit, axis in enumerate(order)) for i in range(8))
        for low in (1, 9):
            high = 10 - low
            yield (0, *range(low, low + 8), *(high + i for i in indices), 17)


def physical_edges(ordered, placement):
    return frozenset((a, b) for a, b in combinations(range(len(placement)), 2)
                     if tuple(sorted((placement[a], placement[b]))) in ordered)


def union_matching_count(width, domains, *, perfect=False, exception_domains=(), allowed=None):
    """Count each matching supported by at least one domain once."""
    neighbors = [0] * width
    edge_domains = [[0] * width for _ in range(width)]
    allowed = None if allowed is None else frozenset(allowed)
    for i, domain in enumerate((*domains, *exception_domains)):
        for a, b in domain:
            if allowed is not None and (a, b) not in allowed:
                continue
            neighbors[a] |= 1 << b
            edge_domains[a][b] |= 1 << i
    if exception_domains:
        for a, b in combinations(range(width), 2) if allowed is None else allowed:
            neighbors[a] |= 1 << b

    ordinary = (1 << len(domains)) - 1
    exceptions = ((1 << len(exception_domains)) - 1) << len(domains)

    @cache
    def count(free, live, spare):
        if not (live | spare):
            return 0
        if not free:
            return 1
        first = free & -free
        a = first.bit_length() - 1
        rest = free ^ first
        if perfect and not (neighbors[a] & rest):
            return 0
        result = 0 if perfect else count(rest, live, spare)
        for b in bit_positions(rest & neighbors[a]):
            keep = edge_domains[a][b]
            result += count(rest ^ (1 << b), (live & keep) | (spare & ~keep), spare & keep)
        return result

    return count((1 << width) - 1, ordinary, exceptions)


def three_cube_fourths():
    width, prefix = named_prefix('e18_3')
    rows, _ = green_support()
    ordered = frozenset(stationary_edges(width, rows))
    domains = set()
    for placement in three_cube_placements():
        transported = deterministic_transport(ordered, prefix, placement)
        if transported is None:
            raise ValueError('The alignment is not deterministic through the three-layer filter')
        domains.add(physical_edges(ordered, transported))
    domains = tuple(sorted(domains, key=lambda edges: tuple(sorted(edges))))
    return {
        'domains': len(domains),
        'excluded_fourths': union_matching_count(width, domains),
        'excluded_perfect_fourths': union_matching_count(width, domains, perfect=True),
    }


def three_cube_fifth_scopes(fourth):
    width, prefix = named_prefix('e18_3')
    _, columns = green_support()
    scopes = set()
    for placement in three_cube_placements():
        trace = effective_trace(columns, (*prefix, fourth), placement)
        height = max(trace.heights)
        if height == 0:
            return (frozenset(),)
        if height != 1:
            raise ValueError('The preparation before the fourth layer must be deterministic')
        scopes.add(height_extension_scope(trace, 1))
    return tuple(sorted(scopes, key=lambda scope: tuple(sorted(scope))))


def switched_fourth_counts():
    width, reference = named_prefix('e18_4')
    _, before = named_prefix('e18_3')
    fourth = tuple(sorted(set(reference[3]) - {(1, 9), (2, 10)} | {(1, 10), (2, 9)}))
    scopes = three_cube_fifth_scopes(fourth)
    all_edges = frozenset(combinations(range(width), 2))
    excluded = tuple(all_edges - scope for scope in scopes)
    trace = effective_trace(row_columns(width, sorted(stationary_reference())), (*before, fourth), range(width))
    if trace.active:
        raise ValueError('The switched fourth must preserve the stationary support')
    passive = all_edges - height_extension_scope(trace, 0)
    image = prefix_images(width, (*before, fourth))
    real = nonredundant_columns(row_columns(width, image))
    return {
        'scopes': len(scopes),
        'scope_sizes': sorted(map(len, scopes)),
        'green_excluded_fifths': union_matching_count(width, excluded),
        'green_excluded_perfect_fifths': union_matching_count(width, excluded, perfect=True),
        'joint_excluded_fifths': union_matching_count(width, excluded, exception_domains=(passive,)),
        'joint_excluded_perfect_fifths': union_matching_count(width, excluded, exception_domains=(passive,), perfect=True),
        'nonredundant_fifths': union_matching_count(width, (frozenset(real),)),
        'green_excluded_nonredundant_fifths': union_matching_count(width, excluded, allowed=real),
        'joint_excluded_nonredundant_fifths': union_matching_count(
            width, excluded, exception_domains=(passive,), allowed=real,
        ),
    }


def maximal_rank_obstruction(width, image, depth):
    """Use maximal-first normalization on a full comparator-prefix image."""
    from rank_layer_projection import rank_mate_finals

    packed = rank_columns(width, image)
    active, required, _, isolated = filter_rank_columns(
        packed, nonredundant_columns(packed[0]), remaining=depth - 2, maximal_first=True,
    )
    if isolated is not None:
        return True
    mates = [[None] if wire not in required else [] for wire in range(width)]
    for a, b in active:
        mates[a].append(b)
        mates[b].append(a)
    return not rank_mate_finals(width, image, mates, depth, maximal=True, joint=True,
                                joint_limit=128, packed=packed)


def stationary_reference():
    root = Path(__file__).resolve().parent.parent
    source = root / 'thin-layers/results/controls/sorter17_depth10.json'
    layers = json.loads(source.read_text())['layers']
    order = ordinary_relations(layers, 5) | {(i, 17) for i in (0, 1, 2, 5, 6)}
    return stationary_rows(18, order)


def stationary_six_witness():
    source = Path(__file__).resolve().parent / 'results/stationary-support-depth6.json'
    data = json.loads(source.read_text())
    width, layers = data['n'], data['layers']
    rows = stationary_reference()
    if width != 18 or data['support_rows'] != len(rows) or len(layers) != 6:
        raise ValueError('The witness must use six layers on the stationary support')
    for layer in layers:
        used = {wire for edge in layer for wire in edge}
        if len(used) != 2 * len(layer) or any(not 0 <= a < b < width for a, b in layer):
            raise ValueError('The witness must consist of standard matchings')
    trace = effective_trace(row_columns(width, sorted(rows)), layers[:1], range(width))
    if len(trace.active) != 2 or max(trace.heights) != 1:
        raise ValueError('The first layer must have two disjoint effective comparisons')
    if not all(is_sorted(apply_layers(layers, word), width) for word in rows):
        raise ValueError('The witness fails to sort the support')
    return {'rows': len(rows), 'depth': len(layers), 'first_effective_comparisons': len(trace.active)}


def matching_totals(width, ordered):
    neighbors = [0] * width
    for a, b in ordered:
        neighbors[a] |= 1 << b
        neighbors[b] |= 1 << a

    @cache
    def count(free):
        if not free:
            return 1, 1
        first = free & -free
        a = first.bit_length() - 1
        rest = free ^ first
        all_matchings, _ = count(rest)
        perfect_matchings = 0
        for b in bit_positions(rest & neighbors[a]):
            total, perfect = count(rest ^ (1 << b))
            all_matchings += total
            perfect_matchings += perfect
        return all_matchings, perfect_matchings

    return count


def single_exception_counts(width, rows, layers, *, allowed=None):
    """Count layer sequences with at most one effective comparison."""
    free = (1 << width) - 1
    geometry = frozenset(combinations(range(width), 2) if allowed is None else allowed)
    ordered = geometry.intersection(stationary_edges(width, rows))
    before = matching_totals(width, ordered)
    ordinary = before(free)
    totals = [n ** layers for n in ordinary]
    for edge in sorted(geometry - ordered):
        a, b = edge
        one = before(free ^ (1 << a) ^ (1 << b))
        child = apply_image(width, rows, (edge,))
        later = matching_totals(width, geometry.intersection(stationary_edges(width, child)))(free)
        for mode in range(2):
            totals[mode] += one[mode] * sum(ordinary[mode] ** first * later[mode] ** (layers - 1 - first)
                                           for first in range(layers))
    return {'layers': layers, 'matchings': totals[0], 'perfect_matchings': totals[1]}


def stationary_single_exception():
    width, depth = 18, 5
    rows = stationary_reference()
    if not ending_rank_obstruction(width, rows, depth, True, joint_limit=24):
        raise ValueError('The stationary reference itself must be refuted')
    ordered = frozenset(stationary_edges(width, rows))
    ordinary_proofs = maximal_proofs = 0
    unresolved = []
    for edge in combinations(range(width), 2):
        if edge in ordered:
            continue
        child = apply_image(width, rows, (edge,))
        if ending_rank_obstruction(width, child, depth, True, joint_limit=24):
            ordinary_proofs += 1
        elif maximal_rank_obstruction(width, child, depth):
            maximal_proofs += 1
        else:
            unresolved.append(edge)
    return {'ordinary_proofs': ordinary_proofs, 'maximal_proofs': maximal_proofs,
            'unresolved': unresolved}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--green-three', action='store_true', help='count Green-filter fourth matchings covered at cut four')
    parser.add_argument('--switched-fourth', action='store_true', help='replay fifth-matching scopes on a switched fourth')
    parser.add_argument('--single-exception', action='store_true', help='check every one-comparison variant of the stationary support')
    parser.add_argument('--single-exception-counts', action='store_true', help='count three-layer continuations with at most one effective comparison')
    parser.add_argument('--stationary-six', action='store_true', help='verify a six-layer sorter for the stationary support')
    parser.add_argument('--two-run-cover', action='store_true', help='count starts hosting a two-run support')
    args = parser.parse_args()
    if args.green_three:
        print(json.dumps(three_cube_fourths()))
        return
    if args.switched_fourth:
        print(json.dumps(switched_fourth_counts()))
        return
    if args.single_exception:
        print(json.dumps(stationary_single_exception()))
        return
    if args.single_exception_counts:
        print(json.dumps(single_exception_counts(18, stationary_reference(), 3)))
        return
    if args.stationary_six:
        print(json.dumps(stationary_six_witness()))
        return
    source = Path(__file__).parent / 'prefixes' / 'complete18.jsonl'
    starts = [json.loads(line) for line in source.read_text().splitlines()]
    if len(starts) != 411:
        raise ValueError('Expected the complete 411-start cover')
    if args.two_run_cover:
        counts = []
        ten_eight = []
        for row in starts:
            placements = tuple(two_run_placements(row['n'], row['layers'], 4))
            counts.append(len(placements))
            ten_eight.append(sum({a, b} == {8, 10} for a, b, _ in placements))
        print(json.dumps({'starts': len(starts), 'starts_with_support': sum(map(bool, counts)),
                          'placements': sum(counts), 'ten_eight_starts': sum(map(bool, ten_eight)),
                          'ten_eight_placements': sum(ten_eight)}))
        return
    active = green_start_cover(starts)
    print(json.dumps({'checked_starts': len(active), 'active_second_min': min(active.values()),
                      'active_second_max': max(active.values())}))


if __name__ == '__main__':
    main()
