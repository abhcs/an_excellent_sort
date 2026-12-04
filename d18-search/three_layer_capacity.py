"""Apply the three-layer capacity profiles verified by three_layer_capacity.cpp."""

from argparse import ArgumentParser
from functools import cache
from itertools import combinations
import json
from pathlib import Path

from rank_activity import (
    bit_positions, covers_required_wires, final_matchings, final_support,
    nonredundant_columns, rank_columns,
)
from rank_bucket_collisions import equality_constraints, paired_cuts


MAX_WITHOUT_PAIR = 25
MAX_WITH_PAIR = 32
# Flags indicate a final pair across the first cut, the second cut, or neither.
ADJACENT_PROFILES = (
    ((5, 2), (4, 4), (2, 5)),
    ((32, 16), (28, 20), (20, 25)),
    ((25, 20), (20, 28), (16, 32)),
)


@cache
def saturated_final_mask(width):
    full = (1 << width) - 1
    result = 0
    for index, pairs in enumerate(final_matchings(width)):
        idle = full & ~(pairs | pairs << 1)
        if not idle & (idle << 1):
            result |= 1 << index
    return result


def rows_by_rank(width, image):
    ranks = [[] for _ in range(width + 1)]
    for row in image:
        ranks[width - row.bit_count()].append(row)
    return ranks


def _valid_counts(counts, unpaired_only):
    if counts[0] > 1 or counts[-1] > 1 or (not unpaired_only and max(counts) > MAX_WITH_PAIR):
        return False
    return len(counts) <= 2 or max(counts[1], counts[-2]) <= 8


def _allows_profile(case, left, right, unpaired_only):
    return (unpaired_only and case != 0
            or any(left <= a and right <= b for a, b in ADJACENT_PROFILES[case]))


def three_layer_capacity_count(counts, *, unpaired_only=False):
    """Count supported final matchings with a linear scan of the rank cuts."""
    if not _valid_counts(counts, unpaired_only):
        return 0
    width = len(counts) - 1
    states = {(0,): 1}
    for z in range(1, width + 1):
        if z == width:
            flags = (0,)
        elif not unpaired_only and counts[z] > MAX_WITHOUT_PAIR:
            flags = (1,)
        else:
            flags = (0, 1)
        following = {}
        for recent, ways in states.items():
            for paired in flags:
                if recent[-1] and paired:
                    continue
                if len(recent) == 2 and not any(recent) and not paired:
                    continue
                if 1 < z < width and not _allows_profile(
                        recent[-1] + 2 * paired, counts[z - 1], counts[z], unpaired_only):
                    continue
                target = (recent[-1], paired)
                following[target] = following.get(target, 0) + ways
        states = following
    return sum(states.values())


def three_layer_capacity_support(counts, *, finals=None, unpaired_only=False):
    """Keep normalized final matchings whose capacity could cover these counts."""
    width = len(counts) - 1
    if not _valid_counts(counts, unpaired_only):
        return 0
    saturated = saturated_final_mask(width)
    final_mask = saturated if finals is None else saturated & finals
    paired = paired_cuts(width)
    if not unpaired_only:
        for z, count in enumerate(counts[1:-1], 1):
            if count > MAX_WITHOUT_PAIR:
                final_mask &= paired[z - 1]
    for z, (left, right) in enumerate(zip(counts[1:-2], counts[2:-1]), 1):
        if not final_mask:
            break
        first, second = paired[z - 1], paired[z]
        cases = (~(first | second), first, second)
        allowed = 0
        for case, flags in enumerate(cases):
            if _allows_profile(case, left, right, unpaired_only):
                allowed |= flags
        final_mask &= allowed
    return final_mask


def separated_row_bounds(width, buckets, edges, mandatory):
    """Find rows of each weight that no allowed first matching can identify."""
    equality = equality_constraints(width, edges)

    @cache
    def neighbors(allowed):
        result = [0] * width
        for index in bit_positions(allowed):
            a, b = edges[index]
            result[a] |= 1 << b
            result[b] |= 1 << a
        return result

    @cache
    def separate(first, second):
        allowed, required = equality(first, second)
        return not covers_required_wires(neighbors(allowed), mandatory | required)

    lower = []
    for rows in buckets:
        rows = tuple(dict.fromkeys(rows))
        separated = {row: set() for row in rows}
        for x, y in combinations(rows, 2):
            first, second = sorted((x & ~y, y & ~x))
            if separate(first, second):
                separated[x].add(y)
                separated[y].add(x)
        size = 0
        for row in rows:
            candidates = separated[row].copy()
            count = 1
            while candidates:
                member = max(candidates, key=lambda x: (len(candidates & separated[x]), -x))
                candidates &= separated[member]
                count += 1
            size = max(size, count)
        lower.append(size)
    return lower


def four_layer_capacity_support(width, image, *, finals=None, packed=None,
                                individual=False, unpaired_only=False):
    """Project the three-layer profile back across an unknown first matching."""
    columns, interval, pair_support = rank_columns(width, image) if packed is None else packed
    final_mask = saturated_final_mask(width)
    if finals is not None:
        final_mask &= finals
    for column in columns:
        final_mask &= final_support(width, 4, *interval(column))
    if not final_mask:
        return 0, ()

    idle = tuple(final_support(width, 3, *interval(column)) for column in columns)
    activities = tuple(((a, b), pair_support(columns[a], columns[b], 3))
                       for a, b in nonredundant_columns(columns))
    buckets = rows_by_rank(width, image)
    lower = tuple(bool(rows) for rows in buckets)

    @cache
    def projected_bounds(edges, mandatory):
        neighbors = [0] * width
        for a, b in edges:
            neighbors[a] |= 1 << b
            neighbors[b] |= 1 << a
        if not covers_required_wires(neighbors, mandatory):
            return None
        return separated_row_bounds(width, buckets, edges, mandatory)

    def propagate(allowed, previous):
        edges = tuple(edge for edge, support in activities if support & allowed)
        mandatory = sum(1 << wire for wire, mask in enumerate(idle) if not mask & allowed)
        separated = projected_bounds(edges, mandatory)
        if separated is None:
            return 0, previous
        bounds = tuple(max(a, b) for a, b in zip(previous, separated, strict=True))
        return three_layer_capacity_support(bounds, finals=allowed, unpaired_only=unpaired_only), bounds

    while final_mask:
        reduced, lower = propagate(final_mask, lower)
        if reduced == final_mask:
            break
        final_mask = reduced
    if individual and final_mask.bit_count() > 1:
        final_mask = sum(propagate(1 << index, lower)[0] for index in bit_positions(final_mask))
    return final_mask, lower


def main():
    from fastcore import outputs

    parser = ArgumentParser(description=__doc__)
    parser.add_argument('network', type=Path)
    parser.add_argument('--cut', type=int, required=True)
    parser.add_argument('--remaining', type=int, choices=(3, 4), required=True)
    parser.add_argument('--individual-finals', action='store_true',
                        help='also project separately for each surviving final matching')
    parser.add_argument('--unpaired-only', action='store_true',
                        help='use the hand bound for consecutive unpaired cuts')
    args = parser.parse_args()
    data = json.loads(args.network.read_text())
    width = data['n']
    image = outputs(width, data['layers'][:args.cut])
    if args.remaining == 3:
        counts = tuple(map(len, rows_by_rank(width, image)))
        total = three_layer_capacity_count(counts, unpaired_only=args.unpaired_only)
    else:
        finals, counts = four_layer_capacity_support(width, image, individual=args.individual_finals,
                                                      unpaired_only=args.unpaired_only)
        total = finals.bit_count()
    print(json.dumps(dict(remaining=args.remaining, rank_count_lower_bounds=counts,
                          possible_final_matchings=total)))


if __name__ == '__main__':
    main()
