#!/usr/bin/env python3
"""Exclude maximal five-comparison thirds using signed slices of their images."""

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import cache, lru_cache
import gzip
from itertools import combinations
import json
from multiprocessing import get_all_start_methods, get_context
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from augmentation_cover import idle_signed_slice, maximal_thirds, size_five_counts, third_representatives
from r0381_block_merger import replay_catalogues
from r0381_sparse_thirds import (
    CERTIFICATE, COVER, HAND, HERE, IDENTITY, WIDTH, count_tests, edge_bits, edges_in, fastcore,
    image_lookup, mate_constraints, signed_views, trace_cut, trace_third,
)
from r0381_third_cover import augmentable_pairs
from prefix_compression import variable_tables


CASES = {
    'n18-r0011': (2082, 1104, 4, 165_890),
    'n18-r0045': (188, 96, 6, 193_327),
    'n18-r0048': (1464, 1320, 14, 24_880),
    'n18-r0059': (87, 60, 36, 55_074),
    'n18-r0195': (148, 36, 12, 55_632),
    'n18-r0254': (47, 17, 6, 1_008),
    'n18-r0391': (453, 37, 21, 938_322),
}
IDLE_ORBITS = {
    'n18-r0011': (18, 4), 'n18-r0045': (12, 6), 'n18-r0048': (24, 22), 'n18-r0391': (21, 21),
}
PEAK_REJECTIONS = {'n18-r0011': (298, 480), 'n18-r0045': (12, 4)}
ORIENTED_PEAK_CASES = {'n18-r0011'}
BITS = edge_bits(WIDTH)
INCIDENT = [sum(bit for edge, bit in BITS.items() if v in edge) for v in IDENTITY]


@cache
def matching_images(maximum=2):
    """Packed nine-wire images of matchings up to a given size."""
    full = (1 << 512) - 1
    masks = variable_tables(9)
    ordered = {edge: full ^ (masks[edge[0]] & ~masks[edge[1]]) for edge in edge_bits(9)}
    images = []
    for size in range(maximum + 1):
        for pairs in combinations(ordered, size):
            if len({v for edge in pairs for v in edge}) != 2 * size:
                continue
            image = full
            for pair in pairs:
                image &= ordered[pair]
            images.append((image, pairs))
    return images


@cache
def directed_inversions():
    masks = variable_tables(9)
    return {(a, b): ones & ~others for a, ones in enumerate(masks)
            for b, others in enumerate(masks) if a != b}


@lru_cache(maxsize=16_384)
def smallest_directed_matchings(fiber, maximum):
    """Cover absent words by the inversions of disjoint oriented comparisons."""
    all_wires = (1 << 9) - 1
    missing = ((1 << 512) - 1) ^ fiber
    if not missing:
        return ((),)
    if missing & (1 | (1 << all_wires)):
        return ()
    inversions = directed_inversions()

    @cache
    def cover(absent, free, budget):
        if not absent:
            return ((),)
        if not budget:
            return ()
        best = None
        for i, word in enumerate(edges_in(absent)):
            ones = word & free
            zeros = free ^ ones
            choices = ones.bit_count() * zeros.bit_count()
            if not choices:
                return ()
            if best is None or choices < best[0]:
                best = choices, ones, zeros
            if choices <= 3 or i == 15:
                break
        _, ones, zeros = best
        result = set()
        for a in edges_in(ones):
            for b in edges_in(zeros):
                rest = absent & ~inversions[a, b]
                for tail in cover(rest, free ^ (1 << a) ^ (1 << b), budget - 1):
                    result.add(tuple(sorted(((a, b), *tail))))
        return tuple(sorted(result))

    for budget in range(1, maximum + 1):
        result = cover(missing, all_wires, budget)
        if result:
            return result
    return ()


def matching_slices(counter, image, maximum, *, oriented=False):
    """Find signed nine-real fibers containing an image of a small matching."""
    data = ' '.join(map(str, (len(image), *image)))
    command = [str(counter)]
    if maximum == 3:
        command.append('--three-pairs')
    result = subprocess.run(command, input=data, text=True, capture_output=True, check=True)
    for line in result.stdout.splitlines():
        real, high, count, *words = map(int, line.split())
        fiber = sum(word << (i * 64) for i, word in enumerate(words))
        if len(words) != 8 or real.bit_count() != 9 or real & high or count != fiber.bit_count():
            raise ValueError('Invalid packed signed fiber')
        wires = tuple(edges_in(real))
        if oriented:
            for pairs in smallest_directed_matchings(fiber, maximum):
                yield real, high, tuple((wires[a], wires[b]) for a, b in pairs)
            continue
        size = maximum
        for needed, pairs in matching_images(maximum):
            if len(pairs) > size:
                break
            if needed & ~fiber:
                continue
            size = len(pairs)
            yield real, high, tuple((wires[a], wires[b]) for a, b in pairs)


def image_slices(counter, image):
    for real, high, pairs in matching_slices(counter, image, 2):
        signs = tuple(0 if real >> v & 1 else 1 if high >> v & 1 else -1 for v in IDENTITY)
        matching = set(pairs)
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


def peak_matchable(active, views):
    """Assign exactly one wire without a comparison inside each three-pair view."""
    forbidden = {edge for _, pairs in views for edge in pairs}
    graph = [0] * WIDTH
    for a, b in active - forbidden:
        graph[a] |= 1 << b
        graph[b] |= 1 << a
    signatures = [sum(1 << i for i, (real, _) in enumerate(views) if real >> v & 1) for v in IDENTITY]

    @cache
    def match(free, missing):
        if not free:
            return missing == 0
        available = 0
        options = []
        for v in edges_in(free):
            signature = signatures[v]
            available |= signature
            idle = signature & ~missing == 0
            mates = [(w, signature ^ signatures[w]) for w in edges_in(graph[v] & free)
                     if (signature ^ signatures[w]) & ~missing == 0]
            options.append((v, idle, mates))
        if missing & ~available:
            return False
        v, idle, mates = min(options, key=lambda row: row[1] + len(row[2]))
        free ^= 1 << v
        if idle and match(free, missing ^ signatures[v]):
            return True
        return any(match(free ^ (1 << w), missing ^ omission) for w, omission in mates)

    return match((1 << WIDTH) - 1, (1 << len(views)) - 1)


def peak_obstruction(counter, image, fourth, *, oriented=False):
    """Check the nine-wire first-layer and peak bounds on the fourth-layer image."""
    views = set()
    for real, _, pairs in matching_slices(counter, image, 3, oriented=oriented):
        if len(pairs) < 3:
            return 'first'
        views.add((real, tuple(sorted(tuple(sorted(pair)) for pair in pairs))))
    if views:
        used = {v for edge in fourth for v in edge}
        active = {edge for edge in fastcore.nonredundant(WIDTH, image) if used.intersection(edge)}
        if not peak_matchable(active, sorted(views)):
            return 'peak'
    return None


def check_third(task):
    case, prefix, third = task
    counter, locate, check_mates = worker_state
    image = fastcore.outputs(WIDTH, [*prefix, third])
    ordinary = trace_third(prefix, third)
    slices = list(image_slices(counter, image))
    views = ordinary + [view for _, _, view in slices]
    unique = {(view[0], tuple(sorted(view[1]))): view for view in views}
    views = sorted(unique.values(), key=lambda view: (len(view[1]), view[0], tuple(sorted(view[1]))))
    count = short = peak = 0
    for layer in fourth_matchings(prefix, third, image, ordinary, slices):
        count += 1
        if check_mates(signed_views(layer, views, locate)) is not None:
            if case in PEAK_REJECTIONS:
                output = fastcore.apply_layer(WIDTH, image, layer)
                obstruction = peak_obstruction(counter, output, layer)
                if obstruction is None and case in ORIENTED_PEAK_CASES:
                    obstruction = peak_obstruction(counter, output, layer, oriented=True)
                if obstruction is not None:
                    short += obstruction == 'first'
                    peak += obstruction == 'peak'
                    continue
            raise ValueError(f'{case} retains a possible fifth after {third}, {layer}')
    return case, count, short, peak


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
    if case in IDLE_ORBITS:
        orbit_count, idle_count = IDLE_ORBITS[case]
        representatives = list(third_representatives(image, kept))
        kept = []
        for layer in representatives:
            used = sum(1 << v for edge in layer for v in edge)
            output = fastcore.apply_layer(WIDTH, image, layer)
            if idle_signed_slice(output, used) is None:
                kept.append(layer)
        if (len(representatives), len(kept)) != (orbit_count, idle_count):
            raise ValueError(f'{case} has a different idle-slice census')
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
    expected = {}
    for row in map(json.loads, COVER.read_text().splitlines()):
        case = row['case_id']
        if case in cases:
            chosen = third_tasks(case, row['layers'])
            expected[case] = len(chosen)
            tasks.extend(chosen)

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
            for case, count, short, peak in pool.map(check_third, tasks):
                counts[case].append((count, short, peak))
                if len(counts[case]) == expected[case]:
                    total, first_bound, peak_bound = map(sum, zip(*counts[case]))
                    print(f'{case} has {sum(n > 0 for n, _, _ in counts[case])} thirds with a '
                          f'candidate fourth and {total:,} fourths without a fifth', flush=True)
                    if first_bound or peak_bound:
                        print(f'{first_bound} fourths fail the first-layer bound and {peak_bound} '
                              f'fail the peak bound after passing the shared mate check.', flush=True)

    for case in cases:
        _, _, live, fourths = CASES[case]
        actual = counts[case]
        if (len(actual), sum(n > 0 for n, _, _ in actual), sum(n for n, _, _ in actual)) != (
                expected[case], live, fourths):
            raise ValueError(f'{case} has a different fourth-layer census')
        if (sum(short for _, short, _ in actual), sum(peak for _, _, peak in actual)) != PEAK_REJECTIONS.get(case, (0, 0)):
            raise ValueError(f'{case} has different three-pair rejections')


if __name__ == '__main__':
    main()
