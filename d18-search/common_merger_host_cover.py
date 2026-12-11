"""Keep complete projected images in the common D(18) merger reduction."""

from argparse import ArgumentParser
from collections import defaultdict
from pathlib import Path
import json

from common_endpoint_merger import (
    ENDPOINTS, EXTRA, FULL, HIGH, LOW, MAJORITY_ROWS, ORDINARY, SYMMETRIC_ROWS, WIDTH,
    conflicts, full_words, mask, ordinary_words, releases,
)
from diamond_classes import mapped_image
from isolated_pair_descent import census
from late_pair_acceptance import accepted_ordinary
from preparation_image_cover import fastcore
from rank_activity import bit_positions
from two_layer_cover import network


SORTERS = Path(__file__).with_name('results') / 'common-endpoint-merger-sorters.json'


def align(data, required):
    """Use one checked relabelling of the complete ordinary image of each shape."""
    canonical = ordinary_words(HIGH, LOW, ENDPOINTS, EXTRA) | set(required)
    aligned = {}
    for shape_id, shape in enumerate(data['shapes']):
        ordinary = list(shape)
        ordinary.remove(('S', '12'))
        prefix = network(tuple(ordinary))
        high, low, endpoints, edges = conflicts(prefix)
        image = fastcore.outputs(ORDINARY, prefix)
        for dual, (p, n) in enumerate(((high, low), (low, high))):
            target = {word ^ FULL for word in image} if dual else image
            for h, l, flags, extras in releases(p, n, endpoints, edges):
                for extra in extras:
                    order = dict(zip((*ENDPOINTS, EXTRA), (*flags, extra), strict=True))
                    marked = mask(order)
                    used = mask(order.values())
                    for source, destination in ((HIGH, h), (LOW, l), (FULL ^ (HIGH | LOW), FULL ^ (h | l))):
                        order.update(zip(bit_positions(source & ~marked),
                                         bit_positions(destination & ~used), strict=True))
                    if any(mask(order[v] for v in bit_positions(word)) not in target for word in required):
                        continue
                    inverse = tuple(source for source, _ in sorted(order.items(), key=lambda x: x[1]))
                    host = frozenset(mapped_image(target, inverse, False))
                    if not canonical <= host:
                        raise ValueError('The complete host does not contain the common row set')
                    aligned[shape_id] = host, tuple(order[i] for i in range(ORDINARY)), bool(dual)
                    break
                if shape_id in aligned:
                    break
            if shape_id in aligned:
                break
    return aligned


def select(data, aligned):
    """Cover every reachable start using complete hosts with overlapping rows."""
    reaches = defaultdict(set)
    for case, projections in data['witnesses'].items():
        for _, _, shape in projections:
            if shape in aligned:
                reaches[shape].add(case)
    outstanding = set().union(*reaches.values())
    covered = len(outstanding)
    rows = []
    union = set()
    while outstanding:
        shape = max(reaches, key=lambda i: (len(reaches[i] & outstanding), -len(aligned[i][0] - union), -i))
        outstanding.difference_update(reaches[shape])
        words, order, dual = aligned[shape]
        rows.append(dict(shape=shape, cases=sorted(reaches[shape]), ordinary=sorted(words), order=order, dual=dual))
        union.update(words)
    return covered, rows, union


def replay_sorters():
    """Verify the two positive controls for the common subimages."""
    examples = json.loads(SORTERS.read_text())
    target = ordinary_words(HIGH, LOW, ENDPOINTS, EXTRA)
    accepted = {}
    for name, extra in (('945', SYMMETRIC_ROWS), ('1122', MAJORITY_ROWS)):
        raw = examples[name]
        layers = tuple(tuple(map(tuple, layer)) for layer in raw)
        if len(layers) != 8 or any(
                not 0 <= a < b < WIDTH for layer in layers for a, b in layer
        ) or any(len({v for e in layer for v in e}) != 2 * len(layer) for layer in layers):
            raise ValueError('The recorded control is not eight standard matchings')
        output = full_words(target | set(extra))
        for layer in layers:
            output = fastcore.apply_layer(WIDTH, output, layer)
        if output != frozenset((1 << WIDTH) - (1 << i) for i in range(WIDTH + 1)):
            raise ValueError('A recorded merger does not sort all the common rows')
        accepted[name] = accepted_ordinary(layers)
    return accepted


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--export', type=Path, help='write the two replayed complete host covers')
    args = parser.parse_args()
    data = census()
    controls = replay_sorters()
    result = {}
    for name, required in (('945', SYMMETRIC_ROWS), ('1122', MAJORITY_ROWS)):
        aligned = align(data, required)
        covered, rows, union = select(data, aligned)
        common = set.intersection(*(set(row['ordinary']) for row in rows))
        fits = {key: sum(all(image >> word & 1 for word in host) for host, _, _ in aligned.values())
                for key, image in controls.items()}
        print(f'{name}-row core covers {covered} starts via {len(rows)} selected complete hosts')
        print(f'{len(common) * 3} shared rows, {len(union) * 3} union rows, controls sorting complete hosts {fits}')
        result[name] = dict(starts=covered, rows=rows)
    if args.export:
        args.export.write_text(json.dumps(result, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    main()
