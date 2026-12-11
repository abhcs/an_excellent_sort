"""Short conflicts among states that must share a normalized two-layer ending."""

from collections import defaultdict
from functools import lru_cache
from itertools import combinations

from netsat import apply_layers, sorted_mask, window
from two_layer_profiles import path_patterns, try_path


@lru_cache(maxsize=16_384)
def _component_fits(width, rows):
    for pattern in path_patterns(width):
        ending, _ = try_path(width, rows, pattern)
        if ending is not None:
            return True
    if width == 4:
        last = ((0, 1), (2, 3))
        for first in (((0, 2), (1, 3)), ((0, 3), (1, 2))):
            if all(apply_layers((first, last), row) == sorted_mask(width, row.bit_count()) for row in rows):
                return True
    return False


def subset_fits(width, rows):
    """Decide the exact normalized ending problem for any set of binary rows."""
    rows = tuple(rows)
    crossed = 0
    for row in rows:
        left, right = window(row, width)
        if left < right:
            crossed |= (1 << right) - (1 << left)

    start = 0
    for stop in range(1, width + 1):
        if crossed >> (stop - 1) & 1:
            continue
        size = stop - start
        if size > 1:
            local = tuple(sorted({row >> start & ((1 << size) - 1) for row in rows}))
            if not _component_fits(size, local):
                return False
        start = stop
    return True


def conflicts(width, states):
    """Return every incompatible pair and the irreducible triples at nearby weights."""
    states = tuple(sorted(states))
    rejected = {(a, b) for a, b in combinations(states, 2) if not subset_fits(width, (a, b))}
    by_weight = defaultdict(tuple)
    for state in states:
        weight = state.bit_count()
        by_weight[weight] += (state,)
    triples = []
    for weight in sorted(by_weight):
        same = by_weight[weight]
        nearby = same + by_weight[weight + 1] + by_weight[weight + 2]
        for a, b, c in combinations(nearby, 3):
            if a.bit_count() != weight:
                break
            ordered = tuple(sorted((a, b, c)))
            if any(pair in rejected for pair in combinations(ordered, 2)):
                continue
            if not subset_fits(width, ordered):
                triples.append(ordered)
    return tuple(sorted(rejected)), tuple(sorted(triples))
