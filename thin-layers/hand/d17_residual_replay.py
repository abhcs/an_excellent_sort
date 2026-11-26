#!/usr/bin/env python3
"""Check smaller-width transfers for the saved D(17) exceptional families."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from d17_component_replay import replay_case, replay_cases
from diamond_classes import check_map, fastcore, group_images, mapped_image
from diamond_slice_discover import check_signed
from diamond_slice_replay import check_premise, digest, propagate
from late_layer_rules import d17_frontier, schedules, selected_matchings
from prefix_compression import HAND, restriction_state, restrictions


RESULTS = HAND.parent / 'results'
ARCHIVE = RESULTS / 'd17-residual-covers.json.gz'
CUTS = RESULTS / 'd17-residual-cut11.json.gz'
PROFILES_12 = ((3, 4, 3), (3, 3, 4))
PROFILES_11 = ((2, 3, 3), (3, 2, 3), (3, 3, 2))


def exceptional(prefix):
    """Each signed track from layer one misses a full later layer."""
    later = [(len(layer), {a: b for edge in layer for a, b in (edge, edge[::-1])})
             for layer in prefix[1:]]
    for low, high in prefix[0]:
        for wire, route in ((low, min), (high, max)):
            for size, mates in later:
                if wire in mates:
                    wire = route(wire, mates[wire])
                elif size == 5:
                    break
            else:
                return False
    return True


def saved_width14_prefixes():
    first = json.loads((RESULTS / 'l2classes_14_5.json').read_text())['L1']
    result = {}
    with (RESULTS / 'exceptional_census_14_5.jsonl').open() as rows:
        for row in map(json.loads, rows):
            if not row['exceptional']:
                continue
            second = row['L2']
            image = fastcore.outputs(14, [first, second])
            symmetries, _ = fastcore.automorphisms(image, 14, maxg=500)
            thirds = fastcore.canonical_layers(14, fastcore.nonredundant(14, image), 5, symmetries)
            if len(image) != row['X'] or len(thirds) != row['children']:
                raise ValueError(f"Canonical children changed for root {row['case']}")
            for index in row['exceptional']:
                prefix = [first, second, thirds[index]]
                key = row['case'], index
                if key in result or not exceptional(prefix):
                    raise ValueError(f'Invalid saved exceptional child {key}')
                result[key] = prefix
    return result


def checked_gates(prefix, signs, reals):
    width = max((w for layer in prefix for edge in layer for w in edge), default=-1) + 1
    if (len(signs) < width or signs.count(0) != reals
            or any(type(sign) is not int or sign not in (-1, 0, 1) for sign in signs)):
        raise ValueError('Invalid signed restriction')
    return restriction_state(prefix, signs)[0]


def fits(gates, width, profiles):
    return any(next(schedules(gates, width, profile), None) is not None for profile in profiles)


def normalized_residual(prefix, signs):
    """Return the residual in three original slots and its final wire map."""
    reals = [wire for wire, sign in enumerate(signs) if not sign]
    positions = {wire: i for i, wire in enumerate(reals)}
    end = 0
    layers = []
    for depth in range(1, len(prefix) + 1):
        gates, _, _ = restriction_state(prefix[:depth], signs)
        row = []
        for a, b in gates[end:]:
            if positions[a] > positions[b]:
                positions[a], positions[b] = positions[b], positions[a]
            row.append((positions[a], positions[b]))
        layers.append(sorted(row))
        end = len(gates)
    return layers, [positions[wire] for wire in reals]


def verify_map(width, source, target, permutation, dual):
    if sorted(permutation) != list(range(width)) or type(dual) is not bool:
        raise ValueError('Invalid wire map')
    if not check_map(source, target, permutation, dual):
        raise ValueError('Wire map does not identify the exact binary images')


def verify_width13(records, prefixes):
    refs = {}
    anchors = {}
    images = {}
    for case, parent, signs in records['refs']:
        if not 0 <= parent < len(prefixes) or len(signs) != 13:
            raise ValueError(f'Invalid width-12 reference {case}')
        gates = checked_gates(prefixes[parent], signs, 12)
        if case in refs or not fits(gates, 13, PROFILES_12):
            raise ValueError(f'Invalid width-12 reference {case}')
        refs[case], anchors[case] = normalized_residual(prefixes[parent], signs)
        images[case] = fastcore.outputs(12, refs[case])

    seen = set()
    for parent, case, signs, mapping, dual in records['links']:
        gates = checked_gates(prefixes[parent], signs, 12)
        if parent in seen or len(signs) != 13 or not fits(gates, 13, PROFILES_12):
            raise ValueError(f'Invalid width-13 transfer {parent}')
        if sorted(mapping) != list(range(12)):
            raise ValueError('Invalid residual wire map')
        source, positions = normalized_residual(prefixes[parent], signs)
        inverse = sorted(range(12), key=positions.__getitem__)
        permutation = [anchors[case][mapping[i]] for i in inverse]
        verify_map(12, fastcore.outputs(12, source), images[case], permutation, dual)
        seen.add(parent)
    if seen != set(range(len(prefixes))):
        raise ValueError('The width-13 transfer misses saved cases')
    return refs


def verify_width11(records, refs, profiles=PROFILES_11):
    sources = {}
    for case, prefix in records['refs']:
        if case in sources or len(prefix) != 3:
            raise ValueError(f'Invalid width-11 reference {case}')
        for layer in prefix:
            endpoints = [wire for edge in layer for wire in edge]
            if len(endpoints) != len(set(endpoints)) or any(not 0 <= a < b < 11 for a, b in layer):
                raise ValueError(f'Invalid matching in width-11 reference {case}')
        sources[case] = prefix
    images = {case: fastcore.outputs(11, prefix) for case, prefix in sources.items()}
    seen = set()
    for parent, case, signs, mapping, dual in records['links']:
        gates = checked_gates(refs[parent], signs, 11)
        if parent in seen or len(signs) != 12 or not fits(gates, 12, profiles):
            raise ValueError(f'Invalid transfer to width 11 for reference {parent}')
        source, _ = normalized_residual(refs[parent], signs)
        verify_map(11, fastcore.outputs(11, source), images[case], mapping, dual)
        seen.add(parent)
    if seen != refs.keys():
        raise ValueError('Some width-12 references have no width-11 transfer')
    return sources


def verify_width14(records, prefixes):
    counts = Counter()
    seen = set()
    for labels, one_sentinel, transfers in records:
        key = tuple(labels)
        prefix = prefixes[key]
        if key in seen:
            raise ValueError(f'Duplicate width-14 case {key}')
        seen.add(key)
        if one_sentinel is not None:
            if len(one_sentinel) != 14 or not fits(checked_gates(prefix, one_sentinel, 13), 14, ((4, 4, 4),)):
                raise ValueError(f'Invalid width-13 restriction at {key}')
            counts[13, (4, 4, 4)] += 1
        profiles = set()
        for cap, signs in transfers:
            cap = tuple(cap)
            if (cap in profiles or cap not in ((3, 3, 3), *PROFILES_12, (3, 4, 4)) or len(signs) != 14
                    or not fits(checked_gates(prefix, signs, 12), 14, (cap,))):
                raise ValueError(f'Invalid width-12 restriction at {key}')
            profiles.add(cap)
            counts[12, cap] += 1
        if (3, 4, 4) not in profiles:
            raise ValueError(f'Missing width-12 target for {key}')
    if seen != prefixes.keys():
        raise ValueError('The width-14 transfer misses saved cases')
    return counts


def verify_wide_slices(records, prefixes, sources, width):
    keys = sorted(sources)
    templates = [(width, sources[case]) for case in keys]
    indexes = {case: i for i, case in enumerate(keys)}
    seen = set()
    for labels, case, real, fixed, dual, permutation in records:
        key = tuple(labels)
        if (key in seen or not 0 < real < 1 << 14 or not 0 <= fixed < 1 << 14 or real & fixed
                or real.bit_count() != width or type(dual) is not bool
                or sorted(permutation) != list(range(width))):
            raise ValueError(f'Invalid width-14 cut witness at {key}')
        image = fastcore.outputs(14, prefixes[key])
        check_signed(image, templates, (indexes[case], real, fixed, dual, permutation))
        seen.add(key)
    return seen


def width12_references(records, prefixes):
    refs = {}
    for case, key, signs in records:
        prefix = prefixes[tuple(key)]
        if case in refs or len(signs) != 14 or not fits(checked_gates(prefix, signs, 12), 14, ((3, 4, 4),)):
            raise ValueError(f'Invalid width-12 reference {case}')
        refs[case], _ = normalized_residual(prefix, signs)
    return refs


def verify_fourth_cuts(prefixes, candidates, path, replay_jobs=0):
    frontiers = [{'representative': rep, 'fourths': list(selected_matchings(11, mask))}
                 for rep, mask in candidates.items() if mask]
    _, grouped, _ = group_images(frontiers, prefixes, 11)
    classes = [row for row, _ in grouped]
    images = [image for _, image in grouped]
    with gzip.open(path, 'rt') as stream:
        library = json.load(stream)
    if library['class_digest'] != digest(classes):
        raise ValueError('The width-11 class order differs from the cut archive')
    templates = library['templates']
    for width, layers in templates:
        if width not in (9, 11):
            raise ValueError('Unexpected width in the width-11 cut archive')
        check_premise(layers, width)
    seen = set()
    for case, template, real, fixed, dual, permutation in library['binary']:
        if (case in seen or not 0 <= case < len(classes) or not 0 <= template < len(templates)
                or not 0 < real < 1 << 11 or not 0 <= fixed < 1 << 11 or real & fixed
                or real.bit_count() != templates[template][0] or type(dual) is not bool
                or sorted(permutation) != list(range(real.bit_count()))):
            raise ValueError(f'Invalid width-11 cut witness for class {case}')
        check_signed(set(images[case]), templates, (template, real, fixed, dual, permutation))
        seen.add(case)
    excluded = sum(1 + len(classes[case]['members']) for case in seen)
    print(f'{len(seen):,} of {len(classes):,} width-11 fourth image classes excluded by signed cuts', flush=True)
    print(f'{excluded:,} fourth matchings excluded by those classes', flush=True)

    reverse = defaultdict(list)
    linked = set()
    for target, source, dual, permutation in library['inclusions']:
        if (target in linked or not 0 <= target < len(classes) or not 0 <= source < len(classes)
                or type(dual) is not bool or sorted(permutation) != list(range(11))
                or not mapped_image(images[source], permutation, dual) < set(images[target])):
            raise ValueError(f'Invalid strict inclusion for class {target}')
        linked.add(target)
        reverse[source].append(target)
    print(f'{len(linked):,} classes link to strictly smaller fourth images', flush=True)
    if replay_jobs:
        expected = {}
        for case, *counts in library['replay']:
            if (case in expected or not 0 <= case < len(classes) or len(counts) != 5
                    or any(type(count) is not int or count < 0 for count in counts)):
                raise ValueError(f'Invalid width-11 replay record for class {case}')
            expected[case] = counts
        with TemporaryDirectory() as temp:
            binary = Path(temp) / 'tokcore2'
            subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(binary)], check=True)

            def replay(case):
                return replay_case(binary, 11, prefixes, classes, case, projected=True)

            for case, *counts in replay_cases(replay, sorted(expected), replay_jobs):
                if counts != expected[case]:
                    raise ValueError(f'Replay counts changed for width-11 class {case}')
        seen.update(expected)
        print(f'{len(expected):,} suffix refutations replayed', flush=True)
    covered = propagate(seen, reverse)
    pending = set(range(len(classes))) - covered
    print(f'{len(pending - linked):,} terminal images remain', flush=True)
    open_refs = {rep for i in pending for rep, *_ in [classes[i]['representative'], *classes[i]['members']]}
    print(f'{len(prefixes.keys() - open_refs):,} width-11 references are closed', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=ARCHIVE)
    parser.add_argument('--frontier', action='store_true', help='also recount the width-11 fourth matchings')
    parser.add_argument('--cuts', action='store_true', help='also verify the width-11 fourth-image cuts')
    parser.add_argument('--replay', type=int, metavar='JOBS', default=0,
                        help='also verify the saved suffix refutations with this many workers')
    args = parser.parse_args()
    if args.replay < 0:
        parser.error('Expected a nonnegative replay worker count')
    with gzip.open(args.archive, 'rt') as stream:
        data = json.load(stream)
    width13 = json.loads((HAND / 'exconly_13_4.json').read_text())['reps']
    refs = verify_width13(data['width13'], width13)
    width11 = verify_width11(data['width11'], refs)
    print(f'{len(width13):,} width-13 cases transfer through {len(refs):,} width-12 references '
          f'to {len(width11):,} width-11 cases', flush=True)
    width14 = saved_width14_prefixes()
    counts = verify_width14(data['width14'], width14)
    print(f'{len(width14):,} width-14 cases have these checked restrictions', flush=True)
    for (width, cap), count in sorted(counts.items()):
        print(f'  {width} wires, profile {cap}: {count:,}', flush=True)
    covered = verify_wide_slices(data['wide_slices'], width14, width11, 11)
    smaller = width12_references(data['wide12_refs'], width14)
    covered12 = verify_wide_slices(data['wide12_slices'], width14, smaller, 12)
    extra = verify_width11(data['width11_extra'], smaller, ((3, 3, 3),))
    covered11_extra = verify_wide_slices(data['wide11_slices'], width14, extra, 11)
    if (covered & covered12 or covered | covered12 != width14.keys() or covered11_extra != covered12
            or width11.keys() & extra.keys()):
        raise ValueError('The shared residual cover does not partition the widest family')
    narrow = {tuple(labels) for labels, one_sentinel, transfers in data['width14']
              if one_sentinel is not None or any(cap == [3, 3, 3] for cap, _ in transfers)}
    if not narrow <= covered:
        raise ValueError('The shared width-11 cover is missing a previously recorded transfer')
    print(f'{len(covered):,} width-14 images have signed cuts to the same width-11 cases', flush=True)
    print(f'{len(covered12):,} other width-14 images transfer through {len(smaller):,} width-12 references '
          f'to {len(extra):,} extra width-11 cases', flush=True)
    if args.frontier or args.cuts or args.replay:
        candidates = {rep: d17_frontier((11, prefix, True))[1] for rep, prefix in width11.items()}
        print(f'{sum(map(bool, candidates.values())):,} width-11 cases survive with '
              f'{sum(mask.bit_count() for mask in candidates.values()):,} fourth matchings', flush=True)
        if args.cuts or args.replay:
            verify_fourth_cuts(width11, candidates, CUTS, args.replay)
    if args.frontier:
        buckets = set()
        fourths = 0
        for prefix in extra.values():
            _, mask = d17_frontier((11, prefix, True))
            fourths += mask.bit_count()
            image = fastcore.outputs(11, prefix)
            layers = list(selected_matchings(11, mask))
            buckets.update((size, key) for size, _, _, key in fastcore.child_keys(11, image, layers))
        print(f'{fourths:,} fourths for the extra width-11 cases occupy at least {len(buckets):,} image classes',
              flush=True)


if __name__ == '__main__':
    main()
