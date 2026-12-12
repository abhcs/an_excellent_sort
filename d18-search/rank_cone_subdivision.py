"""Replay rank-cone subdivision and the wide cancellation cover."""

from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path

from netsat import verify_all
from rank_activity import bit_positions, covers_required_wires, rank_columns
from rank_boundary_joint import full_cover_profiles
from r0381_obligation_cover import fastcore
from sparse_third_projections import read_records


RESULTS = Path(__file__).with_name('results')
SEPARATING_PREFIX = (
    ((0, 2), (1, 8), (3, 7), (4, 6), (5, 9)),
    ((0, 6), (2, 8), (3, 7), (4, 9)),
    ((0, 2), (1, 9), (3, 4)),
    ((0, 3), (5, 7), (8, 9)),
    ((0, 7), (1, 4), (2, 8), (5, 9)),
)
PARTNER_PREFIX = (
    ((0, 3), (1, 4), (2, 5)),
    ((1, 4), (2, 3)),
    ((1, 2), (3, 5)),
    ((0, 2), (1, 3), (4, 5)),
)
SIX_WIRE_PREPARATION = (
    ((0, 5), (1, 3), (2, 4)),
    ((1, 2), (3, 4)),
    ((0, 3), (2, 5)),
)


def cut_image_and_intervals(width, layers):
    image = fastcore.outputs(width, layers)
    columns, ranks, _ = rank_columns(width, image)
    return image, tuple(map(ranks, columns))


def cone_overload(intervals, remaining):
    """Find a rank overloaded by a recursive count of saturated cones."""
    width = len(intervals)
    locations = defaultdict(set)
    for wire, (lo, hi) in enumerate(intervals):
        if hi - lo + 1 == 1 << remaining:
            locations[lo].add(wire)
    needed = Counter({lo: len(wires) for lo, wires in locations.items()})
    for layers in range(remaining, -1, -1):
        span = 1 << layers
        for rank in range(width):
            origins = sum(count for lo, count in needed.items() if lo <= rank < lo + span)
            if origins > span:
                return layers, rank, origins, span
        if layers == 0:
            break
        half = span // 2
        children = Counter()
        child_locations = defaultdict(set)
        for lo, count in needed.items():
            lower = {wire for wire in locations[lo] if wire < lo + half}
            upper = locations[lo] - lower
            gates = max((count + 1) // 2, len(lower), len(upper))
            children[lo] += gates
            children[lo + half] += gates
            child_locations[lo].update(lower)
            child_locations[lo + half].update(upper)
        needed, locations = children, child_locations
    return None


def cancellation_mates(intervals, image, remaining):
    """Intersect next-layer partner requirements from full-band cancellations."""
    width = len(intervals)
    span = 1 << remaining
    gap = span - 2
    buckets = [[] for _ in range(width + 1)]
    for row in image:
        buckets[row.bit_count()].append(row)
    allowed = {}
    for weight in range(1, width - gap):
        low = width - (weight + gap) - 1
        high = low + span - 1
        half = span // 2
        middle = low + half
        inside = sum(1 << v for v, (a, b) in enumerate(intervals) if low <= a <= b <= high)
        for light, heavy in product(buckets[weight], buckets[weight + gap]):
            forward = heavy & ~light & inside
            for wire in bit_positions(light & ~heavy):
                opposite = ((1 << half) - 1) << (middle if wire < middle else low)
                mates = forward & opposite if intervals[wire] == (low, high) else 0
                allowed[wire] = allowed.get(wire, (1 << width) - 1) & mates
    return allowed


def partner_capacity(intervals, image, remaining):
    width = len(intervals)
    allowed = cancellation_mates(intervals, image, remaining)
    required = sum(1 << wire for wire in allowed)
    unrestricted = (1 << width) - 1
    neighbors = [0] * width
    for a, b in combinations(range(width), 2):
        if allowed.get(a, unrestricted) >> b & 1 and allowed.get(b, unrestricted) >> a & 1:
            neighbors[a] |= 1 << b
            neighbors[b] |= 1 << a
    return not required or covers_required_wires(neighbors, required)


def check_controls():
    _, intervals = cut_image_and_intervals(10, SEPARATING_PREFIX)
    full = [lo for lo, hi in intervals if hi - lo + 1 == 8]
    if (max(hi - lo + 1 for lo, hi in intervals) > 8
            or any(sum(lo <= rank <= hi for lo, hi in intervals) > 8 for rank in range(10))
            or any(0 < b - a < 8 and (b - a) % 2 for a, b in combinations(sorted(full), 2))):
        raise ValueError('An older rank test now rejects the separating control')
    if cone_overload(intervals, 3) != (1, 6, 3, 2):
        raise ValueError('The three-layer subdivision obstruction changed')

    image, intervals = cut_image_and_intervals(6, PARTNER_PREFIX)
    if ({40, 53, 48, 45} - image or cone_overload(intervals, 2) is not None
            or cancellation_mates(intervals, image, 2) != {3: 1 << 2, 4: 1 << 2}
            or partner_capacity(intervals, image, 2)):
        raise ValueError('The distinct partner obstruction changed')

    for name in ('dobbelaere18-78-11.json', 'e18_4_d11.json'):
        layers = read_records(RESULTS / name)['layers']
        if not verify_all(18, layers):
            raise ValueError('The control is not an eighteen-wire sorter')
        for remaining in range(1, 5):
            image, intervals = cut_image_and_intervals(18, layers[:-remaining])
            if cone_overload(intervals, remaining) is not None or not partner_capacity(intervals, image, remaining):
                raise ValueError('A saturated cone test rejected a known sorter')


def wide_cancellation_cover():
    """Classify the layer-six deadlines using the exact two-layer certificates."""
    wide = 0
    patterns = Counter()
    for profile in full_cover_profiles():
        wide += any(ones + zeros == 3 for ones, zeros in profile)
        pattern = tuple(any(ones <= a and zeros <= b for ones, zeros in profile)
                        for a, b in ((1, 3), (2, 2), (3, 1)))
        patterns[pattern] += 1
    if wide != 298 or patterns != {(True, True, True): 403, (True, False, True): 8}:
        raise ValueError('The whole-cover wide cancellation classification changed')
    return wide, patterns[True, True, True]


def check_uniform_extension():
    _, intervals = cut_image_and_intervals(6, SIX_WIRE_PREPARATION)
    if intervals != ((0, 2), (0, 2), (1, 3), (2, 4), (3, 5), (3, 5)):
        raise ValueError('The common three-layer preparation changed')


if __name__ == '__main__':
    check_controls()
    span17, adjacent_bands = wide_cancellation_cover()
    check_uniform_extension()
    print('The separating prefix needs 3 origins for rank 6 with one layer left.')
    print('The 6-wire control requires two different wires to use the same mate.')
    print(f'{span17} starts require span-seventeen cancellations by layer six.')
    print(f'{adjacent_bands} starts must resolve the middle band or both outer bands by layer six.')
    print('One common three-layer extension resolves all these wide bands by layer five.')
