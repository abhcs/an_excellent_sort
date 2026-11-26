#!/usr/bin/env python3
"""Exclude sparse fourth matchings after internal singleton third layers."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import gzip
from hashlib import sha256
from itertools import combinations, product
import json
from multiprocessing import get_all_start_methods, get_context
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory

from block_merger_transfer import BLOCKS, components
from r0381_block_merger import STAGE_SIZES, replay_catalogues
from r0381_sparse_thirds import (
    CERTIFICATE, COVER, HAND, HERE, IDENTITY, WIDTH, burnside, count_tests, edge_bits, fastcore,
    generators, has_shared_matching, image_lookup, signed_views, trace_cut, trace_third,
    validate_generators, write_atlas, write_views,
)
from r0381_third_cover import augmentable_pairs, single_sentinel_scopes
from singleton_third import hidden_wires


def block_slices(block, image, real_count):
    block_mask = sum(1 << v for v in block)
    local = {word & block_mask for word in image}
    for real in combinations(block, real_count):
        real_mask = sum(1 << v for v in real)
        outside = block_mask ^ real_mask
        for fixed in sorted({word & outside for word in local}):
            values = {word & real_mask for word in local if word & outside == fixed}
            if 0 not in values or real_mask not in values:
                continue
            pairs = ()
            if real_count == 2 and len(values) < 4:
                if (1 << real[1]) not in values:
                    continue
                pairs = (real,)
            yield (outside ^ fixed, fixed, pairs)


def signed_slices(image):
    local = [{word & sum(1 << v for v in block) for word in image} for block in BLOCKS]
    if {sum(words) for words in product(*local)} != image:
        raise ValueError('The three-layer image is not a product over the component blocks')
    choices = [{k: list(block_slices(block, image, k)) for k in (1, 2)} for block in BLOCKS]
    result = []
    for singleton in range(len(BLOCKS)):
        for pieces in product(*(row[1 if i == singleton else 2] for i, row in enumerate(choices))):
            low = sum(part[0] for part in pieces)
            high = sum(part[1] for part in pieces)
            signs = tuple(-1 if low >> v & 1 else 1 if high >> v & 1 else 0 for v in IDENTITY)
            first = {edge for part in pieces for edge in part[2]}
            result.append(trace_cut(signs, first))
    return result


def internal_singletons(prefix):
    bits = edge_bits(WIDTH)
    scopes = single_sentinel_scopes(prefix)
    image = fastcore.outputs(WIDTH, prefix)
    active = fastcore.nonredundant(WIDTH, image)
    hidden = hidden_wires(prefix)
    choices = [edge for edge in active if edge[0] // 4 == edge[1] // 4 and all(scope & bits[edge] for scope in scopes)]
    expected = {edge for edge in combinations(sorted(hidden), 2) if edge[0] // 4 == edge[1] // 4}
    if set(choices) != expected:
        raise ValueError('The singleton test changed')
    if choices:
        a, b = choices[0]
        for c, d in choices[1:]:
            first = BLOCKS[a // 4]
            second = BLOCKS[c // 4]
            perm = list(IDENTITY)
            for x, y in zip(first, second, strict=True):
                perm[x], perm[y] = y, x
            if (perm[a], perm[b]) != (c, d) or {
                    sum(1 << perm[v] for v in IDENTITY if word >> v & 1) for word in image} != image:
                raise ValueError('The singleton representatives have different two-layer images')
    return choices


def fourth_tests(prefix, third, active, states):
    bits = edge_bits(WIDTH)
    active_mask = sum(bits[edge] for edge in active)
    tests = {sum(bits[a, b] for a, b in active if a // 4 != b // 4): 5}
    for mask, minimum in count_tests(prefix, third, trace_third(prefix, third)):
        mask &= active_mask
        tests[mask] = max(minimum, tests.get(mask, 0))
    for signs, first, _, _ in states:
        minimum = 3 - len(first)
        if minimum > 0:
            mask = sum(bits[a, b] for a, b in active if signs[a] == signs[b] == 0 and (a, b) not in first)
            tests[mask] = max(minimum, tests.get(mask, 0))
    return sorted(tests.items(), key=lambda row: (row[0].bit_count() / row[1], -row[1], row[0]))


def fourth_symmetries(image):
    automorphisms, complete = fastcore.automorphisms(image, WIDTH, maxg=12_500, budget=750_000)
    if not complete:
        raise ValueError('The fourth-layer symmetry census is incomplete')
    group = set(automorphisms)
    gens = generators(group)
    validate_generators(image, gens, group)
    others = sorted(group - set(gens))
    Random(18).shuffle(others)
    return gens, others, group


def fourth_candidates(prefix, third, image, states):
    bits = edge_bits(WIDTH)
    active = fastcore.nonredundant(WIDTH, image)
    tests = fourth_tests(prefix, third, active, states)
    gens, others, group = fourth_symmetries(image)
    rules = [({edge for edge in active if bits[edge] & mask}, minimum) for mask, minimum in tests[:64]]
    candidates = []
    for layer in fastcore.canonical_layers(WIDTH, active, 5, gens + others, requirements=rules):
        mask = sum(bits[edge] for edge in layer)
        if all((mask & scope).bit_count() >= minimum for scope, minimum in tests[64:]):
            candidates.append(layer)
    return burnside(active, gens, group)[5], candidates


def five_crossing_candidates(prefix, third, image, states):
    bits = edge_bits(WIDTH)
    active = set(fastcore.nonredundant(WIDTH, image))
    inside = {edge for edge in active if edge[0] // 4 == edge[1] // 4}
    if len({v for edge in inside for v in edge}) != 2 * len(inside) or any(
            not set(fastcore.apply_layer(WIDTH, image, [edge])) <= image for edge in inside):
        raise ValueError('The internal comparisons are not disjoint image-preserving additions')
    cross = active - inside
    cross_mask = sum(bits[edge] for edge in cross)
    inside_mask = sum(bits[edge] for edge in inside)
    tests = fourth_tests(prefix, third, active, states)
    bounds = {cross_mask: 5}
    for mask, minimum in tests:
        # Allow every possible internal comparison until the cross matching is known.
        needed = minimum - (mask & inside_mask).bit_count()
        if needed > 0:
            key = mask & cross_mask
            bounds[key] = max(needed, bounds.get(key, 0))
    del bounds[cross_mask]
    early = [(cross_mask, 5), *sorted(bounds.items(), key=lambda row: (
        row[0].bit_count() / row[1], -row[1], row[0]))[:63]]
    rules = [({edge for edge in cross if bits[edge] & mask}, minimum) for mask, minimum in early]
    gens, others, group = fourth_symmetries(image)
    blocks = {frozenset(block) for block in BLOCKS}
    if any({frozenset(perm[v] for v in block) for block in BLOCKS} != blocks for perm, _ in gens):
        raise ValueError('A symmetry fails to preserve the component blocks')
    candidates = []
    for layer in fastcore.canonical_layers(WIDTH, cross, 5, gens + others, requirements=rules):
        used = {v for edge in layer for v in edge}
        augmented = tuple(sorted((*layer, *(edge for edge in inside if not used.intersection(edge)))))
        mask = sum(bits[edge] for edge in augmented)
        if all((mask & scope).bit_count() >= minimum for scope, minimum in tests):
            candidates.append(augmented)
    return burnside(cross, gens, group)[5], candidates


def prepare(directory, screen, templates, atlas):
    global worker_state
    worker_state = directory, screen, image_lookup(templates), atlas


def check_case(task):
    case_id, prefix, singletons, five_crossings = task
    directory, screen, lookup, atlas = worker_state
    third = (singletons[0],)
    image = fastcore.outputs(WIDTH, [*prefix, third])
    states = signed_slices(image)
    if five_crossings:
        orbit_count, candidates = five_crossing_candidates(prefix, third, image, states)
        fewer_pairs = [state for state in states if len(state[1]) < 3]
        fewest = [state for state in fewer_pairs if len(state[1]) < 2]
        middle = [state for state in fewer_pairs if len(state[1]) == 2]
        Random(182).shuffle(middle)
        views_by_stage = ((fewest + middle)[:48], fewer_pairs, states)
    else:
        orbit_count, candidates = fourth_candidates(prefix, third, image, states)
        views_by_stage = (states,) * len(STAGE_SIZES)
    counts = [len(candidates)]
    path = directory / f'{case_id}.txt'
    for size, selected in zip(STAGE_SIZES, views_by_stage, strict=True):
        if not candidates:
            break
        with path.open('w') as stream:
            write_atlas(stream, atlas)
            for i, fourth in enumerate(candidates):
                views = sorted(set(signed_views(fourth, selected, lookup)),
                               key=lambda view: (len(atlas[view[0]][1]), view))
                write_views(stream, i, views[:size], atlas)
        flags = has_shared_matching(screen, path, len(candidates), catalogue_choice=True)
        candidates = [fourth for fourth, flag in zip(candidates, flags, strict=True) if flag]
        counts.append(len(candidates))
    if candidates:
        raise ValueError(f'{case_id} retains a fourth matching {candidates[0]}')
    return case_id, len(singletons), len(states), orbit_count, counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--five-crossings', action='store_true',
                        help='allow internal comparisons when the fourth layer has five crossings')
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    source = COVER.read_bytes()
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    if sha256(source).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    cases = []
    for row in map(json.loads, source.splitlines()):
        prefix = row['layers']
        if tuple(components(prefix)) == BLOCKS:
            edges = internal_singletons(prefix)
            if edges:
                cases.append((row['case_id'], prefix, edges, args.five_crossings))
    if len(cases) != 4 or sum(len(edges) for _, _, edges, _ in cases) != 10:
        raise ValueError('The internal singleton case cover changed')

    with TemporaryDirectory(prefix='d18-block-singletons-') as temporary:
        directory = Path(temporary)
        token = directory / 'tokcore2'
        screen = directory / 'matching-atlas-screen'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(token)], check=True)
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'matching_atlas_screen.cpp'),
                        '-o', str(screen)], check=True)
        templates, atlas = replay_catalogues(token, proof['templates'], 2, args.jobs)
        method = 'fork' if 'fork' in get_all_start_methods() else 'spawn'
        with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context(method), initializer=prepare,
                                 initargs=(directory, screen, templates, atlas)) as pool:
            for case_id, thirds, slices, orbits, counts in pool.map(check_case, cases):
                print(f'{case_id} covers {thirds} internal singletons with {slices:,} slices and '
                      f'{orbits:,} fourth orbits. Survivors by test {counts}', flush=True)


if __name__ == '__main__':
    main()
