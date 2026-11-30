#!/usr/bin/env python3
"""Verify idle-wire augmentation bounds on the entire D(18) two-layer cover."""

import argparse
from collections import Counter
from functools import cache
from itertools import combinations
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from r0381_third_cover import (
    COVER, FULL, WIDTH, augmentable_after_layer, augmentable_pairs, fastcore, pack_image,
    single_sentinel_scopes, validate_generators,
)
from r0381_sparse_thirds import generators
from d17_fifth_intersection import edge_bits
from d17_fourth_compatibility import edges_in
from late_layer_rules import matchings
from two_layer_cover import half_blind_family
from two_layer_path_shift import six_wire_third_replacement, third_replacement
from joint_third_augmentation import joint_third_augmentation


SIGNED_SIZE_FIVE_EXCLUSIONS = {
    'n18-r0009', 'n18-r0011', 'n18-r0045', 'n18-r0046', 'n18-r0047', 'n18-r0048',
    'n18-r0059', 'n18-r0068', 'n18-r0109', 'n18-r0173', 'n18-r0195', 'n18-r0254',
    'n18-r0391',
}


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
            if collect_up_to is None or sentinel <= collect_up_to:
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


def maximal_thirds(image, active, masks):
    """Keep candidates that do not admit augmentation on their third-layer images."""
    states = pack_image(image)
    edges = tuple(edge_bits(WIDTH))
    for mask in masks:
        layer = tuple(edges[i] for i in edges_in(mask))
        if not augmentable_after_layer(states, active, layer):
            yield layer


def screen_flags(screen, mode, records, expected):
    result = subprocess.run([str(screen), mode], input='\n'.join(records), text=True,
                            capture_output=True, check=True)
    flags = result.stdout.strip()
    if len(flags) != expected or set(flags) - {'0', '1'}:
        raise ValueError('The size-five screening program returned an invalid census')
    return tuple(flag == '1' for flag in flags)


def screen_maximal_thirds(screen, image, active, masks):
    edges = tuple(edge_bits(WIDTH))
    layers = [tuple(edges[i] for i in edges_in(mask)) for mask in masks]
    records = [f'{len(image)} {len(active)} {len(layers)}', ' '.join(map(str, image)),
               ' '.join(str(v) for edge in sorted(active) for v in edge)]
    records.extend(' '.join(str(v) for edge in layer for v in edge) for layer in layers)
    flags = screen_flags(screen, '--maximal', records, len(layers))
    sample = list(maximal_thirds(image, active, masks[:2]))
    if sample != [layer for layer, keep in zip(layers[:2], flags[:2]) if keep]:
        raise ValueError('The native and packed augmentation checks disagree')
    return [layer for layer, keep in zip(layers, flags, strict=True) if keep]


def third_symmetries(image):
    group, complete = fastcore.automorphisms(image, WIDTH, maxg=12_500, budget=1_000_000)
    if not complete:
        raise ValueError('The two-layer image symmetry census is incomplete')
    group = set(group)
    validate_generators(image, generators(group), group)
    return group


def third_representatives(image, layers):
    """Cover third-layer candidates by validated two-layer image symmetries."""
    group = third_symmetries(image)
    remaining = set(layers)
    for layer in sorted(layers):
        if layer not in remaining:
            continue
        yield layer
        remaining.difference_update(
            tuple(sorted(tuple(sorted((perm[a], perm[b]))) for a, b in layer)) for perm, _ in group
        )


def check_idle_slices(image, candidates):
    """Count candidates surviving the idle signed slices."""
    sliced = 0
    for layer in candidates:
        used = sum(1 << v for edge in layer for v in edge)
        output = fastcore.apply_layer(WIDTH, image, layer)
        if idle_signed_slice(output, used) is None:
            sliced += 1
    return sliced


def screen_idle_slices(screen, image, candidates):
    records = [str(len(candidates))]
    for layer in candidates:
        used = sum(1 << v for edge in layer for v in edge)
        output = fastcore.apply_layer(WIDTH, image, layer)
        records.append(' '.join(map(str, (len(output), used, *output))))
    flags = screen_flags(screen, '--idle', records, len(candidates))
    sample = tuple(bool(check_idle_slices(image, [layer])) for layer in candidates[:2])
    if flags[:2] != sample:
        raise ValueError('The native and direct idle-slice checks disagree')
    return [layer for layer, keep in zip(candidates, flags, strict=True) if keep]


def compile_size_five_screen(directory):
    screen = directory / 'size-five-screen'
    source = Path(__file__).with_name('size_five_screen.cpp')
    subprocess.run(['c++', '-O3', '-std=c++17', str(source), '-o', str(screen)], check=True)
    return screen


def open_size_five_cases(reductions):
    from rich_size_five_census import RICH_SIZE_FIVE_COUNTS, SCOPED_SIZE_FIVE_COUNTS

    proved = (SIGNED_SIZE_FIVE_EXCLUSIONS | RICH_SIZE_FIVE_COUNTS.keys()
              | SCOPED_SIZE_FIVE_COUNTS.keys() | {'n18-r0002'})
    return sorted((remaining, case) for case, _, remaining in reductions if remaining and case not in proved)


def replay(args, screen):
    counts = Counter()
    exceptions = {}
    by_size_five = []
    idle_slices = {}
    size_five_orbits = []
    idle_orbits = []
    replacement_orbits = []
    joint_orbits = []
    six_wire_orbits = []
    orbit_replay = args.size_five_orbits or args.idle_orbits
    for row in map(json.loads, COVER.read_text().splitlines()):
        prefix = row['layers']
        image = fastcore.outputs(WIDTH, prefix)
        active = set(fastcore.nonredundant(WIDTH, image))
        pairs = augmentable_pairs(image, active)
        minimum = (WIDTH - maximum_idle_size(pairs) + 1) // 2
        counts[minimum] += 1
        if (args.size_five or args.idle_slices or orbit_replay) and minimum <= 5:
            collection_limit = None if orbit_replay else args.idle_slices
            census, candidates = size_five_counts(prefix, active, pairs, collection_limit)
            by_size_five.append(census)
            inspect_slices = 0 < census[2] <= args.idle_slices
            if candidates and (orbit_replay or inspect_slices):
                maximal = (screen_maximal_thirds(screen, image, active, candidates) if orbit_replay
                           else list(maximal_thirds(image, active, candidates)))
                if orbit_replay:
                    representatives = list(third_representatives(image, maximal))
                    size_five_orbits.append((len(maximal), len(representatives)))
                    suffix = ''
                    if args.idle_orbits:
                        remaining = screen_idle_slices(screen, image, representatives)
                        idle_orbits.append(len(remaining))
                        suffix = f', with {len(remaining):,} after idle signed slices'
                        if args.replacement_orbits and remaining:
                            witness = third_replacement(prefix, image)
                            undominated = [layer for layer in remaining if witness(layer) is None]
                            replacement_orbits.append((row['case_id'], len(remaining), len(undominated)))
                            suffix += f' and {len(undominated):,} after one-layer replacements'
                            if args.joint_orbits and undominated:
                                augment = joint_third_augmentation(image)
                                kept = [layer for layer in undominated if augment(layer) is None]
                                joint_orbits.append((row['case_id'], len(undominated), len(kept)))
                                suffix += f' and {len(kept):,} after paired augmentations'
                                if args.six_wire_orbits and kept:
                                    replace = six_wire_third_replacement(prefix, image)
                                    reduced = sum(replace(layer) is None for layer in kept)
                                    six_wire_orbits.append((row['case_id'], len(kept), reduced))
                                    suffix += f' and {reduced:,} after six-wire replacements'
                    print(f"{row['case_id']} has {len(maximal):,} maximal candidates in "
                          f"{len(representatives):,} symmetry classes{suffix}.", flush=True)
                if inspect_slices:
                    idle_slices[row['case_id']] = census[2], len(maximal), check_idle_slices(image, maximal)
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
    if size_five_orbits:
        maximal, representatives = map(sum, zip(*size_five_orbits))
        open_cases = sum(count > 0 for count, _ in size_five_orbits)
        if (maximal, representatives, open_cases) != (142_663, 12_974, 106):
            raise ValueError('The maximal size-five orbit census changed')
        print(f'{maximal:,} labelled maximal thirds give {representatives:,} symmetry classes '
              f'across {open_cases} two-layer cases.')
    if idle_orbits:
        remaining = sum(idle_orbits)
        closed = idle_orbits.count(0)
        if (remaining, closed) != (6_089, 50):
            raise ValueError('The size-five idle-orbit census changed')
        print(f'{remaining:,} size-five representatives pass the idle signed slices. '
              f'Among the 107 starting cases, {closed} have no size-five candidate left.')
    if replacement_orbits:
        before, after = map(sum, zip(*(row[1:] for row in replacement_orbits), strict=True))
        closed = {case for case, _, remaining in replacement_orbits if not remaining}
        additional = closed - SIGNED_SIZE_FIVE_EXCLUSIONS
        print(f'One-layer replacements reduce {before:,} size-five representatives to {after:,}.')
        print(f'{len(additional)} further two-layer cases require at least six third comparisons.')
        print('Cases newly closed at size five', ', '.join(sorted(additional)))
    if joint_orbits:
        before, after = map(sum, zip(*(row[1:] for row in joint_orbits), strict=True))
        closed = {case for case, _, remaining in joint_orbits if not remaining}
        additional = closed - SIGNED_SIZE_FIVE_EXCLUSIONS
        print(f'Paired augmentations reduce {before:,} size-five representatives to {after:,}.')
        pending = [row[1:] for row in joint_orbits if row[0] not in SIGNED_SIZE_FIVE_EXCLUSIONS]
        if pending:
            before, after = map(sum, zip(*pending, strict=True))
            print(f'They reduce {before:,} representatives to {after:,} in cases open after the signed replays.')
        print(f'{len(additional)} further two-layer cases require at least six third comparisons.')
        print('Cases newly closed at size five by paired augmentations', ', '.join(sorted(additional)))
    if six_wire_orbits:
        before, after = map(sum, zip(*(row[1:] for row in six_wire_orbits), strict=True))
        print(f'Six-wire replacements reduce {before:,} size-five representatives to {after:,}.')
        open_cases = open_size_five_cases(six_wire_orbits)
        print(f'{sum(counts.values()) - len(open_cases)} of {sum(counts.values())} two-layer cases '
              'can begin at size six or higher.')
        for remaining, case in open_cases:
            print(f'{case} has {remaining:,} size-five representatives still to prove.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--size-five', action='store_true', help='count labelled size-five survivors')
    parser.add_argument('--idle-slices', type=int, default=0, metavar='MAX',
                        help='test idle signed slices in cases with at most MAX size-five candidates')
    parser.add_argument('--size-five-orbits', action='store_true',
                        help='replay actual-image augmentation and symmetry reduction on all size-five candidates')
    parser.add_argument('--idle-orbits', action='store_true',
                        help='apply idle signed slices after the full size-five symmetry reduction')
    parser.add_argument('--replacement-orbits', action='store_true',
                        help='also apply one-layer replacements to the size-five representatives')
    parser.add_argument('--joint-orbits', action='store_true',
                        help='also check two idle comparisons for joint augmentation')
    parser.add_argument('--six-wire-orbits', action='store_true',
                        help='also check whether two comparisons can grow to three on six wires')
    args = parser.parse_args()
    args.joint_orbits |= args.six_wire_orbits
    args.replacement_orbits |= args.joint_orbits
    args.idle_orbits |= args.replacement_orbits
    if args.idle_slices < 0:
        parser.error('--idle-slices must be nonnegative')
    if not (args.size_five_orbits or args.idle_orbits):
        replay(args, None)
        return
    with TemporaryDirectory(prefix='d18-size-five-') as temporary:
        replay(args, compile_size_five_screen(Path(temporary)))


if __name__ == '__main__':
    main()
