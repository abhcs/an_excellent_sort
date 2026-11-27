#!/usr/bin/env python3
"""Verify the signed views and mate restrictions for the n18-r0047 hand proof."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from r0381_block_merger import replay_catalogues
from r0381_sparse_thirds import CERTIFICATE, COVER, HAND, WIDTH, edge_bits, fastcore, mapped_image, mate_constraints
from r0381_third_cover import cube
from two_layer_cover import type_step


CASE = 'n18-r0047'
THIRD = ((0, 5), (1, 9), (2, 11), (4, 14), (15, 16))
FOURTH = ((0, 1), (2, 3), (4, 10), (5, 9), (6, 14), (7, 15), (8, 16), (11, 12))

# Cut-three real wires, positive wires, held pair orders, atlas reference,
# and the cut-four embedding in narrow wire order.
VIEWS = (
    ((1, 3, 6, 7, 8, 10, 11, 13, 14), (5, 9, 15, 16, 17), ((1, 11), (10, 13)),
     2, (1, 10, 6, 13, 3, 7, 12, 14, 8)),
    ((1, 2, 3, 6, 8, 9, 10, 14, 15), (5, 11, 13, 16, 17), ((1, 9), (14, 15)),
     4, (1, 5, 6, 8, 10, 15, 2, 14, 3)),
    ((1, 3, 6, 7, 8, 11, 13, 16, 17), (5, 9), ((1, 11), (16, 17)),
     3, (17, 16, 12, 1, 3, 14, 15, 8, 13)),
    ((1, 2, 3, 4, 6, 7, 8, 12, 15), (5, 9, 11, 13, 14, 16, 17), ((1, 3), (4, 6)),
     4, (6, 10, 3, 8, 11, 1, 15, 2, 7)),
)
REFS = (2, 3, 4)
MATES = {3: (13, 14), 7: (1, 6, 8, 10, 12), 15: (13, 14, 16, 17)}


def check_views(image, templates):
    projected = []
    for name, (real, positive, pairs, ref, dest) in zip('ABCD', VIEWS, strict=True):
        fiber = {word for word in cube(real, sum(1 << v for v in positive))
                 if all((word >> a & 1) <= (word >> b & 1) for a, b in pairs)}
        if not fiber <= image:
            raise ValueError(f'View {name} is absent from the cut-three image')
        signs = tuple(0 if v in real else 1 if v in positive else -1 for v in range(WIDTH))
        signs = type_step(signs, FOURTH)
        fixed = sum(1 << v for v, sign in enumerate(signs) if sign == 1)
        observed = set(fastcore.apply_layer(WIDTH, fiber, FOURTH))
        template = REFS.index(ref)
        narrow = fastcore.outputs(9, templates[template])
        if set(dest) != {v for v, sign in enumerate(signs) if sign == 0} or not any(
            observed == {fixed | word for word in mapped_image(narrow, dest, dual)}
            for dual in (False, True)
        ):
            raise ValueError(f'View {name} differs from its cut-four template')
        projected.append((template, dest))
    return projected


def main():
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    cover = COVER.read_bytes()
    if sha256(cover).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    prefix = next(row['layers'] for row in map(json.loads, cover.splitlines()) if row['case_id'] == CASE)
    image = fastcore.outputs(WIDTH, [*prefix, THIRD])
    with TemporaryDirectory(prefix='d18-four-view-') as temporary:
        token = Path(temporary) / 'tokcore2'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(token)], check=True)
        templates, atlas = replay_catalogues(token, [proof['templates'][ref] for ref in REFS], 2, 3)
    if [(len(rows), min(mask.bit_count() for mask in rows)) for _, rows in atlas] != [
        (90, 4), (36, 4), (601, 3),
    ]:
        raise ValueError('The catalogue counts or comparison minima changed')

    views = check_views(image, templates)
    constraints = mate_constraints(atlas)(views, include_bans=True)
    if constraints is None:
        raise ValueError('The four views have an isolated mandatory wire')
    _, banned = constraints
    mates = {v: tuple(w for w in range(WIDTH) if w != v
                      and not banned & edge_bits(WIDTH)[tuple(sorted((v, w)))]) for v in MATES}
    if mates != MATES:
        raise ValueError(f'The joint mate domains changed: {mates}')

    ref, dest = views[2]
    for mask in atlas[ref][1]:
        occupied = {dest[v] for edge, bit in edge_bits(9).items() if mask & bit for v in edge}
        if not {15, 16, 17} <= occupied:
            raise ValueError('View C no longer requires all three of its exclusive wires')
    ref, dest = views[3]
    if atlas[ref][0] & edge_bits(9)[tuple(sorted((dest.index(6), dest.index(10))))]:
        raise ValueError('The comparison 6–10 is effective in view D')
    print('Verified four signed cut-four images, their joint mate domains, '
          'the three compulsory wires in C, and the redundant pair in D.')


if __name__ == '__main__':
    main()
