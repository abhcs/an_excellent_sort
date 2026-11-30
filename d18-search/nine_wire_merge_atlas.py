#!/usr/bin/env python3
"""Replay the first matching of a six-layer merger on nine wires."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from r0381_sparse_thirds import HAND, edge_bits, edges_in, fastcore, nonredundant_mask
from d17_fifth_intersection import matching_masks
from nine_wire_two_layer import pair_orbits
from component_clauses import fourth_clauses
from diamond_block_replay import run_prefix


EXPECTED = {
    3: (672, 18, 90, 3),
    4: (1833, 67, 937, 29),
}
THREE_PAIR_REPRESENTATIVES = (
    ((0, 2), (1, 3), (4, 6), (7, 8)),
    ((0, 2), (1, 4), (5, 6), (7, 8)),
    ((0, 2), (1, 5), (3, 6), (7, 8)),
)


def three_pair_rows(scope):
    """Separate the degree and singleton conditions from the equal-end condition."""
    bits = edge_bits(9)
    edges = tuple(bits)
    singleton_edges = bits[6, 7] | bits[6, 8] | bits[7, 8]
    relaxed = []
    exact = []
    for row in matching_masks(9):
        if row & ~scope or row.bit_count() != 4 or (row & singleton_edges).bit_count() != 1:
            continue
        comparisons = [edges[i] for i in edges_in(row)]
        used = {v for edge in comparisons for v in edge}
        if not {6, 7, 8} <= used:
            continue
        relaxed.append(row)
        idle, = set(range(9)) - used
        internal = [(a, b) for a, b in comparisons if b < 6]
        pair_blocks = {v // 2 for edge in internal for v in edge}
        # Two comparisons between the same blocks must preserve both ends.
        # On a path through three blocks only the comparison at the idle end must.
        equal_ends = internal if len(pair_blocks) == 2 else [
            (a, b) for a, b in internal if idle // 2 in (a // 2, b // 2)
        ]
        if all((a ^ b) & 1 == 0 for a, b in equal_ends):
            exact.append(row)
    return sorted(relaxed), sorted(exact)


def merge_catalogue(binary, pair_count, jobs):
    """Return the legal scope and all first matchings admitting a five-layer tail."""
    first = tuple((a, a + 1) for a in range(0, 2 * pair_count, 2))
    orbit_of = pair_orbits(first)
    if pair_count == 3:
        # The synthetic first layer has three comparisons, so H9 requires four here.
        orbit_of = {layer: representative for layer, representative in orbit_of.items() if len(layer) == 4}
    representatives = sorted(set(orbit_of.values()))

    def admits_tail(second):
        result = run_prefix(binary, (first, second), idle=True, channels=9, depth=7, projected=True,
                            component_clauses=fourth_clauses(9, (first,), second))
        if len(result) < 7 or result[6] not in ('FOUND', 'none'):
            raise ValueError(f'Incomplete five-layer replay after {first} and {second}')
        return result[6] == 'FOUND'

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        accepted = tuple(second for second, live in zip(representatives, pool.map(admits_tail, representatives),
                                                        strict=True) if live)
    bits = edge_bits(9)
    kept = set(accepted)
    rows = sorted(sum(bits[edge] for edge in layer) for layer, rep in orbit_of.items() if rep in kept)
    scope = nonredundant_mask(9, fastcore.outputs(9, [first]))
    if (len(orbit_of), len(representatives), len(rows), len(accepted)) != EXPECTED[pair_count]:
        raise ValueError(f'The {pair_count}-pair catalogue changed')
    if pair_count == 3 and accepted != THREE_PAIR_REPRESENTATIVES:
        raise ValueError('The admissible three-pair representatives changed')
    if pair_count == 4 and tuple(sum(row.bit_count() == k for row in rows) for k in (3, 4)) != (348, 589):
        raise ValueError('The admissible four-pair matching sizes changed')
    return scope, rows, accepted, len(orbit_of), len(representatives)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pairs', type=int, choices=(3, 4), action='append')
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    with TemporaryDirectory(prefix='nine-wire-merge-atlas-') as temporary:
        binary = Path(temporary) / 'tokcore2'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(binary)], check=True)
        for pair_count in args.pairs or (3, 4):
            _, rows, accepted, total, orbits = merge_catalogue(binary, pair_count, args.jobs)
            print(f'{pair_count} sorted pairs. {total} first matchings in {orbits} orbits. '
                  f'{len(rows)} admit a five-layer tail, in {len(accepted)} orbits.', flush=True)
            for second in accepted:
                print(second, flush=True)


if __name__ == '__main__':
    main()
