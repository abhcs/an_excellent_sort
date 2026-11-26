#!/usr/bin/env python3
"""Check the smaller exceptional frontiers with five-layer crossing clauses."""

import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import json
import multiprocessing
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from component_clauses import fourth_clauses
from diamond_block_replay import run_prefix
from diamond_classes import group_images
from diamond_slice_replay import ARTIFACTS, digest
from late_layer_rules import d17_frontier, matching_bank, selected_matchings
from prefix_compression import HAND


LOCAL = ARTIFACTS / 'd17-component-local'


def collect_frontier(width, prefixes, jobs):
    matching_bank(width)
    inputs = [(width, prefix, True) for prefix in prefixes]
    with multiprocessing.get_context('fork').Pool(jobs) as pool:
        for index, (outcome, candidates) in enumerate(pool.imap(d17_frontier, inputs, chunksize=16)):
            if outcome == 'open':
                yield {'representative': index, 'fourths': list(selected_matchings(width, candidates))}


def replay_case(binary, width, prefixes, classes, case, projected=False):
    index, fourth = classes[case]['representative']
    prefix = prefixes[index]
    clauses = fourth_clauses(width, prefix, fourth)
    result = run_prefix(binary, [*prefix, fourth], idle=True, channels=width,
                        component_clauses=clauses, projected=projected)
    if len(result) < 7 or result[6] != 'none':
        raise ValueError(f'Unexpected suffix outcome for class {case}: {result}')
    return [case, *map(int, result[1:6])]


def replay_cases(replay, ids, jobs):
    ids = iter(ids)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        pending = {pool.submit(replay, case) for case in (next(ids, None) for _ in range(jobs))
                   if case is not None}
        while pending:
            done, pending = wait(pending, return_when=FIRST_COMPLETED)
            for task in done:
                yield task.result()
                following = next(ids, None)
                if following is not None:
                    pending.add(pool.submit(replay, following))


def read_checkpoint(path, expected):
    records = {}
    if path.is_file():
        with path.open() as stream:
            if json.loads(next(stream)) != expected:
                raise ValueError('The checkpoint belongs to a different frontier')
            for line in stream:
                case, *counts = json.loads(line)
                if (case in records or not 0 <= case < expected['classes'] or len(counts) != 5
                        or any(type(count) is not int or count < 0 for count in counts)):
                    raise ValueError(f'Invalid suffix record for class {case}')
                records[case] = counts
    return records


def report(classes, covered):
    open_starts = {rep for i, row in enumerate(classes) if i not in covered
                   for rep, *_ in [row['representative'], *row['members']]}
    all_starts = {rep for row in classes for rep, *_ in [row['representative'], *row['members']]}
    print(f'Closed by replay {sorted(all_starts - open_starts)}', flush=True)
    print(f'Class refutations {len(covered):,} of {len(classes):,}', flush=True)
    print(f'Open representatives {sorted(open_starts)}', flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--width', type=int, choices=(12, 13), default=12)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--census-only', action='store_true')
    parser.add_argument('--checkpoint', type=Path)
    parser.add_argument('--projected', action='store_true',
                        help='screen sixth layers using projected rank supports')
    parser.add_argument('--verify', action='store_true', help='check the existing checkpoint by replay')
    args = parser.parse_args()
    if args.jobs < 1 or (args.verify and args.census_only):
        parser.error('Expected a positive job count and one replay mode')
    width = args.width
    family = HAND / f'exconly_{width}_{width - 9}.json'
    prefixes = json.loads(family.read_text())['reps']
    frontier = list(collect_frontier(width, prefixes, args.jobs))
    _, grouped, _ = group_images(frontier, prefixes, width)
    classes = [record for record, _ in grouped]
    header = {'width': width, 'digest': digest(classes), 'classes': len(classes)}
    if args.projected:
        header['projected'] = True
    census = {row['representative']: len(row['fourths']) for row in frontier}
    print(f'{len(frontier)} of {len(prefixes)} representative prefixes remain after the earlier screens', flush=True)
    print(f'{sum(census.values()):,} fourths in {len(classes):,} classes', flush=True)
    print(json.dumps({'checkpoint': header, 'fourths_by_representative': census}), flush=True)
    if args.census_only:
        return
    name = f'width-{width}-projected' if args.projected else f'width-{width}'
    path = args.checkpoint or LOCAL / f'{name}.jsonl'
    recorded = read_checkpoint(path, header)
    if args.verify and not recorded:
        parser.error('An existing checkpoint with suffix records is required for verification')
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temp:
        binary = Path(temp) / 'tokcore2'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(binary)], check=True)

        def replay(case):
            return replay_case(binary, width, prefixes, classes, case, args.projected)

        if args.verify:
            for case, *counts in replay_cases(replay, sorted(recorded), args.jobs):
                if recorded[case] != counts:
                    raise ValueError(f'Suffix replay counts changed for class {case}')
            report(classes, recorded)
            return
        if not path.is_file():
            path.write_text(json.dumps(header) + '\n')
        with path.open('a') as stream:
            pending = sorted(set(range(len(classes))) - recorded.keys())
            for case, *counts in replay_cases(replay, pending, args.jobs):
                stream.write(json.dumps([case, *counts]) + '\n')
                stream.flush()
                recorded[case] = counts
                if len(recorded) % 100 == 0:
                    print(f'{len(recorded):,} of {len(classes):,} classes refuted', flush=True)
    report(classes, recorded)


if __name__ == '__main__':
    main()
