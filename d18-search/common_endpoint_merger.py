"""Replay a single eight-layer merger obligation that reaches a majority of D(18) starts."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations, permutations, product

from diamond_classes import mapped_image
from endpoint_cube_descent import CONTROL, components, masks, missing_supports
from isolated_pair_descent import census
from late_pair_acceptance import PAIR, RUN, WIDTH, WORDS, accepted_ordinary
from preparation_image_cover import fastcore
from rank_activity import bit_positions
from two_layer_cover import network
from two_layer_pair_acceptance import anchored, complemented, has_middle_cube, profile


ORDINARY = len(RUN)
FULL = WORDS - 1
LOW = (1 << 6) - 1
HIGH = sum(1 << v for v in range(9, ORDINARY))
ENDPOINTS = (9, 10, 11, 0, 1, 2)
CONFLICTS = ((0, 4), (0, 5), (1, 4), (1, 5), (2, 3))
EXTRA = 12
# Additional ordinary rows in the fixed 15-coordinate layout.
SYMMETRIC_ROWS = (
    0x0602, 0x0e02, 0x1602, 0x1e02, 0x2602, 0x2e02, 0x3602, 0x3e02, 0x4602,
    0x4e02, 0x5602, 0x5e02, 0x6602,
)
MAJORITY_ROWS = (
    0x0602, 0x0e02, 0x1602, 0x1e02, 0x2440, 0x2602, 0x2640, 0x2642, 0x2c40,
    0x2e02, 0x2e40, 0x2e42, 0x3440, 0x3602, 0x3640, 0x3642, 0x3c40, 0x3e02,
    0x3e40, 0x3e42, 0x4602, 0x4e02, 0x5602, 0x5e02, 0x6040, 0x6240, 0x6440,
    0x6602, 0x6640, 0x6642, 0x6840, 0x6900, 0x6940, 0x6a40, 0x6b00, 0x6b40,
    0x7cd0, 0x7cd1, 0x7dd0, 0x7dd1, 0x7ec8, 0x7ec9, 0x7eca, 0x7ecb, 0x7ecc,
    0x7ecd, 0x7ece, 0x7ecf, 0x7ed0, 0x7ed1, 0x7ed2, 0x7ed3, 0x7ed4, 0x7ed5,
    0x7ed6, 0x7ed7, 0x7ed8, 0x7ed9, 0x7eda, 0x7edb, 0x7edc, 0x7edd, 0x7ede,
    0x7edf, 0x7fa0, 0x7fa1, 0x7fa2, 0x7fa3, 0x7fa4, 0x7fa5, 0x7fa6, 0x7fa7,
)


def mask(positions):
    return sum(1 << v for v in positions)


def endpoint_changes(endpoints):
    region = mask(endpoints)
    conflicts = tuple(mask((endpoints[a], endpoints[b])) for a, b in CONFLICTS)
    return tuple(change for change in masks(region)
                 if all(change & edge != edge for edge in conflicts))


def extra_word(endpoints):
    return mask(endpoints[i] for i in (0, 1, 2, 4))


def added_rows(high, endpoints, extra):
    """Five ordinary rows shared by the strengthened majority target."""
    p0, p1, p2, _, n1, _ = endpoints
    core = mask((p0, p1, n1))
    remaining_high = high ^ mask((p0, p1, p2, extra))
    return {core | change for change in (0, 1 << p2, 1 << extra, mask((p2, extra)), remaining_high)}


def ordinary_words(high, low, endpoints, extra=None, *, last_row=False):
    """The extreme cubes, the middle releases, and an optional low-weight row."""
    free = FULL ^ (high | low)
    changes = endpoint_changes(endpoints)
    if extra is not None:
        changes += tuple((1 << extra) | bit for bit in (0, 1 << endpoints[0], 1 << endpoints[4]))
    rows = set(masks(high))
    rows.update(FULL ^ subset for subset in masks(low))
    rows.update((high ^ change) | tail for change in changes for tail in masks(free))
    if last_row:
        rows.update(added_rows(high, endpoints, extra))
    return rows


def full_words(ordinary):
    pair_states = (0, 1 << PAIR[1], mask(PAIR))
    return frozenset(mask(RUN[i] for i in bit_positions(word)) | pair
                     for word in ordinary for pair in pair_states)


def conflicts(prefix):
    counts = profile(prefix)
    high = {v for v, (a, _) in enumerate(counts) if a == 1}
    low = {v for v, (_, b) in enumerate(counts) if b == 1}
    _, paths, _ = components(prefix)
    pairs = {frozenset((vertices[0], vertices[-1])) for vertices, _ in paths}
    endpoints = set().union(*pairs)
    pairs.update(frozenset(edge) for edge in prefix[1] if set(edge) <= endpoints
                 and tuple(counts[v] for v in edge) == ((3, 1), (1, 3)))
    return high, low, endpoints, pairs


def releases(high, low, endpoints, edges):
    """Find six chosen extrema and their compatible optional endpoint changes."""
    if min(len(high), len(low)) < 6:
        return
    for drop_high, drop_low in product(combinations(sorted(high & endpoints), len(high) - 6),
                                      combinations(sorted(low & endpoints), len(low) - 6)):
        dropped = set((*drop_high, *drop_low))
        if any(edge <= dropped for edge in edges):
            continue
        blocked = set().union(*(edge for edge in edges if edge & dropped))
        eligible = endpoints - dropped - blocked
        p, n = high - dropped, low - dropped
        for left, right in product(combinations(sorted(eligible & p), 3),
                                   combinations(sorted(eligible & n), 3)):
            for p0, p1, p2 in permutations(left):
                for n0, n1, n2 in permutations(right):
                    chosen = (p0, p1, p2, n0, n1, n2)
                    if any((i, j) not in CONFLICTS and frozenset((chosen[i], chosen[j])) in edges
                           for i, j in combinations(range(6), 2)):
                        continue
                    extras = (eligible & p) - set(chosen)
                    yield mask(p), mask(n), chosen, tuple(sorted(v for v in extras
                        if frozenset((v, p0)) not in edges and frozenset((v, n1)) not in edges))


def placed_rows(rows, high, low, endpoints, extra):
    """Place the additional rows with unmarked wires ordered within each group."""
    order = dict(zip((*ENDPOINTS, EXTRA), (*endpoints, extra), strict=True))
    marked = mask(order)
    used = mask(order.values())
    for source, target in ((HIGH, high), (LOW, low), (FULL ^ (HIGH | LOW), FULL ^ (high | low))):
        order.update(zip(bit_positions(source & ~marked), bit_positions(target & ~used), strict=True))
    return {mask(order[v] for v in bit_positions(word)) for word in rows}


def checked_shapes(data):
    base, symmetric, majority = set(), set(), set()
    for index, shape in enumerate(data['shapes']):
        ordinary = list(shape)
        ordinary.remove(('S', '12'))
        prefix = network(tuple(ordinary))
        high, low, endpoints, edges = conflicts(prefix)
        image = fastcore.outputs(ORDINARY, prefix)
        for dual, (p, n) in enumerate(((high, low), (low, high))):
            target = {word ^ FULL for word in image} if dual else image
            for h, l, flags, extras in releases(p, n, endpoints, edges):
                if index not in base:
                    if not ordinary_words(h, l, flags) <= target:
                        raise ValueError('A three-cube embedding failed direct binary replay')
                    base.add(index)
                if extra_word(flags) not in target:
                    continue
                for extra in extras:
                    if not added_rows(h, flags, extra) <= target:
                        continue
                    if not ordinary_words(h, l, flags, extra, last_row=True) <= target:
                        raise ValueError('The additional rows failed direct binary replay')
                    if placed_rows(SYMMETRIC_ROWS, h, l, flags, extra) <= target:
                        symmetric.add(index)
                    if placed_rows(MAJORITY_ROWS, h, l, flags, extra) <= target:
                        majority.add(index)
                    if index in symmetric and index in majority:
                        break
                if index in symmetric and index in majority:
                    break
            if index in symmetric and index in majority:
                break
    return base, symmetric, majority


def target_starts(data, shapes):
    return {case for case, projections in data['witnesses'].items()
            if any(index in shapes for _, _, index in projections)}


def verify_control():
    """The known merger sorts the first 302 rows, but cannot accommodate the added row."""
    accepted = accepted_ordinary(CONTROL)
    highs = anchored(accepted)[6]
    lows = anchored(complemented(accepted))[6]
    layouts = 0
    for high, low in product(highs, lows):
        if high & low or not has_middle_cube(accepted, high, low):
            continue
        free = FULL ^ (high | low)
        absent = missing_supports(accepted, high, free, high | low)
        for left, right in product(combinations(bit_positions(high), 3), combinations(bit_positions(low), 3)):
            region = mask((*left, *right))
            bad = tuple(change for change in absent if not change & ~region)
            for flags in product(permutations(left), permutations(right)):
                chosen = flags[0] + flags[1]
                edges = tuple(mask((chosen[a], chosen[b])) for a, b in CONFLICTS)
                if not all(any(change & edge == edge for edge in edges) for change in bad):
                    continue
                for extra in bit_positions(high & ~region):
                    additions = (0, 1 << chosen[0], 1 << chosen[4])
                    if all(accepted >> ((high ^ (1 << extra) ^ change) | tail) & 1
                           for change in additions for tail in masks(free)):
                        layouts += 1
                        if accepted >> extra_word(chosen) & 1:
                            raise ValueError('The added row can be handled by relabelling the control')
    if not layouts:
        raise ValueError('The control did not sort the base row family')
    return layouts


def first_matching_census(words):
    """Count first matchings under safe additions and full image symmetries."""
    from augmentation_cover import independent_sets
    from green_crown_descent import matching_counter

    active = set(fastcore.nonredundant(WIDTH, words))
    safe = {edge for edge in active if fastcore.apply_layer(WIDTH, words, (edge,)) <= words}
    neighbors = [0] * WIDTH
    for a, b in safe:
        neighbors[a] |= 1 << b
        neighbors[b] |= 1 << a
    perfect = matching_counter(active, perfect=True)
    full = (1 << WIDTH) - 1
    labelled = tuple(sum(perfect(full ^ idle)
                        for idle in independent_sets(full, neighbors, WIDTH - 2 * size))
                     for size in range(WIDTH // 2 + 1))
    group, complete = fastcore.automorphisms(words, WIDTH, budget=400_000)
    if not complete or any(mapped_image(words, order, dual) != words for order, dual in group):
        raise ValueError('The merger symmetry group failed replay')
    min_size = next(size for size, count in enumerate(labelled) if count)
    requirements = ((active, min_size), *(
        ({edge for edge in active if mask(edge) & mask(pair)}, 1) for pair in sorted(safe)))
    canonical = Counter(map(len, fastcore.canonical_layers(
        WIDTH, active, WIDTH // 2, group, requirements=requirements)))
    return len(active), len(safe), len(group), labelled, dict(sorted(canonical.items()))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--first', action='store_true', help='also count normalized first matchings')
    args = parser.parse_args()
    data = census()
    base, symmetric, majority = checked_shapes(data)
    print(f'Three-cube and six-endpoint target: {len(target_starts(data, base))} starts')
    print(f'Symmetric target: {len(target_starts(data, symmetric))} starts')
    print(f'Larger target: {len(target_starts(data, majority))} starts')
    print(f'Control layouts eliminated by the added row: {verify_control()}')
    ordinary = ordinary_words(HIGH, LOW, ENDPOINTS, EXTRA)
    symmetric_words = full_words(ordinary | set(SYMMETRIC_ROWS))
    larger_words = full_words(ordinary | set(MAJORITY_ROWS))
    sorted_rows = {(1 << WIDTH) - (1 << i) for i in range(WIDTH + 1)}
    if not sorted_rows <= symmetric_words & larger_words:
        raise ValueError('An obligation lacks the full sorted chain')
    print(f'Symmetric target has {len(symmetric_words)} full rows')
    print(f'Larger target has {len(larger_words)} full rows')
    if args.first:
        active, safe, group, labelled, canonical = first_matching_census(symmetric_words)
        print(f'First-matching graph: {active} active edges, {safe} safe additions, {group} symmetries')
        print(f'Labelled first matchings by size: {labelled}')
        print(f'Normalized first matchings by size: {canonical}')


if __name__ == '__main__':
    main()
