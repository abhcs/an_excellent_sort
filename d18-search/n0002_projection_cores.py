#!/usr/bin/env python3
"""Replay signed fifth-row obstructions shared across fourth matchings."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from r0381_sparse_thirds import CERTIFICATE, COVER, HAND, HERE, WIDTH, fastcore
from d17_fourth_compatibility import edges_in, extensions, lift
from n0116_signed_family import WIDE_BITS, WIDE_GEOMETRY, check_embedding, signed_product
from signed_branch_replay import cut_three
from signed_fourth_cover import fourth_scopes
from signed_row_cover import matching_mask, pairwise_rows, real_change_scope, replay_selected
from two_layer_cover import type_step
from two_layer_path_shift import fourth_path_conflicts


RECORD = HERE / 'results' / 'r0002-projection-cores.json'


def family_constraints(image, fourth, views, fifth):
    scope = 0
    domains = []
    checks = []
    for real, positive, pairs, ref, dest in views:
        fiber, signs = signed_product(image, real, positive, pairs)
        scope |= real_change_scope(fiber, signs)
        output = fastcore.apply_layer(WIDTH, fiber, fourth)
        routed = type_step(signs, fourth)
        template, catalogue = fifth[ref]
        check_embedding(output, routed, template, dest)
        domains.append(lift(*catalogue, dest, ambient=WIDTH))
        real_mask = sum(1 << v for v in dest)
        checks.append((fiber, signs, real_mask, {word & real_mask for word in output}))
    rows, sweeps = pairwise_rows(domains)
    if all(rows):
        raise ValueError('The signed fifth domains do not give a pairwise contradiction')
    return scope, checks, sweeps


def verify_family(prefix, family, counter, fifth):
    third = tuple(map(tuple, family['third']))
    fourth = tuple(map(tuple, family['fourth']))
    matching_mask(third)
    fourth_mask = matching_mask(fourth)
    image, ordinary, fibers, _ = cut_three(prefix, third, counter)
    legal, bounds = fourth_scopes(prefix, third, image, ordinary, fibers)
    allowed = sum(WIDE_BITS[edge] for edge in legal)
    conflicts = tuple(WIDE_BITS[a] | WIDE_BITS[b] for a, b in fourth_path_conflicts(prefix, third, legal))

    scope, checks, sweeps = family_constraints(image, fourth, family['projected_views'], fifth)
    scope &= allowed
    required = fourth_mask & scope
    used = sum(WIDE_GEOMETRY[i][1] for i in edges_in(required))
    covered = []
    for mask in extensions(scope, {(required, used)}, allowed, ambient=WIDTH):
        if any((mask & support).bit_count() < minimum for support, minimum in bounds):
            continue
        if any(mask & conflict == conflict for conflict in conflicts):
            continue
        covered.append(mask)

    if len(covered) != family['normalized_count'] or fourth_mask not in covered:
        raise ValueError('The normalized fourth-matching family changed')
    for mask in covered:
        layer = tuple(WIDE_GEOMETRY[i][0] for i in edges_in(mask))
        for fiber, signs, real_mask, wanted in checks:
            routed = type_step(signs, layer)
            moved_real = sum(1 << v for v, sign in enumerate(routed) if not sign)
            actual = fastcore.apply_layer(WIDTH, fiber, layer)
            if moved_real != real_mask or {word & real_mask for word in actual} != wanted:
                raise ValueError('A covered fourth matching changed a catalogue projection')

    print(f'{len(checks)} views empty a domain in {sweeps} pruning sweep(s). '
          f'{required.bit_count()} required edges in a scope of {scope.bit_count()} '
          f'describe all {len(covered)} excluded fourth matchings.', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=3)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    record = json.loads(RECORD.read_text())
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    source = COVER.read_bytes()
    if sha256(source).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    prefix = next(row['layers'] for row in map(json.loads, source.splitlines())
                  if row['case_id'] == record['case'])
    with TemporaryDirectory(prefix='d18-projection-cores-') as temporary:
        directory = Path(temporary)
        token = directory / 'tokcore2'
        counter = directory / 'nine-real-fibers'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(token)], check=True)
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'nine_real_fibers.cpp'),
                        '-o', str(counter)], check=True)
        views = [view for family in record['families'] for view in family['projected_views']]
        fifth = replay_selected(token, proof, 'templates', 2, views, args.jobs)
        for family in record['families']:
            verify_family(prefix, family, counter, fifth)


if __name__ == '__main__':
    main()
