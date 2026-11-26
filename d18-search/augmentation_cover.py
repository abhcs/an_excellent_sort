#!/usr/bin/env python3
"""Verify idle-wire augmentation bounds on the entire D(18) two-layer cover."""

import argparse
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
from two_layer_cover import half_blind_family


def adjacency(pairs):
    neighbors = [0] * WIDTH
    for a, b in pairs:
        neighbors[a] |= 1 << b
        neighbors[b] |= 1 << a
    return neighbors


def maximum_idle_size(pairs):
    neighbors = adjacency(pairs)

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


def forced_third_edges(real_masks, used):
    """Required edges when every fourth comparison touches a used wire."""
    required = set()
    for reals in real_masks:
        real_used = reals & used
        size = real_used.bit_count()
        if size < 2:
            return None
        if size == 2:
            required.add(tuple(edges_in(real_used)))
    return required


def independent_sets(vertices, neighbors, size):
    if size == 0:
        yield 0
        return
    while vertices.bit_count() >= size:
        v = (vertices & -vertices).bit_length() - 1
        vertices ^= 1 << v
        for rest in independent_sets(vertices & ~neighbors[v], neighbors, size - 1):
            yield rest | (1 << v)


def size_five_counts(prefix, active, pairs, collect_up_to):
    real_masks = half_blind_family(WIDTH, prefix)
    scopes = single_sentinel_scopes(prefix)
    bits = edge_bits(WIDTH)
    neighbors = adjacency(active)

    @cache
    def matching_count(available):
        if not available:
            return 1
        a = (available & -available).bit_length() - 1
        rest = available ^ (1 << a)
        return sum(matching_count(rest ^ (1 << b)) for b in edges_in(neighbors[a] & rest))

    def sentinel_matchings(available, edges):
        if not available:
            if all(scope & edges for scope in scopes):
                yield edges
            return
        a = (available & -available).bit_length() - 1
        rest = available ^ (1 << a)
        for b in edges_in(neighbors[a] & rest):
            yield from sentinel_matchings(rest ^ (1 << b), edges | bits[a, b])

    raw = shifted = sentinel = 0
    candidates = []
    for idle in independent_sets(FULL, adjacency(pairs), WIDTH - 10):
        used = FULL ^ idle
        raw += matching_count(used)
        forced = forced_third_edges(real_masks, used)
        if forced is None or not forced <= active:
            continue
        used_by_forced = {v for edge in forced for v in edge}
        if len(used_by_forced) != 2 * len(forced):
            continue
        rest = used ^ sum(1 << v for v in used_by_forced)
        shifted += matching_count(rest)
        for matching in sentinel_matchings(rest, sum(bits[edge] for edge in forced)):
            sentinel += 1
            if sentinel <= collect_up_to:
                candidates.append(matching)
    return (raw, shifted, sentinel), candidates


def idle_signed_slice(image, used):
    """Find a nine-real slice needing more fourth comparisons than can touch used wires."""
    idle = FULL ^ used
    real_sets = [(idle | (1 << v), 1) for v in edges_in(used)]
    real_sets.extend(((idle ^ (1 << a)) | (1 << b) | (1 << c), 0)
                     for a in edges_in(idle) for b, c in combinations(edges_in(used), 2))
    for real, pair_limit in real_sets:
        outside = FULL ^ real
        counts = Counter(word & outside for word in image)
        for high, size in counts.items():
            if size == 512:
                return outside ^ high, high, ()
            if pair_limit and size >= 384:
                fiber = [word for word in image if word & outside == high]
                for a, b in combinations(edges_in(real), 2):
                    ordered = sum(not (word >> a & 1) or bool(word >> b & 1) for word in fiber)
                    if ordered == 384:
                        return outside ^ high, high, ((a, b),)
    return None


def check_idle_slices(image, active, masks):
    """Count candidates surviving actual-image augmentation and the idle signed slices."""
    states = pack_image(image)
    edges = tuple(edge_bits(WIDTH))
    augmented = sliced = 0
    for mask in masks:
        layer = tuple(edges[i] for i in edges_in(mask))
        if augmentable_after_layer(states, active, layer):
            continue
        augmented += 1
        used = sum(1 << v for edge in layer for v in edge)
        output = fastcore.apply_layer(WIDTH, image, layer)
        if idle_signed_slice(output, used) is None:
            sliced += 1
    return augmented, sliced


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--size-five', action='store_true', help='count labelled size-five survivors')
    parser.add_argument('--idle-slices', type=int, default=0, metavar='MAX',
                        help='test idle signed slices in cases with at most MAX size-five candidates')
    args = parser.parse_args()
    if args.idle_slices < 0:
        parser.error('--idle-slices must be nonnegative')
    counts = Counter()
    exceptions = {}
    by_size_five = []
    idle_slices = {}
    for row in map(json.loads, COVER.read_text().splitlines()):
        prefix = row['layers']
        image = fastcore.outputs(WIDTH, prefix)
        active = set(fastcore.nonredundant(WIDTH, image))
        pairs = augmentable_pairs(image, active)
        minimum = (WIDTH - maximum_idle_size(pairs) + 1) // 2
        counts[minimum] += 1
        if (args.size_five or args.idle_slices) and minimum <= 5:
            census, candidates = size_five_counts(prefix, active, pairs, args.idle_slices)
            by_size_five.append(census)
            if 0 < census[2] <= args.idle_slices:
                after_augmentation, after_slice = check_idle_slices(image, active, candidates)
                idle_slices[row['case_id']] = census[2], after_augmentation, after_slice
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
            reals = half_blind_family(WIDTH, prefix)
            for layer in survivors:
                used = sum(1 << v for edge in layer for v in edge)
                if all(real & used for real in reals):
                    raise ValueError(f"No idle nine-real restriction in {row['case_id']}")
            exceptions[row['case_id']] = (idle, total, len(survivors), len(remaining), len(orbits))
    if counts != {4: 2, 5: 134, 6: 272, 7: 3} or exceptions != {
            'n18-r0173': (1, 33, 33, 24, 3), 'n18-r0177': (1, 31, 31, 31, 7)}:
        raise ValueError('The augmentation census changed')
    print('Cases by guaranteed third-matching size after augmentation', dict(sorted(counts.items())))
    for case, (idle, total, after_sentinel, remaining, orbits) in sorted(exceptions.items()):
        print(f'{case} has {idle} eligible idle set, {total} labelled size-four matchings, '
              f'{after_sentinel} pass the single-sentinel test, and {remaining} admit no augmentation '
              f'on their actual third-layer images, giving {orbits} orbits')
    print('The layer-shift rule excludes all 64 labelled size-four matchings from a maximal-third search.')
    if by_size_five:
        raw, shifted, sentinel = map(sum, zip(*by_size_five))
        open_cases = sum(row[2] > 0 for row in by_size_five)
        if (raw, shifted, sentinel, open_cases) != (858_764, 481_915, 481_915, 107):
            raise ValueError('The size-five census changed')
        print(f'{raw:,} labelled size-five matchings after augmentation. '
              f'{shifted:,} pass the layer-shift rule and {sentinel:,} pass the single-sentinel '
              f'test, across {open_cases} two-layer cases.')
    if idle_slices:
        for case, (before, after_augmentation, after_slice) in sorted(idle_slices.items()):
            print(f'{case} has {before:,} matches, {after_augmentation:,} after actual-image '
                  f'augmentation and {after_slice:,} after idle signed slices.')
        skipped = sum(after_slice == 0 for _, _, after_slice in idle_slices.values())
        print(f'{skipped} more cases require at least six third comparisons.')


if __name__ == '__main__':
    main()
