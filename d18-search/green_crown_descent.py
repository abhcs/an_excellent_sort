"""Use the middle six entries of each Green block to constrain layer four."""

from collections import Counter
from functools import cache
from itertools import combinations, product

from check_late_pair_contacts import matchings
from diamond_block_replay import apply
from netsat import cube_layers
from prefix_compression import structural_trace


BLOCKS = (1, 9)
PAIR = (0, 17)


def crown_layers(block):
    """Two matching layers realizing the order on the middle of a 3-cube."""
    return tuple(tuple((block + a, block + b) for a, b in layer) for layer in
                 (((1, 3), (2, 6), (4, 5)), ((1, 5), (2, 3), (4, 6))))


CROWNS = frozenset(edge for block in BLOCKS for layer in crown_layers(block) for edge in layer)
PORTS = frozenset(v for edge in CROWNS for v in edge)
SIGNS = {v: sign for a, b in CROWNS for v, sign in ((a, -1), (b, 1))}


def green_block_image():
    image = {apply(cube_layers(range(8), 3), row) for row in range(256)}
    middle = {row >> 1 & 63 for row in image if row & 129 == 128}
    compact = tuple(tuple((a - 1, b - 1) for a, b in layer) for layer in crown_layers(0))
    if middle != {apply(compact, row) for row in range(64)}:
        raise ValueError('The two-layer preparation does not realize the Green slice')
    return image


def effective_edges(ports, ordered):
    return frozenset(combinations(sorted(ports), 2)) - ordered


def green17_count():
    """Count fourths with no direct comparison between the two Green blocks."""
    counts = []
    for wires in (range(9), range(9, 17)):
        scope = effective_edges((PORTS | {0}).intersection(wires), CROWNS)
        tally = Counter(bool(set(layer) & scope) for layer in matchings(wires))
        counts.append(tally)
    return counts[0].total() * counts[1].total(), counts[0][False] * counts[1][False]


def independent_ports(fourth):
    """Select nonadjacent crown ports, one per fourth comparison."""
    choices = (set(edge) & PORTS for edge in fourth)
    return next((ports for ports in product(*choices)
                 if all(edge not in CROWNS for edge in combinations(sorted(ports), 2))), None)


def possible_two_comparison_shapes(fourth):
    """Check the two structural cases left at a budget of two comparisons."""
    if all(set(edge).intersection(PAIR) for edge in fourth):
        ports = tuple(sorted(v for edge in fourth for v in edge if v in PORTS))
        return ports in CROWNS
    for local, contact in (fourth, fourth[::-1]):
        outside = set(contact) & PORTS
        if len(outside) != 1:
            continue
        vertex, = outside
        if all(tuple(sorted((vertex, v))) in CROWNS for v in local):
            return True
    return False


def check_deletion(prep, fourth, pins):
    outer = {b + i: sign for b in BLOCKS for i, sign in ((0, -2), (7, 2))}
    signed_ports = {**SIGNS, PAIR[0]: -1, PAIR[1]: 1}
    signs = tuple(signed_ports[v] if v in pins else outer.get(v, 0) for v in range(18))
    gates, _ = structural_trace((*prep, fourth), signs)
    if len(pins) == 1:
        earlier, _ = structural_trace(prep, signs)
        if gates != earlier:
            raise ValueError('The D(13) projection retains a fourth comparison')
    elif len(gates) >= 14 - 2 * len(pins):
        raise ValueError('The projection reaches the preparation bound')


def matching_counter(allowed, perfect):
    neighbors = [0] * 18
    for a, b in allowed:
        neighbors[a] |= 1 << b

    @cache
    def count(free):
        if not free:
            return 1
        first = free & -free
        rest = free ^ first
        result = 0 if perfect else count(rest)
        eligible = neighbors[first.bit_length() - 1] & rest
        while eligible:
            chosen = eligible & -eligible
            eligible ^= chosen
            result += count(rest ^ chosen)
        return result

    return count


def green18_count(allowed):
    """Lift the rejected low-count projections to labelled fourth matchings."""
    prep = tuple(tuple(edge for block in BLOCKS for edge in crown_layers(block)[i])
                 + ((PAIR,) if i == 0 else ()) for i in range(2))
    effective = effective_edges(PORTS | set(PAIR), CROWNS | {PAIR}) & allowed
    ordered = allowed - effective
    counters = tuple(matching_counter(ordered, perfect) for perfect in (False, True))
    tally = Counter()
    projections = (fourth for size in range(4) for fourth in combinations(sorted(effective), size))
    for fourth in projections:
        used = {v for edge in fourth for v in edge}
        if len(used) != 2 * len(fourth):
            continue
        if len(fourth) < 2:
            pins = (next(iter(used), PAIR[0]),)
        else:
            pins = independent_ports(fourth)
            if len(fourth) == 2 and (pins is None) != possible_two_comparison_shapes(fourth):
                raise ValueError('The classification of two-comparison fourths is incomplete')
        if pins is not None:
            check_deletion(prep, fourth, pins)
        label = (len(fourth), pins is None)
        free = ((1 << 18) - 1) ^ sum(1 << v for v in used)
        tally[label] += 1
        for kind, count in zip(('all', 'perfect'), counters, strict=True):
            tally[(*label, kind)] += count(free)
    return tally


def green18_legal_edges(block_image):
    rows = tuple((left << 1) | (right << 9) | pair
                 for left, right, pair in product(block_image, block_image, (0, 1 << 17, 1 << 17 | 1)))
    return frozenset((a, b) for a, b in combinations(range(18), 2)
                     if any(row >> a & 1 and not row >> b & 1 for row in rows))


if __name__ == '__main__':
    block_image = green_block_image()
    print('Seventeen wires, total and excluded', green17_count())
    for title, allowed in (('All', frozenset(combinations(range(18), 2))),
                           ('Nonredundant', green18_legal_edges(block_image))):
        free = (1 << 18) - 1
        print(title, matching_counter(allowed, False)(free),
              'matchings including', matching_counter(allowed, True)(free), 'perfect matchings')
        for key, value in sorted(green18_count(allowed).items(), key=lambda row: (len(row[0]), row[0])):
            print(key, value)
