#!/usr/bin/env python3
"""Replay the signed-prefix screens in ../prefix-compression.md without SAT."""

import argparse
from functools import cache
import gzip
from itertools import combinations, product
import json
from pathlib import Path
import re


HAND = Path(__file__).resolve().parent
LOGS = HAND.parent / 'logs'


@cache
def restrictions(width, reals):
    """The signs on original input tracks, with zero for a free real input."""
    cases = []
    for wires in combinations(range(width), width - reals):
        for signs in product((-1, 1), repeat=len(wires)):
            kinds = [0] * width
            for wire, sign in zip(wires, signs):
                kinds[wire] = sign
            cases.append(tuple(kinds))
    return cases


@cache
def variable_tables(count):
    """Truth tables on the entire Boolean cube of the free inputs."""
    full = (1 << (1 << count)) - 1
    return [full // ((1 << (1 << i)) + 1) << (1 << i) for i in range(count)]


def restricted_prefix(prefix, kinds):
    """Return ordered real comparisons and the original-wire to track map at the cut."""
    gates, tracks, _ = restriction_state(prefix, kinds)
    return gates, tracks


def advance_landings(lows, highs, a, b):
    """Keep the longest low and high singleton paths at the gate outputs."""
    low, high = max(lows[a], lows[b]), max(highs[a], highs[b])
    lows[a], lows[b] = (low + 1 if low >= 0 else -1), -1
    highs[a], highs[b] = -1, (high + 1 if high >= 0 else -1)


def structural_trace(prefix, signs):
    """Prune signed-infinity comparisons, retaining all real-real gates."""
    tracks = list(range(len(signs)))
    gates = []
    for layer in prefix:
        for a, b in layer:
            u, v = tracks[a], tracks[b]
            if signs[u] == signs[v] == 0:
                gates.append((u, v))
            elif signs[u] > signs[v]:
                tracks[a], tracks[b] = v, u
    return gates, tracks


def restriction_state(prefix, kinds):
    """Also return the restricted Boolean function on each real track."""
    tracks = list(range(len(kinds)))
    real_tracks = [t for t in tracks if kinds[t] == 0]
    functions = dict(zip(real_tracks, variable_tables(len(real_tracks))))
    gates = []
    for layer in prefix:
        for a, b in layer:
            lo, hi = tracks[a], tracks[b]
            if kinds[lo] or kinds[hi]:
                if kinds[lo] > kinds[hi]:
                    tracks[a], tracks[b] = hi, lo
                continue

            low_function, high_function = functions[lo], functions[hi]
            if (low_function & ~high_function) == 0:
                continue  # The comparator always preserves the incoming order.
            if (high_function & ~low_function) == 0:
                tracks[a], tracks[b] = hi, lo  # The comparator always swaps.
                continue
            functions[lo] = low_function & high_function
            functions[hi] = low_function | high_function
            gates.append((lo, hi))
    return gates, tracks, functions


def two_layer_schedules(gates, cap):
    """Yield (first size, second size, second-layer track mask) for every schedule."""
    if len(gates) > 2 * cap:
        return
    masks = [(1 << lo) | (1 << hi) for lo, hi in gates]
    first, second, flexible = [], [], []
    for i, mask in enumerate(masks):
        has_predecessor = any(mask & other for other in masks[:i])
        has_successor = any(mask & other for other in masks[i + 1:])
        if has_predecessor and has_successor:
            return
        if has_predecessor:
            second.append(mask)
        elif has_successor:
            first.append(mask)
        else:
            flexible.append(mask)
    if len(first) > cap or len(second) > cap:
        return
    for count in range(max(0, len(first) + len(flexible) - cap),
                       min(cap - len(second), len(flexible)) + 1):
        for later in combinations(flexible, count):
            second_size = len(second) + count
            # These gates are disjoint, so adding the masks gives their union.
            yield len(gates) - second_size, second_size, sum(second) + sum(later)


def d13_screen():
    refuted = set()
    with (LOGS / 'ind13_tok10.txt').open() as token_log:
        for line in token_log:
            if ' refuted ' in line:
                refuted.add(int(line.split()[0]))

    def compressible(prefix, width):
        for kinds in restrictions(width, 9):
            gates, _ = restricted_prefix(prefix, kinds)
            if next(two_layer_schedules(gates, 3), None) is not None:
                return True
        return False

    reps = json.loads((HAND / 'reps_10_3.json').read_text())['reps']
    compressed = {i for i in refuted if compressible(reps[i], 10)}
    direct = json.loads((HAND / 'direct_11_4.json').read_text())['reps']
    witness_pattern = re.compile(r'10-channel lemma (\d+),')
    covered = 0
    with gzip.open(LOGS / 'ind13_class_witness.tsv.gz', 'rt') as witnesses:
        for line in witnesses:
            match = witness_pattern.search(line)
            if match and int(match[1]) in compressed:
                covered += 1
    return {
        'ten_channel_representatives': len(refuted),
        'ten_channel_representatives_excluded_by_h9': len(compressed),
        'eleven_channel_classes_with_a_recorded_link_to_those': covered,
        'direct_eleven_channel_representatives': len(direct),
        'direct_eleven_channel_representatives_excluded_by_h9':
            sum(compressible(prefix, 11) for prefix in direct),
    }


def fourth_layer_constraints(prefix, width):
    """Return sentinel end masks and forbidden edges, or None for immediate exclusion."""
    sentinel_ends = set()
    forbidden = set()
    for kinds in restrictions(width, 11):
        gates, tracks = restricted_prefix(prefix, kinds)
        sentinel_mask = sum(1 << w for w, t in enumerate(tracks) if kinds[t])
        all_busy = {t for gate in gates for t in gate}
        for first, second, second_mask in two_layer_schedules(gates, 4):
            if second <= 2:
                return None
            sentinel_ends.add(sentinel_mask)
            if second == 3:
                idle = [w for w, t in enumerate(tracks)
                        if not kinds[t] and not (second_mask & (1 << t))]
                forbidden.update(combinations(idle, 2))
            if first < 4:
                idle = [w for w, t in enumerate(tracks) if not kinds[t] and t not in all_busy]
                forbidden.update(combinations(idle, 2))
    return sorted(sentinel_ends), forbidden


def possible_fourth_layer(width, sentinel_ends, forbidden):
    """Find a matching leaving five real edges for each restriction, if one exists."""
    full = (1 << width) - 1
    neighbors = [full ^ (1 << w) for w in range(width)]
    for a, b in forbidden:
        neighbors[a] &= ~(1 << b)
        neighbors[b] &= ~(1 << a)

    @cache
    def find(available, remaining, allowances):
        if remaining == 0:
            return ()
        if available.bit_count() < 2 * remaining:
            return None
        first = available & -available
        a = first.bit_length() - 1
        rest = available ^ first
        partners = rest & neighbors[a]
        while partners:
            partner = partners & -partners
            partners ^= partner
            edge = first | partner
            next_allowances = tuple(budget - bool(end & edge)
                                    for budget, end in zip(allowances, sentinel_ends))
            if any(budget < 0 for budget in next_allowances):
                continue
            suffix = find(rest ^ partner, remaining - 1, next_allowances)
            if suffix is not None:
                return ((a, partner.bit_length() - 1),) + suffix
        return find(rest, remaining, allowances)

    for size in range(width // 2, 4, -1):
        witness = find(full, size, (size - 5,) * len(sentinel_ends))
        if witness is not None:
            find.cache_clear()
            return witness
    find.cache_clear()
    return None


def screen_family(width, prefixes):
    report = {'representatives': len(prefixes), 'no_two_layer_schedule': 0,
              'fourth_layer_survives': 0, 'excluded': []}
    for index, prefix in enumerate(prefixes):
        constraints = fourth_layer_constraints(prefix, width)
        if constraints is None:
            report['excluded'].append(index)
        elif not constraints[0]:
            report['no_two_layer_schedule'] += 1
        elif possible_fourth_layer(width, *constraints) is None:
            report['excluded'].append(index)
        else:
            report['fourth_layer_survives'] += 1
    return report


def d17_screen():
    result = {}
    for width, cap in ((12, 3), (13, 4)):
        data = json.loads((HAND / f'exconly_{width}_{cap}.json').read_text())
        result[f'{width},{cap}'] = screen_family(width, data['reps'])
    data = json.loads((HAND / 'case0_exceptional.json').read_text())
    prefixes = [[data['L1'], data['L2'], third] for third in data['L3s']]
    result['14,5 case 0'] = screen_family(14, prefixes)
    return result


def d18_screen():
    folder = HAND.parent.parent / 'd18-search' / 'prefixes'
    files = ('e18_3_L4', 'e18_3_L4sym', 'halves_d4', 'symbeam_bz_d4',
             'symbeam_pb_d4', 'symbeam_pb_d5')
    report = {}
    for name in files:
        with (folder / f'{name}.jsonl').open() as source:
            prefixes = [json.loads(line)['layers'] for line in source]
        excluded = []
        for index, prefix in enumerate(prefixes):
            for kinds in restrictions(18, 17):
                gates, _ = restricted_prefix(prefix, kinds)
                track_depth = [0] * 18
                for lo, hi in gates:
                    track_depth[lo] = track_depth[hi] = max(track_depth[lo], track_depth[hi]) + 1
                if max(track_depth) < len(prefix):
                    excluded.append(index)
                    break
        report[name] = {'prefixes': len(prefixes), 'excluded': excluded}
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    screens = {'d13': d13_screen, 'd17': d17_screen, 'd18': d18_screen}
    parser.add_argument('screen', choices=screens)
    args = parser.parse_args()
    print(json.dumps(screens[args.screen](), indent=2))
