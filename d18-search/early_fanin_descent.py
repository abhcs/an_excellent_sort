"""Check the cut-four fan-in consequence of all singleton restrictions."""

from argparse import ArgumentParser
from collections import Counter
from functools import cache
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from diamond_classes import mapped_image
from isolated_pair_descent import CONTROL_NETWORKS, HERE, isolated_pairs, project
from nine_wire_prefix_cover import COVER, WIDTH
from prefix_compression import restriction_state, structural_trace, variable_tables
from r0381_obligation_cover import fastcore
from sparse_third_projections import read_records, write_records
from two_layer_cover import network, reflection, signature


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


def fanin_bounds(cones):
    """Maximum fan-in and union of all possible supports of size at least fifteen."""
    maximum = 0
    large_support = 0
    for a, b, c, d in combinations((mask for mask in cones if mask), 4):
        support = a | b | c | d
        size = support.bit_count()
        maximum = max(maximum, size)
        if size >= 15:
            large_support |= support
    return maximum, large_support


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


def closed_cycles(contacts):
    """Read the physical second edges around each contracted cycle."""
    if any(len(row) != 2 for row in contacts):
        return ()
    remaining = set(range(len(contacts)))
    cycles = []
    while remaining:
        start = current = min(remaining)
        previous = None
        order = []
        while current in remaining:
            remaining.remove(current)
            next_vertex, edge = next(pair for pair in contacts[current] if pair[1] != previous)
            order.append(edge)
            current, previous = next_vertex, edge
        if current != start:
            raise ValueError('A contracted cycle reached a different component')
        cycles.append(tuple(order))
    return tuple(cycles)


def cycle_edges(contacts):
    """Read the physical second edges around a single contracted cycle."""
    cycles = closed_cycles(contacts)
    return cycles[0] if len(cycles) == 1 else None


def cyclic_layers(cycle):
    """Build a shared continuation for every deletion on the odd cycle."""
    size = len(cycle)
    blocks = tuple(cycle[2 * i % size] for i in range(size))
    third = tuple((blocks[i][1], blocks[(i + 1) % size][0]) for i in range(size))
    fourth = tuple((third[i][1], third[(i + 2) % size][0]) for i in range(size))
    return tuple(tuple(sorted(tuple(sorted(edge)) for edge in layer)) for layer in (third, fourth))


def joint_union_layers(cycles):
    """Build common support trees for a power of two plus one first pairs."""
    odd = [cycle for cycle in cycles if len(cycle) % 2]
    if len(odd) != 1:
        return None
    cycle, = odd
    even = tuple(part for part in cycles if len(part) % 2 == 0)
    available = {edge: list(edge) for part in cycles for edge in part}
    block_count = (len(available) - 1) // 2
    if block_count < 1 or block_count & (block_count - 1):
        raise ValueError('The contracted graph does not have a power of two plus one vertices')
    layers = [[] for _ in range(block_count.bit_length() - 1)]
    for offset in range(4):
        blocks = tuple(cycle[(offset + i) % len(cycle)] for i in range(1, len(cycle), 2))
        blocks += tuple(edge for part in even for edge in part[offset % 2::2])
        ports = tuple(available[edge].pop() for edge in blocks)
        for layer in layers:
            layer.extend(tuple(sorted(edge)) for edge in zip(ports[::2], ports[1::2], strict=True))
            ports = ports[::2]
    return tuple(tuple(sorted(layer)) for layer in layers)


def check_joint_union(prefix, tail):
    """Verify the common support trees on every normalized deletion."""
    width = 2 * len(prefix[0])
    for layer in tail:
        if len({wire for edge in layer for wire in edge}) != 2 * len(layer):
            raise ValueError('The support union construction did not realize matchings')
    for a, b in prefix[0]:
        for deleted, sign in ((a, -1), (b, 1)):
            supports = support_trace(width, (*prefix, *tail), deleted, sign)
            if large_support_union(supports, width - 3).bit_count() < width - 2:
                raise ValueError('The common layers leave a deficient signed deletion')


def large_support_union(supports, minimum):
    union = 0
    for support in supports:
        if support.bit_count() >= minimum:
            union |= support
    return union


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


SIX_WIRE_CORE = frozenset((0, 16, 32, 34, 40, 42, 48, 50, 52, 54, 56, 58, 59, 60, 62, 63))
SIX_WIRE_EMBEDDINGS = {
    '121212': (3, 0, 1, 5, 4, 2),
    '121221': (1, 3, 0, 4, 2, 5),
    '122112': (2, 1, 0, 4, 5, 3),
}


def check_six_wire_core():
    if {(1 << 6) - (1 << i) for i in range(7)} - SIX_WIRE_CORE:
        raise ValueError('The shared six-wire image lacks the sorted chain')
    if mapped_image(SIX_WIRE_CORE, (5, 1, 4, 3, 2, 0), True) != SIX_WIRE_CORE:
        raise ValueError('The shared six-wire image is not invariant under the recorded duality')
    for word, order in SIX_WIRE_EMBEDDINGS.items():
        image = fastcore.outputs(6, network((('S', word),)))
        if not mapped_image(SIX_WIRE_CORE, order, False) <= image:
            raise ValueError(f'The shared six-wire image does not embed in {word}')


def six_wire_path_projections(prefix):
    for deleted in range(WIDTH):
        first, second = project(prefix, deleted)
        if len(second) != 7:
            continue
        sentence = signature(WIDTH - 1, first, second)
        for i, (kind, word) in enumerate(sentence):
            if kind != 'S' or len(word) != 6:
                continue
            path = (kind, word)
            if min(path, reflection((path,))[0])[1] not in SIX_WIRE_EMBEDDINGS:
                raise ValueError('An isolated six-wire path lacks a checked embedding')
            rest = sentence[:i] + sentence[i + 1:]
            left, right = network(rest)
            if len(left) != 5 or len(right) != 5:
                raise ValueError('The eleven-wire remainder has a different preparation profile')
            yield deleted, word, min(rest, reflection(rest))


def audit():
    source = COVER.read_bytes()
    digest = sha256(source).hexdigest()
    cases = tuple(map(json.loads, source.splitlines()))
    declared = read_records(COVER.with_suffix('.summary.json'))
    if len(cases) != 411 or digest != declared['sha256']:
        raise ValueError('The complete D(18) cover changed')
    rows = []
    tally = Counter()
    large_support_tally = Counter()
    omitted_pair_tally = Counter()
    joint_union = Counter()
    for record in cases:
        prefix = tuple(tuple(map(tuple, layer)) for layer in record['layers'])
        first, second = prefix
        if (len(first) != WIDTH // 2 or any(not 0 <= a < b < WIDTH for layer in prefix for a, b in layer)
                or any(len({v for edge in layer for v in edge}) != 2 * len(layer) for layer in prefix)):
            raise ValueError('The two-layer prefix is not in the cover normal form')
        pair_of, contacts = contracted_graph(first, second)
        possible = deletion_matching(contacts)
        cycles = closed_cycles(contacts)
        if all(possible) != (len(cycles) == 1):
            raise ValueError('The deletion test disagrees with the cycle characterization')
        limits = [None] * WIDTH
        large_supports = [None] * WIDTH
        for a, b in first:
            for deleted, sign in ((a, -1), (b, 1)):
                cones = support_trace(WIDTH, prefix, deleted, sign)
                limit, large_support = fanin_bounds(cones)
                if (limit == 16) != possible[pair_of[deleted]]:
                    raise ValueError('The exact support union disagrees with the contracted matching')
                limits[deleted] = limit
                large_supports[deleted] = large_support
        row = dict(case=record['case_id'], second=len(second), limits=limits,
                   large_supports=large_supports)
        row['six_wire_paths'] = tuple(six_wire_path_projections(prefix))
        if len(cycles) == 1:
            tail = cyclic_layers(cycles[0])
            check_shared(prefix, tail)
            row['common_layers'] = tail
        union_tail = joint_union_layers(cycles)
        if (union_tail is not None) != (min(mask.bit_count() for mask in large_supports) >= 16):
            raise ValueError('The common construction disagrees with the per-deletion support bounds')
        if union_tail is not None:
            check_joint_union(prefix, union_tail)
            joint_union[tuple(sorted(map(len, cycles)))] += 1
        rows.append(row)
        tally[min(limits)] += 1
        large_support_tally[len(second), min(mask.bit_count() for mask in large_supports)] += 1
        second_ports = {wire for edge in second for wire in edge}
        pair_masks = tuple((1 << a) | (1 << b) for a, b in first)
        for deleted, support in enumerate(large_supports):
            missing_pair = any(not pair & (support | (1 << deleted)) for pair in pair_masks)
            if missing_pair != (support.bit_count() < 16):
                raise ValueError('The support-union bound disagrees with the surviving-pair test')
        if any(large_supports[wire].bit_count() < 16 for wire in second_ports):
            omitted_pair_tally[len(second) - 1] += 1
    return dict(cover_sha256=digest, by_limit=tally,
                by_large_support=[(*key, n) for key, n in sorted(large_support_tally.items())],
                by_restricted_second_size=omitted_pair_tally,
                joint_union=[(*key, count) for key, count in sorted(joint_union.items())], cases=rows)


def check_controls():
    from component_segment_barrier import dependencies
    from extreme_wire_lift import gate_times
    from netsat import verify_all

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
        gates = tuple(tuple(edge) for layer in layers for edge in layer)
        predecessors, successors = dependencies(gates, 17)
        _, latest = gate_times(predecessors, successors, 10)
        last_schedule = tuple(tuple(gate for gate, time in zip(gates, latest, strict=True) if time == t)
                              for t in range(1, 11))
        if not verify_all(17, last_schedule):
            raise ValueError('The latest schedule of the same comparator order does not sort')
        count = large_support_union(support_trace(17, last_schedule[:4]), 15).bit_count()
        if count != 16:
            raise ValueError('The minimum support union for this comparator order changed')
        print(f'{path.name} has a cut-four support union of {count} in its latest schedule.')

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


def check_budget_control():
    from component_depth_bound import LOWER
    from convex_prefix_rewrite import track_heights
    from merger_rank_capacity import normalized_placements
    from preparation_comparisons import minimum_comparisons

    name = 'dobbelaere18-78-11.json'
    layers = read_records(HERE / 'results' / name)['layers'][:4]
    first = layers[0]
    for t, layer in enumerate(layers):
        supports = support_trace(WIDTH, layers[:t])
        if any(supports[a] & supports[b] for a, b in layer):
            raise ValueError('The budget control has overlapping comparator inputs')
    if max(mask.bit_count() for mask in support_trace(WIDTH, layers, 0, -1)) != 14:
        raise ValueError('The budget control has a different cut-four fan-in')
    # Fix input 0 low. Its first-layer mate is an unpaired input
    # when choosing the additional sentinels.
    pairs = [(a - 1, b - 1) for a, b in first if a != 0]
    minima = {}
    checked = 0
    for real_signs in normalized_placements(pairs, WIDTH - 1, range(9, WIDTH)):
        signs = (-1, *real_signs)
        reals = real_signs.count(0)
        gates, _ = structural_trace(layers, signs)
        count = len(gates)
        height = max(track_heights(gates, WIDTH))
        if (count < minimum_comparisons(reals) or height + 6 < LOWER[reals]
                or (reals == 10 and count == 4 and height > 1)):
            raise ValueError(f'The budget control fails on {signs}')
        minima[reals] = min(minima.get(reals, count), count)
        checked += 1
    if checked != 498_589:
        raise ValueError('The signed budget control placement census changed')
    print(f'{name} with input 0 fixed low passes {checked:,} normalized signed tests.')
    print(f'Minimum effective counts by retained width {minima}')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--budget-control', action='store_true')
    args = parser.parse_args()
    data = audit()
    print('Best singleton restriction across the 411 starts', dict(sorted(data['by_limit'].items())))
    print('Second-layer size, minimum union of large supports, starts')
    for row in data['by_large_support']:
        print(*row)
    print('Starts omitting a first pair by projected second-layer size',
          dict(sorted(data['by_restricted_second_size'].items())))
    print('Starts with a common four-layer continuation', sum('common_layers' in row for row in data['cases']))
    print('Starts meeting the support-union premise on all 18 deletions with the same two matchings',
          sum(row[-1] for row in data['joint_union']))
    check_controls()
    check_six_wire_core()
    path_cases = [row['six_wire_paths'] for row in data['cases'] if row['six_wire_paths']]
    remainder_shapes = {shape for rows in path_cases for _, _, shape in rows}
    print(f'Six-wire path descent covers {len(path_cases)} starts with {len(remainder_shapes)} '
          'eleven-wire remainder shapes.')
    if args.budget_control:
        check_budget_control()
    if args.output:
        write_records(args.output, data)


if __name__ == '__main__':
    main()
