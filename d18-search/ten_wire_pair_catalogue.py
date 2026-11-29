#!/usr/bin/env python3
"""Replay the next matching on ten wires arranged in five sorted pairs."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from r0381_sparse_thirds import CERTIFICATE, COVER, HAND, HERE, WIDTH, edge_bits, fastcore
from component_clauses import fourth_clauses
from d17_fourth_compatibility import edges_in, extensions, join, lift
from diamond_block_replay import run_prefix
from late_layer_rules import matchings
from n0116_signed_family import check_embedding, signed_product
from nine_wire_merge_atlas import merge_catalogue
from r0381_block_merger import replay_catalogues
from signed_fourth_cover import matching_slices
from signed_row_cover import pairwise_rows
from two_layer_cover import type_step


WIRES = tuple(range(10))
PAIRS = tuple((a, a + 1) for a in range(0, len(WIRES), 2))
BITS = edge_bits(len(WIRES))
TEN_SCOPE = sum(bit for edge, bit in BITS.items() if edge not in PAIRS)
RECORD = HERE / 'results' / 'r0002-ten-pair-cores.json'


def five_pair_catalogue(binary, four_pair_atlas, jobs):
    """Use single deletions to select the ten-wire prefixes needing exact replay."""
    deletions = []
    for v in WIRES:
        real = tuple(u for edge in PAIRS if v not in edge for u in edge) + (v ^ 1,)
        scope, lifted = lift(*four_pair_atlas, real, ambient=len(WIRES))
        deletions.append((scope, {mask for mask, _ in lifted}))
    pending = set()
    for layer in matchings(WIRES):
        mask = sum(BITS[edge] for edge in layer)
        if not mask & ~TEN_SCOPE and all(mask & scope in rows for scope, rows in deletions):
            pending.add(mask)
    if tuple(sum(mask.bit_count() == k for mask in pending) for k in (4, 5)) != (225, 544):
        raise ValueError('The ten-wire single-deletion census changed')

    orders = [tuple(2 * order[v // 2] + (v % 2 ^ dual) for v in WIRES)
              for order in permutations(range(len(PAIRS))) for dual in range(2)]
    classes = {}
    edges = tuple(BITS)
    while pending:
        second = tuple(edges[i] for i in edges_in(min(pending)))
        orbit = {sum(BITS[tuple(sorted((order[a], order[b])))] for a, b in second) for order in orders}
        if not orbit <= pending:
            raise ValueError('A ten-wire pairing symmetry left the matching census')
        classes[second] = orbit
        pending.difference_update(orbit)

    def admits_tail(second):
        result = run_prefix(binary, (PAIRS, second), idle=True, channels=len(WIRES), depth=7,
                            projected=True, component_clauses=fourth_clauses(len(WIRES), (PAIRS,), second))
        if len(result) < 7 or result[6] not in ('FOUND', 'none'):
            raise ValueError(f'Incomplete ten-wire replay after {second}')
        return result[6] == 'FOUND'

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        accepted = [second for second, live in zip(classes, pool.map(admits_tail, classes), strict=True) if live]
    rows = sorted(mask for second in accepted for mask in classes[second])
    if (len(classes), len(accepted), tuple(sum(mask.bit_count() == k for mask in rows) for k in (4, 5))) != (
        12, 4, (75, 80)
    ):
        raise ValueError('The exact ten-wire pairing catalogue changed')
    if any(not any(
        mask & BITS[a, b] and mask & BITS[a + 1, b + 1]
        for a, _ in PAIRS for b, _ in PAIRS if a < b
    ) for mask in rows):
        raise ValueError('A ten-wire catalogue row has no aligned double comparison')
    return TEN_SCOPE, rows


def mixed_fifths(counter, image, active, views, nine_atlas, ten_atlas):
    products = {tuple(v for pair in pairs for v in pair)
                for _, _, pairs in matching_slices(counter, image, 5, oriented=True, width=10)
                if len(pairs) == 5}
    if not products:
        return None
    domains = [lift(*ten_atlas, dest, ambient=WIDTH) for dest in sorted(products)]
    for ref, dest in sorted(views, key=lambda view: (len(nine_atlas[view[0]][1]), view)):
        domains.append(lift(*nine_atlas[ref], dest, ambient=WIDTH))
    bits = edge_bits(WIDTH)
    edges = tuple(bits)
    allowed = sum(bits[edge] for edge in active)
    scope, partial = join(domains, allowed)
    return [tuple(edges[k] for k in edges_in(mask))
            for mask in extensions(scope, partial, allowed, ambient=WIDTH)]


def verify_core(prefix, record, fourth, nine_atlas, ten_atlas):
    from signed_branch_replay import shifted_edges

    third = tuple(map(tuple, record['third']))
    fourth = tuple(map(tuple, fourth))
    cut_three = fastcore.outputs(WIDTH, [*prefix, third])
    cut_four = fastcore.apply_layer(WIDTH, cut_three, fourth)
    bits = edge_bits(WIDTH)
    active = sum(bits[edge] for edge in shifted_edges(cut_four, fourth))
    domains = []
    for view in record['views']:
        real, positive, pairs = (view[key] for key in ('real', 'positive', 'pairs'))
        if 'ref' in view:
            fiber, signs = signed_product(cut_three, real, positive, pairs)
            template, atlas = nine_atlas[view['ref']]
            dest = view['destination']
            check_embedding(fastcore.apply_layer(WIDTH, fiber, fourth), type_step(signs, fourth), template, dest)
        else:
            dest = [wire for pair in pairs for wire in pair]
            if len(dest) != len(WIRES) or sorted(dest) != sorted(set(real)):
                raise ValueError('A ten-wire product must have five disjoint pairs')
            signed_product(cut_four, real, positive, pairs)
            atlas = ten_atlas
        scope, choices = lift(*atlas, dest, ambient=WIDTH)
        domains.append((scope, [choice for choice in choices if choice[0] & ~active == 0]))

    counts = [len(join(domains[:i], active)[1]) for i in range(1, len(domains) + 1)]
    if counts != record['counts'] or counts[-1]:
        raise ValueError('The mixed nine- and ten-wire contradiction changed')
    rows, sweeps = pairwise_rows(domains)
    print(f'Third {third}, fourth {fourth}. Joined row counts {counts}. '
          f'Pairwise counts {tuple(map(len, rows))} after {sweeps} sweep(s).', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    records = json.loads(RECORD.read_text())
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    source = COVER.read_bytes()
    if sha256(source).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    prefix = next(row['layers'] for row in map(json.loads, source.splitlines()) if row['case_id'] == records['case'])
    with TemporaryDirectory(prefix='d18-ten-pair-') as temporary:
        binary = Path(temporary) / 'tokcore2'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(binary)], check=True)
        ten_atlas = five_pair_catalogue(binary, merge_catalogue(binary, 4, args.jobs)[:2], args.jobs)
        print(f'{len(ten_atlas[1])} ten-wire rows survive exact replay.', flush=True)
        refs = sorted({view['ref'] for record in records['cores'] for view in record['views'] if 'ref' in view})
        templates, atlases = replay_catalogues(binary, [proof['templates'][ref] for ref in refs], 2, args.jobs)
        nine_atlas = dict(zip(refs, zip(templates, atlases, strict=True), strict=True))
        for record in records['cores']:
            for fourth in record['fourths']:
                verify_core(prefix, record, fourth, nine_atlas, ten_atlas)


if __name__ == '__main__':
    main()
