"""Lift a sorter by one wire while preserving the order of its gates on each track."""

import argparse
import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from component_segment_barrier import dependencies
from netsat import verify_all
from prefix_compression import variable_tables
from rank_activity import bit_positions


@dataclass(frozen=True)
class Gap:
    wire: int
    before: int
    after: int
    earliest: int
    latest: int
    capture: int
    unsafe: int


def inversion(columns):
    bad = 0
    for left, right in zip(columns, columns[1:]):
        bad |= left & ~right
    return bad


def gate_times(predecessors, successors, depth):
    earliest = [0] * len(predecessors)
    latest = [0] * len(predecessors)
    for gate, parents in enumerate(predecessors):
        earliest[gate] = 1 + max((earliest[parent] for parent in parents), default=0)
    for gate in reversed(range(len(successors))):
        latest[gate] = min((latest[child] - 1 for child in successors[gate]), default=depth)
    return earliest, latest


def ordinary_distances(successors):
    """Longest path lengths in edges, including zero from a gate to itself."""
    size = len(successors)
    distances = [[-1] * size for _ in successors]
    for gate in reversed(range(size)):
        row = distances[gate]
        row[gate] = 0
        for child in successors[gate]:
            for end in range(child, size):
                distance = distances[child][end]
                if distance >= 0:
                    row[end] = max(row[end], distance + 1)
    return distances


def compare(columns, a, b):
    left, right = columns[a], columns[b]
    columns[a], columns[b] = left & right, left | right


def gap_specs(width, gates, earliest, latest, depth):
    before = [-1] * width
    for after in range(len(gates) + 1):
        wires = gates[after] if after < len(gates) else range(width)
        for wire in wires:
            pred = before[wire]
            start = earliest[pred] + 1 if pred >= 0 else 1
            stop = latest[after] - 1 if after < len(gates) else depth
            if start <= stop:
                yield wire, pred, after, start, stop
            before[wire] = after


def sample_gap_table(width, gates, specs, inputs):
    """Propagate gap sensitivities to each sample's lowest occupied output rank."""
    ports = [[] for _ in range(len(gates) + 1)]
    for site, (wire, _, after, _, _) in enumerate(specs):
        ports[after].append((site, wire))
    capture = [0] * len(specs)
    safe = [0] * len(specs)
    for i, word in enumerate(inputs):
        sensitive = [0] * width
        row = 1 << i
        state = word
        for after, available in enumerate(ports):
            for site, wire in available:
                if state >> wire & 1:
                    capture[site] |= row
                    sensitive[wire] |= 1 << site
            if after == len(gates):
                break
            left, right = gates[after]
            left_one, right_one = state >> left & 1, state >> right & 1
            either = sensitive[left] | sensitive[right]
            if left_one and right_one:
                sensitive[left], sensitive[right] = either, sensitive[left] & sensitive[right]
            else:
                sensitive[left], sensitive[right] = 0, either
                if left_one:
                    state ^= (1 << left) | (1 << right)
        rank = width - word.bit_count()
        if state != ((1 << width) - (1 << rank)):
            raise ValueError('The ordinary network must sort these inputs')
        for site in bit_positions(sensitive[rank]):
            safe[site] |= row
    return tuple(Gap(*spec, hits, hits & ~good) for spec, hits, good in zip(specs, capture, safe))


def gap_table(width, gates, earliest, latest, depth, inputs=None):
    """Compute the two input sets for each ordinary wire gap."""
    specs = tuple(gap_specs(width, gates, earliest, latest, depth))
    if inputs is not None:
        return sample_gap_table(width, gates, specs, inputs)
    gaps = []
    columns = list(variable_tables(width))
    next_gate = 0
    for wire, pred, after, start, stop in specs:
        while next_gate < after:
            compare(columns, *gates[next_gate])
            next_gate += 1
        erased = columns.copy()
        erased[wire] = 0
        for left, right in gates[after:]:
            compare(erased, left, right)
        capture = columns[wire]
        gaps.append(Gap(wire, pred, after, start, stop, capture, capture & inversion(erased)))
    for left, right in gates[next_gate:]:
        compare(columns, left, right)
    if inversion(columns):
        raise ValueError('The ordinary network must sort')
    return tuple(gaps)


def ordered_slots(earlier, start, later, stop, distances):
    """Check pairwise timing constraints of two ordered extra comparisons."""
    gates = len(distances)
    if later.after < gates and earlier.before >= 0 and distances[later.after][earlier.before] >= 0:
        return False
    if earlier.after < gates and later.before >= 0:
        distance = distances[earlier.after][later.before]
        if distance >= 0 and stop - start < distance + 2:
            return False
    return True


def capture_sieve(gaps, distances, depth):
    """Retain slots whose unsafe inputs can all be covered by earlier slots."""
    slots = []
    prior = []
    covered = 0
    possible = 0
    for time in range(1, depth + 1):
        ready = []
        for gap in gaps:
            if not gap.earliest <= time <= gap.latest:
                continue
            possible += 1
            if not gap.capture or gap.unsafe & ~covered:
                continue
            if gap.unsafe:
                compatible = 0
                for old_time, old in prior:
                    if ordered_slots(old, old_time, gap, time, distances):
                        compatible |= old.capture
                        if not gap.unsafe & ~compatible:
                            break
                if gap.unsafe & ~compatible:
                    continue
            ready.append(gap)
        for gap in ready:
            prior.append((time, gap))
            covered |= gap.capture
        slots.append(ready)
    return tuple(slots), covered, possible


def search_schedules(width, gates, predecessors, latest, slots, goal, state_limit):
    """Search the finite set of scheduled gate ideals and captured inputs."""
    masks = tuple(sum(1 << p for p in parents) for parents in predecessors)
    all_gates = (1 << len(gates)) - 1
    future = [0] * (len(slots) + 1)
    for i in reversed(range(len(slots))):
        future[i] = future[i + 1]
        for gap in slots[i]:
            future[i] |= gap.capture

    frontier = {0: {0: ()}}
    peak = 1
    for i, ports in enumerate(slots):
        next_frontier = defaultdict(dict)
        states = 0
        deadline = sum(1 << g for g, last in enumerate(latest) if last <= i + 1)
        for done, histories in frontier.items():
            ready = sum(1 << g for g in bit_positions(all_gates ^ done) if not masks[g] & ~done)
            required = deadline & ~done
            if required & ~ready:
                continue
            occupier = {wire: 1 << g for g in bit_positions(ready) for wire in gates[g]}
            available = [gap for gap in ports
                         if (gap.before < 0 or done >> gap.before & 1)
                         and not done >> gap.after & 1
                         and not required & occupier.get(gap.wire, 0)]
            for covered, schedule in histories.items():
                actions = [(None, covered, 0)]
                actions.extend((gap.wire, covered | gap.capture, occupier.get(gap.wire, 0))
                               for gap in available
                               if not gap.unsafe & ~covered and gap.capture & ~covered)
                for wire, caught, blocked in actions:
                    if goal & ~(caught | future[i + 1]):
                        continue
                    optional = ready & ~(required | blocked)
                    chosen = optional
                    while True:
                        layer = required | chosen
                        finished = done | layer
                        survivors = next_frontier[finished]
                        if all(caught & ~old for old in survivors):
                            ordinary = tuple(gates[g] for g in bit_positions(layer))
                            if wire is not None:
                                ordinary += ((wire, width),)
                            path = (*schedule, ordinary)
                            if finished == all_gates and caught == goal:
                                return 'found', path + ((),) * (len(slots) - i - 1), peak
                            old_size = len(survivors)
                            for old in tuple(survivors):
                                if not old & ~caught:
                                    del survivors[old]
                            survivors[caught] = path
                            states += len(survivors) - old_size
                            peak = max(peak, states)
                            if state_limit is not None and states > state_limit:
                                return 'state limit', None, peak
                        if not chosen:
                            break
                        chosen = (chosen - 1) & optional
        frontier = next_frontier
        if not states:
            break
    return 'excluded by search', None, peak


def lift_wire(width, layers, depth, *, state_limit=None, inputs=None):
    """Return a certified exclusion, an actual sorter, or a state-limit result."""
    if inputs is None:
        if not verify_all(width, layers):
            raise ValueError('The ordinary network must sort')
    else:
        inputs = tuple(inputs)
        if not inputs or len(set(inputs)) != len(inputs) or any(not 0 < word < 1 << width for word in inputs):
            raise ValueError('Use distinct nonzero inputs of the ordinary width')
    gates = tuple(tuple(gate) for layer in layers for gate in layer)
    predecessors, successors = dependencies(gates, width)
    earliest, latest = gate_times(predecessors, successors, depth)
    if max(earliest, default=0) > depth:
        return {'result': 'ordinary depth exceeds target'}
    gaps = gap_table(width, gates, earliest, latest, depth, inputs)
    slots, covered, possible = capture_sieve(gaps, ordinary_distances(successors), depth)
    goal = (1 << len(inputs)) - 1 if inputs is not None else (1 << (1 << width)) - 2
    result = {
        'possible_slots': possible,
        'retained_slots': sum(map(len, slots)),
        'capturable_inputs': covered.bit_count(),
    }
    missed = goal & ~covered
    if missed:
        if inputs is not None:
            witness = inputs[next(bit_positions(missed))]
            return dict(result, result='excluded by sieve', missed_input=witness)
        # Prefer a singleton control when one survives uncaptured.
        singleton = sum(1 << (1 << wire) for wire in range(width))
        witness = next(bit_positions(missed & singleton or missed))
        return dict(result, result='excluded by sieve', missed_input=witness)
    if inputs is not None:
        return dict(result, result='sample sieve inconclusive')
    label, extension, peak = search_schedules(width, gates, predecessors, latest, slots, goal, state_limit)
    if extension is not None and not verify_all(width + 1, extension):
        raise ValueError('The lifted network fails direct verification')
    return dict(result, result=label, extension=extension, peak_states=peak)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('network', type=Path)
    parser.add_argument('--depth', type=int)
    parser.add_argument('--state-limit', type=int)
    parser.add_argument('--inputs', type=int, nargs='+', help='try the sieve with just these nonzero bit masks')
    parser.add_argument('--dual', action='store_true')
    args = parser.parse_args()
    data = json.loads(args.network.read_text())
    width, layers = data['n'], data['layers']
    if args.dual:
        layers = [[(width - 1 - b, width - 1 - a) for a, b in layer] for layer in layers]
    depth = len(layers) if args.depth is None else args.depth
    print(json.dumps(lift_wire(width, layers, depth, state_limit=args.state_limit, inputs=args.inputs)))


if __name__ == '__main__':
    main()
