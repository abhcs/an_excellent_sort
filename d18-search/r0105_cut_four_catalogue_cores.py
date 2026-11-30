#!/usr/bin/env python3
"""Replay smaller cut-four obstructions made from signed nine-wire catalogues."""

import argparse
from functools import reduce
import gzip
import json
from operator import and_, or_
from pathlib import Path
from tempfile import TemporaryDirectory

from r0381_sparse_thirds import CERTIFICATE, HERE, WIDTH, fastcore
from d17_fourth_compatibility import lift
from nine_wire_merge_atlas import merge_catalogue
from r0381_block_merger import compile_token, replay_catalogues
from r0381_obligation_cover import IDENTITY, layers_key, map_image, third_image
from signed_row_cover import matching_mask, pairwise_rows


RECORD = HERE / 'results' / 'r0105-cut-four-catalogue-cores.json'
THIRD = RECORD.with_name('r0105-shared-size-seven-third.json')
SECOND_RECORD = RECORD.with_name('r0105-second-cut-four-catalogue-cores.json')
SECOND_THIRD = RECORD.with_name('r0105-second-shared-size-seven-third.json')
NARROW = 9


def checked_cores(records, references):
    """Check the catalogue contradiction without any wide fifth-edge restrictions."""
    supports = []
    for index, record in enumerate(records):
        rows = []
        support = set()
        for ref, fixed, dual, order in record['views']:
            if (type(ref) is not int or ref not in references or type(fixed) is not int
                    or not 0 <= fixed < 1 << WIDTH or type(dual) is not bool
                    or len(order) != NARROW or len(set(order)) != NARROW
                    or any(type(w) is not int or not 0 <= w < WIDTH or fixed >> w & 1 for w in order)):
                raise ValueError('Invalid signed placement of a nine-wire catalogue')
            image, catalogue = references[ref]
            flip = (1 << NARROW) - 1 if dual else 0
            support.update(word | fixed for word in map_image((word ^ flip for word in image), tuple(order), False))
            rows.append(lift(*catalogue, order, ambient=WIDTH))
        if not rows:
            raise ValueError('A catalogue core has no signed placements')
        domains, sweeps = pairwise_rows(rows)
        if all(domains):
            raise ValueError('Pairwise pruning did not exclude a fifth matching')
        varying = reduce(and_, support) ^ reduce(or_, support)
        width = varying.bit_count()
        if width != record['width']:
            raise ValueError('The core has an unexpected number of varying wires')
        supports.append(frozenset(support))
        print(f'Core {index} has {len(support):,} states on {width} varying wires. '
              f'Pairwise pruning empties a catalogue in {sweeps} sweeps.')
    return supports


def checked_fourths(layers, records, supports):
    image = third_image(layers)
    covered = set()
    for raw_fourth, ref, dual, order in records:
        fourth = layers_key((raw_fourth,))[0]
        matching_mask(fourth)
        if (fourth in covered or type(ref) is not int or not 0 <= ref < len(supports)
                or type(dual) is not bool or tuple(sorted(order)) != IDENTITY):
            raise ValueError('Invalid placement of a cut-four catalogue core')
        if not map_image(supports[ref], tuple(order), dual) <= fastcore.apply_layer(WIDTH, image, fourth):
            raise ValueError('The catalogue core is absent from the cut-four image')
        covered.add(fourth)
    print(f'The checked catalogue cores exclude {len(covered)} fourth matchings.')
    return covered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--second-target', action='store_true',
                        help='check the second shared size-seven target')
    parser.add_argument('--narrow-replay-cache', type=Path)
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    record_path, third_path = (SECOND_RECORD, SECOND_THIRD) if args.second_target else (RECORD, THIRD)
    record = json.loads(record_path.read_bytes())
    layers = layers_key(json.loads(third_path.read_bytes()))
    proof = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    stored = proof['templates']
    wanted = sorted({ref for core in record['cores'] for ref, *_ in core['views']})
    ordinary = [ref for ref in wanted if 0 <= ref < len(stored)]
    with TemporaryDirectory(prefix='d18-cut-four-cores-') as tmp:
        token = compile_token(Path(tmp), replay_cache=args.narrow_replay_cache)
        templates, atlas = replay_catalogues(token, stored, 2, args.jobs, selection=ordinary)
        references = {ref: (fastcore.outputs(NARROW, template), catalogue)
                      for ref, template, catalogue in zip(ordinary, templates, atlas, strict=True)}
        for ref in wanted:
            if ref in references:
                continue
            pairs = ref - len(stored) + 3
            if pairs not in (3, 4):
                raise ValueError('Unknown sorted-pair catalogue')
            layer = tuple((i, i + 1) for i in range(0, 2 * pairs, 2))
            catalogue = merge_catalogue(token, pairs, args.jobs)[:2]
            references[ref] = fastcore.outputs(NARROW, (layer,)), catalogue
        checked_fourths(layers, record['fourths'], checked_cores(record['cores'], references))


if __name__ == '__main__':
    main()
