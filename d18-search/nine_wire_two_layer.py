#!/usr/bin/env python3
"""Check the first-two-layer comparison bound for eight-layer nine-wire sorters."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
from hashlib import sha256
from itertools import pairwise
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from sixth_matching_compatibility import HAND, HERE
from component_clauses import fourth_clauses
from diamond_block_replay import run_prefix
from diamond_classes import fastcore
from diamond_slice_replay import check_layers
from late_layer_rules import matchings
from two_layer_cover import half_blind_family, type_step


WIDTH = 9
WIRES = tuple(range(WIDTH))
FORK = (((0, 1),), ((0, 2),))
COVER = HERE / 'prefixes' / 'complete18.jsonl'
CERTIFICATE = HERE / 'results' / 'nine-wire-two-layer.json.gz'


def permutation(swaps):
    result = list(WIRES)
    for a, b in swaps:
        result[a], result[b] = result[b], result[a]
    return result


def mapped(layer, labels):
    return tuple(sorted(tuple(sorted((labels[a], labels[b]))) for a, b in layer))


def orbits(available, generators):
    """Find all matching orbits by explicit generator walks."""
    pending = {layer for layer in matchings(WIRES) if set(layer) <= available}
    representatives = {}
    while pending:
        root = min(pending)
        pending.remove(root)
        todo = [root]
        for layer in todo:
            representatives[layer] = root
            for generator in generators:
                image = mapped(layer, generator)
                if image in pending:
                    pending.remove(image)
                    todo.append(image)
    return representatives


def pair_orbits(first):
    generators = [permutation(((a, c), (b, d))) for (a, b), (c, d) in pairwise(first)]
    generators.extend(permutation((edge,)) for edge in pairwise(WIRES[2 * len(first):]))
    # Reversing the roles within every first pair preserves its image
    # when accompanied by a common binary complement.
    generators.append(permutation(first))
    active = set(fastcore.nonredundant(WIDTH, fastcore.outputs(WIDTH, [first])))
    return orbits(active, generators)


def normalized_second(layers):
    first, second = layers[:2]
    order = [wire for edge in first for wire in edge]
    order.extend(wire for wire in WIRES if wire not in order)
    return mapped(second, [order.index(wire) for wire in WIRES])


def verify_fork(binary, jobs):
    available = set(fastcore.nonredundant(WIDTH, fastcore.outputs(WIDTH, FORK)))
    generators = [permutation(((1, 2),))]
    generators.extend(permutation((edge,)) for edge in pairwise(WIRES[3:]))
    third_layers = sorted(set(orbits(available, generators).values()))

    def replay(third):
        result = run_prefix(binary, [*FORK, third], idle=True, channels=WIDTH, depth=8,
                            component_clauses=fourth_clauses(WIDTH, FORK, third), projected=True)
        if len(result) < 7 or result[6] != 'none':
            raise ValueError(f'The fork has a six-layer completion through {third}')

    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(replay, third_layers))
    return len(third_layers)


def verify_positive_pairs(sorters):
    classes = {k: pair_orbits(tuple((2 * i, 2 * i + 1) for i in range(k))) for k in range(5)}
    expected = {(k, rep) for k, rows in classes.items() for rep in rows.values() if k + len(rep) >= 3}
    sorted_words = {(1 << WIDTH) - (1 << i) for i in range(WIDTH + 1)}
    seen = set()
    for layers in sorters:
        if len(layers) != 8:
            raise ValueError('Expected an eight-layer sorting witness')
        for layer in layers:
            check_layers([layer], set(WIRES))
            if any(a >= b for a, b in layer):
                raise ValueError('Expected min-first witness comparators')
        if fastcore.outputs(WIDTH, layers) != sorted_words:
            raise ValueError('An eight-layer witness fails on binary inputs')
        k = len(layers[0])
        second = normalized_second(layers)
        seen.add((k, classes[k][second]))
    if seen != expected:
        raise ValueError(f'Positive examples cover {len(seen)} of {len(expected)} expected classes')
    return len(expected)


def verify_cover_pairs(source, witnesses):
    cover = list(map(json.loads, source.splitlines()))
    if len(cover) != len(witnesses):
        raise ValueError('Expected one third-and-fourth-layer pair per cover case')
    for case, continuation in zip(cover, witnesses, strict=True):
        check_layers(continuation, set(range(18)))
        third, fourth = continuation
        if any(a >= b for layer in continuation for a, b in layer):
            raise ValueError('Expected min-first cover comparators')
        prefix = case['layers']
        previous = set(map(tuple, third))
        for signs in half_blind_family(18, prefix).values():
            at_two = type_step(signs, prefix[1])
            at_three = type_step(at_two, third)
            first_count = sum(at_two[a] == at_two[b] == 0 for a, b in third)
            second_count = sum(at_three[a] == at_three[b] == 0 and (a, b) not in previous for a, b in fourth)
            if first_count + second_count < 3:
                raise ValueError(f'The pair fails the necessary test for {case["case_id"]}')
    return len(cover)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    source = COVER.read_bytes()
    if sha256(source).hexdigest() != proof['cover_sha256']:
        raise ValueError('The D(18) cover changed')
    with TemporaryDirectory(prefix='nine-wire-fork-') as directory:
        binary = Path(directory) / 'tokcore2'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(binary)], check=True)
        print(f'{verify_fork(binary, args.jobs)} third-layer classes refute the nine-wire fork')
    print(f'{verify_positive_pairs(proof["sorters"])} two-layer classes with at least three '
          'comparators have verified completions')
    print(f'{verify_cover_pairs(source, proof["cover_pairs"])} D(18) cover cases pass the comparison test')


if __name__ == '__main__':
    main()
