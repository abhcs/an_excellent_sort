#!/usr/bin/env python3
"""Check an obstruction shared by six fourth matchings of n18-r0002."""

import argparse
from functools import reduce
import gzip
from hashlib import sha256
import json
from operator import or_
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from r0381_block_merger import replay_catalogues
from r0381_sparse_thirds import CERTIFICATE, COVER, HAND, WIDTH, fastcore, image_lookup, signed_prefix_view
from n0116_signed_family import WIDE_BITS, WIDE_GEOMETRY, check_embedding, mate_domain, signed_product
from nine_wire_merge_atlas import merge_catalogue
from signed_row_cover import matching_mask, pairwise_rows
from d17_fourth_compatibility import edges_in, lift
from two_layer_cover import type_step


RECORD = Path(__file__).resolve().parent / 'results' / 'r0002-mate-cover.json'
SIXTH_REFS = (23, 14)
ALL_WIRES = (1 << WIDTH) - 1


def read_record():
    return json.loads(RECORD.read_text())


def read_sixths(token, proof, jobs):
    return replay_catalogues(token, [proof['sixth_templates'][ref] for ref in SIXTH_REFS], 3, jobs)


def merge_template(pairs):
    return (tuple((i, i + 1) for i in range(0, 2 * pairs, 2)),)


def read_fifths(token, proof, record, jobs):
    stored = proof['templates']
    refs = sorted({ref for row in record['fourths'] for _, ref, _ in row['fifth_views']})
    ordinary = [ref for ref in refs if ref < len(stored)]
    templates, atlas = replay_catalogues(token, [stored[ref] for ref in ordinary], 2, jobs)
    fifth = dict(zip(ordinary, zip(templates, atlas, strict=True), strict=True))
    for ref in refs:
        if ref in fifth:
            continue
        pairs = ref - len(stored) + 3
        if pairs not in (3, 4):
            raise ValueError('Unknown sorted-pair catalogue')
        fifth[ref] = merge_template(pairs), merge_catalogue(token, pairs, jobs)[:2]
    return fifth


def verify(prefix, record, fifth, sixth_templates, sixth_atlas):
    third = tuple(map(tuple, record['third']))
    matching_mask(third)
    image = fastcore.outputs(WIDTH, [*prefix, third])
    locate = image_lookup(sixth_templates)
    excluded = set()
    sweep_counts = []
    for row in record['fourths']:
        fourth = tuple(map(tuple, row['layer']))
        matching_mask(fourth)
        wide = fastcore.apply_layer(WIDTH, image, fourth)
        lifted = []
        for source, ref, dest in row['fifth_views']:
            cut, real, positive, pairs = record['products'][source]
            fiber, signs = signed_product(image if cut == 3 else wide, real, positive, pairs)
            if cut == 3:
                fiber = fastcore.apply_layer(WIDTH, fiber, fourth)
                signs = type_step(signs, fourth)
            elif cut != 4:
                raise ValueError('A fifth view must start at cut three or four')
            template, (scope, rows) = fifth[ref]
            check_embedding(fiber, signs, template, dest)
            lifted.append(lift(scope, rows, dest, ambient=WIDTH))

        scope = reduce(or_, (view_scope for view_scope, _ in lifted))
        rows, sweeps = pairwise_rows(lifted)
        if any(len(domain) != 1 for domain in rows) or scope.bit_count() != 89:
            raise ValueError('The pairwise fifth exclusions must leave one row per view')
        sweep_counts.append(sweeps)
        mask = reduce(or_, (domain[0][0] for domain in rows))
        core = tuple(WIDE_GEOMETRY[i][0] for i in edges_in(mask))
        matching_mask(core)
        if len(core) != 7:
            raise ValueError('The fifth catalogue must force seven comparisons')
        used = sum(1 << v for edge in core for v in edge)
        idle = ALL_WIRES ^ used
        idle_edges = sum(1 << i for i, (_, ends) in enumerate(WIDE_GEOMETRY) if ends & idle == ends)
        if scope & idle_edges:
            raise ValueError('A catalogue constrains a comparison between idle wires')

        routed = []
        for expected, source in enumerate(row['mate_views']):
            cut, real, positive, raw_pairs = record['products'][source]
            if cut != 3:
                raise ValueError('The shared mate views must start at cut three')
            pairs = tuple(map(tuple, raw_pairs))
            fiber, signs = signed_product(image, real, positive, pairs)
            layers = pairs, fourth, core
            ref, dest = signed_prefix_view(layers, signs, locate)
            if ref != expected or sum(bool(idle >> v & 1) for v in dest) > 1:
                raise ValueError('A mate catalogue or its idle real wires changed')
            for layer in layers[1:]:
                fiber = fastcore.apply_layer(WIDTH, fiber, layer)
                signs = type_step(signs, layer)
            check_embedding(fiber, signs, sixth_templates[ref], dest)
            routed.append(dest)

        requiring, banning = routed
        options = mate_domain(sixth_atlas[0][1], requiring)
        if len(options) != 1:
            raise ValueError('The requiring view must force a unique mate for wire 2')
        mate = next(iter(options))
        if mate not in (10, 14) or idle & ((1 << 2) | (1 << mate)):
            raise ValueError('A comparison on idle wires could move a distinguished wire')
        scope, rows = lift(*sixth_atlas[1], banning, ambient=WIDTH)
        edge = WIDE_BITS[2, mate]
        if not scope & edge or any(mask & edge for mask, _ in rows):
            raise ValueError('The second view must forbid the required comparison')
        excluded.add(fourth)
    if len(excluded) != 6:
        raise ValueError('The fourth-matching family changed')
    print(f'Pairwise fifth-row pruning sweeps: {sweep_counts}.', flush=True)
    print('Six fourth matchings. The same two mate catalogues exclude all 60 fifth extensions.',
          flush=True)
    return excluded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=3)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    record = read_record()
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    source = COVER.read_bytes()
    if sha256(source).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    prefix = next(row['layers'] for row in map(json.loads, source.splitlines())
                  if row['case_id'] == record['case'])
    with TemporaryDirectory(prefix='d18-mate-cover-') as temporary:
        token = Path(temporary) / 'tokcore2'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(token)], check=True)
        fifth = read_fifths(token, proof, record, args.jobs)
        verify(prefix, record, fifth, *read_sixths(token, proof, args.jobs))


if __name__ == '__main__':
    main()
