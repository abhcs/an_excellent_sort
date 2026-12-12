"""Replay the scalar preparation-budget limit for the cut-four conjecture."""

from convex_prefix_rewrite import track_heights
from early_fanin_descent import support_trace
from isolated_pair_descent import CONTROL_NETWORKS, HERE, project
from merger_rank_capacity import normalized_placements
from prefix_compression import restriction_state, structural_trace
from six_layer_preparation import sparse_eleven_sorter
from sparse_third_projections import read_records


# https://bertdobbelaere.github.io/sorting_networks_extended.html#N16L61D9
SORTER16 = (
    ((0, 5), (1, 4), (2, 12), (3, 13), (6, 7), (8, 9), (10, 15), (11, 14)),
    ((0, 2), (1, 10), (3, 6), (4, 7), (5, 14), (8, 11), (9, 12), (13, 15)),
    ((0, 8), (1, 3), (2, 11), (4, 13), (5, 9), (6, 10), (7, 15), (12, 14)),
    ((0, 1), (2, 4), (3, 8), (5, 6), (7, 12), (9, 10), (11, 13), (14, 15)),
    ((1, 3), (2, 5), (4, 8), (6, 9), (7, 11), (10, 13), (12, 14)),
    ((1, 2), (3, 5), (4, 11), (6, 8), (7, 9), (10, 12), (13, 14)),
    ((2, 3), (4, 5), (6, 7), (8, 9), (10, 11), (12, 13)),
    ((4, 6), (5, 7), (8, 10), (9, 11)),
    ((3, 4), (5, 6), (7, 8), (9, 10), (11, 12)),
)


def sorter_budget(layers, signs):
    """Check sorting and bound the preparation resources before the last six layers."""
    width = len(signs)
    for layer in layers:
        if (any(not 0 <= a < b < width for a, b in layer)
                or len({wire for edge in layer for wire in edge}) != 2 * len(layer)):
            raise ValueError('Invalid layer in a sorting witness')
    _, order, values = restriction_state(layers, signs)
    reals = [values[wire] for wire in order if not signs[wire]]
    if any(lower & ~upper for lower, upper in zip(reals, reals[1:])):
        raise ValueError('A budget witness does not sort on the full Boolean cube')
    prefix = layers[:-6]
    gates, _ = structural_trace(prefix, signs)
    return len(gates), len(prefix)


def known_sorter_budgets():
    nine = read_records(HERE / 'results' / 'nine-profile-sharpness-recovery.json')
    ten = read_records(HERE / 'results' / 'ten-wire-four-pairs-depth-seven.json')
    twelve = read_records(HERE / 'results' / 'twelve-wire-six-layer-preparation.json')
    seventeen = read_records(HERE.parent / CONTROL_NETWORKS[0])['layers']
    # Move the successor first. Both gates move across only disjoint comparisons.
    seventeen[4].remove([8, 12])
    seventeen[5].append([8, 12])
    seventeen[3].remove([8, 16])
    seventeen[4].append([8, 16])
    sorters = {
        9: nine['records'][0]['result']['network'],
        10: ten['layers'],
        11: sparse_eleven_sorter(),
        12: (*twelve['preparation'], *twelve['suffix']),
        17: seventeen,
    }
    budgets = {width: sorter_budget(layers, (0,) * width) for width, layers in sorters.items()}
    restrictions = (
        ((0, -1), (1, -1), (2, 1)),
        ((0, -1), (1, -1)),
        ((0, -1),),
        (),
    )
    for width, pinned in enumerate(restrictions, start=13):
        fixed = dict(pinned)
        budgets[width] = sorter_budget(SORTER16, tuple(fixed.get(wire, 0) for wire in range(16)))
    return budgets


def main():
    budgets = known_sorter_budgets()
    layers = read_records(HERE / 'results' / 'budget-counterexample18.json')['network'][:4]
    deleted = 2
    first, second = project(layers[:2], deleted)
    supports = support_trace(18, layers, deleted, 1)
    large = [support for support in supports if support.bit_count() >= 15]
    expected_support = ((1 << 18) - 1) ^ (1 << deleted) ^ 1 ^ (1 << 17)
    if (len(first), len(second)) != (8, 7) or large != [expected_support] * 2 or [0, 17] not in layers[0]:
        raise ValueError('The separating prefix has changed')
    counts = {}
    heights = {}
    checked = 0
    for signs in normalized_placements(first, 17, sorted(budgets)):
        width = signs.count(0)
        gates, _, _ = restriction_state(layers, (*signs[:deleted], 1, *signs[deleted:]))
        count, height = len(gates), max(track_heights(gates, 18))
        needed_count, needed_height = budgets[width]
        if count < needed_count or height < needed_height:
            raise ValueError(f'The comparison and depth witness fails on {signs}')
        counts[width] = min(counts.get(width, count), count)
        heights[width] = min(heights.get(width, height), height)
        checked += 1
    if checked != 498_589:
        raise ValueError('The normalized placement census has changed')
    print(f'Checked {checked:,} signed restrictions.')
    print('Width  Sortable count  Sortable depth  Minimum count  Minimum depth')
    for width, (count, height) in sorted(budgets.items()):
        print(width, count, height, counts[width], heights[width])


if __name__ == '__main__':
    main()
