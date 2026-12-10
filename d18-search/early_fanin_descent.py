"""Check the cut-four fan-in consequence of all singleton restrictions."""

from argparse import ArgumentParser
from collections import Counter
from functools import cache
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from isolated_pair_descent import CONTROL_NETWORKS, HERE, isolated_pairs
from nine_wire_prefix_cover import COVER, WIDTH
from prefix_compression import restriction_state, variable_tables
from r0381_obligation_cover import fastcore
from sparse_third_projections import read_records, write_records


def support_trace(width, layers, deleted=None, sign=0):
    """Use physical wire positions and Boolean input-support bitsets."""
    cones = [1 << v for v in range(width)]
    sentinel = deleted
    if sentinel is not None:
        cones[sentinel] = 0
    for layer in layers:
        for a, b in layer:
            if sentinel == a or sentinel == b:
                destination = a if sign < 0 else b
                if destination != sentinel:
                    cones[a], cones[b] = cones[b], cones[a]
                    sentinel = destination
            else:
                cones[a] = cones[b] = cones[a] | cones[b]
    return tuple(cones)


def fanin_capacity(cones):
    """The maximum structural fan-in after two more unrestricted layers."""
    return max((a | b | c | d).bit_count()
               for a, b, c, d in combinations((mask for mask in cones if mask), 4))


def contracted_graph(first, second):
    pair_of = {v: i for i, pair in enumerate(first) for v in pair}
    contacts = [[] for _ in first]
    for edge in second:
        a, b = map(pair_of.__getitem__, edge)
        if a == b:
            raise ValueError('An edge is repeated in the first two layers')
        contacts[a].append((b, edge))
        contacts[b].append((a, edge))
    return pair_of, tuple(tuple(row) for row in contacts)


def deletion_matching(contacts):
    @cache
    def perfect(free):
        if not free:
            return True
        a = (free & -free).bit_length() - 1
        rest = free ^ (1 << a)
        return any(rest >> b & 1 and perfect(rest ^ (1 << b)) for b, _ in contacts[a])

    return tuple(perfect(((1 << len(contacts)) - 1) ^ (1 << i)) for i in range(len(contacts)))


def cycle_edges(contacts):
    """Read the physical second edges around a single contracted cycle."""
    if any(len(row) != 2 for row in contacts):
        return None
    order = []
    current, previous = 0, None
    while True:
        next_vertex, edge = next(pair for pair in contacts[current] if pair[1] != previous)
        order.append(edge)
        current, previous = next_vertex, edge
        if current == 0:
            return tuple(order) if len(order) == len(contacts) else None


def cyclic_layers(cycle):
    """Build a shared continuation for every deletion on the odd cycle."""
    size = len(cycle)
    blocks = tuple(cycle[2 * i % size] for i in range(size))
    third = tuple((blocks[i][1], blocks[(i + 1) % size][0]) for i in range(size))
    fourth = tuple((third[i][1], third[(i + 2) % size][0]) for i in range(size))
    return tuple(tuple(sorted(tuple(sorted(edge)) for edge in layer)) for layer in (third, fourth))


def essential_inputs(function, variables):
    return sum(bool((function & mask) >> (1 << i) ^ (function & ~mask))
               for i, mask in enumerate(variables))


def check_shared(prefix, tail):
    """Verify structural and semantic saturation with the same two layers."""
    layers = (*prefix, *tail)
    if any(len({v for edge in layer for v in edge}) != WIDTH for layer in tail):
        raise ValueError('The common continuation is not two perfect matchings')
    variables = variable_tables(WIDTH - 1)
    for a, b in prefix[0]:
        for deleted, sign in ((a, -1), (b, 1)):
            supports = support_trace(WIDTH, layers, deleted, sign)
            signs = tuple(sign if v == deleted else 0 for v in range(WIDTH))
            _, tracks, columns = restriction_state(layers, signs)
            if not any(mask.bit_count() == 16 and essential_inputs(columns[track], variables) == 16
                       for mask, track in zip(supports, tracks, strict=True)):
                raise ValueError('A singleton restriction lacks a shared sixteen-input cone')


def audit():
    source = COVER.read_bytes()
    digest = sha256(source).hexdigest()
    cases = tuple(map(json.loads, source.splitlines()))
    declared = read_records(COVER.with_suffix('.summary.json'))
    if len(cases) != 411 or digest != declared['sha256']:
        raise ValueError('The complete D(18) cover changed')
    rows = []
    tally = Counter()
    for record in cases:
        prefix = tuple(tuple(map(tuple, layer)) for layer in record['layers'])
        first, second = prefix
        if (len(first) != WIDTH // 2 or any(not 0 <= a < b < WIDTH for layer in prefix for a, b in layer)
                or any(len({v for edge in layer for v in edge}) != 2 * len(layer) for layer in prefix)):
            raise ValueError('The two-layer prefix is not in the cover normal form')
        pair_of, contacts = contracted_graph(first, second)
        possible = deletion_matching(contacts)
        cycle = cycle_edges(contacts)
        if all(possible) != (cycle is not None):
            raise ValueError('The deletion test disagrees with the cycle characterization')
        limits = [None] * WIDTH
        for a, b in first:
            for deleted, sign in ((a, -1), (b, 1)):
                cones = support_trace(WIDTH, prefix, deleted, sign)
                limit = fanin_capacity(cones)
                if (limit == 16) != possible[pair_of[deleted]]:
                    raise ValueError('The exact support union disagrees with the contracted matching')
                limits[deleted] = limit
        row = dict(case=record['case_id'], second=len(second), limits=limits)
        if cycle is not None:
            tail = cyclic_layers(cycle)
            check_shared(prefix, tail)
            row['common_layers'] = tail
        rows.append(row)
        tally[min(limits)] += 1
    return dict(cover_sha256=digest, by_limit=tally, cases=rows)


def check_controls():
    variables = variable_tables(WIDTH - 1)
    for name in CONTROL_NETWORKS:
        path = HERE.parent / name
        layers = read_records(path)['layers']
        if fastcore.outputs(17, layers) != {(1 << 17) - (1 << i) for i in range(18)}:
            raise ValueError('A seventeen-wire control does not sort')
        columns = variables.copy()
        for layer in layers[:4]:
            for a, b in layer:
                columns[a], columns[b] = columns[a] & columns[b], columns[a] | columns[b]
        histogram = Counter(essential_inputs(function, variables) for function in columns)
        if not histogram[16]:
            raise ValueError('The conjecture fails on a known depth-ten sorter')
        print(f'{path.name} has {histogram[16]} sixteen-variable columns at cut four.')

    path = HERE / 'results' / 'nine-profile-sharpness-recovery.json'
    example = read_records(path)['records'][0]['result']['network']
    first, second, *tail = tuple(tuple(map(tuple, layer)) for layer in example)
    pair = (7, 8)
    layers = ((*first, pair), tuple(edge for edge in second if edge != pair), *tail)
    bound = max(mask.bit_count() for mask in support_trace(9, layers[:3]))
    if (len(layers) != 7 or len(layers[0]) != 4 or pair not in isolated_pairs(layers[:2]) or bound != 6
            or fastcore.outputs(9, layers) != {(1 << 9) - (1 << i) for i in range(10)}):
        raise ValueError('The nine-wire control is not an isolated-pair sorter with fan-in six')
    print('The seven-layer nine-wire sorter isolates a pair and has cut-three fan-in six.')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    data = audit()
    print('Best singleton restriction across the 411 starts', dict(sorted(data['by_limit'].items())))
    print('Starts with a common four-layer continuation', sum('common_layers' in row for row in data['cases']))
    check_controls()
    if args.output:
        write_records(args.output, data)


if __name__ == '__main__':
    main()
