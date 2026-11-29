#!/usr/bin/env python3
"""Verify the signed image and enumerate the third layers of D(18) case r0381."""

import argparse
from collections import Counter
from functools import cache
from itertools import combinations, permutations, product
import json
from pathlib import Path
from random import Random

from nine_wire_two_layer import COVER
from d17_fifth_intersection import edge_bits
from d17_fourth_compatibility import edges_in
from diamond_classes import fastcore
from prefix_compression import restriction_state, variable_tables
from two_layer_cover import half_blind_family, type_step


WIDTH = 18
IDENTITY = tuple(range(WIDTH))
FULL = (1 << WIDTH) - 1
CASE = 381


def cube(real, fixed):
    words = {fixed}
    for wire in real:
        words |= {word | (1 << wire) for word in words}
    return words


def verify_signed_image(prefix):
    actual = fastcore.outputs(WIDTH, prefix)
    signed = set()
    for signs in half_blind_family(WIDTH, prefix).values():
        state = type_step(signs, prefix[1])
        real = [wire for wire, value in enumerate(state) if value == 0]
        fixed = sum(1 << wire for wire, value in enumerate(state) if value == 1)
        signed.update(cube(real, fixed))
    square = cube((2, 3), 0) | cube((0, 1), 12)
    model = {0}
    for start in range(0, 16, 4):
        model = {word | (local << start) for word in model for local in square}
    model = {word | (local << 16) for word in model for local in (0, 2, 3)}
    if actual != model or signed != model:
        raise ValueError('The binary image is not the union of the specified signed cubes')
    return actual


def symmetry_group():
    """Permute the squares and their two-element sides, with optional global duality."""
    def swap(pairs):
        perm = list(IDENTITY)
        for a, b in pairs:
            perm[a], perm[b] = perm[b], perm[a]
        return tuple(perm)

    dual = swap([*((a, a + 2) for a in range(16) if not a & 2), (16, 17)])
    generators = [(swap([(a, a + 1)]), False) for a in range(0, 16, 2)]
    generators.extend((swap([(4 * i + k, 4 * j + k) for k in range(4)]), False)
                      for i, j in combinations(range(4), 2))
    generators.append((dual, True))

    group = set()
    for order in permutations(range(4)):
        for sides in range(256):
            perm = tuple((4 * order[i // 4] + i % 4) ^ (sides >> (i // 2) & 1)
                         for i in range(16)) + (16, 17)
            group.add((perm, False))
            group.add((tuple(dual[i] for i in perm), True))
    return generators, group


def validate_generators(image, generators, group):
    known = {(IDENTITY, False)}
    todo = list(known)
    for perm, dual in generators:
        mapped = {sum(1 << perm[i] for i in edges_in(word ^ (FULL if dual else 0))) for word in image}
        if sorted(perm) != list(IDENTITY) or mapped != image:
            raise ValueError('A claimed symmetry fails on the wide image')
    for perm, dual in todo:
        for left, reflect in generators:
            candidate = tuple(left[i] for i in perm), dual ^ reflect
            if candidate not in known:
                known.add(candidate)
                todo.append(candidate)
    if known != group:
        raise ValueError('The named generators do not yield the claimed group')


def fixed_matchings(active, perm, *, idle_sets=None):
    """Count fixed matchings by taking disjoint whole edge orbits."""
    pending = set(active)
    through = [[] for _ in IDENTITY]
    while pending:
        pair = min(pending)
        orbit = set()
        vertices = 0
        while pair not in orbit:
            orbit.add(pair)
            vertices |= (1 << pair[0]) | (1 << pair[1])
            pair = tuple(sorted((perm[pair[0]], perm[pair[1]])))
        pending.difference_update(orbit)
        if vertices.bit_count() == 2 * len(orbit):
            for v in edges_in(vertices):
                through[v].append((vertices, len(orbit)))

    if idle_sets is not None:
        @cache
        def exact_cover(remaining):
            if not remaining:
                return 1
            v = (remaining & -remaining).bit_length() - 1
            return sum(exact_cover(remaining ^ vertices) for vertices, _ in through[v]
                       if vertices & remaining == vertices)

        totals = [0] * (WIDTH // 2 + 1)
        for idle in idle_sets:
            matched = FULL ^ idle
            totals[matched.bit_count() // 2] += exact_cover(matched)
        return totals

    @cache
    def count(free):
        if not free:
            return (1,)
        v = (free & -free).bit_length() - 1
        totals = list(count(free ^ (1 << v)))
        totals.extend([0] * (free.bit_count() // 2 + 1 - len(totals)))
        for vertices, size in through[v]:
            if vertices & free == vertices:
                for k, n in enumerate(count(free ^ vertices)):
                    totals[k + size] += n
        return tuple(totals)

    return count(FULL)


def burnside(active, generators, group, *, idle_sets=None):
    if idle_sets is not None:
        idle_sets = tuple(idle_sets)
    pending = {perm for perm, _ in group}
    if len(pending) != len(group):
        raise ValueError('The group action by wire permutations is not faithful')
    totals = [0] * 10
    conjugators = [(h, tuple(h.index(i) for i in IDENTITY)) for h, _ in generators]
    while pending:
        representative = min(pending)
        pending.remove(representative)
        orbit = [representative]
        for perm in orbit:
            for h, inverse in conjugators:
                conjugate = tuple(h[perm[i]] for i in inverse)
                if conjugate in pending:
                    pending.remove(conjugate)
                    orbit.append(conjugate)
        for k, n in enumerate(fixed_matchings(active, representative, idle_sets=idle_sets)):
            totals[k] += len(orbit) * n
    if any(n % len(group) for n in totals):
        raise ValueError('The fixed-matching sums are not divisible by the group order')
    return [n // len(group) for n in totals]


def single_sentinel_scopes(prefix):
    scopes = set()
    for v in IDENTITY:
        for sign in (-1, 1):
            kinds = tuple(sign if i == v else 0 for i in IDENTITY)
            gates, tracks, functions = restriction_state(prefix, kinds)
            height = dict.fromkeys(functions, 0)
            for a, b in gates:
                height[a] = height[b] = max(height[a], height[b]) + 1
            scope = 0
            for (a, b), bit in edge_bits(WIDTH).items():
                x, y = tracks[a], tracks[b]
                if x not in functions or y not in functions or max(height[x], height[y]) < len(prefix):
                    continue
                f, g = functions[x], functions[y]
                if f & ~g and g & ~f:
                    scope |= bit
            scopes.add(scope)
    return scopes


def pack_image(image):
    packed = bytearray(1 << (WIDTH - 3))
    for word in image:
        packed[word >> 3] |= 1 << (word & 7)
    return int.from_bytes(packed, 'little')


def packed_layer(states, layer):
    ones = variable_tables(WIDTH)
    for a, b in layer:
        inverted = states & ones[a] & ~ones[b]
        states = (states ^ inverted) | (inverted << ((1 << b) - (1 << a)))
    return states


def packed_augmentable_pairs(states, active):
    active = tuple(active)
    outside = ~states
    ones = variable_tables(WIDTH)
    vertices = {v for edge in active for v in edge}
    high = {v: states & ones[v] for v in vertices}
    low = {v: states & ~ones[v] for v in vertices}
    result = set()
    for a, b in active:
        # Swapping bits a=1 and b=0 adds this offset to the word.
        offset = (1 << b) - (1 << a)
        forward = ((high[a] & low[b]) << offset) & outside
        reverse = ((high[b] & low[a]) >> offset) & outside
        if not forward or not reverse:
            result.add((a, b))
    return result


def augmentable_pairs(image, active):
    """Nonredundant pairs whose comparator preserves the image in some orientation."""
    return packed_augmentable_pairs(pack_image(image), active)


def augmentable_after_layer(states, active, layer):
    """Additional pairs that preserve the actual image of the layer."""
    used = {v for edge in layer for v in edge}
    idle_pairs = [edge for edge in combinations((v for v in IDENTITY if v not in used), 2)
                  if edge in active]
    return packed_augmentable_pairs(packed_layer(states, layer), idle_pairs) if idle_pairs else set()


def earlier_start_transfers(prefix, case, frontier, *, record=None):
    from two_layer_path_shift import transfer_thirds

    (four, six), retained = transfer_thirds(prefix, case, frontier, widths=(4, 6), record=record)
    return four, six, retained


def diamond_prefix(choices):
    realizations = (
        (((0, 1), (2, 3)), ((0, 3), (1, 2))),
        (((0, 2), (1, 3)), ((0, 3), (1, 2))),
        (((0, 3), (1, 2)), ((0, 2), (1, 3))),
    )
    first = tuple((4 * i + a, 4 * i + b) for i, mode in enumerate(choices) for a, b in realizations[mode][0])
    second = tuple((4 * i + a, 4 * i + b) for i, mode in enumerate(choices) for a, b in realizations[mode][1])
    return first + ((16, 17),), second


DIAMOND_SAMPLES = (
    ((2, 2, 2, 2), (115, 1748, 524)),
    ((1, 2, 1, 2), (66, 617, 147)),
    ((0, 0, 1, 2), (18, 198, 46)),
    ((2, 0, 0, 0), (6, 58, 9)),
)


def replay_equivalent_prefixes(image, case, retained, *, record=None):
    def transfer(choices, frontier):
        prefix = diamond_prefix(choices)
        if fastcore.outputs(WIDTH, prefix) != image:
            raise ValueError('A different diamond realization changed the cut-two image')
        four, six, remaining = earlier_start_transfers(prefix, case, frontier, record=record)
        counts = four + six
        by_size = tuple(sum(n for (size, _), n in counts.items() if size == k) for k in (7, 8, 9))
        return remaining, by_size

    for choices, expected in DIAMOND_SAMPLES:
        retained, by_size = transfer(choices, retained)
        if by_size != expected:
            raise ValueError(f'The earlier transfers changed for diamond realization {choices}')
        print(f'Diamond realization {choices} transfers {sum(by_size):,} further thirds, '
              f'with counts by size {by_size}.', flush=True)
    tried = {(0, 0, 0, 0), *(choices for choices, _ in DIAMOND_SAMPLES)}
    others = sorted(set(product(range(3), repeat=4)) - tried, key=lambda choices: (-choices.count(2), choices))
    before = Counter(map(len, retained))
    for choices in others:
        retained, _ = transfer(choices, retained)
    after = Counter(map(len, retained))
    if after != {7: 237, 8: 4656, 9: 950}:
        raise ValueError('The census after all 81 diamond realizations changed')
    print(f'The other {len(others)} realizations transfer {sum((before - after).values()):,} further thirds, '
          f'leaving {dict(sorted(after.items()))} by size.', flush=True)
    return retained


def replay_wide_prefixes(image, case, retained, *, record=None):
    from two_layer_path_shift import transfer_thirds

    choices = ((0, 0, 0, 0), *(choice for choice, _ in DIAMOND_SAMPLES))
    variants = [(choice, diamond_prefix(choice)) for choice in choices]
    if any(fastcore.outputs(WIDTH, prefix) != image for _, prefix in variants):
        raise ValueError('A wide-replay diamond realization changed the cut-two image')
    expected = {8: {7: 178, 8: 3725, 9: 718}, 10: {7: 144, 8: 3213, 9: 516}}
    for width, expected_counts in expected.items():
        for choice, prefix in variants:
            (counts,), retained = transfer_thirds(prefix, case, retained, widths=(width,), record=record)
            by_size = Counter()
            for (size, _), count in counts.items():
                by_size[size] += count
            print(f'{width} wires on diamond realization {choice} transfer {counts.total():,} '
                  f'thirds by size {dict(sorted(by_size.items()))}.', flush=True)
        counts = Counter(map(len, retained))
        if counts != expected_counts:
            raise ValueError(f'The retained census after width {width} changed')
        print(f'After {width} wires, retained thirds by size {dict(sorted(counts.items()))}.', flush=True)
    return retained


def replay_shared_second_prefixes(image, case, retained, *, record=None):
    from two_layer_path_shift import shared_second_transfers

    choices = ((0, 0, 0, 0), *(choice for choice, _ in DIAMOND_SAMPLES))
    extra = (0, 2, 2, 1)
    last = (1, 1, 2, 0)
    variants = {choice: diamond_prefix(choice) for choice in (*choices, extra, last)}
    if any(fastcore.outputs(WIDTH, prefix) != image for prefix in variants.values()):
        raise ValueError('A shared-second replay changed the cut-two image')
    stages = (
        ('n18-r0169', choices, {8: 288, 9: 197}),
        (None, choices[:3], {8: 89, 9: 131}),
        ('n18-r0161', (extra,), {8: 80, 9: 131}),
        (None, choices[3:], {8: 72, 9: 131}),
        ('n18-r0161', (last,), {8: 71, 9: 131}),
    )
    for target, realizations, expected in stages:
        for choice in realizations:
            if not retained:
                break
            counts, retained = shared_second_transfers(variants[choice], case, retained, target_case=target,
                                                       record=record)
            if counts:
                destinations = Counter()
                for (_, destination), count in counts.items():
                    destinations[destination] += count
                print(f'Shared second comparisons on {choice} transfer {counts.total():,} '
                      f'thirds to {dict(sorted(destinations.items()))}.', flush=True)
        by_size = Counter(map(len, retained))
        if by_size != expected:
            raise ValueError(f'The retained census after transfers to {target or "all earlier cases"} changed')
        print(f'Thirds remaining by size after transfers to {target or "all earlier cases"} '
              f'{dict(sorted(by_size.items()))}.', flush=True)
    return retained


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--count-only', action='store_true')
    mode.add_argument('--earlier-starts', action='store_true',
                      help='count third layers transferred to earlier two-layer cover cases')
    mode.add_argument('--equivalent-prefixes', action='store_true',
                      help='also transfer thirds using all 81 verified diamond realizations')
    mode.add_argument('--wide-earlier-starts', action='store_true',
                      help='also replay eight- and ten-wire transfers on five diamond realizations')
    mode.add_argument('--standalone-obligations', type=Path, metavar='OUTPUT',
                      help='write all third branches and their transfer targets for a standalone proof')
    parser.add_argument('--shared-second', action='store_true',
                        help='also apply the shared second comparisons before the rewrite')
    args = parser.parse_args()
    wide = args.wide_earlier_starts or args.standalone_obligations is not None
    shared = args.shared_second or args.standalone_obligations is not None
    earlier = args.earlier_starts or args.equivalent_prefixes or wide
    if args.shared_second and not wide:
        parser.error('--shared-second applies to --wide-earlier-starts')
    row = json.loads(COVER.read_text().splitlines()[CASE])
    if row['case_id'] != 'n18-r0381':
        raise ValueError('The cover case changed')
    prefix = row['layers']
    image = verify_signed_image(prefix)
    active = fastcore.nonredundant(WIDTH, image)
    generators, group = symmetry_group()
    validate_generators(image, generators, group)
    counts = burnside(active, generators, group)
    print(f'{len(image):,} states equal the union of the half-blind images', flush=True)
    print(f'{sum(fixed_matchings(active, IDENTITY)):,} labeled third layers, '
          f'{sum(counts):,} orbits by Burnside counting', flush=True)
    print('Orbits by size', counts, flush=True)
    if args.count_only:
        return

    rest = sorted(group - set(generators))
    Random(18).shuffle(rest)
    representatives = [(), *fastcore.canonical_layers(WIDTH, active, 9, generators + rest)]
    sizes = Counter(map(len, representatives))
    if [sizes[k] for k in range(10)] != counts:
        raise ValueError('The generated representatives disagree with the orbit count')
    scopes = single_sentinel_scopes(prefix)
    bits = edge_bits(WIDTH)
    safe = augmentable_pairs(image, active)
    lower = {*range(0, 16, 4), *range(1, 16, 4), 16}
    expected_safe = {(a, a + 1) for a in range(0, 16, 2)} | {
        (a, b) for a, b in active if (a in lower) != (b in lower) and a // 4 != b // 4
    }
    if safe != expected_safe or len(safe) != 72:
        raise ValueError('The augmentable-pair census changed')
    safe_masks = [(1 << a) | (1 << b) for a, b in safe]
    excluded = Counter()
    maximal = Counter()
    height_two = Counter()
    maximal_after_layer = Counter()
    frontier = []
    packed = pack_image(image)
    active_set = set(active)
    for layer in representatives:
        mask = sum(bits[edge] for edge in layer)
        if any(not mask & scope for scope in scopes):
            excluded[len(layer)] += 1
        used = sum(1 << v for edge in layer for v in edge)
        if all(used & pair for pair in safe_masks):
            maximal[len(layer)] += 1
            if all((a in lower) != (b in lower) for a, b in layer):
                height_two[len(layer)] += 1
            if not augmentable_after_layer(packed, active_set, layer):
                maximal_after_layer[len(layer)] += 1
                if earlier:
                    frontier.append(layer)
    print(f'{sum(excluded.values())} third-layer orbits excluded by D(17), '
          f'with counts by size {dict(sorted(excluded.items()))}')
    if maximal != {7: 894, 8: 10_639, 9: 2_403}:
        raise ValueError('The augmentation-reduced census changed')
    if height_two != {8: 24, 9: 14}:
        raise ValueError('The height-two census after augmentation changed')
    if maximal_after_layer != {7: 874, 8: 10_617, 9: 2_403}:
        raise ValueError('The census after testing the third-layer images changed')
    print(f'{sum(maximal.values()):,} third-layer orbits remain after augmentation, '
          f'with counts by size {dict(sorted(maximal.items()))}')
    print(f'{sum(height_two.values())} of those orbits compare exclusively across the lower and upper roles')
    print(f'{sum(maximal_after_layer.values()):,} orbits remain after testing their own third-layer images')
    if earlier:
        obligations = {}

        def record_transfer(source, third, proof):
            destination, second, replacement, permutation = proof
            if third in obligations:
                raise ValueError('A third matching was transferred twice')
            obligations[third] = dict(third=third, destination=destination, target_layers=(source[0], second, replacement),
                                      output_permutation=permutation)

        record = record_transfer if args.standalone_obligations is not None else None
        transferred, transferred_six, retained = earlier_start_transfers(prefix, row['case_id'], frontier, record=record)
        expected = {
            (7, 'n18-r0169'): 32, (8, 'n18-r0169'): 166,
            (8, 'n18-r0170'): 78,
            (7, 'n18-r0171'): 18, (8, 'n18-r0171'): 546, (9, 'n18-r0171'): 158,
            (7, 'n18-r0346'): 75, (8, 'n18-r0346'): 809, (9, 'n18-r0346'): 214,
        }
        if transferred != expected:
            raise ValueError('The census of replacements into earlier two-layer starts changed')
        expected_six = {
            (7, 'n18-r0161'): 6, (8, 'n18-r0161'): 30, (9, 'n18-r0161'): 3,
            (7, 'n18-r0162'): 1, (8, 'n18-r0162'): 29, (9, 'n18-r0162'): 8,
            (7, 'n18-r0169'): 61, (8, 'n18-r0169'): 377, (9, 'n18-r0169'): 72,
            (7, 'n18-r0170'): 9, (8, 'n18-r0170'): 23,
            (7, 'n18-r0171'): 140, (8, 'n18-r0171'): 241,
            (7, 'n18-r0216'): 8, (8, 'n18-r0216'): 101, (9, 'n18-r0216'): 32,
            (7, 'n18-r0377'): 2, (8, 'n18-r0377'): 1,
        }
        if transferred_six != expected_six:
            raise ValueError('The census of six-wire replacements into earlier starts changed')
        for width, counts in ((4, transferred), (6, transferred_six)):
            for (size, case), count in sorted(counts.items()):
                print(f'{count:,} size-{size} thirds transfer to {case} via {width} wires.')
        if args.equivalent_prefixes or wide:
            retained = replay_equivalent_prefixes(image, row['case_id'], retained, record=record)
        if wide:
            retained = replay_wide_prefixes(image, row['case_id'], retained, record=record)
        if shared:
            retained = replay_shared_second_prefixes(image, row['case_id'], retained, record=record)
        print(f'{len(frontier) - len(retained):,} of {len(frontier):,} thirds transfer to earlier cases.')
        if args.standalone_obligations is not None:
            if set(obligations).intersection(retained) or set(obligations).union(retained) != set(frontier):
                raise ValueError('The standalone obligations do not cover the retained third-layer census')
            result = dict(start=row['case_id'], transfer_targets=list(obligations.values()), direct_thirds=retained)
            args.standalone_obligations.write_text(json.dumps(result) + '\n')


if __name__ == '__main__':
    main()
