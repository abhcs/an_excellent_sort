#!/usr/bin/env python3
"""Replay the diamond rank-block witness and fixed-fourth refutations."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from functools import cache, lru_cache
import gzip
from hashlib import sha256
from itertools import combinations
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


HAND = Path(__file__).resolve().parent
CASES = HAND.parent / 'results' / 'diamond-rank-block-cases.json'
CHANNELS = 14
DEPTH = 9


def apply(prefix, state):
    for layer in prefix:
        for a, b in layer:
            if state >> a & 1 and not state >> b & 1:
                state ^= (1 << a) | (1 << b)
    return state


@cache
def matching_number(edges):
    if not edges:
        return 0
    wire = min(min(edge) for edge in edges)
    unmatched = frozenset(edge for edge in edges if wire not in edge)
    best = matching_number(unmatched)
    for a, b in edges:
        if a == wire:
            best = max(best, 1 + matching_number(frozenset(edge for edge in unmatched if b not in edge)))
    return best


def probe_bank(prefix, pairs):
    probes = defaultdict(list)
    for x, y in pairs:
        small = apply(prefix, x)
        large = apply(prefix, y)
        wire = (small ^ large).bit_length() - 1
        if (large ^ small).bit_count() != 1 or small >= large:
            raise ValueError(f'Inputs {x}, {y} failed to produce a probe')
        probes[CHANNELS - 1 - small.bit_count()].append((wire, small))
    return probes


def probe_block(probes, ranks):
    witnesses = [probe for k in ranks for probe in probes[k]]
    support = {wire for wire, _ in witnesses}
    merges = set()
    for a, b in combinations(sorted(support), 2):
        directions = {state >> (b if wire == a else a) & 1
                      for wire, state in witnesses if wire in (a, b)}
        if len(directions) == 1:
            merges.add((a, b))
    return len(support), frozenset(merges)


def check_example(data, example):
    prefix = [data['L1'], data['L2'], data['L3s'][example['index']], example['L4'], example['L5']]
    probes = probe_bank(prefix, example['probe_inputs'])
    first = example['first_rank']
    second = first + 2
    size_first, _ = probe_block(probes, (first,))
    size_second, _ = probe_block(probes, (second,))
    size_left, merge_left = probe_block(probes, (first - 1, first))
    size_a, merge_a = probe_block(probes, (first, first + 1))
    size_b, merge_b = probe_block(probes, (second, second + 1))
    limit = 1 << (DEPTH - len(prefix) - 2)
    if (min(size_first, size_second) <= 2 * limit
            or size_left - matching_number(merge_left) <= 2 * limit):
        raise ValueError(f"Probe bank {example['index']} did not force both final blocks")
    shared = merge_a & merge_b
    required = size_a + size_b - 4 * limit - CHANNELS // 2
    if matching_number(shared) >= required:
        raise ValueError(f"Probe bank {example['index']} did not prove a shared-merge contradiction")
    return required, sorted(shared)


def check_forward_example(data, case):
    index = case['representative']
    prefix = [data['L1'], data['L2'], data['L3s'][index], case['fourth'], case['fifth']]
    probes = probe_bank(prefix, case['probe_inputs'])
    for ranks in [(3,), (5,), (6,), (8,), (10,), (5, 6)]:
        size, merges = probe_block(probes, ranks)
        if size - matching_number(merges) <= 4 * len(ranks):
            raise ValueError(f'Probe bank did not exclude final block {ranks}')
    # Excluding those singletons and (5,6) forces the central five blocks.
    # Grouping the extreme ranks into pairs only decreases the label count.
    if len({rank // 2 for rank, row in probes.items() if any(w == 13 for w, _ in row)}) <= 4:
        raise ValueError('Probe bank did not exclude leaving wire 13 idle')
    for mate in range(13):
        side = int(mate in case['min_end_partners'])
        labels = {rank // 2 for rank, row in probes.items() for wire, state in row
                  if (wire == 13 and (state >> mate & 1) == side)
                  or (wire == mate and (state >> 13 & 1) == side)}
        if len(labels) <= 4:
            raise ValueError(f'Probe bank did not exclude pairing wire 13 with {mate}')
    print(f'Representative {index}: {len(case["probe_inputs"])} probe pairs rule out every mate '
          'of wire 13 and leaving it idle', flush=True)


class PrefixReplayCache:
    """Reuse completed tokcore2 invocations with identical proof inputs."""

    def __init__(self, binary, directory):
        self.binary = binary
        self.digest = sha256(binary.read_bytes())
        self.directory = directory
        directory.mkdir(parents=True, exist_ok=True)

    def replay(self, request, env):
        from fcntl import LOCK_EX, flock

        digest = self.digest.copy()
        options = sorted((name, value) for name, value in env.items() if name.startswith('TOK_'))
        digest.update(json.dumps((options, request)).encode())
        path = self.directory / (digest.hexdigest() + '.jsonl')
        with path.open('a+b') as receipt:
            flock(receipt, LOCK_EX)
            receipt.seek(0)
            saved = receipt.read()
            if saved.endswith(b'\n'):
                result = json.loads(saved)
                if not isinstance(result, list) or any(not isinstance(word, str) for word in result):
                    raise ValueError('Invalid cached narrow replay result')
                return result
            result = replay_query(self.binary, request, env)
            receipt.truncate(0)
            receipt.write((json.dumps(result) + '\n').encode())
            return result


def compile_token(directory, *, replay_cache=None, fixed_ending=False):
    binary = directory / ('tokcore2_ending' if fixed_ending else 'tokcore2')
    flags = ['-DTOK_FIXED_ENDING'] if fixed_ending else []
    subprocess.run(['cc', '-O3', *flags, str(HAND / 'tokcore2.c'), '-o', str(binary)], check=True)
    return binary if replay_cache is None else PrefixReplayCache(binary, replay_cache)


@contextmanager
def token_backend(binary=None, *, replay_cache=None):
    """Share exact suffix queries for one proof, with optional restart reuse."""
    if binary is not None:
        yield binary
        return
    with TemporaryDirectory() as temp:
        directory = Path(temp)
        cache = directory / 'narrow-replays' if replay_cache is None else replay_cache
        yield compile_token(directory, replay_cache=cache)


def replay_query(binary, request, env):
    return subprocess.run([str(binary)], input=request, env=env,
                          capture_output=True, text=True, check=True).stdout.split()


def run_prefix(binary, prefix, block_mode=4, screen=0, idle=False, *, channels=CHANNELS,
               component_clauses=None, projected=False, first_matchings=False, depth=DEPTH,
               final_mask=None):
    """Replay a prefix, using a fixed-ending binary when a last mask is supplied."""
    rows = [f'{channels} {depth} 1', str(len(prefix))]
    for layer in prefix:
        rows.append(' '.join(map(str, [len(layer), *(wire for edge in layer for wire in edge)])))
    if component_clauses is not None:
        rows.append(str(len(component_clauses)))
        for edges in component_clauses:
            rows.append(' '.join(map(str, [len(edges), *(wire for edge in edges for wire in edge)])))
    env = {**os.environ, 'TOK_BLOCK': str(block_mode), 'TOK_MATCH': '1',
           'TOK_SCREEN_LAYER': str(screen), 'TOK_STATIC': '0', 'TOK_IDLE': str(int(idle)),
           'TOK_COMPONENT': str(int(component_clauses is not None)),
           'TOK_PROJECTED': str(int(projected)), 'TOK_FIRST': str(int(first_matchings))}
    if final_mask is not None:
        env['TOK_FINAL_MASK'] = str(final_mask)
    request = '\n'.join(rows) + '\n'
    if isinstance(binary, PrefixReplayCache):
        return binary.replay(request, env)
    return replay_query(binary, request, env)


def replay(binary, data, case):
    representative = case['representative']
    prefix = [data['L1'], data['L2'], data['L3s'][representative], case['fourth']]
    out = run_prefix(binary, prefix, idle=case.get('idle_dominance', False))
    actual = (*map(int, out[1:6]), out[6])
    expected = (case['fifths'], case['sixths'], case['sevenths'], 0, 0, case['outcome'])
    if actual != expected:
        raise ValueError(f"Representative {representative}, fourth {case['fourth']}: "
                         f'expected {expected}, got {actual}')
    return actual[:3]


def check_forward_cases(binary, data, cases):
    for case in cases:
        index = case['representative']
        prefix = [data['L1'], data['L2'], data['L3s'][index], case['fourth'], case['fifth']]
        backward = run_prefix(binary, prefix, block_mode=4, screen=5)
        joint = run_prefix(binary, prefix, block_mode=5, screen=5)
        if backward[5:8] != ['SURVIVOR', 'cut', '1'] or joint[5:8] != ['none', 'cut', '0']:
            raise ValueError(f'Forward cone constraints failed to close the fifth of representative {index}')
    print(f'{len(cases)} residual fifths closed by forward cone constraints', flush=True)


def check_coverage(path, data, anchors):
    with gzip.open(path, 'rt') as stream:
        proof_map = json.load(stream)
    return verify_image_coverage(proof_map, data, anchors)


def verify_image_coverage(proof_map, data, anchors, membership=None):
    from diamond_classes import check_map, fastcore

    if not fastcore.available:
        raise RuntimeError('Coverage replay requires fastcore')
    classes = proof_map['classes']

    def key(index, layer):
        return index, tuple(map(tuple, layer))

    @lru_cache(maxsize=2048)
    def image(index, layer):
        return fastcore.apply_layer(CHANNELS, roots[index], layer)

    def class_image(class_id):
        return image(*key(*classes[class_id]['representative']))

    roots = [fastcore.outputs(CHANNELS, [data['L1'], data['L2'], third])
             for third in data['L3s']]
    if membership is None:
        membership = {}
        for class_id, group in enumerate(classes):
            for representative, fourth, *_ in [group['representative'], *group['members']]:
                case = key(representative, fourth)
                if case in membership:
                    raise ValueError(f'Duplicate fourth matching in class {class_id}')
                membership[case] = class_id
    covered = {membership[key(case['representative'], case['fourth'])] for case in anchors}
    reverse = defaultdict(list)
    for link in proof_map['idle_dominations']:
        reverse[link['target_class']].append(link)
    pending = list(covered)
    while pending:
        target_id = pending.pop()
        for link in reverse[target_id]:
            source_id = link['source_class']
            if source_id in covered:
                continue
            representative, layer = key(link['representative'], link['fourth'])
            extra = tuple(link['added'])
            larger = tuple(sorted(layer + (extra,)))
            if (set(extra) & {wire for edge in layer for wire in edge}
                    or membership[representative, layer] != source_id
                    or membership[representative, larger] != target_id
                    or not image(representative, larger) < image(representative, layer)):
                raise ValueError(f'Invalid idle-comparator dominance link {link}')
            covered.add(source_id)
            pending.append(source_id)

    count = Counter()
    for class_id in sorted(covered):
        group = classes[class_id]
        target = class_image(class_id)
        count[group['representative'][0]] += 1
        for representative, fourth, perm, comp in group['members']:
            if (sorted(perm) != list(range(CHANNELS))
                    or not check_map(image(*key(representative, fourth)), target, perm, comp)):
                raise ValueError(f'Invalid image equivalence in class {class_id}')
            count[representative] += 1
    print(f'{len(covered):,} covered image classes account for {count.total():,} frontier fourths')
    return dict(sorted(count.items()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scope', choices=['original', 'transfer', 'all'], default='all')
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--example', action='store_true', help='check only the explicit probe banks')
    parser.add_argument('--class-map', type=Path, help='also recheck the covered frontier maps')
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    if args.class_map and (args.example or args.scope == 'transfer'):
        parser.error('--class-map requires replaying the original frontier')
    data = json.loads((HAND / 'case0_exceptional.json').read_text())
    cases = json.loads(CASES.read_text())
    example = cases['hand_example']
    required, shared = check_example(data, example)
    print(f"Representative {example['index']}: {len(example['probe_inputs'])} probe pairs force "
          f'{required} shared merges, with {shared} the only candidates', flush=True)
    local_witnesses = {example['index']}
    for witness in cases['local_witnesses']:
        check_example(data, witness)
        local_witnesses.add(witness['index'])
    if local_witnesses != set(range(len(data['L3s']))):
        raise ValueError('Expected a shared-merge witness for every diamond start')
    print(f'{len(local_witnesses)} diamond starts have checked local shared-merge witnesses', flush=True)
    check_forward_example(data, next(case for case in cases['forward_cases'] if 'probe_inputs' in case))
    if args.example:
        return

    rows = cases['original'] + cases['transfer'] if args.scope == 'all' else cases[args.scope]
    with TemporaryDirectory() as temp:
        binary = Path(temp) / 'tokcore2'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(binary)], check=True)
        check_forward_cases(binary, data, cases['forward_cases'])
        with ThreadPoolExecutor(max_workers=args.jobs) as executor:
            futures = [executor.submit(replay, binary, data, case) for case in rows]
            counts = [future.result() for future in futures]
    fifths, sixths, sevenths = map(sum, zip(*counts))
    print(f'{len(rows)} fixed fourths refuted; checked {fifths:,} fifths, '
          f'{sixths:,} sixths and {sevenths:,} sevenths')
    if args.class_map:
        covered = check_coverage(args.class_map, data, cases['original'])
        expected = {int(k): v for k, v in cases['frontier_coverage'].items()}
        if covered != expected:
            raise ValueError(f'Expected frontier coverage {expected}, got {covered}')


if __name__ == '__main__':
    main()
