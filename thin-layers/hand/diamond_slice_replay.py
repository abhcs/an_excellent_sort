#!/usr/bin/env python3
"""Check signed cut witnesses and replay residual diamond fourths without SAT."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from functools import cache
import gzip
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from diamond_block_replay import CASES, CHANNELS, check_coverage, run_prefix
from diamond_classes import fastcore
from diamond_frontier import HAND, convex, third_orders, variable_tables
from late_layer_rules import FourthMatchings


ARTIFACTS = HAND.parent / 'results'
WITNESSES = ARTIFACTS / 'diamond-cut-slices.json'
ARCHIVE = ARTIFACTS / 'diamond-prefix-lrat'
CAPS = {9: 2, 11: 4, 12: 5, 13: 6}
FULL = (1 << CHANNELS) - 1


def case_key(index, layer):
    return index, tuple(map(tuple, layer))


def digest(classes):
    canonical = json.dumps([row['representative'] for row in classes], separators=(',', ':'))
    return sha256(canonical.encode()).hexdigest()


def check_layers(layers, reals):
    if len(layers) > 3:
        raise ValueError('A cut replacement uses more than three layers')
    for layer in layers:
        wires = [wire for edge in layer for wire in edge]
        if (any(len(edge) != 2 for edge in layer)
                or len(wires) != len(set(wires)) or not set(wires) <= reals):
            raise ValueError(f'Invalid replacement layer {layer}')


def check_premise(layers, width):
    check_layers(layers, set(range(width)))
    counts = tuple(map(len, layers))
    if width not in CAPS or any(count > CAPS[width] for count in counts):
        raise ValueError(f'No recorded lower bound applies to width {width} and profile {counts}')


def poset_rule(witness, orders):
    branch, real, layers = witness
    reals = [wire for wire in range(CHANNELS) if real >> wire & 1]
    if not 0 <= branch < len(orders) or real & ~FULL or not convex(orders[branch], real):
        raise ValueError('Invalid poset slice')
    width = len(reals)
    check_layers(layers, set(reals))
    slots = {wire: i for i, wire in enumerate(reals)}
    normalized = [[(slots[a], slots[b]) for a, b in layer] for layer in layers]
    check_premise(normalized, width)
    values = dict(zip(reals, variable_tables(width)))
    for layer in layers:
        for a, b in layer:
            values[a], values[b] = values[a] & values[b], values[a] | values[b]
    for a in reals:
        for b in reals:
            if orders[branch][a] >> b & 1 and values[a] & ~values[b]:
                raise ValueError(f'Replacement failed to enforce order {a} < {b}')
    return [(a, b) for a, b in combinations(reals, 2)
            if values[a] & ~values[b] and values[b] & ~values[a]]


def check_posets(witnesses, frontier, members, data, already):
    closed = set()
    direct = 0
    for rep, rules in witnesses.items():
        rep = int(rep)
        layers = [layer for layer in frontier[rep] if members[rep, layer] not in already]
        bank = FourthMatchings(CHANNELS, layers)
        orders = third_orders(tuple(map(tuple, data['L3s'][rep])))
        live = bank.all
        for witness in rules:
            live ^= bank.at_most(live, 0, poset_rule(witness, orders))
        hits = bank.all ^ live
        direct += hits.bit_count()
        mask = hits.to_bytes((len(layers) + 7) // 8, 'little')
        closed.update(members[rep, layer] for i, layer in enumerate(layers) if mask[i // 8] >> (i % 8) & 1)
    return closed, direct


def check_binary(witnesses, templates, classes, data):
    for width, layers in templates:
        check_premise(layers, width)
    roots = [fastcore.outputs(CHANNELS, [data['L1'], data['L2'], third])
             for third in data['L3s'][:4]]

    @cache
    def image(template):
        width, layers = templates[template]
        return fastcore.outputs(width, layers)

    closed = set()
    widths = Counter()
    for case, template, real, fixed, dual, permutation in witnesses:
        if not 0 <= template < len(templates):
            raise ValueError(f'Invalid synthetic template {template}')
        width, _ = templates[template]
        reals = [wire for wire in range(CHANNELS) if real >> wire & 1]
        if (case in closed or real & ~FULL or fixed & ~FULL or fixed & real
                or len(reals) != width or sorted(permutation) != list(range(width))
                or not 0 <= case < len(classes) or not isinstance(dual, bool)):
            raise ValueError(f'Invalid binary witness for class {case}')
        rep, layer = classes[case]['representative']
        target = fastcore.apply_layer(CHANNELS, roots[rep], layer)
        destinations = [1 << reals[slot] for slot in permutation]
        complement = (1 << width) - 1 if dual else 0
        for state in image(template):
            word = state ^ complement
            mapped = fixed | sum(mask for bit, mask in enumerate(destinations) if word >> bit & 1)
            if mapped not in target:
                raise ValueError(f'Class {case} slice is missing binary state {mapped}')
        closed.add(case)
        widths[width] += 1
    return closed, dict(sorted(widths.items()))


def check_subsets(records, classes, data):
    roots = [fastcore.outputs(CHANNELS, [data['L1'], data['L2'], third])
             for third in data['L3s'][:4]]

    @cache
    def image(case):
        rep, layer = classes[case]['representative']
        return fastcore.apply_layer(CHANNELS, roots[rep], layer)

    for source, target, dual, permutation in records:
        if (not 0 <= source < len(classes) or not 0 <= target < len(classes)
                or not isinstance(dual, bool) or sorted(permutation) != list(range(CHANNELS))):
            raise ValueError(f'Invalid fourth-image map from {source} to {target}')
        flipped = FULL if dual else 0
        mask = [1 << wire for wire in permutation]
        mapped = {sum(bit for i, bit in enumerate(mask) if (state ^ flipped) >> i & 1)
                  for state in image(source)}
        if not mapped < image(target):
            raise ValueError(f'Class {source} does not strictly embed in class {target}')


def propagate(seeds, reverse):
    covered = set(seeds)
    pending = list(seeds)
    while pending:
        for source in reverse[pending.pop()]:
            if source not in covered:
                covered.add(source)
                pending.append(source)
    return covered


def totals(classes, ids):
    return dict(sorted(Counter(rep for case in ids for rep, *_ in
                               [classes[case]['representative'], *classes[case]['members']]).items()))


def anchor(classes, case):
    rep, fourth = classes[case]['representative']
    return {'representative': rep, 'fourth': fourth}


def suffix_result(binary, classes, case, data):
    rep, fourth = classes[case]['representative']
    prefix = [data['L1'], data['L2'], data['L3s'][rep], fourth]
    out = run_prefix(binary, prefix, idle=True)
    if len(out) < 7 or out[6] != 'none':
        raise ValueError(f'Unexpected completion state for class {case}: {out}')
    return tuple(map(int, out[1:6]))


def check_suffix_record(binary, classes, record, data):
    case, *observed = record
    if not 0 <= case < len(classes) or len(observed) not in (2, 5) or any(n < 0 for n in observed):
        raise ValueError(f'Invalid suffix record for class {case}')
    expected = tuple(observed) + (0,) * (5 - len(observed))
    if suffix_result(binary, classes, case, data) != expected:
        raise ValueError(f'Suffix replay counts changed for class {case}')


def read_frontier(path, classes):
    frontier = {}
    with path.open() as stream:
        for row in map(json.loads, stream):
            rep = row['representative']
            layers = [tuple(map(tuple, layer)) for layer in row['fourths']]
            if rep in frontier or len(layers) != len(set(layers)):
                raise ValueError(f'Duplicate frontier entry for representative {rep}')
            frontier[rep] = layers
    members = {}
    for case, group in enumerate(classes):
        for rep, layer, *_ in [group['representative'], *group['members']]:
            key = case_key(rep, layer)
            if key in members:
                raise ValueError('Duplicate member in fourth-image classes')
            members[key] = case
    if set(members) != {(rep, layer) for rep, layers in frontier.items() for layer in layers}:
        raise ValueError('Fourth-image classes do not partition the supplied frontier')
    return frontier, members


def complete_remaining(binary, cases, classes, data, jobs, checkpoint):
    """Append completed roots in a format that can be resumed and rechecked."""
    cases = iter(cases)
    with checkpoint.open('a') as stream, ThreadPoolExecutor(max_workers=jobs) as executor:
        pending = {executor.submit(suffix_result, binary, classes, case, data): case
                   for case in (next(cases, None) for _ in range(jobs)) if case is not None}
        while pending:
            done, _ = wait(pending, return_when=FIRST_COMPLETED)
            for future in done:
                case = pending.pop(future)
                counts = future.result()
                stream.write(json.dumps([case, *counts]) + '\n')
                stream.flush()
                yield case
                following = next(cases, None)
                if following is not None:
                    pending[executor.submit(suffix_result, binary, classes, following, data)] = following


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--class-map', type=Path, default=ARCHIVE / 'matching-isomorphisms.json.gz')
    parser.add_argument('--frontier', type=Path, default=ARCHIVE / 'fourth-survivors.jsonl')
    parser.add_argument('--cuts-only', action='store_true', help='stop before the new suffix replay')
    parser.add_argument('--finish', type=Path, metavar='CHECKPOINT',
                        help='also replay every remaining root and append its counts')
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    if args.jobs < 1 or (args.cuts_only and args.finish):
        parser.error('Expected a positive job count and at most one of --cuts-only and --finish')
    if not fastcore.available:
        raise RuntimeError('The cut replay requires fastcore')
    with gzip.open(args.class_map, 'rt') as stream:
        proof_map = json.load(stream)
    classes = proof_map['classes']
    library = json.loads(WITNESSES.read_text())
    if library['class_digest'] != digest(classes):
        raise ValueError('Class indices do not match the cut witness file')
    data = json.loads((HAND / 'case0_exceptional.json').read_text())
    frontier, members = read_frontier(args.frontier, classes)
    reverse = defaultdict(list)
    linked = set()
    for link in proof_map['idle_dominations']:
        reverse[link['target_class']].append(link['source_class'])
        linked.add(link['source_class'])

    previous = json.loads(CASES.read_text())['original']
    seeds = {members[case_key(row['representative'], row['fourth'])] for row in previous}
    initial = propagate(seeds, reverse)
    posets, direct = check_posets(library['poset'], frontier, members, data, initial)
    seeds.update(posets)
    print(f'Poset replacements close {direct:,} fourths directly', flush=True)
    binary, widths = check_binary(library['binary'], library['templates'], classes, data)
    seeds.update(binary)
    subsets = library['subsets']
    check_subsets(subsets, classes, data)
    for source, target, *_ in subsets:
        reverse[source].append(target)
        linked.add(target)
    cuts = propagate(seeds, reverse)
    expected = {int(rep): count for rep, count in library['cut_coverage'].items()}
    if totals(classes, cuts) != expected:
        raise ValueError('Cut coverage differs from the recorded counts')
    print(f'Binary images checked by synthetic width {widths}', flush=True)
    print(f'Before new suffix replay, {sum(expected.values()):,} fourths are covered', flush=True)

    if not args.cuts_only:
        cases = list(library['replay'])
        if args.finish and args.finish.is_file():
            cases.extend(json.loads(line) for line in args.finish.read_text().splitlines())
        with TemporaryDirectory() as temp:
            binary_path = Path(temp) / 'tokcore2'
            subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(binary_path)], check=True)
            with ThreadPoolExecutor(max_workers=args.jobs) as executor:
                list(executor.map(lambda row: check_suffix_record(binary_path, classes, row, data), cases))
            seeds.update(case for case, *_ in cases)
            print(f'{len(cases):,} recorded suffix refutations replayed', flush=True)
            if args.finish:
                remaining = sorted(set(range(len(classes))) - propagate(seeds, reverse) - linked)
                print(f'Replaying {len(remaining):,} remaining terminal images', flush=True)
                for case in complete_remaining(binary_path, remaining, classes, data, args.jobs, args.finish):
                    seeds.add(case)

    covered = propagate(seeds, reverse)
    transferred = {target for source, target, *_ in subsets if source in covered}
    anchors = [anchor(classes, case) for case in sorted(seeds | transferred)]
    actual = check_coverage(args.class_map, data, anchors)
    if actual != totals(classes, covered):
        raise ValueError('Checked dominations differ from the coverage traversal')
    full = {rep: len(layers) for rep, layers in frontier.items()}
    totals_left = {rep: count - actual.get(rep, 0) for rep, count in full.items()}
    roots = len(set(range(len(classes))) - covered - linked)
    print(f'Remaining fourths by representative {totals_left} and {roots:,} terminal images', flush=True)


if __name__ == '__main__':
    main()
