"""Replay the signed preparation barrier and the eight-comparison equality descent."""

from collections import defaultdict
from functools import cache
from hashlib import sha256
from itertools import combinations, product
import json

from late_pair_acceptance import evaluate
from nine_wire_prefix_cover import COVER, WIDTH
from prefix_compression import variable_tables
from rank_activity import bit_positions
from r0381_obligation_cover import fastcore
from sparse_third_projections import read_records
from two_layer_cover import canonical_component, reflection, signature


MIN_REALS = 13
MAX_DELETIONS = WIDTH - MIN_REALS
TEMPLATES = (
    (('H', '0'), ('H', '00'), ('H', '012'), ('H', '012'), ('H', '0120')),
    (('H', '00'), ('H', '00'), ('H', '012'), ('H', '012'), ('H', '021')),
    (('H', '0'), ('H', '00'), ('H', '00'), ('H', '012'), ('H', '01212')),
    (('H', '0'), ('H', '00'), ('H', '00'), ('H', '0120'), ('S', '1221')),
)


def order_graph(columns):
    graph = [0] * len(columns)
    for a, b in combinations(range(len(columns)), 2):
        if not columns[a] & ~columns[b] or not columns[b] & ~columns[a]:
            graph[a] |= 1 << b
            graph[b] |= 1 << a
    return tuple(graph)


def components(graph, remaining):
    while remaining:
        todo = remaining & -remaining
        remaining ^= todo
        group = todo
        while todo:
            bit = todo & -todo
            todo ^= bit
            neighbors = graph[bit.bit_length() - 1] & remaining
            remaining ^= neighbors
            todo |= neighbors
            group |= neighbors
        yield group


@cache
def deletion_costs(graph):
    """Minimum component cost for each number of deletions in one component."""
    width = len(graph)
    full = (1 << width) - 1
    costs = []
    for deleted in range(min(MAX_DELETIONS, width) + 1):
        highest = max(sum(1 for _ in components(graph, full ^ sum(1 << v for v in gone)))
                      for gone in combinations(range(width), deleted))
        costs.append(width - deleted - highest)
    return tuple(costs)


def retained_costs(graph):
    cost = (0,)
    for group in components(graph, (1 << len(graph)) - 1):
        ports = tuple(bit_positions(group))
        local = tuple(sum(1 << j for j, target in enumerate(ports) if graph[v] >> target & 1) for v in ports)
        partial = deletion_costs(local)
        cost = tuple(min(cost[i] + partial[deleted - i]
                         for i in range(max(0, deleted - len(partial) + 1), min(deleted + 1, len(cost))))
                     for deleted in range(min(MAX_DELETIONS + 1, len(cost) + len(partial) - 1)))
    return cost


def cover_barrier():
    raw = COVER.read_bytes()
    records = tuple(map(json.loads, raw.splitlines()))
    expected = read_records(COVER.with_suffix('.summary.json'))['sha256']
    if len(records) != 411 or sha256(raw).hexdigest() != expected:
        raise ValueError('The complete eighteen-wire cover changed')
    minima = [WIDTH] * (MAX_DELETIONS + 1)
    variables = variable_tables(WIDTH)
    for record in records:
        graph = order_graph(evaluate(variables, record['layers']))
        minima = [min(a, b) for a, b in zip(minima, retained_costs(graph), strict=True)]
    result = tuple(reversed(minima))
    if result != (2, 4, 6, 9, 11, 13):
        raise ValueError('The signed preparation comparison floor changed')
    return result


def six_by_eight_shapes():
    """Two paths beginning and ending with second-layer edges, plus cycles."""
    paths, cycles = set(), set()
    for pairs in range(7):
        for blocks in product(('12', '21'), repeat=pairs):
            word = ''.join(blocks)
            paths.add((pairs, canonical_component('H', '0' + word + '0')))
            if pairs >= 2:
                cycles.add((pairs, canonical_component('C', word)))
    paths, cycles = sorted(paths), sorted(cycles)

    @cache
    def tails(start, remaining):
        if not remaining:
            return ((),)
        result = []
        for index in range(start, len(cycles)):
            size, cycle = cycles[index]
            if size > remaining:
                break
            result.extend((cycle, *tail) for tail in tails(index, remaining - size))
        return tuple(result)

    for i, (size, path) in enumerate(paths):
        for other_size, other in paths[i:]:
            if size + other_size > 6:
                break
            for tail in tails(0, 6 - size - other_size):
                shape = tuple(sorted((path, other, *tail)))
                if shape <= reflection(shape):
                    yield shape


def matching_layers(shape):
    """Decode the paths that may have a first-layer singleton at each end."""
    first, second = [], []
    offset = 0
    for kind, word in shape:
        for i in range(int(kind == 'H'), len(word) - 1, 2):
            if word[i + 1] != '0':
                pair = (offset + i, offset + i + 1)
                first.append(pair if word[i] == '1' else pair[::-1])
        for i in range(int(kind != 'H'), len(word) - 1, 2):
            second.append((offset + i, offset + i + 1))
        if kind == 'C':
            second.append((offset, offset + len(word) - 1))
        offset += len(word)
    # Standardize each first comparison and transport the second matching.
    placement = list(range(offset))
    for a, b in first:
        if a > b:
            placement[a], placement[b] = placement[b], placement[a]
    return tuple(tuple(sorted(tuple(sorted((placement[a], placement[b]))) for a, b in layer))
                 for layer in (first, second))


def projected_shapes(layers):
    first, second = layers
    for pairs in combinations(first, 3):
        for deleted in product(*pairs):
            if any(a in deleted and b in deleted for a, b in second):
                continue
            order = {v: i for i, v in enumerate(v for v in range(16) if v not in deleted)}
            reduced = tuple(tuple((order[a], order[b]) for a, b in layer if a in order and b in order)
                            for layer in layers)
            if tuple(map(len, reduced)) != (3, 5):
                raise ValueError('The equality projection lost the wrong number of gates')
            shape = signature(13, *reduced)
            yield min(shape, reflection(shape))


def equality_cover():
    hosts = tuple(sorted(set(six_by_eight_shapes())))
    covers = defaultdict(int)
    for i, shape in enumerate(hosts):
        layers = matching_layers(shape)
        if tuple(map(len, layers)) != (6, 8) or signature(16, *layers) != shape:
            raise ValueError('The six-by-eight shape no longer round-trips')
        for projected in set(projected_shapes(layers)):
            covers[projected] |= 1 << i

    covered = 0
    additions = []
    states = []
    for shape in TEMPLATES:
        layers = matching_layers(shape)
        if tuple(map(len, layers)) != (3, 5) or signature(13, *layers) != shape:
            raise ValueError('A thirteen-wire template no longer round-trips')
        additions.append((covers[shape] & ~covered).bit_count())
        covered |= covers[shape]
        states.append(len(fastcore.outputs(13, layers)))
    best_three = max((a | b | c).bit_count() for a, b, c in combinations(covers.values(), 3))
    result = len(hosts), len(covers), covered.bit_count(), best_three, tuple(additions), tuple(states)
    if result != (141, 45, 141, 139, (114, 21, 4, 2), (1200, 1125, 1170, 1152)):
        raise ValueError('The eight-comparison equality cover changed')
    return result


if __name__ == '__main__':
    print(f'Minimum order-component cost on 13 through 18 real wires: {cover_barrier()}')
    hosts, projections, covered, best_three, additions, states = equality_cover()
    print(f'{hosts} six-by-eight starts have {projections} distinct thirteen-wire projections.')
    print(f'Four projections cover {covered} starts, adding {additions}. The best three cover {best_three}.')
    print(f'The selected projection sizes are {states}.')
