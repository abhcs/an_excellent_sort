"""Verify rank-gap meetings of an isolated pair on the shared D(18) start."""

from collections import deque
from itertools import combinations_with_replacement, pairwise, product

from common_isolated_prefix import FIRST, ISOLATED, REQUIRED, WIDTH
from common_isolated_prefix_limits import second_matchings
from diamond_classes import fastcore
from late_pair_acceptance import CONTROL, PAIR, RUN, TWO_RUN_MERGER


def changed_intervals(*tracks):
    return sorted((a, b) for a, b in tracks if a < b)


def compare_tracks(left, right):
    return tuple(map(min, zip(left, right, strict=True))), tuple(map(max, zip(left, right, strict=True)))


def check_local_splits():
    """Replay each possible comparison of the two nested four-valued rows."""
    tracks = tuple(combinations_with_replacement(range(4), 2))
    for left, right in product(tracks, repeat=2):
        changes = changed_intervals(left, right)
        if len(changes) == 2 and changes[0][1] > changes[1][0]:
            continue
        result = changed_intervals(*compare_tracks(left, right))
        if len(changes) == 2 and result != changes:
            raise ValueError('Disjoint changes failed to remain disjoint')
        if changes == [(0, 3)] and (1, 2) in result:
            raise ValueError('A single comparison split off both boundaries')
        if (1, 2) in result and (1, 2) not in changes:
            if not any({a, b} == {1, 2} for a, b in zip(left, right, strict=True)):
                raise ValueError('A middle split had no pair meeting')


def meeting_layers(tail, ordinary_weight):
    row = [0] * WIDTH
    for wire in RUN[len(RUN) - ordinary_weight:]:
        row[wire] = 3
    for wire, value in zip(PAIR, (1, 2), strict=True):
        row[wire] = value
    layers = []
    for t, layer in enumerate(tail, 1):
        for a, b in layer:
            if {row[a], row[b]} == {1, 2}:
                layers.append(t)
            row[a], row[b] = min(row[a], row[b]), max(row[a], row[b])
    if row != sorted(row):
        raise ValueError('The tagged merger control fails')
    return tuple(layers)


def check_mergers():
    expected = tuple((5,) if weight % 2 == 0 else () for weight in range(WIDTH - 1))
    for tail in (CONTROL, TWO_RUN_MERGER):
        if tuple(meeting_layers(tail, k) for k in range(WIDTH - 1)) != expected:
            raise ValueError('The sharp meeting control changed')
    print('Both five-layer mergers have exactly eight meeting contexts, all in the last layer.')


def check_pivot_bands():
    """Check the parity and depth arithmetic of the last-layer obstruction."""
    def depth(threshold):
        rounded = (threshold - 1).bit_length() + (15 - threshold).bit_length()
        return 7 if threshold == 8 else rounded

    first = tuple(p for p in range(2, 16, 2) if depth(p) <= 5)
    if first != (2, 14) or min(map(depth, first)) != 5 or depth(8) != 7:
        raise ValueError('The first even pivot deadlines changed')
    for p, expected in ((2, (8, 10)), (14, (6, 8))):
        lo, hi = (p, 16) if p < 8 else (0, p)
        second = tuple(q for q in range(lo + 1, hi) if q % 2 == 0 and max(q - lo, hi - q) <= 8)
        if second != expected or min(map(depth, second)) != 7:
            raise ValueError('The second even pivot deadlines changed')
    print('Last-layer-only meetings force an ordinary pivot needing seven layers by layer six.')


def disjoint_edges(left, right, dimension):
    """Find disjoint Hamming edges using shortest augmenting paths."""
    neighbors = {x: tuple(y for i in range(dimension) if (y := x ^ (1 << i)) in right) for x in left}
    forward, backward = {}, {}
    while True:
        distance = {x: 0 for x in left if x not in forward}
        queue = deque(distance)
        last = None
        while queue:
            x = queue.popleft()
            depth = distance[x]
            if last is not None and depth >= last:
                break
            for y in neighbors[x]:
                if y not in backward:
                    last = depth
                elif (other := backward[y]) not in distance:
                    distance[other] = depth + 1
                    queue.append(other)
        if last is None:
            break

        def extend(x):
            for y in neighbors[x]:
                if y in backward:
                    other = backward[y]
                    if distance.get(other) != distance[x] + 1 or not extend(other):
                        continue
                elif distance[x] != last:
                    continue
                forward[x], backward[y] = y, x
                return True
            del distance[x]
            return False

        for x in left:
            if x not in forward and x in distance:
                extend(x)
    if len(set(forward.values())) != len(forward) or any(y not in neighbors[x] for x, y in forward.items()):
        raise ValueError('The Hamming edges do not give a matching certificate')
    return len(forward)


def shared_meeting_bounds():
    """Find certified meeting quotas without assigning later matchings."""
    dimension = WIDTH - 2
    fixed = fastcore.outputs(dimension, (FIRST, tuple(sorted(REQUIRED - {ISOLATED}))))
    totals = []
    adjacent = []
    for optional in second_matchings():
        weights = [set() for _ in range(dimension + 1)]
        for row in fastcore.apply_layer(dimension, fixed, optional):
            weights[row.bit_count()].add(row)
        even = set().union(*weights[::2])
        odd = set().union(*weights[1::2])
        matched = disjoint_edges(even, odd, dimension)
        if matched != min(len(even), len(odd)):
            raise ValueError('The meeting bound no longer reaches the smaller parity class')
        totals.append(matched)
        adjacent.append(tuple(disjoint_edges(a, b, dimension) for a, b in pairwise(weights)))
    by_weight = tuple(min(counts) for counts in zip(*adjacent, strict=True))
    if (len(totals), min(totals), max(totals), by_weight) != (
            212, 612, 822, (1, 5, 16, 38, 73, 117, 160, 184, 156, 115, 72, 38, 16, 5, 1)):
        raise ValueError('The shared meeting census changed')
    print(f'Each of the 212 images needs {min(totals)} to {max(totals)} meeting contexts.')
    print(f'Adjacent-weight meeting bounds: {by_weight}.')


def main():
    check_local_splits()
    check_mergers()
    check_pivot_bands()
    shared_meeting_bounds()


if __name__ == '__main__':
    main()
