"""Check when serial component sorting cannot shorten a signed restriction."""

from argparse import ArgumentParser
from collections import Counter
from functools import cache
import json
from pathlib import Path

from component_depth_bound import LOWER, UPPER
from merger_rank_capacity import normalized_placements
from netsat import apply_layers, is_sorted
from prefix_compression import restriction_state
from rank_activity import bit_positions


def dependencies(gates, width):
    predecessors = []
    successors = [[] for _ in gates]
    latest = [-1] * width
    for gate, (left, right) in enumerate(gates):
        incoming = sorted({latest[left], latest[right]} - {-1})
        predecessors.append(incoming)
        for parent in incoming:
            successors[parent].append(gate)
        latest[left] = latest[right] = gate
    return predecessors, successors


def closure(edges, order):
    """Inclusive ancestors or descendants, according to traversal order."""
    reachable = [0] * len(edges)
    for gate in order:
        mask = 1 << gate
        for other in edges[gate]:
            mask |= reachable[other]
        reachable[gate] = mask
    return reachable


def protected_path(gates, width, minimum):
    """Find a path whose cost reaches minimum under every serial partition."""
    predecessors, successors = dependencies(gates, width)
    order = range(len(gates))
    ancestors = closure(predecessors, order)
    descendants = closure(successors, reversed(order))
    tail_height = [0] * len(gates)
    for gate in reversed(order):
        tail_height[gate] = 1 + max((tail_height[child] for child in successors[gate]), default=0)
    height = max(tail_height, default=0)
    track_masks = [(1 << left) | (1 << right) for left, right in gates]

    @cache
    def sorter_depth(interval):
        tracks = 0
        for gate in bit_positions(interval):
            tracks |= track_masks[gate]
        return UPPER[tracks.bit_count()]

    path = []
    cost = [0] * (height + 1)

    def extend(gate, length):
        path.append(gate)
        end = len(path)
        # Minimize over every position at which the final block can start.
        cost[end] = min(
            cost[start] + min(end - start, sorter_depth(descendants[first] & ancestors[gate]))
            for start, first in enumerate(path)
        )
        # Appending singleton blocks would leave this path below the target.
        if cost[end] + length - end >= minimum:
            if end == length or any(
                tail_height[child] >= length - end and extend(child, length)
                for child in successors[gate]
            ):
                return True
        path.pop()
        return False

    for length in range(height, max(1, minimum) - 1, -1):
        for gate in order:
            if tail_height[gate] >= length and extend(gate, length):
                return tuple(path), height
    return None, height


def minimum_partition_depth(gates, width):
    """Compute the exact serial cost if the path test is inconclusive."""
    predecessors, _ = dependencies(gates, width)
    requirements = [sum(1 << parent for parent in row) for row in predecessors]

    @cache
    def segment_depth(segment):
        components = [1 << wire for wire in range(width)]
        heights = [0] * width
        for gate in bit_positions(segment):
            left, right = gates[gate]
            level = 1 + max(heights[left], heights[right])
            heights[left] = heights[right] = level
            component = components[left] | components[right]
            for wire in bit_positions(component):
                components[wire] = component
        return max(
            min(max(heights[wire] for wire in bit_positions(component)), UPPER[component.bit_count()])
            for component in set(components)
        )

    cost = {0: 0}
    level = {0}
    for _ in gates:
        level = {
            start | (1 << gate)
            for start in level
            for gate, need in enumerate(requirements)
            if not start & (1 << gate) and not need & ~start
        }
        next_cost = {}
        for end in level:
            best = segment_depth(end)
            for start, depth in cost.items():
                if depth + 1 < best and not start & ~end:
                    best = min(best, depth + segment_depth(end ^ start))
            next_cost[end] = best
        cost.update(next_cost)
    return cost[(1 << len(gates)) - 1]


def main():
    parser = ArgumentParser(description=__doc__)
    source = Path(__file__).with_name('results') / 'budget-counterexample18.json'
    parser.add_argument('--first-width', type=int, default=18, choices=range(2, 19))
    parser.add_argument('--last-width', type=int, default=11, choices=range(2, 19))
    args = parser.parse_args()
    if args.first_width < args.last_width:
        parser.error('first width must be at least last width')
    data = json.loads(source.read_text())
    network = data['network']
    width = data['n']
    failure = data['binary_failure']
    result = apply_layers(network, failure['input'])
    if result != failure['output'] or is_sorted(result, width):
        raise ValueError('The recorded input does not witness failure of the network')

    for reals in range(args.first_width, args.last_width - 1, -1):
        counts = Counter()
        first_shortcut = None
        for signs in normalized_placements(network[0], width, (reals,)):
            gates, _, _ = restriction_state(network, signs)
            path, height = protected_path(gates, width, LOWER[reals])
            if path:
                counts[(height, len(path), None)] += 1
                continue
            depth = minimum_partition_depth(gates, width)
            counts[(height, None, depth)] += 1
            if depth < LOWER[reals] and first_shortcut is None:
                first_shortcut = signs
        print(json.dumps({
            'reals': reals,
            'required_depth': LOWER[reals],
            'counts': [
                {'height': height, 'path_length': length,
                 'minimum_partition_depth': depth, 'placements': total}
                for (height, length, depth), total in sorted(
                    counts.items(), key=lambda entry: tuple(value or 0 for value in entry[0])
                )
            ],
            'first_shortcut': first_shortcut,
        }), flush=True)


if __name__ == '__main__':
    main()
