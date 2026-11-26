#!/usr/bin/env python3
"""Replay the sparse-start and fourth-layer rules in ../late-layer-rules.md."""

import argparse
from collections import Counter
from functools import cache
import gzip
from itertools import combinations
import json
import multiprocessing
import random
import re

from prefix_compression import HAND, LOGS, restriction_state, restrictions, two_layer_schedules


@cache
def pairs(width):
    return tuple(combinations(range(width), 2))


def schedules(gates, width, capacities):
    """Yield last-use times and spare slots for valid schedules of the retained gates."""
    if len(gates) > sum(capacities):
        return
    latest = [len(capacities) - 1] * width
    deadlines = []
    for lo, hi in reversed(gates):
        deadline = min(latest[lo], latest[hi])
        if deadline < 0:
            return
        deadlines.append(deadline)
        latest[lo] = latest[hi] = deadline - 1
    deadlines.reverse()
    free = list(capacities)
    last = [-1] * width

    def place(index):
        if index == len(gates):
            yield tuple(last), tuple(free)
            return
        lo, hi = gates[index]
        left, right = last[lo], last[hi]
        for slot in range(max(left, right) + 1, deadlines[index] + 1):
            if free[slot]:
                last[lo] = last[hi] = slot
                free[slot] -= 1
                yield from place(index + 1)
                free[slot] += 1
        last[lo], last[hi] = left, right

    yield from place(0)


def two_slot_min_last(gates, cap):
    """Smallest last-layer load in a two-layer schedule, or None."""
    if len(gates) > 2 * cap:
        return None
    all_used = late_used = future_used = 0
    early = late = 0
    masks = [(1 << a) | (1 << b) for a, b in gates]
    for mask in masks:
        if mask & late_used:
            return None
        if mask & all_used:
            late += 1
            late_used |= mask
        all_used |= mask
    for mask in reversed(masks):
        early += bool(mask & future_used)
        future_used |= mask
    if max(early, late) <= cap:
        return max(late, len(gates) - cap)
    return None


def active_edges(tracks, functions):
    """Fourth edges that compare real tracks with neither order forced at the cut."""
    rows = [functions.get(track) for track in tracks]
    result = []
    for i, j in pairs(len(tracks)):
        left, right = rows[i], rows[j]
        if left is not None and right is not None and left & ~right and right & ~left:
            result.append((i, j))
    return tuple(result)


def deadline_rules(gates, tracks, edges, capacities):
    """For each earlier schedule, give all fourth-layer inequalities that permit it."""
    width = len(tracks)
    for last, free in schedules(gates, width, capacities):
        released = [(edge, 1 + max(last[tracks[edge[0]]], last[tracks[edge[1]]])) for edge in edges]
        rule = []
        for slot in range(len(free), -1, -1):
            eligible = tuple(edge for edge, release in released if release >= slot)
            capacity = sum(free[slot:])
            if len(eligible) > capacity:
                rule.append((capacity, eligible))
        yield tuple(rule)


def matchings(wires):
    if not wires:
        yield ()
        return
    first, *rest = wires
    yield from matchings(rest)
    for i, partner in enumerate(rest):
        for later in matchings(rest[:i] + rest[i + 1:]):
            yield ((first, partner),) + later


@cache
def matching_counts(width):
    count = [1, 1]
    for n in range(2, width + 1):
        count.append(count[-1] + (n - 1) * count[-2])
    return tuple(count)


def selected_matchings(width, candidates):
    if not candidates:
        return
    mask = candidates.to_bytes((candidates.bit_length() + 7) // 8, 'little')
    count = matching_counts(width)
    if candidates.bit_count() * 20 >= count[width]:
        for index, layer in enumerate(matchings(list(range(width)))):
            if index // 8 < len(mask) and mask[index // 8] & (1 << (index % 8)):
                yield layer
        return

    def unrank(index):
        wires = list(range(width))
        layer = []
        while len(wires) > 1:
            n = len(wires)
            first = wires.pop(0)
            if index >= count[n - 1]:
                partner, index = divmod(index - count[n - 1], count[n - 2])
                layer.append((first, wires.pop(partner)))
        return tuple(layer)

    for offset, byte in enumerate(mask):
        while byte:
            bit = byte & -byte
            yield unrank(8 * offset + bit.bit_length() - 1)
            byte ^= bit


class FourthMatchings:
    """Represent the candidate matchings by a bit set, with one index per matching."""

    def __init__(self, width, rows=None):
        if rows is None:
            count = matching_counts(width)[width]
            rows = matchings(list(range(width)))
        else:
            count = len(rows)
        by_edge = {edge: bytearray((count + 7) // 8) for edge in pairs(width)}
        for index, matching in enumerate(rows):
            for edge in matching:
                by_edge[edge][index // 8] |= 1 << (index % 8)
        self.edges = {edge: int.from_bytes(mask, 'little') for edge, mask in by_edge.items()}
        self.all = (1 << count) - 1

    def at_most(self, candidates, limit, edges):
        if len(edges) <= limit:
            return candidates
        if limit == 0:
            for edge in edges:
                candidates &= ~self.edges[edge]
            return candidates
        # hits[k] records matchings with at least k hits among previously visited edges.
        hits = [candidates] + [0] * limit
        for edge in edges:
            mask = self.edges[edge]
            candidates &= ~(hits[-1] & mask)
            for k in range(limit, 0, -1):
                hits[k] |= hits[k - 1] & mask
        return candidates

    def remove_deletable(self, prefix, width):
        _, tracks, functions = restriction_state(prefix, (0,) * width)
        active = set(active_edges(tracks, functions))
        return self.at_most(self.all, 0, tuple(set(pairs(width)) - active))


@cache
def matching_bank(width):
    return FourthMatchings(width)


def sparse_nine(prefix, width):
    """Transfer SS(9,8,2,3) to an eight-layer completion of this prefix."""
    for signs in restrictions(width, 9):
        gates, _, _ = restriction_state(prefix, signs)
        if next(schedules(gates, width, (2, 2, 2)), None) is not None:
            return True
    return False


def restrict_deadlines(prefix, width, bank, candidates, targets, sign_bank=None):
    seen = set()
    for reals, profiles in targets:
        max_gates = max(map(sum, profiles))
        placements = restrictions(width, reals) if sign_bank is None else sign_bank[reals]
        for signs in placements:
            gates, tracks, functions = restriction_state(prefix, signs)
            if len(gates) > max_gates:
                continue
            active = active_edges(tracks, functions)
            for profile in profiles:
                for rule in deadline_rules(gates, tracks, active, profile):
                    if rule in seen:
                        continue
                    seen.add(rule)
                    absorbed = candidates
                    for limit, edges in rule:
                        absorbed = bank.at_most(absorbed, limit, edges)
                        if not absorbed:
                            break
                    candidates ^= absorbed
                    if not candidates:
                        return 0
    return candidates


def d13_fourth(prefix, width, bank):
    targets = ((10, ((5, 5), (4, 4, 5))),
               (9, ((3, 3, 4), (2, 4, 4))), (8, ((2, 2, 2),)))
    initial = bank.remove_deletable(prefix, width)
    surviving = restrict_deadlines(prefix, width, bank, initial, targets)
    return initial.bit_count(), surviving.bit_count()


def d13_screen():
    with (LOGS / 'ind13_tok10.txt').open() as token_log:
        refuted = {int(line.split()[0]) for line in token_log if ' refuted ' in line}
    reps = json.loads((HAND / 'reps_10_3.json').read_text())['reps']
    settled = {i for i in refuted if sparse_nine(reps[i], 10)}
    bank10 = matching_bank(10)
    via_fourth = {i for i in refuted - settled if d13_fourth(reps[i], 10, bank10)[1] == 0}
    proved = settled | via_fourth
    pattern = re.compile(r'10-channel lemma (\d+),')
    links = 0
    with gzip.open(LOGS / 'ind13_class_witness.tsv.gz', 'rt') as witnesses:
        for line in witnesses:
            match = pattern.search(line)
            if match and int(match[1]) in proved:
                links += 1

    bank = matching_bank(11)
    direct = json.loads((HAND / 'direct_11_4.json').read_text())['reps']
    same_depth, fourth_layer = [], []
    before = after = 0
    for i, prefix in enumerate(direct):
        if sparse_nine(prefix, 11):
            same_depth.append(i)
        else:
            initial, surviving = d13_fourth(prefix, 11, bank)
            before += initial
            after += surviving
            if not surviving:
                fourth_layer.append(i)
    return {'ten_channel_token_representatives': len(refuted),
            'ten_channel_sparse_nine_exclusions': len(settled),
            'ten_channel_fourth_layer_exclusions': sorted(via_fourth),
            'eleven_channel_classes_with_a_recorded_link': links,
            'direct_eleven_channel_representatives': len(direct),
            'direct_same_depth_exclusions': same_depth,
            'direct_fourth_layer_exclusions': fourth_layer,
            'fourth_matchings_before': before, 'fourth_matchings_after': after}


def transversal_pairs(landing_sets, width, count):
    """Find disjoint pairs all of whose transversals occur in the landing family."""
    if len(landing_sets) < 1 << count:
        return None

    def extend(anchors, index, occupied, choices, seen):
        if index == count:
            return choices
        anchor = anchors[index]
        for partner in range(width):
            bit = 1 << partner
            if occupied & bit:
                continue
            next_seen = tuple((landing ^ (1 << anchor)) | bit for landing in seen)
            if all(landing in landing_sets for landing in next_seen):
                result = extend(anchors, index + 1, occupied | bit,
                                choices + ((anchor, partner),), seen + next_seen)
                if result is not None:
                    return result
        return None

    for start in sorted(landing_sets):
        anchors = [i for i in range(width) if start & (1 << i)]
        result = extend(anchors, 0, start, (), (start,))
        if result is not None:
            return result
    return None


def d17_frontier(job):
    width, prefix, deadlines = job
    bank = matching_bank(width)
    cuts, forbidden, landings = {}, set(), {9: set(), 11: set()}
    for reals, cap in ((11, 4), (9, 2)):
        for signs in restrictions(width, reals):
            gates, tracks, functions = restriction_state(prefix, signs)
            last = two_slot_min_last(gates, cap)
            if last is None:
                continue
            if (reals == 11 and last <= 2) or (reals == 9 and last == 0):
                return 'absorption', 0
            threshold = 5 if reals == 11 else 4 if last == 1 else 3
            edges = active_edges(tracks, functions)
            cuts[edges] = max(cuts.get(edges, 0), threshold)
            if threshold > reals - (width + 1) // 2:
                landing = sum(1 << i for i, track in enumerate(tracks) if signs[track])
                landings[reals].add(landing)
            if reals == 11:
                active = set(edges)
                occupied = {t for gate in gates for t in gate}
                for first, second, late in two_layer_schedules(gates, cap):
                    for i, j in active:
                        u, v = tracks[i], tracks[j]
                        if (second == 3 and (late & ((1 << u) | (1 << v))) == 0) or (
                            first < 4 and u not in occupied and v not in occupied
                        ):
                            forbidden.add((i, j))

    for reals in (9, 11):
        if transversal_pairs(landings[reals], width, width - reals) is not None:
            return f'{reals}-real transversal', 0
    candidates = bank.remove_deletable(prefix, width)
    candidates = bank.at_most(candidates, 0, tuple(forbidden))
    for edges, threshold in sorted(cuts.items(), key=lambda kv: (len(kv[0]) / kv[1], kv[0])):
        candidates ^= bank.at_most(candidates, threshold - 1, edges)
        if not candidates:
            return 'matching counts', 0
    if deadlines:
        targets = ((11, ((4, 4, 4),)), (9, ((2, 2, 2),)))
        candidates = restrict_deadlines(prefix, width, bank, candidates, targets)
        if not candidates:
            return 'deadlines', 0
    return 'open', candidates


def d17_fourth(job):
    return d17_frontier(job)[0]


def d17_screen(width, jobs, deadlines):
    data = json.loads((HAND / f'exconly_{width}_{width - 9}.json').read_text())
    prefixes = data['reps']
    # Populate once before forking so the large matching bit sets are shared.
    matching_bank(width)
    inputs = [(width, prefix, deadlines) for prefix in prefixes]
    if jobs == 1:
        outcomes = list(map(d17_fourth, inputs))
    else:
        with multiprocessing.get_context('fork').Pool(jobs) as pool:
            outcomes = pool.map(d17_fourth, inputs, chunksize=16)
    return {'representatives': len(prefixes), 'by_rule': dict(Counter(outcomes)),
            'excluded': [i for i, status in enumerate(outcomes) if status != 'open']}


def diamond_screen():
    width = 14
    bank = matching_bank(width)
    data = json.loads((HAND / 'case0_exceptional.json').read_text())
    targets = ((11, ((4, 4, 4),)), (9, ((2, 2, 2),)))
    rng = random.Random(1714)
    sign_bank = {reals: rng.sample(restrictions(width, reals), 256) for reals, _ in targets}
    counts = []
    for third in data['L3s'][:4]:
        prefix = [data['L1'], data['L2'], third]
        before = bank.remove_deletable(prefix, width)
        after = restrict_deadlines(prefix, width, bank, before, targets, sign_bank)
        counts.append({'before': before.bit_count(), 'after': after.bit_count()})
    return {'placements_per_target': 256, 'sample_seed': 1714, 'first_four_diamonds': counts}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('screen', choices=('d13', 'd17', 'd17-diamonds'))
    parser.add_argument('--width', choices=(12, 13), type=int, default=12)
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--deadlines', action='store_true', help='apply the slower three-layer screen to D(17) survivors')
    args = parser.parse_args()
    if args.screen == 'd13':
        report = d13_screen()
    elif args.screen == 'd17-diamonds':
        report = diamond_screen()
    else:
        report = d17_screen(args.width, args.jobs, args.deadlines)
    print(json.dumps(report, indent=2))
