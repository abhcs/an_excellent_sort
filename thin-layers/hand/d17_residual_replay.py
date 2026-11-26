#!/usr/bin/env python3
"""Check smaller-width transfers for the saved D(17) exceptional families."""

import argparse
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from component_clauses import fourth_clauses
from d17_component_replay import replay_case, replay_cases
from d17_fifth_intersection import checked_prefix, verify_intersection
from diamond_block_replay import run_prefix
from diamond_classes import check_map, fastcore, group_images, mapped_image
from diamond_slice_discover import check_signed
from diamond_slice_replay import check_layers, check_premise, digest, propagate
from late_layer_rules import d17_frontier, schedules, selected_matchings
from prefix_compression import HAND, restriction_state, restrictions


RESULTS = HAND.parent / 'results'
ARCHIVE = RESULTS / 'd17-residual-covers.json.gz'
CUTS = RESULTS / 'd17-residual-cut11.json.gz'
EXTRA_CUTS = RESULTS / 'd17-residual-extra-cut11.json.gz'
ALTERNATE_CUTS = RESULTS / 'd17-residual-alternate-cut11.json.gz'
PROFILES_12 = ((3, 4, 3), (3, 3, 4))
PROFILES_11 = ((2, 3, 3), (3, 2, 3), (3, 3, 2))
SEVEN_LAYER_PROFILES = {9: ((3, 3), (2, 4)), 10: ((4, 4),), 11: ((5, 5),)}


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


def width11_references(records):
    sources = {}
    for case, prefix in records:
        if case in sources or len(prefix) != 3:
            raise ValueError(f'Invalid width-11 reference {case}')
        for layer in prefix:
            endpoints = [wire for edge in layer for wire in edge]
            if len(endpoints) != len(set(endpoints)) or any(not 0 <= a < b < 11 for a, b in layer):
                raise ValueError(f'Invalid matching in width-11 reference {case}')
        sources[case] = prefix
    return sources


def verify_width11(records, refs, profiles=PROFILES_11):
    sources = width11_references(records['refs'])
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


def verify_wide_slices(records, prefixes, sources, width, ambient=14):
    keys = sorted(sources)
    templates = [(width, sources[case]) for case in keys]
    indexes = {case: i for i, case in enumerate(keys)}
    seen = set()
    for labels, case, real, fixed, dual, permutation in records:
        key = tuple(labels) if isinstance(labels, list) else labels
        if (key in seen or not 0 < real < 1 << ambient or not 0 <= fixed < 1 << ambient or real & fixed
                or real.bit_count() != width or type(dual) is not bool
                or sorted(permutation) != list(range(width))):
            raise ValueError(f'Invalid width-{ambient} cut witness at {key}')
        image = fastcore.outputs(ambient, prefixes[key])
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


def verify_cut_premise(width, layers, depth):
    if depth == 8 and width in (9, 11):
        check_premise(layers, width)
        return
    if depth == 7 and width in SEVEN_LAYER_PROFILES and len(layers) <= 2:
        check_layers(layers, set(range(width)))
        if any(all(len(layer) <= cap for layer, cap in zip(layers, profile))
               for profile in SEVEN_LAYER_PROFILES[width]):
            return
    raise ValueError(f'No depth-{depth} cut premise applies to the width-{width} template {layers}')


def verify_replayed_templates(templates, depths, records):
    expected = {}
    for template, *counts in records:
        if (type(template) is not int or not 0 <= template < len(templates) or template in expected
                or len(counts) != 5 or any(type(count) is not int or count < 0 for count in counts)):
            raise ValueError(f'Invalid suffix record for template {template}')
        expected[template] = counts
    if expected.keys() != {index for index, depth in enumerate(depths) if depth == 9}:
        raise ValueError('Every depth-nine template needs its own suffix refutation')
    if not expected:
        return

    with TemporaryDirectory() as temp:
        binary = Path(temp) / 'tokcore2'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(binary)], check=True)

        def replay(template):
            width, layers = templates[template]
            layers = checked_prefix(width, layers)
            clauses = fourth_clauses(width, layers[:3], layers[3])
            out = run_prefix(binary, layers, idle=True, channels=width,
                             component_clauses=clauses, projected=True)
            if len(out) < 7 or out[6] != 'none':
                raise ValueError(f'Narrow template {template} did not refute the suffix')
            return [template, *map(int, out[1:6])]

        for template, *counts in replay_cases(replay, sorted(expected), 4):
            if counts != expected[template]:
                raise ValueError(f'Narrow suffix counts changed for template {template}')
    print(f'{len(expected):,} narrow templates refuted by suffix replay', flush=True)


def verify_fifth_intersections(prefixes, classes, images, records):
    rows = {}
    for case, start, witnesses, tails in records:
        if not 0 <= case < len(images) or case in rows or not witnesses:
            raise ValueError(f'Invalid fifth-matching intersection for class {case}')
        rows[case] = start, witnesses, tails
    if rows:
        with TemporaryDirectory() as temp:
            binary = Path(temp) / 'tokcore2'
            subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(binary)], check=True)

            def replay(case):
                representative, fourth = classes[case]['representative']
                prefix = [*prefixes[representative], fourth]
                verify_intersection(binary, prefix, images[case], *rows[case])

            for _ in replay_cases(replay, sorted(rows), 4):
                pass
        print(f'{len(rows):,} fourth-image classes excluded by fifth-matching intersections', flush=True)
    return rows.keys()


def verify_sorters(prefixes, classes, covered, records):
    sorted_words = {(1 << 11) - (1 << i) for i in range(12)}
    references = set()
    seen = set()
    for case, suffix in records:
        if not 0 <= case < len(classes) or case in covered or case in seen or len(suffix) != 5:
            raise ValueError(f'Invalid positive completion for class {case}')
        for layer in suffix:
            check_layers([layer], set(range(11)))
            if any(a >= b for a, b in layer):
                raise ValueError(f'Invalid comparator orientation in completion {case}')
        representative, fourth = classes[case]['representative']
        if fastcore.outputs(11, [*prefixes[representative], fourth, *suffix]) != sorted_words:
            raise ValueError(f'Positive completion {case} did not sort all binary inputs')
        seen.add(case)
        references.update(rep for rep, *_ in [classes[case]['representative'], *classes[case]['members']])
    if references:
        print(f'Positive depth-nine completions at width-11 references {sorted(references)}', flush=True)
    return references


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
    depths = library.get('template_depths', [8] * len(templates))
    if len(depths) != len(templates):
        raise ValueError('Width-11 cut templates and depths have different lengths')
    for (width, layers), depth in zip(templates, depths):
        if depth != 9:
            verify_cut_premise(width, layers, depth)
    verify_replayed_templates(templates, depths, library.get('replayed_templates', ()))
    seen = set()
    cut_counts = Counter()
    for case, template, real, fixed, dual, permutation in library['binary']:
        if (case in seen or not 0 <= case < len(classes) or not 0 <= template < len(templates)
                or not 0 < real < 1 << 11 or not 0 <= fixed < 1 << 11 or real & fixed
                or real.bit_count() != templates[template][0] or type(dual) is not bool
                or sorted(permutation) != list(range(real.bit_count()))):
            raise ValueError(f'Invalid width-11 cut witness for class {case}')
        check_signed(set(images[case]), templates, (template, real, fixed, dual, permutation))
        seen.add(case)
        cut_counts[depths[template], real.bit_count()] += 1
    excluded = sum(1 + len(classes[case]['members']) for case in seen)
    print(f'{len(seen):,} of {len(classes):,} width-11 fourth image classes excluded by signed cuts', flush=True)
    print(f'{excluded:,} fourth matchings excluded by those classes', flush=True)
    for (depth, width), count in sorted(cut_counts.items()):
        print(f'  {width} wires, depth {depth}: {count:,}', flush=True)
    seen.update(verify_fifth_intersections(prefixes, classes, images, library.get('fifth_intersections', ())))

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
    if replay_jobs and library['replay']:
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
    positive = verify_sorters(prefixes, classes, covered, library.get('known_sorters', ()))
    pending = set(range(len(classes))) - covered
    matchings = sum(1 + len(classes[case]['members']) for case in pending)
    print(f'{len(pending):,} classes accounting for {matchings:,} fourth matchings remain', flush=True)
    print(f'{len(pending - linked):,} terminal images remain', flush=True)
    open_refs = {rep for i in pending for rep, *_ in [classes[i]['representative'], *classes[i]['members']]}
    closed_refs = prefixes.keys() - open_refs
    print(f'{len(closed_refs):,} width-11 references are closed', flush=True)
    return closed_refs, positive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=ARCHIVE)
    parser.add_argument('--frontier', action='store_true', help='also recount the width-11 fourth matchings')
    parser.add_argument('--cuts', action='store_true', help='also verify the width-11 fourth-image cuts')
    parser.add_argument('--extra-cuts', action='store_true', help='verify fourth-image cuts for the extra references')
    parser.add_argument('--alternate-cuts', action='store_true',
                        help='verify fourth-image cuts for the four new alternative references')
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
    alternatives13 = data.get('width13_alternatives', ())
    verify_wide_slices(alternatives13, dict(enumerate(width13)), width11, 11, ambient=13)
    direct13 = set(data.get('width13_direct', ()))
    for parent in sorted(direct13):
        if not 0 <= parent < len(width13) or d17_frontier((13, width13[parent], True))[1]:
            raise ValueError(f'Width-13 parent {parent} does not close by the fourth-layer rules')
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
    alternative_refs = width11_references(data.get('wide_alternative_refs', ()))
    if alternative_refs.keys() & (width11.keys() | extra.keys()):
        raise ValueError('Alternative width-11 references must have distinct indices')
    alternatives = data.get('wide_alternatives', ())
    alternate_parents = verify_wide_slices(alternatives, width14, width11 | extra | alternative_refs, 11)
    if not alternate_parents <= width14.keys():
        raise ValueError('An alternative transfer has no corresponding width-14 parent')
    if alternatives:
        print(f'{len(alternate_parents):,} width-14 parents have alternative signed transfers', flush=True)
    if args.frontier or args.cuts or args.replay:
        candidates = {rep: d17_frontier((11, prefix, True))[1] for rep, prefix in width11.items()}
        print(f'{sum(map(bool, candidates.values())):,} width-11 cases survive with '
              f'{sum(mask.bit_count() for mask in candidates.values()):,} fourth matchings', flush=True)
        if args.cuts or args.replay:
            closed, _ = verify_fourth_cuts(width11, candidates, CUTS, args.replay)
            closed12 = {parent for parent, case, *_ in data['width11']['links'] if case in closed}
            closed13 = {parent for parent, case, *_ in data['width13']['links'] if case in closed12} | direct13
            closed13.update(parent for parent, case, *_ in alternatives13 if case in closed)
            closed14 = {tuple(parent) for parent, case, *_ in data['wide_slices'] if case in closed}
            closed14.update(tuple(parent) for parent, case, *_ in alternatives if case in closed)
            print(f'The first reference family and direct rules close {len(closed13):,} width-13 '
                  f'and {len(closed14):,} width-14 parents', flush=True)
    if args.extra_cuts:
        candidates = {rep: d17_frontier((11, prefix, True))[1] for rep, prefix in extra.items()}
        print(f'{sum(mask.bit_count() for mask in candidates.values()):,} fourth matchings '
              f'for the {len(extra):,} extra width-11 references', flush=True)
        closed, positive = verify_fourth_cuts(extra, candidates, EXTRA_CUTS, args.replay)
        count14 = sum(case in closed for _, case, *_ in data['wide11_slices'])
        print(f'The extra reference family closes {count14:,} width-14 parents', flush=True)
        if positive:
            affected = {tuple(key) for key, case, *_ in data['wide11_slices'] if case in positive}
            repaired = {tuple(key) for key, case, *_ in alternatives if case not in positive} & affected
            diamond = sum(root == 0 for root, _ in affected)
            print(f'{len(affected):,} width-14 parents use a positive reference, including {diamond} diamond starts',
                  flush=True)
            print(f'{len(repaired):,} of those parents have checked transfers to another reference', flush=True)
    elif args.frontier:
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
    if args.alternate_cuts:
        candidates = {rep: d17_frontier((11, prefix, True))[1] for rep, prefix in alternative_refs.items()}
        print(f'{sum(mask.bit_count() for mask in candidates.values()):,} fourth matchings '
              f'for the {len(alternative_refs):,} new alternative references', flush=True)
        verify_fourth_cuts(alternative_refs, candidates, ALTERNATE_CUTS, args.replay)


if __name__ == '__main__':
    main()
