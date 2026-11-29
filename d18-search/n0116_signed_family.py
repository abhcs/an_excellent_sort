#!/usr/bin/env python3
"""Verify a sixth-layer obstruction shared by four fourth matchings."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from r0381_block_merger import replay_catalogues
from r0381_sparse_thirds import CERTIFICATE, COVER, HAND, WIDTH, edge_bits, fastcore, mapped_image
from r0381_third_cover import cube
from d17_fourth_compatibility import edge_geometry, extensions, join, lift
from two_layer_cover import type_step


CASE = 'n18-r0116'
THIRD = ((0, 1), (2, 4), (6, 7), (8, 16), (10, 14), (12, 13))
FOURTH = ((0, 6), (1, 12), (2, 3), (4, 5), (7, 8), (9, 10), (11, 14), (13, 15), (16, 17))
RESIDUAL_FOURTHS = (FOURTH, FOURTH[1:])
FOURTH_CORE = tuple(edge for edge in FOURTH if edge not in ((0, 6), (4, 5)))

# The real wires, positive wires and pair orders at cut three, followed by
# the atlas reference and its embedding after the fourth matching.
FIFTH_VIEWS = (
    ((1, 2, 3, 7, 9, 14, 15, 16, 17), (4, 5, 11), ((7, 16), (15, 17)),
     30, (8, 16, 2, 3, 12, 15, 17, 10, 11)),
    ((1, 2, 3, 7, 8, 10, 11, 13, 15), (4, 5, 14, 16, 17), ((7, 11),),
     4, (2, 3, 7, 12, 10, 11, 13, 8, 15)),
    ((1, 2, 3, 7, 8, 9, 10, 14, 15), (4, 5, 11, 16, 17), ((10, 14),),
     4, (2, 3, 9, 12, 15, 11, 7, 10, 8)),
    ((1, 2, 3, 7, 8, 9, 13, 14, 15), (4, 5, 11, 16, 17), ((13, 14),),
     4, (2, 3, 13, 12, 10, 11, 7, 15, 8)),
    ((1, 2, 3, 8, 9, 10, 14, 15, 16), (4, 5, 11, 17), ((8, 16), (10, 14)),
     4, (8, 16, 9, 12, 15, 11, 2, 10, 3)),
    ((1, 2, 3, 8, 9, 13, 14, 15, 16), (4, 5, 11, 17), ((8, 16), (13, 14)),
     4, (8, 16, 13, 12, 10, 11, 2, 15, 3)),
    ((1, 3, 4, 7, 8, 10, 11, 13, 15), (5, 14, 16, 17), ((1, 4), (7, 11)),
     4, (12, 4, 7, 3, 10, 11, 13, 8, 15)),
    ((1, 2, 3, 8, 10, 11, 13, 15, 16), (4, 5, 14, 17), ((8, 16), (10, 11)),
     13, (8, 10, 16, 2, 13, 11, 12, 15, 3)),
    ((1, 3, 4, 8, 9, 10, 13, 15, 16), (5, 11, 14, 17), ((1, 4), (8, 16)),
     13, (12, 8, 4, 9, 13, 16, 3, 15, 10)),
    ((1, 3, 4, 7, 8, 9, 10, 15, 17), (5, 11, 14, 16), ((1, 4), (15, 17)),
     13, (12, 15, 4, 7, 9, 16, 3, 10, 8)),
)
FORCED = ((2, 16), (3, 15), (4, 13), (7, 9), (8, 12), (10, 11))
JOIN_COUNTS = (588, 430, 196, 165, 122, 73, 59, 44, 4, 1)
FIFTH_REFS = tuple(sorted({row[3] for row in FIFTH_VIEWS}))

# Each row also gives the embedding without and with the optional route.
SIXTH_VIEWS = (
    ((1, 2, 3, 7, 8, 9, 10, 13, 15), (4, 5, 11, 14, 16, 17), (), 10,
     (7, 8, 9, 10, 2, 3, 4, 15, 12), (7, 8, 9, 10, 2, 3, 4, 15, 12), {4}),
    ((1, 2, 3, 7, 8, 9, 10, 12, 15), (4, 5, 11, 13, 14, 16, 17), ((7, 8), (12, 15)), 78,
     (4, 12, 1, 3, 10, 9, 8, 7, 2), (4, 12, 6, 3, 10, 9, 8, 7, 2), {9, 10}),
)
SIXTH_REFS = tuple(row[3] for row in SIXTH_VIEWS)
VISIBLE = ((3, 15), (4, 13), (7, 9), (8, 12))
ROUTE = (1, 6)
WIDE_BITS = edge_bits(WIDTH)
WIDE_GEOMETRY = edge_geometry(WIDTH)
NARROW_BITS = edge_bits(9)


def signed_product(image, real, positive, pairs):
    fiber = {word for word in cube(real, sum(1 << v for v in positive))
             if all((word >> a & 1) <= (word >> b & 1) for a, b in pairs)}
    if not fiber <= image:
        raise ValueError('A signed cut-three product is absent')
    signs = tuple(0 if v in real else 1 if v in positive else -1 for v in range(WIDTH))
    return fiber, signs


def check_embedding(image, signs, template, dest):
    fixed = sum(1 << v for v, sign in enumerate(signs) if sign == 1)
    source = fastcore.outputs(9, template)
    if set(dest) != {v for v, sign in enumerate(signs) if not sign} or not any(
        set(image) == {fixed | word for word in mapped_image(source, dest, dual)}
        for dual in (False, True)
    ):
        raise ValueError('A narrow image embedding changed')


def mate_domain(rows, destination):
    source = destination.index(2)
    options = set()
    for row in rows:
        mates = {destination[b if a == source else a] for (a, b), mask in NARROW_BITS.items()
                 if source in (a, b) and mask & row}
        if len(mates) != 1:
            raise ValueError('The sixth matching can leave wire 2 idle')
        options.update(mates)
    return options


def check_family(image, fifth, sixth):
    fourth_scope = 0

    def cut_four(real, positive, pairs):
        nonlocal fourth_scope
        fiber, signs = signed_product(image, real, positive, pairs)
        # Preserve the signed constants as well as the real values here.
        fourth_scope |= sum(WIDE_BITS[e] for e in fastcore.nonredundant(WIDTH, fiber))
        return fastcore.apply_layer(WIDTH, fiber, FOURTH), type_step(signs, FOURTH)

    all_edges = (1 << len(WIDE_BITS)) - 1
    lifted = []
    observed_counts = []
    for real, positive, pairs, ref, dest in FIFTH_VIEWS:
        output, signs = cut_four(real, positive, pairs)
        template, (scope, rows) = fifth[ref]
        check_embedding(output, signs, template, dest)
        lifted.append(lift(scope, rows, dest, ambient=WIDTH))
        scope, partial = join(lifted, all_edges)
        observed_counts.append(len(partial))
    forced = sum(WIDE_BITS[e] for e in FORCED)
    occupied = sum(1 << v for e in FORCED for v in e)
    if tuple(observed_counts) != JOIN_COUNTS or scope.bit_count() != 64 or partial != {(forced, occupied)}:
        raise ValueError('The common fifth projection changed')

    sensitive = 0
    visible = sum(WIDE_BITS[e] for e in VISIBLE)
    for real, positive, pairs, ref, unchanged, routed, required in SIXTH_VIEWS:
        output, signs = cut_four(real, positive, pairs)
        free = sum(1 << v for v, sign in enumerate(signs) if not sign)
        swapping = set(fastcore.nonredundant(WIDTH, output))
        sensitive |= sum(WIDE_BITS[e] for e, ends in WIDE_GEOMETRY if ends & free and e in swapping)
        template, (_, rows) = sixth[ref]
        for layer, dest in ((VISIBLE, unchanged), ((*VISIBLE, ROUTE), routed)):
            observed = fastcore.apply_layer(WIDTH, output, layer)
            check_embedding(observed, type_step(signs, layer), template, dest)
            if mate_domain(rows, dest) != required:
                raise ValueError('The sixth-layer mate constraint changed')

    routed = visible | WIDE_BITS[ROUTE]
    if routed & ~sensitive:
        raise ValueError('A comparison in the signed effect became insensitive')
    fifths = list(extensions(scope, partial, all_edges, ambient=WIDTH))
    if len(fifths) != 76 or {m & sensitive for m in fifths} != {visible, routed}:
        raise ValueError('A common fifth falls outside the two signed effects')

    fourth_active = sum(WIDE_BITS[e] for e in fastcore.nonredundant(WIDTH, image))
    fourth_core = sum(WIDE_BITS[e] for e in FOURTH_CORE)
    fourth_ends = sum(1 << v for e in FOURTH_CORE for v in e)
    reference = sum(WIDE_BITS[e] for e in FOURTH)
    if reference & fourth_scope != fourth_core:
        raise ValueError('The fourth-layer signed effect changed')
    fourths = set(extensions(fourth_scope, {(fourth_core, fourth_ends)}, fourth_active, ambient=WIDTH))
    if fourths != {fourth_core | extra for extra in (0, WIDE_BITS[0, 6], WIDE_BITS[4, 5],
                                                   WIDE_BITS[0, 6] | WIDE_BITS[4, 5])}:
        raise ValueError('The covered fourth-matching family changed')


def verify(prefix, proof, token, jobs):
    refs = (FIFTH_REFS, SIXTH_REFS)
    atlases = []
    for depth, selected, field in zip((2, 3), refs, ('templates', 'sixth_templates'), strict=True):
        templates, atlas = replay_catalogues(token, [proof[field][ref] for ref in selected], depth, jobs)
        atlases.append(dict(zip(selected, zip(templates, atlas, strict=True), strict=True)))
    image = fastcore.outputs(WIDTH, [*prefix, THIRD])
    check_family(image, *atlases)
    print('Four fourth matchings share the signed images. All 76 common fifths have one of '
          'two effects, both excluded by the same sixth-layer mate demands.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=3)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    cover = COVER.read_bytes()
    if sha256(cover).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    prefix = next(row['layers'] for row in map(json.loads, cover.splitlines()) if row['case_id'] == CASE)
    with TemporaryDirectory(prefix='d18-n0116-family-') as temporary:
        token = Path(temporary) / 'tokcore2'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(token)], check=True)
        verify(prefix, proof, token, args.jobs)


if __name__ == '__main__':
    main()
