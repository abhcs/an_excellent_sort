#!/usr/bin/env python3
"""Replay complete sparse third-layer exclusions for D(18) case n18-r0381."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import cache
import gzip
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory

from half_blind_fifth import orbit_catalogue
from r0381_third_cover import (
    CASE, COVER, IDENTITY, WIDTH, burnside, single_sentinel_scopes,
    symmetry_group, validate_generators, verify_signed_image,
)
from sixth_matching_compatibility import HAND, HERE, checked_prefix
from d17_fifth_intersection import edge_bits, nonredundant_mask
from diamond_classes import fastcore, mapped_image
from two_layer_cover import half_blind_family, type_step


CERTIFICATE = HERE / 'results' / 'r0381-sparse-thirds.json.gz'
BRANCHES = (
    (((0, 1), (2, 3)), 1_010_426, 17_813),
    (((0, 1), (4, 5)), 3_065_403, 6_042),
    (((0, 1), (6, 7)), 3_060_408, 5_959),
    (((0, 16), (1, 17)), 1_169_215, 832),
    (((0, 16), (2, 17)), 951_836, 691),
    (((0, 17), (2, 16)), 1_018_404, 1_248),
    (((0, 4), (1, 5)), 1_640_396, 1_456),
    (((0, 6), (1, 7)), 1_583_987, 641),
    (((0, 4), (1, 6)), 10_533_942, 5_734),
    (((0, 4), (2, 6)), 4_447_259, 1_194),
    (((0, 6), (2, 4)), 4_717_510, 4_724),
    (((0, 1), (2, 4)), 10_656_383, 21_458),
    (((0, 1), (2, 6)), 10_519_805, 14_428),
)


def fourth_group(third, group):
    """Act at cut three by untangling the stabilizer of the third matching."""
    edges = set(third)
    result = set()
    for perm, dual in group:
        if {tuple(sorted((perm[a], perm[b]))) for a, b in third} != edges:
            continue
        output = list(perm)
        for a, b in third:
            if (perm[a] > perm[b]) != dual:
                output[a], output[b] = output[b], output[a]
        result.add((tuple(output), dual))
    return result


def generators(group):
    result = []
    known = {(IDENTITY, False)}
    for symmetry in sorted(group, key=lambda row: (sum(i != j for i, j in enumerate(row[0])), row)):
        if symmetry in known:
            continue
        result.append(symmetry)
        todo = list(known)
        for perm, dual in todo:
            for left, reflect in result:
                new = tuple(left[i] for i in perm), dual ^ reflect
                if new not in known:
                    known.add(new)
                    todo.append(new)
    return result


def image_lookup(templates):
    images = [fastcore.outputs(9, prefix) for prefix in templates]
    bins = defaultdict(list)
    for ref, image in enumerate(images):
        bins[fastcore.child_keys(9, image, [()])[0][-1]].append(ref)

    @cache
    def locate(first_size, second):
        first = tuple((2 * k, 2 * k + 1) for k in range(first_size))
        image = fastcore.outputs(9, [first, second])
        key = fastcore.child_keys(9, image, [()])[0][-1]
        for ref in bins[key]:
            result = fastcore.equivalent(images[ref], image, 9, budget=120_000)
            if result is not None:
                perm, dual = result
                if mapped_image(images[ref], perm, dual) != image:
                    raise ValueError('An output-image isomorphism failed direct replay')
                return ref, perm
        raise ValueError(f'Missing narrow image for {first}, {second}')

    return locate


def trace_third(prefix, third):
    """Describe each narrow image as one min-first matching and a physical wire map."""
    result = []
    for signs in half_blind_family(WIDTH, prefix).values():
        at_two = type_step(signs, prefix[1])
        at_three = type_step(at_two, third)
        retained = {edge for edge in third if all(at_two[v] == 0 for v in edge)}
        dest = [v for edge in sorted(retained) for v in edge]
        dest.extend(v for v in IDENTITY if at_three[v] == 0 and v not in dest)
        result.append((at_three, retained, tuple(dest), {v: j for j, v in enumerate(dest)}))
    return result


def signed_views(fourth, states, locate):
    views = set()
    for signs, first, dest, position in states:
        route = list(dest)
        second = []
        for edge in fourth:
            a, b = edge
            x, y = signs[a], signs[b]
            if x == y == 0 and edge not in first:
                u, v = position[a], position[b]
                second.append(tuple(sorted((u, v))))
                if u > v:
                    route[u], route[v] = route[v], route[u]
            elif x == 0 and y < 0:
                route[position[a]] = b
            elif x > 0 and y == 0:
                route[position[b]] = a
        ref, perm = locate(len(first), tuple(sorted(second)))
        views.add((ref, tuple(route[k] for k in perm)))
    return views


def count_tests(prefix, third, states):
    """Necessary scoped comparison counts for the fourth matching."""
    bits = edge_bits(WIDTH)
    tests = dict.fromkeys(single_sentinel_scopes([*prefix, third]), 1)
    for signs, first, _, _ in states:
        bound = 3 - len(first)
        if bound <= 0:
            continue
        scope = sum(bit for edge, bit in bits.items()
                    if edge not in first and all(signs[v] == 0 for v in edge))
        tests[scope] = max(bound, tests.get(scope, 0))
    return sorted(tests.items(), key=lambda item: item[0].bit_count() / item[1])


def verify_branch(directory, screen, prefix, group, atlas, locate, branch):
    third, expected_orbits, expected_survivors = branch
    image = fastcore.outputs(WIDTH, [*prefix, third])
    active = fastcore.nonredundant(WIDTH, image)
    symmetries = fourth_group(third, group)
    gens = generators(symmetries)
    validate_generators(image, gens, symmetries)
    sizes = burnside(active, gens, symmetries)
    if sum(sizes) != expected_orbits:
        raise ValueError(f'Fourth-matching orbit census changed after {third}')

    states = trace_third(prefix, third)
    tests = count_tests(prefix, third, states)
    edges = edge_bits(WIDTH)
    requirements = [({edge for edge, bit in edges.items() if bit & scope}, bound)
                    for scope, bound in tests]
    rest = sorted(symmetries - set(gens))
    Random(18).shuffle(rest)
    fourths = fastcore.canonical_layers(WIDTH, active, 9, gens + rest, requirements=requirements)
    if len(fourths) != expected_survivors:
        raise ValueError(f'The fourth-matching survivor count changed after {third}')
    input_path = directory / 'fifth-catalogues.txt'
    with input_path.open('w') as stream:
        print(len(atlas), file=stream)
        for scope, matches in atlas:
            print(scope, len(matches), *matches, file=stream)
        for index, fourth in enumerate(fourths):
            mask = sum(edges[edge] for edge in fourth)
            if any((mask & scope).bit_count() < bound for scope, bound in tests):
                raise ValueError('The canonical generator emitted a fourth matching that fails a bound')
            views = signed_views(fourth, states, locate)
            print(index, len(views), file=stream)
            for ref, dest in sorted(views, key=lambda item: (len(atlas[item[0]][1]), item)):
                print(ref, *dest, file=stream)
    with input_path.open() as stream:
        result = subprocess.run([str(screen)], stdin=stream, text=True, capture_output=True, check=True)
    rows = result.stdout.splitlines()
    if len(rows) != len(fourths) or any(row.split() != [str(i), '0'] for i, row in enumerate(rows)):
        raise ValueError(f'A fourth orbit after {third} still has a fifth matching')
    print(f'{third}: {sum(sizes):,} fourth-layer orbits closed, {len(fourths):,} by the catalogue check',
          flush=True)


def verify_two_block_cover(prefix, active, root_generators, group, replays):
    generators_and_others = root_generators + sorted(group - set(root_generators))
    thirds = fastcore.canonical_layers(WIDTH, active, 2, generators_and_others)
    two_block = {layer for layer in thirds if len(layer) == 2
                 and len({v // 4 for edge in layer for v in edge}) <= 2}
    scopes = single_sentinel_scopes(prefix)
    bits = edge_bits(WIDTH)
    direct = {layer for layer in two_block if any(not scope & sum(bits[e] for e in layer) for scope in scopes)}
    if len(two_block) != 15 or len(direct) != 2 or two_block - direct != replays:
        raise ValueError('The two-comparison cover on at most two blocks changed')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=6)
    parser.add_argument('--branch', type=int, choices=range(len(BRANCHES)))
    args = parser.parse_args()
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    source = COVER.read_bytes()
    if sha256(source).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    prefix = json.loads(source.splitlines()[CASE])['layers']
    image = verify_signed_image(prefix)
    root_generators, group = symmetry_group()
    validate_generators(image, root_generators, group)
    active = set(fastcore.nonredundant(WIDTH, image))
    if any(not set(third) <= active for third, _, _ in BRANCHES):
        raise ValueError('A third-layer branch changed')
    third_orbits = {
        min(tuple(sorted(tuple(sorted((perm[a], perm[b]))) for a, b in third)) for perm, _ in group)
        for third, _, _ in BRANCHES
    }
    if len(third_orbits) != len(BRANCHES):
        raise ValueError('The exclusions refer to overlapping third-layer orbits')
    verify_two_block_cover(prefix, active, root_generators, group, third_orbits)

    templates = [checked_prefix(9, layers, depth=2) for layers, _ in proof['templates']]
    with TemporaryDirectory(prefix='d18-r0381-') as temporary:
        directory = Path(temporary)
        token = directory / 'tokcore2'
        screen = directory / 'matching-atlas-screen'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(token)], check=True)
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'matching_atlas_screen.cpp'),
                        '-o', str(screen)], check=True)

        def catalogue(row):
            prefix, (_, expected) = row
            actual = orbit_catalogue(token, 9, prefix)
            if actual != expected or not actual:
                raise ValueError(f'The catalogue changed for {prefix}')
            return nonredundant_mask(9, fastcore.outputs(9, prefix)), actual

        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            atlas = list(pool.map(catalogue, zip(templates, proof['templates'])))
        print(f'{len(atlas)} exact narrow catalogues replayed', flush=True)
        locate = image_lookup(templates)
        branches = BRANCHES if args.branch is None else (BRANCHES[args.branch],)
        for branch in branches:
            verify_branch(directory, screen, prefix, group, atlas, locate, branch)


if __name__ == '__main__':
    main()
