#!/usr/bin/env python3
"""Replay six-layer signed-slice constraints on fifth matchings of the D(18) beam ancestors."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import cache
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from sixth_matching_compatibility import AMBIENT, HAND, HERE, NARROW, PREFIXES, verify_catalogues

from d17_fifth_intersection import edge_bits, nonredundant_mask
from d17_fourth_compatibility import checked_slice, edges_in, lift
from diamond_classes import fastcore
from diamond_slice_replay import check_layers


CERTIFICATE = HERE / 'results' / 'fifth-matching-screen.json.gz'
CUT = 4


def ancestors(prefixes):
    result = {}
    for case, row in enumerate(prefixes):
        layers = tuple(tuple(map(tuple, layer)) for layer in row['layers'][:CUT])
        if row['n'] != AMBIENT or len(layers) != CUT:
            raise ValueError(f'Unexpected width or depth for case {case}')
        for layer in layers:
            check_layers([layer], set(range(AMBIENT)))
            if any(a >= b for a, b in layer):
                raise ValueError(f'Expected min-first comparators for case {case}')
        result.setdefault(layers, case)
    return {case: layers for layers, case in result.items()}


def baseline(active):
    neighbours = [0] * AMBIENT
    for (a, b), bit in edge_bits(AMBIENT).items():
        if active & bit:
            neighbours[a] |= 1 << b

    @cache
    def count(wires):
        if not wires:
            return 1
        first = wires & -wires
        tail = wires ^ first
        total = count(tail)
        for mate in edges_in(neighbours[first.bit_length() - 1] & tail):
            total += count(tail ^ (1 << mate))
        return total

    return count((1 << AMBIENT) - 1)


def screen_count(binary, active, views):
    geometry = tuple(edge_bits(AMBIENT))
    edges = [geometry[i] for i in edges_in(active)]
    rows = [f'{len(edges)} {len(views)}', *(f'{a} {b}' for a, b in edges)]
    for scope, choices in views:
        indices = tuple(edges_in(scope))
        rows.append(f'{len(indices)} {len(choices)}')
        rows.extend(f'{geometry[i][0]} {geometry[i][1]}' for i in indices)
        rows.extend(str(sum(1 << j for j, i in enumerate(indices) if matching >> i & 1))
                    for matching, _ in choices)
    output = subprocess.run([str(binary)], input='\n'.join(rows) + '\n', text=True,
                            capture_output=True, check=True)
    return int(output.stdout)


def load_views(image, witnesses, templates, catalogues):
    result = []
    for ref, real, fixed, permutation in witnesses:
        checked_slice(image, templates, ref, real, fixed, False, permutation, NARROW, ambient=AMBIENT)
        selected = list(edges_in(real))
        destinations = [selected[index] for index in permutation]
        active, masks = catalogues[ref]
        result.append(lift(active, masks, destinations, ambient=AMBIENT))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    source = PREFIXES.read_bytes()
    if sha256(source).hexdigest() != proof['prefix_sha256']:
        raise ValueError('The saved beam prefixes changed')
    roots = ancestors(list(map(json.loads, source.splitlines())))
    if sorted(row[0] for row in proof['parents']) != sorted(roots):
        raise ValueError('The certificate must cover all distinct beam ancestors')

    with TemporaryDirectory(prefix='d18-fifth-') as directory:
        token = Path(directory) / 'tokcore2'
        counter = Path(directory) / 'matching-scope-count'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(token)], check=True)
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'matching_scope_count.cpp'),
                        '-o', str(counter)], check=True)
        templates, catalogues = verify_catalogues(proof['templates'], token, args.jobs,
                                                  prefix_depth=CUT, remaining=6)

        def replay(row):
            case, witnesses, expected_base, expected_live = row
            image = fastcore.outputs(AMBIENT, roots[case])
            active = nonredundant_mask(AMBIENT, image)
            views = load_views(image, witnesses, templates, catalogues)
            start = baseline(active)
            live = screen_count(counter, active, views)
            if (start, live) != (expected_base, expected_live):
                raise ValueError(f'The fifth-matching counts changed for case {case}')
            return case, start, live

        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            results = list(pool.map(replay, proof['parents']))

    for case, start, live in results:
        print(f'Beam row {case}: {start:,} fifth matchings, {live:,} survive')
    print(f'{sum(start - live for _, start, live in results):,} fifth matchings excluded')


if __name__ == '__main__':
    main()
