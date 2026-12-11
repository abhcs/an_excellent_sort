"""Restore an isolated first pair to a sorter while retaining its ordinary gate order."""

from argparse import ArgumentParser
from dataclasses import dataclass, replace
from functools import cache
import json
from pathlib import Path

from component_segment_barrier import dependencies
from extreme_wire_lift import capture_sieve, gap_table, gate_times, Gap, ordinary_distances, ordered_slots
from netsat import verify_all
from prefix_compression import structural_trace
from rank_activity import bit_positions


@dataclass(frozen=True)
class Slot:
    side: int
    time: int
    gap: Gap


def ordinary_order(layers, signs):
    """Prune both extreme tracks and standardize the remaining comparators."""
    gates, tracks = structural_trace(layers, signs)
    labels = {wire: rank for rank, wire in enumerate(v for v, sign in enumerate(signs) if not sign)}
    ordinary = []
    for a, b in gates:
        if labels[a] > labels[b]:
            labels[a], labels[b] = labels[b], labels[a]
        ordinary.append((labels[a], labels[b]))
    if tuple(labels[v] for v in tracks if v in labels) != tuple(range(len(labels))):
        raise ValueError('The restricted orientation has a nonidentity terminal permutation')
    return tuple(ordinary)


def lift_slots(width, gates, depth, first_contact, predecessors, successors):
    earliest, latest = gate_times(predecessors, successors, depth)
    distances = ordinary_distances(successors)
    reflected = tuple((width - 1 - b, width - 1 - a) for a, b in gates)
    slots = []
    coverage = []
    for side, order in enumerate((reflected, gates)):
        gaps = tuple(replace(gap, earliest=max(first_contact, gap.earliest))
                     for gap in gap_table(width, order, earliest, latest, depth) if gap.latest >= first_contact)
        by_time, covered, _ = capture_sieve(gaps, distances, depth)
        for time, options in enumerate(by_time, 1):
            for gap in options:
                if side == 0:
                    gap = replace(gap, wire=width - 1 - gap.wire)
                slots.append(Slot(side, time, gap))
        coverage.append(covered)
    return tuple(slots), tuple(coverage), distances


def compatible(first, second, distances):
    if first.time > second.time:
        first, second = second, first
    if first.time == second.time and (first.side == second.side or first.gap.wire == second.gap.wire):
        return False
    return ordered_slots(first.gap, first.time, second.gap, second.time, distances)


def incompatible_inputs(slots, distances, goal):
    """Find two inputs whose first safe contacts cannot coexist."""
    low = tuple(slot for slot in slots if slot.side == 0)
    high = tuple(slot for slot in slots if slot.side == 1)
    high_rows = tuple(slot.gap.capture & ~slot.gap.unsafe for slot in high)
    # Group lower inputs with identical sets of usable first contacts.
    groups = {0: goal}
    high_coverage = []
    for i, slot in enumerate(low):
        rows = slot.gap.capture & ~slot.gap.unsafe
        allowed = 0
        for other, offered in zip(high, high_rows, strict=True):
            if compatible(slot, other, distances):
                allowed |= offered
        high_coverage.append(allowed)
        for profile, words in tuple(groups.items()):
            affected = words & rows
            if affected:
                groups[profile | (1 << i)] = affected
                if affected == words:
                    del groups[profile]
                else:
                    groups[profile] ^= affected
    for profile, words in groups.items():
        covered = 0
        for i in bit_positions(profile):
            covered |= high_coverage[i]
        if missed := goal & ~covered:
            return next(bit_positions(words)), next(bit_positions(missed))
    return None


def realize(width, gates, predecessors, depth, selected):
    """Schedule ordinary gates at the earliest times consistent with fixed slots."""
    extra = [[] for _ in range(depth)]
    limits = [[] for _ in gates]
    for slot in selected:
        time, gap = slot.time, slot.gap
        wire = gap.wire + 1
        extra[time - 1].append((0, wire) if slot.side == 0 else (wire, width + 1))
        if gap.after < len(gates):
            limits[gap.after].append(time)
    times = []
    for (a, b), parents, times_before in zip(gates, predecessors, limits, strict=True):
        time = 1 + max((*times_before, *(times[parent] for parent in parents)), default=0)
        if time > depth:
            raise ValueError('A compatible slot assignment exceeded the depth')
        times.append(time)
        extra[time - 1].append((a + 1, b + 1))
    if any(slot.gap.before >= 0 and times[slot.gap.before] >= slot.time for slot in selected):
        raise ValueError('An ordinary predecessor missed a contact deadline')
    extra[0].append((0, width + 1))
    return tuple(tuple(sorted(layer)) for layer in extra)


def search_slots(slots, distances, goal, depth, limit):
    """Choose safe contacts for both additions in one schedule."""
    dates = [[0, 0] for _ in range(depth + 1)]
    for i, slot in enumerate(slots):
        dates[slot.time][slot.side] |= 1 << i
    matches = tuple(sum(1 << j for j, later in enumerate(slots)
                        if slot.time <= later.time and compatible(slot, later, distances)) for slot in slots)
    visited = 0

    def reachable(time, available, side, caught):
        for date in range(time, depth + 1):
            later = caught
            for i in bit_positions(available & dates[date][side]):
                gap = slots[i].gap
                if not gap.unsafe & ~caught:
                    later |= gap.capture
            caught = later
            if caught == goal:
                return True
        return False

    def actions(time, side, available, caught):
        ready = []
        for i in bit_positions(available & dates[time][side]):
            gap = slots[i].gap
            fresh = gap.capture & ~caught
            if fresh and not gap.unsafe & ~caught:
                ready.append((fresh.bit_count(), i, caught | fresh))
        for _, i, updated in sorted(ready, reverse=True):
            yield i, available & matches[i], updated
        yield None, available & ~dates[time][side], caught

    @cache
    def visit(time, available, low, high):
        nonlocal visited
        visited += 1
        if limit is not None and visited > limit:
            raise OverflowError
        if low == high == goal:
            return ()
        if not reachable(time, available, 0, low) or not reachable(time, available, 1, high):
            return None
        for lo, allowed, caught_low in actions(time, 0, available, low):
            for hi, future, caught_high in actions(time, 1, allowed, high):
                tail = visit(time + 1, future, caught_low, caught_high)
                if tail is not None:
                    return (*(slots[i] for i in (lo, hi) if i is not None), *tail)
        return None

    try:
        return visit(1, (1 << len(slots)) - 1, 0, 0), visited
    finally:
        visit.cache_clear()


def lift_pair(width, gates, depth, *, first_contact=3, state_limit=None):
    if not 2 <= first_contact <= depth:
        raise ValueError('The first outside contact must follow the first-layer pair')
    predecessors, successors = dependencies(gates, width)
    if max(gate_times(predecessors, successors, depth)[0], default=0) > depth:
        return dict(result='ordinary depth exceeds target')
    slots, coverage, distances = lift_slots(width, gates, depth, first_contact, predecessors, successors)
    goal = (1 << (1 << width)) - 2
    missed = tuple(goal & ~covered for covered in coverage)
    if any(missed):
        return dict(result='excluded by individual sieve', missed=[next(bit_positions(rows), None) for rows in missed])
    words = incompatible_inputs(slots, distances, goal)
    if words is not None:
        return dict(result='excluded by incompatible first contacts', inputs=words)
    try:
        selected, visited = search_slots(slots, distances, goal, depth, state_limit)
    except OverflowError:
        return dict(result='state limit', visited=state_limit)
    if selected is None:
        return dict(result='excluded by shared schedule', visited=visited)
    layers = realize(width, gates, predecessors, depth, selected)
    if not verify_all(width + 2, layers):
        raise ValueError('The restored pair fails direct sorting verification')
    return dict(result='found', layers=layers, visited=visited)


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('network', type=Path)
    parser.add_argument('--depth', type=int)
    parser.add_argument('--first-contact', type=int, default=3)
    parser.add_argument('--state-limit', type=int)
    args = parser.parse_args()
    network = json.loads(args.network.read_text())
    width, layers = network['n'], network['layers']
    gates = tuple(tuple(edge) for layer in layers for edge in layer)
    print(json.dumps(lift_pair(width, gates, args.depth or len(layers), first_contact=args.first_contact,
                               state_limit=args.state_limit)))
