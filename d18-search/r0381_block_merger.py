#!/usr/bin/env python3
"""Replay sparse first-layer exclusions for the r0381 sorted-block merger."""

import argparse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import gzip
from hashlib import sha256
from itertools import product
import json
from multiprocessing import get_all_start_methods, get_context
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory

from r0381_sparse_thirds import (
    CASE, CERTIFICATE, COVER, HAND, HERE, WIDTH, burnside, checked_prefix, count_tests, edge_bits,
    fastcore, fourth_group, generators, has_shared_matching, image_lookup, mapped_image,
    regenerate_catalogue, signed_views, symmetry_group, trace_cut, trace_third, validate_generators,
    verify_signed_image, write_atlas, write_views,
)


BLOCKS = tuple(tuple(range(i, min(i + 4, WIDTH))) for i in range(0, WIDTH, 4))
THIRD = tuple((a, a + 1) for a in range(0, 16, 2))
STAGE_SIZES = (32, 96, 594)


def chain_product():
    return {sum(words) for words in product(*(
        [sum(1 << v for v in block[k:]) for k in range(len(block) + 1)] for block in BLOCKS
    ))}


def pair_slices(prefix, image):
    """Keep a contiguous sorted pair in four runs and a singleton in the other."""
    patterns = {}
    narrow = fastcore.outputs(9, [tuple((a, a + 1) for a in range(0, 8, 2))])
    for singleton in range(len(BLOCKS)):
        sizes = [1 if k == singleton else 2 for k in range(len(BLOCKS))]
        for starts in product(*(range(len(block) - size + 1) for block, size in zip(BLOCKS, sizes))):
            signs = [-1] * WIDTH
            pairs = set()
            for block, start, size in zip(BLOCKS, starts, sizes):
                for v in block[start:start + size]:
                    signs[v] = 0
                for v in block[start + size:]:
                    signs[v] = 1
                if size == 2:
                    pairs.add(block[start:start + size])
            signs = tuple(signs)
            view = trace_cut(signs, pairs)
            fixed = sum(1 << v for v, sign in enumerate(signs) if sign == 1)
            if not all((fixed | word) in image for word in mapped_image(narrow, view[2], False)):
                raise ValueError('A sorted-pair slice is absent from the wide image')
            patterns[signs] = view
    baseline = [patterns.pop(view[0]) for view in trace_third(prefix, THIRD)]
    extra = list(patterns.values())
    Random(18).shuffle(extra)
    if len(baseline) != STAGE_SIZES[0] or len(baseline) + len(extra) != STAGE_SIZES[-1]:
        raise ValueError('The sorted-pair slice census changed')
    return baseline + extra


def prepare(directory, screen, states, templates, atlas):
    global worker_state
    worker_state = directory, screen, states, atlas, image_lookup(templates)


def check_batch(batch):
    offset, fourths = batch
    directory, screen, states, atlas, lookup = worker_state
    path = directory / f'batch-{offset}.txt'
    survivors = []
    for size in STAGE_SIZES:
        if fourths:
            with path.open('w') as stream:
                write_atlas(stream, atlas)
                for i, fourth in enumerate(fourths):
                    write_views(stream, i, signed_views(fourth, states[:size], lookup), atlas)
            flags = has_shared_matching(screen, path, len(fourths), catalogue_choice=True)
            fourths = [fourth for fourth, flag in zip(fourths, flags, strict=True) if flag]
            path.unlink()
        survivors.append(len(fourths))
    return survivors, fourths[:1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cap', type=int, choices=range(1, 10), default=4)
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    source = COVER.read_bytes()
    if sha256(source).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    prefix = json.loads(source.splitlines()[CASE])['layers']
    initial = verify_signed_image(prefix)
    image = set(fastcore.apply_layer(WIDTH, initial, THIRD))
    if image != chain_product() or not image <= initial:
        raise ValueError('The saturated internal third layer does not produce the claimed chain product')
    _, root_group = symmetry_group()
    group = fourth_group(THIRD, root_group)
    gens = generators(group)
    validate_generators(image, gens, group)
    active = fastcore.nonredundant(WIDTH, image)
    sizes = burnside(active, gens, group)
    if sum(sizes) != 6_121_273:
        raise ValueError('The first-matching census of the merger changed')

    states = pair_slices(prefix, image)
    bits = edge_bits(WIDTH)
    rules = [({edge for edge, bit in bits.items() if bit & mask}, minimum)
             for mask, minimum in count_tests(prefix, THIRD, trace_third(prefix, THIRD))]
    others = sorted(group - set(gens))
    Random(18).shuffle(others)
    fourths = fastcore.canonical_layers(WIDTH, active, args.cap, gens + others, requirements=rules)
    print(f'{sum(sizes[:args.cap + 1]):,} first-matching orbits, {len(fourths):,} pass the count rules', flush=True)
    templates = [checked_prefix(9, layers, depth=2) for layers, _ in proof['templates']]

    with TemporaryDirectory(prefix='d18-block-merger-') as temporary:
        directory = Path(temporary)
        token = directory / 'tokcore2'
        screen = directory / 'matching-atlas-screen'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(token)], check=True)
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'matching_atlas_screen.cpp'),
                        '-o', str(screen)], check=True)

        def catalogue(row):
            narrow, expected = row
            return regenerate_catalogue(token, narrow, expected)

        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            atlas = list(pool.map(catalogue, zip(templates, (row[1] for row in proof['templates']), strict=True)))
        print(f'{len(atlas)} fifth-layer catalogues replayed', flush=True)
        batches = ((i, fourths[i:i + 64]) for i in range(0, len(fourths), 64))
        totals = [0] * len(STAGE_SIZES)
        witness = []
        method = 'fork' if 'fork' in get_all_start_methods() else 'spawn'
        with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context(method), initializer=prepare,
                                 initargs=(directory, screen, states, templates, atlas)) as pool:
            for counts, live in pool.map(check_batch, batches):
                totals = [a + b for a, b in zip(totals, counts, strict=True)]
                if live and not witness:
                    witness = live
        for size, remaining in zip(STAGE_SIZES, totals, strict=True):
            print(f'{remaining:,} first-layer orbits have a common next matching across {size} slices')
        if witness:
            print(f'Example surviving first matching {witness[0]}')
            raise SystemExit(1)


if __name__ == '__main__':
    main()
