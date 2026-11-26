#!/usr/bin/env python3
"""Replay signed-slice transfers for diamond representatives 4 through 35."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import gzip
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from d17_residual_replay import verify_replayed_templates
from diamond_block_replay import verify_image_coverage
from diamond_classes import fastcore, mapped_image
from diamond_slice_replay import (ARTIFACTS, CHANNELS, HAND, WITNESSES, anchor, case_key,
                                  check_binary, check_layers, check_subsets, check_suffix_record,
                                  complete_remaining, digest, propagate, totals)


LOCAL = ARTIFACTS / 'diamond-transfer-local'
RECORDS = ARTIFACTS / 'diamond-transfer-cases.json.gz'
NARROW_CUTS = ARTIFACTS / 'diamond-narrow-cuts.json.gz'
TRANSFER = set(range(4, 36))


def load_gzip(path):
    with gzip.open(path, 'rt') as stream:
        return json.load(stream)


def check_frontier(path, classes):
    membership = {}
    count = Counter()
    for case, group in enumerate(classes):
        for rep, fourth, *_ in [group['representative'], *group['members']]:
            key = case_key(rep, fourth)
            if key in membership:
                raise ValueError(f'Duplicate fourth in class {case}')
            membership[key] = case
            count[rep] += 1
    frontier = {}
    with path.open() as stream:
        for row in map(json.loads, stream):
            rep = row['representative']
            fourths = {case_key(rep, fourth) for fourth in row['fourths']}
            if (rep in frontier or len(fourths) != count[rep] or len(fourths) != len(row['fourths'])
                    or any(fourth not in membership for fourth in fourths)):
                raise ValueError(f'Classes disagree with the frontier at representative {rep}')
            frontier[rep] = (row['normalized_fourths'], len(fourths))
    if set(frontier) != TRANSFER:
        raise ValueError('The frontier must contain representatives 4 through 35')
    return frontier, membership


def check_external(records, classes, data):
    roots = [fastcore.outputs(CHANNELS, [data['L1'], data['L2'], third]) for third in data['L3s']]

    @lru_cache(maxsize=2048)
    def image(rep, fourth):
        return fastcore.apply_layer(CHANNELS, roots[rep], fourth)

    seeds = set()
    for case, rep, fourth, dual, permutation in records:
        if (not 0 <= rep < 4 or not 0 <= case < len(classes) or case in seeds
                or not isinstance(dual, bool) or sorted(permutation) != list(range(CHANNELS))):
            raise ValueError(f'Invalid transfer for class {case}')
        check_layers([fourth], set(range(CHANNELS)))
        if any(a >= b for a, b in fourth):
            raise ValueError(f'Expected a standard fourth matching in representative {rep}')
        target = image(*case_key(*classes[case]['representative']))
        if not mapped_image(image(*case_key(rep, fourth)), permutation, dual) < target:
            raise ValueError(f'No strict inclusion for class {case}')
        seeds.add(case)
    return seeds


def transfer_subsets(records, seeds, classes, data):
    if any(source not in seeds for source, *_ in records):
        raise ValueError('An inclusion source has no recorded refutation')
    check_subsets(records, classes, data)
    seeds.update(target for _, target, *_ in records)


def check_census(frontier, counts, expected):
    actual = [[index, normalized, surviving, *(state.get(index, 0) for state in counts)]
              for index, (normalized, surviving) in sorted(frontier.items())]
    if actual != expected:
        raise ValueError('The independently checked coverage differs from the recorded census')


def pending_cases(proof_map, seeds, reverse, linked, representatives):
    classes = proof_map['classes']
    covered = propagate(seeds, reverse)
    if not representatives:
        return sorted(set(range(len(classes))) - covered - linked)
    parent = {row['source_class']: row['target_class'] for row in proof_map['idle_dominations']}
    owners = {rep: Counter() for rep in representatives}
    for case in set(range(len(classes))) - covered:
        terminal = case
        while terminal in parent:
            terminal = parent[terminal]
        for rep, *_ in [classes[case]['representative'], *classes[case]['members']]:
            if rep in owners:
                owners[rep][terminal] += 1
    return list(dict.fromkeys(case for rep in representatives
                              for case, _ in sorted(owners[rep].items(),
                                                    key=lambda row: (-row[1], row[0]))))


def verify_cuts(records, proof_map, frontier, data):
    classes = proof_map['classes']
    prior = json.loads(WITNESSES.read_text())
    count = records['original_classes']
    if digest(classes[:count]) != prior['class_digest'] or digest(classes) != records['class_digest']:
        raise ValueError('The grouped images do not match the witness archive')
    reverse = defaultdict(list)
    linked = set()
    for link in proof_map['idle_dominations']:
        reverse[link['target_class']].append(link['source_class'])
        linked.add(link['source_class'])
    seeds = set(range(count))
    stages = [totals(classes, propagate(seeds, reverse))]
    binary, widths = check_binary(records['binary'], records['templates'], classes, data)
    old = {row[0] for row in records['binary'] if row[1] < len(prior['templates'])}
    if records['templates'][:len(prior['templates'])] != prior['templates']:
        raise ValueError('The inherited templates changed')
    stages.append(totals(classes, propagate(seeds | old, reverse)))
    seeds.update(binary)
    stages.append(totals(classes, propagate(seeds, reverse)))
    seeds.update(check_external(records['inclusions'], classes, data))
    stages.append(totals(classes, propagate(seeds, reverse)))
    check_census(frontier, stages, [row[:-1] for row in records['census']])
    print(f'Checked signed-slice images by width {widths}', flush=True)
    return seeds, reverse, linked, stages


def verify_narrow_cuts(classes, data):
    records = load_gzip(NARROW_CUTS)
    if digest(classes) != records['class_digest']:
        raise ValueError('The grouped images differ from the narrow cut archive')
    templates = records['templates']
    verify_replayed_templates(templates, [9] * len(templates), records['replayed_templates'])
    closed, widths = check_binary(records['binary'], templates, classes, data, checked_templates=True)
    print(f'Checked narrow fourth-image cuts by width {widths}', flush=True)
    return closed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--classes', type=Path, default=LOCAL / 'classes.json.gz')
    parser.add_argument('--frontier', type=Path, default=LOCAL / 'frontier.jsonl')
    parser.add_argument('--cuts-only', action='store_true')
    parser.add_argument('--narrow-cuts', action='store_true',
                        help='also check cuts from nine- and ten-wire suffix refutations')
    parser.add_argument('--finish', type=Path, metavar='CHECKPOINT')
    parser.add_argument('--representatives', nargs='+', type=int, metavar='REP',
                        help='focus --finish on these representatives, in order')
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    if args.jobs < 1 or (args.cuts_only and args.finish):
        parser.error('Expected a positive job count and at most one of --cuts-only and --finish')
    if args.representatives and (not args.finish or set(args.representatives) - TRANSFER):
        parser.error('--representatives with indices 4 through 35 requires --finish')
    records = load_gzip(RECORDS)
    proof_map = load_gzip(args.classes)
    classes = proof_map['classes']
    data = json.loads((HAND / 'case0_exceptional.json').read_text())
    frontier, membership = check_frontier(args.frontier, classes)
    seeds, reverse, linked, stages = verify_cuts(records, proof_map, frontier, data)
    cut_total = sum(stages[-1].get(i, 0) for i in TRANSFER)
    print(f'{cut_total:,} fourths closed before suffix replay', flush=True)
    narrow = verify_narrow_cuts(classes, data) if args.narrow_cuts else set()
    if not args.cuts_only:
        replay = records['replay']
        extra = [] if not args.finish or not args.finish.is_file() else [
            json.loads(line) for line in args.finish.read_text().splitlines()]
        with TemporaryDirectory() as temp:
            binary = Path(temp) / 'tokcore2'
            subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(binary)], check=True)
            recorded = replay + extra
            with ThreadPoolExecutor(max_workers=args.jobs) as pool:
                for checked, _ in enumerate(pool.map(
                        lambda row: check_suffix_record(binary, classes, row, data), recorded), 1):
                    if checked % 100 == 0 or checked == len(recorded):
                        print(f'Checked {checked:,} of {len(recorded):,} recorded suffixes', flush=True)
            seeds.update(row[0] for row in replay)
            transfer_subsets(records['replay_inclusions'], seeds, classes, data)
            stages.append(totals(classes, propagate(seeds, reverse)))
            check_census(frontier, stages, records['census'])
            seeds.update(row[0] for row in extra)
            if args.finish:
                pending = pending_cases(proof_map, seeds | narrow, reverse, linked, args.representatives)
                print(f'{len(pending):,} terminal images to replay', flush=True)
                seeds.update(complete_remaining(binary, pending, classes, data, args.jobs, args.finish))

    seeds.update(narrow)
    covered = propagate(seeds, reverse)
    actual = verify_image_coverage(proof_map, data, (anchor(classes, case) for case in seeds), membership)
    if actual != totals(classes, covered):
        raise ValueError('The image-map replay differs from the proof graph')
    remaining = {rep: frontier[rep][1] - actual.get(rep, 0) for rep in sorted(TRANSFER)}
    print(f'Remaining fourths by representative {remaining}')
    print(f'{len(set(range(len(classes))) - covered - linked):,} terminal images remain')


if __name__ == '__main__':
    main()
