"""Count the first pairs that can be omitted by common cut-four cones."""

from argparse import ArgumentParser
from collections import Counter
from functools import cache
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from early_fanin_descent import contracted_graph, deletion_matching, support_trace
from nine_wire_prefix_cover import COVER, WIDTH
from sparse_third_projections import read_records, write_records


def fanin_patterns(first, second):
    pair_of, contacts = contracted_graph(first, second)
    supports = tuple((1 << pair_of[a]) | (1 << pair_of[b]) for a, b in second)
    full = (1 << len(first)) - 1
    types = tuple(combinations(range(len(second)), 2))
    type_index = {blocks: i for i, blocks in enumerate(types)}
    patterns = [[] for _ in first]
    for i, j, k, m in combinations(range(len(second)), 4):
        used = supports[i] | supports[j] | supports[k] | supports[m]
        if used.bit_count() != 8:
            continue
        omitted = (full ^ used).bit_length() - 1
        for left, right in (((i, j), (k, m)), ((i, k), (j, m)), ((i, m), (j, k))):
            patterns[omitted].append((type_index[left], type_index[right]))
    if tuple(map(bool, patterns)) != deletion_matching(contacts):
        raise ValueError('The cone patterns disagree with the singleton deletion matching test')
    return types, tuple(map(tuple, patterns))


def best_packing(block_count, types, patterns):
    """Return a maximum set of labels and one pair of third-edge types per label."""
    labels = tuple(sorted((i for i, options in enumerate(patterns) if options),
                          key=lambda i: (len(patterns[i]), i)))

    @cache
    def pack(remaining, degrees):
        if not remaining:
            return ()
        ports = [0] * block_count
        for (a, b), degree in zip(types, degrees, strict=True):
            copies = (degree + 1) // 2
            ports[a] += copies
            ports[b] += copies
        omitted, *rest = remaining
        for left, right in patterns[omitted]:
            new_ports = [block for edge_type in (left, right) if degrees[edge_type] % 2 == 0
                         for block in types[edge_type]]
            if any(ports[block] == 2 for block in new_ports):
                continue
            updated = list(degrees)
            updated[left] += 1
            updated[right] += 1
            tail = pack(tuple(rest), tuple(updated))
            if tail is not None:
                return ((omitted, left, right), *tail)
        return None

    for count in range(len(labels), 0, -1):
        for subset in combinations(labels, count):
            witness = pack(subset, (0,) * len(types))
            if witness is not None:
                return witness
    return ()


def realize(second, types, packing):
    degrees = Counter(edge_type for _, left, right in packing for edge_type in (left, right))
    available = [list(edge) for edge in second]
    outputs = {}
    third = []
    for edge_type, degree in sorted(degrees.items()):
        a, b = types[edge_type]
        wires = outputs[edge_type] = []
        for _ in range((degree + 1) // 2):
            edge = available[a].pop(), available[b].pop()
            third.append(tuple(sorted(edge)))
            wires.extend(edge)
    fourth = [tuple(sorted((outputs[left].pop(), outputs[right].pop()))) for _, left, right in packing]
    return tuple(sorted(third)), tuple(sorted(fourth))


def check_witness(prefix, tail, omitted):
    layers = (*prefix, *tail)
    if any(len({v for edge in layer for v in edge}) != 2 * len(layer) for layer in tail):
        raise ValueError('The packing does not realize two matchings')
    pair_masks = {(1 << a) | (1 << b): i for i, (a, b) in enumerate(prefix[0])}
    full = (1 << WIDTH) - 1
    supports = support_trace(WIDTH, layers)
    wide = {pair_masks[full ^ mask] for mask in supports if mask.bit_count() == 16}
    if max(mask.bit_count() for mask in supports) > 16 or wide != set(omitted):
        raise ValueError('The constructed matchings have a different omission set')
    cut_one_cones = support_trace(WIDTH, layers[1:])
    for i, (a, b) in enumerate(prefix[0]):
        for deleted, sign in ((a, -1), (b, 1)):
            projected = support_trace(WIDTH, layers, deleted, sign)
            capacity = max(mask.bit_count() for mask in projected)
            if (capacity == 16) != (i in wide):
                raise ValueError('A signed singleton restriction disagrees with the wide cones')
            for original, cut_one, restricted in zip(supports, cut_one_cones, projected, strict=True):
                expected_large = original.bit_count() == 16 and not cut_one & (1 << deleted)
                if (restricted.bit_count() >= 15) != expected_large:
                    raise ValueError('A signed fifteen-input cone disagrees with its cut-one ports')


def audit():
    source = COVER.read_bytes()
    digest = sha256(source).hexdigest()
    cases = tuple(map(json.loads, source.splitlines()))
    if len(cases) != 411 or digest != read_records(COVER.with_suffix('.summary.json'))['sha256']:
        raise ValueError('The complete D(18) cover changed')
    tally = Counter()
    rows = []
    for record in cases:
        prefix = tuple(tuple(map(tuple, layer)) for layer in record['layers'])
        types, patterns = fanin_patterns(*prefix)
        possible = [i for i, options in enumerate(patterns) if options]
        packing = best_packing(len(prefix[1]), types, patterns)
        omitted = sorted(i for i, _, _ in packing)
        tail = realize(prefix[1], types, packing)
        check_witness(prefix, tail, omitted)
        tally[len(possible), len(omitted)] += 1
        rows.append(dict(case=record['case_id'], possible=possible, omitted=omitted, layers=tail))
    return dict(cover_sha256=digest, by_capacity=[(*key, n) for key, n in sorted(tally.items())], cases=rows)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    data = audit()
    print('Individually possible, jointly possible, starts')
    for row in data['by_capacity']:
        print(*row)
    print('Starts with joint capacity below four', sum(n for _, joint, n in data['by_capacity'] if joint < 4))
    if args.output:
        write_records(args.output, data)


if __name__ == '__main__':
    main()
