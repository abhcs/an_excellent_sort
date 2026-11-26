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

from d17_fifth_intersection import checked_prefix, nonredundant_mask, suffix_matchings
from d17_fourth_compatibility import checked_slice, edges_in, join, lift
from diamond_classes import fastcore
from diamond_slice_replay import check_layers


AMBIENT = 18
NARROW = 9
DEPTH = 5
PREFIXES = HERE / 'prefixes' / 'symbeam_pb_d5.jsonl'
CERTIFICATE = HERE / 'results' / 'sixth-matching-compatibility.json.gz'


def verify_catalogues(archive, binary, jobs):
    templates = []
    for layers, _ in archive:
        templates.append((NARROW, checked_prefix(NARROW, layers, depth=DEPTH)))

    def replay(item):
        (width, prefix), (_, expected) = item
        masks = suffix_matchings(binary, width, prefix)
        if masks != tuple(expected):
            raise ValueError(f'The narrow sixth-matching catalogue changed for {prefix}')
        return nonredundant_mask(width, fastcore.outputs(width, prefix)), masks

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        catalogues = list(pool.map(replay, zip(templates, archive)))
    return templates, catalogues


def verify_parents(prefixes, templates, catalogues, records):
    if sorted(case for case, _ in records) != list(range(len(prefixes))):
        raise ValueError('The certificate must cover each saved prefix exactly once')

    all_nonempty = []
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
        for ref, real, fixed, permutation in witnesses:
            checked_slice(image, templates, ref, real, fixed, False, permutation, NARROW, ambient=AMBIENT)
            selected = list(edges_in(real))
            destinations = [selected[index] for index in permutation]
            active, masks = catalogues[ref]
            views.append(lift(active, masks, destinations, ambient=AMBIENT))
        _, remaining = join(views, nonredundant_mask(AMBIENT, image))
        if remaining:
            raise ValueError(f'Sixth matchings remain for case {case}')
        if all(choices for _, choices in views):
            all_nonempty.append(case)
    return all_nonempty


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
    all_nonempty = verify_parents(prefixes, templates, catalogues, records)
    witness_count = sum(len(witnesses) for _, witnesses in records)
    print(f'{len(prefixes)} saved width-18 prefixes closed by {witness_count} signed inclusions '
          f'and {len(catalogues)} exact narrow catalogues')
    print(f'{len(all_nonempty)} prefixes closed using only nonempty catalogues')


if __name__ == '__main__':
    main()
