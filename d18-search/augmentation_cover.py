#!/usr/bin/env python3
"""Verify idle-wire augmentation bounds on the entire D(18) two-layer cover."""

from collections import Counter
from functools import cache
from itertools import combinations
import json

from r0381_third_cover import (
    COVER, FULL, WIDTH, augmentable_after_layer, augmentable_pairs, fastcore, pack_image,
    single_sentinel_scopes, validate_generators,
)
from r0381_sparse_thirds import generators
from d17_fifth_intersection import edge_bits
from d17_fourth_compatibility import edges_in
from late_layer_rules import matchings


def maximum_idle_size(pairs):
    neighbors = [0] * WIDTH
    for a, b in pairs:
        neighbors[a] |= 1 << b
        neighbors[b] |= 1 << a

    @cache
    def independent(remaining):
        if not remaining:
            return 0
        v = max(edges_in(remaining), key=lambda w: (neighbors[w] & remaining).bit_count())
        rest = remaining ^ (1 << v)
        return max(independent(rest), 1 + independent(rest & ~neighbors[v]))

    return independent(FULL)


def size_four_thirds(prefix, active, pairs):
    bits = edge_bits(WIDTH)
    scopes = single_sentinel_scopes(prefix)
    idle_count = total = 0
    survivors = []
    for idle in combinations(range(WIDTH), WIDTH - 8):
        idle = set(idle)
        if any(a in idle and b in idle for a, b in pairs):
            continue
        idle_count += 1
        for layer in matchings([v for v in range(WIDTH) if v not in idle]):
            if len(layer) == 4 and set(layer) <= active:
                total += 1
                mask = sum(bits[edge] for edge in layer)
                if all(scope & mask for scope in scopes):
                    survivors.append(tuple(sorted(layer)))
    return idle_count, total, survivors


def main():
    counts = Counter()
    exceptions = {}
    for row in map(json.loads, COVER.read_text().splitlines()):
        prefix = row['layers']
        image = fastcore.outputs(WIDTH, prefix)
        active = set(fastcore.nonredundant(WIDTH, image))
        pairs = augmentable_pairs(image, active)
        minimum = (WIDTH - maximum_idle_size(pairs) + 1) // 2
        counts[minimum] += 1
        if minimum <= 4:
            idle, total, survivors = size_four_thirds(prefix, active, pairs)
            states = pack_image(image)
            remaining = [layer for layer in survivors if not augmentable_after_layer(states, active, layer)]
            automorphisms, complete = fastcore.automorphisms(image, WIDTH, maxg=12_500, budget=1_000_000)
            if not complete:
                raise ValueError('The size-four exceptions have an incomplete symmetry census')
            group = set(automorphisms)
            validate_generators(image, generators(group), group)
            orbits = {min(tuple(sorted(tuple(sorted((perm[a], perm[b]))) for a, b in layer))
                          for perm, _ in group) for layer in remaining}
            exceptions[row['case_id']] = (idle, total, len(survivors), len(remaining), len(orbits))
    if counts != {4: 2, 5: 134, 6: 272, 7: 3} or exceptions != {
            'n18-r0173': (1, 33, 33, 24, 3), 'n18-r0177': (1, 31, 31, 31, 7)}:
        raise ValueError('The augmentation census changed')
    print('Cases by guaranteed third-matching size after augmentation', dict(sorted(counts.items())))
    for case, (idle, total, after_sentinel, remaining, orbits) in sorted(exceptions.items()):
        print(f'{case} has {idle} eligible idle set, {total} labelled size-four matchings, '
              f'{after_sentinel} pass the single-sentinel test, and {remaining} admit no augmentation '
              f'on their actual third-layer images, giving {orbits} orbits')


if __name__ == '__main__':
    main()
