#!/usr/bin/env python3
"""Exclude maximal five-comparison thirds using signed slices of their images."""

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import cache
import gzip
from itertools import combinations
import json
from multiprocessing import get_all_start_methods, get_context
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from augmentation_cover import maximal_thirds, size_five_counts
from r0381_block_merger import replay_catalogues
from r0381_sparse_thirds import (
    CERTIFICATE, COVER, HAND, HERE, IDENTITY, WIDTH, count_tests, edge_bits, edges_in, fastcore,
    image_lookup, mate_constraints, signed_views, trace_cut, trace_third,
)
from r0381_third_cover import augmentable_pairs
from prefix_compression import variable_tables


CASES = {
    'n18-r0059': (87, 60, 36, 55_074),
    'n18-r0195': (148, 36, 12, 55_632),
    'n18-r0254': (47, 17, 6, 1_008),
}
BITS = edge_bits(WIDTH)
INCIDENT = [sum(bit for edge, bit in BITS.items() if v in edge) for v in IDENTITY]


@cache
def matching_images():
    """Packed nine-wire images of matchings with at most two comparisons."""
    full = (1 << 512) - 1
    masks = variable_tables(9)
    ordered = {edge: full ^ (masks[edge[0]] & ~masks[edge[1]]) for edge in edge_bits(9)}
    return (
        [(full, ())]
        + [(mask, (edge,)) for edge, mask in ordered.items()]
        + [(left & right, (a, b)) for (a, left), (b, right) in combinations(ordered.items(), 2)
           if not set(a).intersection(b)]
    )


def image_slices(counter, image):
    """Find signed nine-real fibers containing an image of a small matching."""
    data = ' '.join(map(str, (len(image), *image)))
    result = subprocess.run([str(counter)], input=data, text=True, capture_output=True, check=True)
    for line in result.stdout.splitlines():
        real, high, count, *words = map(int, line.split())
        fiber = sum(word << (i * 64) for i, word in enumerate(words))
        if len(words) != 8 or real.bit_count() != 9 or real & high or count != fiber.bit_count():
            raise ValueError('Invalid packed signed fiber')
        wires = tuple(edges_in(real))
        size = 2
        for needed, pairs in matching_images():
            if len(pairs) > size:
                break
            if needed & ~fiber:
                continue
            size = len(pairs)
            matching = {(wires[a], wires[b]) for a, b in pairs}
            signs = tuple(0 if real >> v & 1 else 1 if high >> v & 1 else -1 for v in IDENTITY)
            yield real, matching, trace_cut(signs, matching)


def fourth_matchings(prefix, third, image, ordinary, slices):
    """Enumerate fourth layers for a lexicographically maximal third and fourth."""
    used = {v for edge in third for v in edge}
    active = set(fastcore.nonredundant(WIDTH, image))
    legal = {edge for edge in active if used.intersection(edge)}
    allowed = sum(BITS[edge] for edge in legal)
    tests = {}

    def require(scope, minimum):
        scope &= allowed
        tests[scope] = max(tests.get(scope, 0), minimum)

    for scope, minimum in count_tests(prefix, third, ordinary):
        require(scope, minimum)
    for real, matching, _ in slices:
        scope = sum(BITS[a, b] for a, b in legal
                    if (a, b) not in matching and real >> a & 1 and real >> b & 1)
        require(scope, 3 - len(matching))
    for a, b in augmentable_pairs(image, active):
        require(INCIDENT[a] | INCIDENT[b], 1)

    ordered = sorted(tests.items(), key=lambda item: (item[0].bit_count() / item[1], -item[1], item[0]))
    minimal = []
    for scope, minimum in ordered:
        if not any(other_min >= minimum and not other & ~scope for other, other_min in minimal):
            minimal.append((scope, minimum))
    if any(scope.bit_count() < minimum for scope, minimum in minimal):
        return

    requirements = [({edge for edge in legal if BITS[edge] & scope}, minimum)
                    for scope, minimum in minimal[:64]]
    identity = [(IDENTITY, False)]
    for layer in fastcore.canonical_layers(WIDTH, legal, 9, identity, requirements=requirements):
        mask = sum(BITS[edge] for edge in layer)
        if all((mask & scope).bit_count() >= minimum for scope, minimum in minimal[64:]):
            yield layer


def prepare(counter, templates, atlas):
    global worker_state
    worker_state = counter, image_lookup(templates, allow_missing=True), mate_constraints(atlas)


def check_third(task):
    case, prefix, third = task
    counter, locate, check_mates = worker_state
    image = fastcore.outputs(WIDTH, [*prefix, third])
    ordinary = trace_third(prefix, third)
    slices = list(image_slices(counter, image))
    views = ordinary + [view for _, _, view in slices]
    unique = {(view[0], tuple(sorted(view[1]))): view for view in views}
    views = sorted(unique.values(), key=lambda view: (len(view[1]), view[0], tuple(sorted(view[1]))))
    count = 0
    for layer in fourth_matchings(prefix, third, image, ordinary, slices):
        if check_mates(signed_views(layer, views, locate)) is not None:
            raise ValueError(f'{case} retains a possible fifth after {third}, {layer}')
        count += 1
    return case, count


def third_tasks(case, prefix):
    expected, maximal, _, _ = CASES[case]
    image = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    pairs = augmentable_pairs(image, active)
    census, masks = size_five_counts(prefix, active, pairs, expected)
    if census[2] != expected or len(masks) != expected:
        raise ValueError(f'{case} has a different size-five census')
    kept = list(maximal_thirds(image, active, masks))
    if len(kept) != maximal:
        raise ValueError(f'{case} has a different maximal size-five census')
    return [(case, prefix, layer) for layer in kept]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', choices=tuple(CASES), action='append')
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    cases = set(args.case or CASES)
    tasks = []
    for row in map(json.loads, COVER.read_text().splitlines()):
        if row['case_id'] in cases:
            tasks.extend(third_tasks(row['case_id'], row['layers']))

    with TemporaryDirectory(prefix='d18-fourth-slices-') as temporary:
        directory = Path(temporary)
        token = directory / 'tokcore2'
        counter = directory / 'nine-real-fibers'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(token)], check=True)
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'nine_real_fibers.cpp'),
                        '-o', str(counter)], check=True)
        with gzip.open(CERTIFICATE, 'rt') as stream:
            proof = json.load(stream)
        templates, atlas = replay_catalogues(token, proof['templates'], 2, args.jobs)
        print(f'{len(atlas)} fifth-layer catalogues checked', flush=True)
        method = 'fork' if 'fork' in get_all_start_methods() else 'spawn'
        counts = defaultdict(list)
        with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context(method), initializer=prepare,
                                 initargs=(counter, templates, atlas)) as pool:
            for case, count in pool.map(check_third, tasks):
                counts[case].append(count)
                if len(counts[case]) == CASES[case][1]:
                    print(f'{case} has {sum(result > 0 for result in counts[case])} thirds with a '
                          f'candidate fourth and {sum(counts[case]):,} fourths without a fifth', flush=True)

    for case in cases:
        _, maximal, live, fourths = CASES[case]
        if (len(counts[case]), sum(n > 0 for n in counts[case]), sum(counts[case])) != (maximal, live, fourths):
            raise ValueError(f'{case} has a different fourth-layer census')


if __name__ == '__main__':
    main()
