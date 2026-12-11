"""Verify the ten-wire, nine-comparison preparations before a five-layer suffix."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import cache
import gzip
import json
from math import perm
from pathlib import Path
from tempfile import TemporaryDirectory

from component_clauses import fourth_clauses
from diamond_block_replay import apply, compile_token, matching_number, run_prefix
from diamond_classes import mapped_image
from four_layer_preparation import minimum_four_layer_comparisons
from prefix_compression import restriction_state, restrictions, structural_trace
from preparation_image_cover import fastcore, image_signature, preparation_images


WIDTH = 10
COMPARISONS = 9
NINE_ARCHIVE = Path(__file__).with_name('results') / 'nine-wire-five-layer-equality.json.gz'
SHARP_PREPARATION = tuple((edge,) for edge in
                          ((2, 3), (4, 5), (6, 7), (8, 9), (6, 8), (4, 8), (3, 8), (7, 9), (3, 7)))
SHARP_TAIL = (
    ((0, 1), (2, 6), (3, 4), (5, 9), (7, 8)),
    ((0, 4), (1, 7), (2, 3), (5, 6), (8, 9)),
    ((0, 3), (1, 5), (4, 6), (7, 8)),
    ((0, 2), (1, 3), (4, 5), (6, 7), (8, 9)),
    ((1, 2), (3, 4), (5, 6), (7, 8)),
)


def compact_image(gates, signs):
    """Form a restricted image in arbitrary compact real-track order."""
    order = {v: i for i, v in enumerate(v for v, sign in enumerate(signs) if not sign)}
    return fastcore.outputs(len(order), tuple(((order[a], order[b]),) for a, b in gates))


@cache
def equivalence_budget(width):
    # Each orientation visits only partial injections in the DFS's fixed wire order.
    return sum(perm(width, depth) for depth in range(width))


class ImageBank:
    def __init__(self, width, images=()):
        self.width = width
        self.buckets = defaultdict(list)
        for image in images:
            self.buckets[image_signature(width, image)].append(image)

    def contains(self, image):
        for previous in self.buckets.get(image_signature(self.width, image), ()):
            transport = fastcore.equivalent(previous, image, self.width, budget=equivalence_budget(self.width))
            if transport is not None:
                if mapped_image(previous, *transport) != image:
                    raise ValueError('The signed equivalence does not transport the image')
                return True
        return False


def verify_ten_equality(token):
    archive = json.loads(gzip.decompress(NINE_ARCHIVE.read_bytes()))
    nine_failures = ImageBank(9, (fastcore.outputs(9, row['preparation'])
                                  for row in archive['proofs'] if not row['completable']))
    accepted = []
    tally = Counter()
    for image, comparisons in preparation_images(WIDTH, COMPARISONS, singleton_limit=2):
        prefix = tuple((edge,) for edge in comparisons)
        if fastcore.outputs(WIDTH, prefix) != image:
            raise ValueError('The recorded preparation does not produce the cover image')
        for signs in restrictions(WIDTH, 9):
            structural, _ = structural_trace(prefix, signs)
            if len(structural) > 7:
                continue
            gates, _, _ = restriction_state(prefix, signs)
            if len(gates) < 7:
                tally['nine-wire count'] += 1
                break
            if nine_failures.contains(compact_image(gates, signs)):
                tally['nine-wire equality refutation'] += 1
                break
        else:
            need = minimum_four_layer_comparisons(WIDTH) - COMPARISONS
            if matching_number(frozenset(fastcore.nonredundant(WIDTH, image))) < need:
                tally['four-layer preparation count'] += 1
                continue
            result = run_prefix(token, prefix, channels=WIDTH, depth=len(prefix) + 5,
                                block_mode=5, idle=True, projected=True,
                                component_clauses=fourth_clauses(WIDTH, prefix[:-1], prefix[-1]))
            if len(result) < 7 or result[6] not in ('FOUND', 'none'):
                raise ValueError('The ten-wire suffix replay was incomplete')
            if result[6] == 'FOUND':
                accepted.append(image)
                tally['completable'] += 1
            else:
                tally['direct refutation'] += 1
    sharp = (*SHARP_PREPARATION, *SHARP_TAIL)
    expected = {(1 << WIDTH) - (1 << i) for i in range(WIDTH + 1)}
    if {apply(sharp, row) for row in range(1 << WIDTH)} != expected:
        raise ValueError('The sharpness witness does not sort')
    result = ImageBank(WIDTH, accepted)
    if not result.contains(fastcore.outputs(WIDTH, SHARP_PREPARATION)):
        raise ValueError('The exact cover lost the sharpness witness')
    return result, tally


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--replay-cache', type=Path, help='reuse completed narrow suffix replays')
    args = parser.parse_args()
    with TemporaryDirectory(prefix='ten-wire-equality-') as directory:
        token = compile_token(Path(directory), replay_cache=args.replay_cache)
        _, tally = verify_ten_equality(token)
    print(tally.total(), 'ten-wire preparations', dict(tally))
    print('Verified C_5(10) = 9 on the explicit sorter')


if __name__ == '__main__':
    main()
