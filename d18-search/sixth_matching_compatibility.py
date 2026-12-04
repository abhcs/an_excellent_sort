#!/usr/bin/env python3
"""Replay signed-slice sixth-matching certificates for the saved D(18) prefixes."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
HAND = HERE.parent / 'thin-layers' / 'hand'
sys.path.insert(0, str(HAND))

from d17_fifth_intersection import checked_prefix, edge_bits, nonredundant_mask, suffix_matchings
from d17_fourth_compatibility import checked_slice, edge_geometry, edges_in, extensions, join, lift
from diamond_classes import fastcore
from diamond_slice_replay import check_layers


AMBIENT = 18
NARROW = 9
DEPTH = 5
PREFIXES = HERE / 'prefixes' / 'symbeam_pb_d5.jsonl'
CERTIFICATE = HERE / 'results' / 'sixth-matching-compatibility.json.gz'


def verify_catalogues(archive, binary, jobs, *, prefix_depth=DEPTH, remaining=5):
    templates = []
    for layers, _ in archive:
        templates.append((NARROW, checked_prefix(NARROW, layers, depth=prefix_depth)))

    def replay(item):
        (width, prefix), (_, expected) = item
        masks = suffix_matchings(binary, width, prefix, remaining=remaining)
        if masks != tuple(expected):
            raise ValueError(f'The narrow first-matching catalogue changed for {prefix}')
        return nonredundant_mask(width, fastcore.outputs(width, prefix)), masks

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        catalogues = list(pool.map(replay, zip(templates, archive)))
    return templates, catalogues


def signed_inputs(real, fixed):
    if (not 0 < real < 1 << AMBIENT or real.bit_count() != NARROW
            or not 0 <= fixed < 1 << AMBIENT or real & fixed):
        raise ValueError('Invalid signed input placement')
    words = {fixed}
    for wire in edges_in(real):
        words |= {word | (1 << wire) for word in words}
    return words


def fifth_preimage(prefix, real, fixed):
    restricted = signed_inputs(real, fixed)
    for layer in prefix:
        restricted = fastcore.apply_layer(AMBIENT, restricted, layer)
    free = min(restricted) ^ max(restricted)
    if free.bit_count() != NARROW:
        raise ValueError('Invalid signed cut-four image')
    swapping = nonredundant_mask(AMBIENT, restricted)
    geometry = edge_geometry(AMBIENT)
    scope = sum(1 << i for i in edges_in(swapping) if geometry[i][1] & free)
    return restricted, scope


def verify_parents(prefixes, templates, catalogues, records):
    if sorted(case for case, _ in records) != list(range(len(prefixes))):
        raise ValueError('The certificate must cover each saved prefix exactly once')

    all_nonempty = []
    excluded = {}
    edge_map = edge_bits(AMBIENT)
    geometry = edge_geometry(AMBIENT)
    all_edges = (1 << len(edge_map)) - 1
    for case, witnesses in records:
        row = prefixes[case]
        layers = row['layers']
        if row['n'] != AMBIENT or len(layers) != DEPTH:
            raise ValueError(f'Unexpected width or depth for case {case}')
        for layer in layers:
            check_layers([layer], set(range(AMBIENT)))
            if any(a >= b for a, b in layer):
                raise ValueError(f'Expected min-first comparators for case {case}')
        image = fastcore.outputs(AMBIENT, layers)
        if len(image) != row['outputs']:
            raise ValueError(f'The image size changed for case {case}')

        views = []
        sensitive = 0
        for ref, real, fixed, permutation, input_real, input_fixed in witnesses:
            restricted, scope = fifth_preimage(layers[:-1], input_real, input_fixed)
            sensitive |= scope

            after_fifth = fastcore.apply_layer(AMBIENT, restricted, layers[-1])
            checked_slice(after_fifth, templates, ref, real, fixed, False, permutation, NARROW, ambient=AMBIENT)
            selected = list(edges_in(real))
            destinations = [selected[index] for index in permutation]
            active, masks = catalogues[ref]
            views.append(lift(active, masks, destinations, ambient=AMBIENT))
        _, remaining = join(views, all_edges)
        if remaining:
            raise ValueError(f'Sixth matchings remain for case {case}')
        if all(choices for _, choices in views):
            all_nonempty.append(case)

        four = tuple(tuple(map(tuple, layer)) for layer in layers[:-1])
        fifth = sum(edge_map[tuple(edge)] for edge in layers[-1])
        required = fifth & sensitive
        occupied = sum(geometry[i][1] for i in edges_in(required))
        active_at_four = nonredundant_mask(AMBIENT, fastcore.outputs(AMBIENT, four))
        family = extensions(sensitive, {(required, occupied)}, active_at_four, ambient=AMBIENT)
        excluded.setdefault(four, set()).update(family)
    return all_nonempty, excluded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    source = PREFIXES.read_bytes()
    if sha256(source).hexdigest() != proof['prefix_sha256']:
        raise ValueError('The saved five-layer prefixes changed')
    prefixes = list(map(json.loads, source.splitlines()))
    records = proof['parents']
    with TemporaryDirectory(prefix='d18-sixth-') as directory:
        binary = Path(directory) / 'tokcore2'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(binary)], check=True)
        templates, catalogues = verify_catalogues(proof['templates'], binary, args.jobs)
    all_nonempty, excluded = verify_parents(prefixes, templates, catalogues, records)
    fifth_counts = sorted(map(len, excluded.values()))
    if fifth_counts != proof['fifth_counts']:
        raise ValueError('The counts of excluded fifth matchings changed')
    witness_count = sum(len(witnesses) for _, witnesses in records)
    print(f'{len(prefixes)} saved width-18 prefixes closed by {witness_count} signed inclusions '
          f'and {len(catalogues)} exact narrow catalogues')
    print(f'{len(all_nonempty)} prefixes closed using only nonempty catalogues')
    print(f'{sum(fifth_counts):,} distinct fifth matchings excluded across {len(excluded)} four-layer starts')


if __name__ == '__main__':
    main()
