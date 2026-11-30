"""Verify a shared obstruction from two overlapping three-pair views."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from r0381_sparse_thirds import HERE, WIDTH, edge_bits, fastcore
from d17_fourth_compatibility import join, lift
from diamond_slice_replay import check_layers
from nine_wire_merge_atlas import merge_catalogue, three_pair_rows
from r0381_block_merger import compile_token
from r0381_obligation_cover import layers_key, map_image


PROOF = HERE / 'results' / 'r0381-three-pair-overlap.json'
THREE_PAIRS = ((0, 1), (2, 3), (4, 5))
OVERLAP = ((0, 1, 5, 4, 7, 8, 3, 6, 9), (1, 2, 6, 4, 7, 9, 3, 5, 8))


def check_overlap(binary, jobs):
    scope, catalogue, *_ = merge_catalogue(binary, 3, jobs)
    relaxed, equal_ends = three_pair_rows(scope)
    if len(relaxed) != 180 or catalogue != equal_ends:
        raise ValueError('The equal-end rule fails to characterize the replayed three-pair catalogue')

    allowed = (1 << len(edge_bits(10))) - 1
    counts = []
    for left, right in ((relaxed, relaxed), (catalogue, relaxed), (relaxed, catalogue), (catalogue, catalogue)):
        views = [lift(scope, rows, order, ambient=10) for rows, order in zip((left, right), OVERLAP, strict=True)]
        counts.append(len(join(views, allowed)[1]))
    if counts != [29, 8, 8, 0]:
        raise ValueError('The two-view three-pair obstruction changed')

    archive = json.loads(PROOF.read_bytes())
    layers = layers_key(archive['layers'])
    if len(layers) != 3:
        raise ValueError('The three-pair overlap proof needs three initial layers')
    check_layers(layers, set(range(WIDTH)))
    image = fastcore.outputs(WIDTH, layers)
    narrow = fastcore.outputs(9, [THREE_PAIRS])
    for entry in archive['cases']:
        fourth = tuple(map(tuple, entry['fourth']))
        check_layers([fourth], set(range(WIDTH)))
        placement = entry['placement']
        if len(placement) != 10 or len(set(placement)) != 10 or not set(placement) <= set(range(WIDTH)):
            raise ValueError('Invalid placement of the shared three-pair overlap')
        output = fastcore.apply_layer(WIDTH, image, fourth)
        for local, high in zip(OVERLAP, entry['fixed'], strict=True):
            order = tuple(placement[v] for v in local)
            real = sum(1 << v for v in order)
            if not 0 <= high < 1 << WIDTH or high & real:
                raise ValueError('Invalid fixed wires in the three-pair overlap proof')
            if any((word | high) not in output for word in map_image(narrow, order, False)):
                raise ValueError('A signed three-pair product is absent from the fourth image')

    print(f'Three-pair rows {len(relaxed)} to {len(catalogue)} by the equal-end rule.')
    print(f'Overlap counts {counts}. The same empty join excludes {len(archive["cases"])} fourths.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--narrow-replay-cache', type=Path, metavar='DIR')
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    with TemporaryDirectory(prefix='three-pair-overlap-') as directory:
        check_overlap(compile_token(Path(directory), replay_cache=args.narrow_replay_cache), args.jobs)


if __name__ == '__main__':
    main()
