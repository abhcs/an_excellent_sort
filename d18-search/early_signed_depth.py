"""Audit how many sentinels can put the first two matching layers in one."""

from collections import Counter, defaultdict
from itertools import combinations, product
import json

from augmentation_cover import adjacency
from prefix_compression import restriction_state
from r0381_sparse_thirds import COVER, WIDTH, edge_bits, fastcore
from rank_activity import covers_required_wires, required_matchings


def contacts(first, second):
    ports = {wire: (i, 1 << j) for i, edge in enumerate(first) for j, wire in enumerate(edge)}
    if len(ports) != 2 * len(first):
        raise ValueError('The first layer must be a perfect matching of its tracks')
    if len({wire for edge in second for wire in edge}) != 2 * len(second):
        raise ValueError('The second layer must be a matching')
    between = defaultdict(list)
    neighbours = [set() for _ in first]
    for a, b in second:
        u, p = ports[a]
        v, q = ports[b]
        if u != v:
            between[u, v].append((p, q))
            between[v, u].append((q, p))
            neighbours[u].add(v)
            neighbours[v].add(u)
    return between, neighbours


def can_flatten(links, left, right):
    return not any(left & a and right & b and (left == 3 or right == 3) for a, b in links)


def minimum_deletions(first, second):
    """Find the minimum number of signed sentinels for dependency height at most one."""
    between, neighbours = contacts(first, second)
    unseen = set(range(len(first)))
    total = 0
    while unseen:
        start = min(unseen, key=lambda v: (len(neighbours[v]), v))
        path = [start]
        unseen.remove(start)
        while choices := neighbours[path[-1]] & unseen:
            wire = min(choices)
            unseen.remove(wire)
            path.append(wire)
        cycle = len(path) > 2 and start in neighbours[path[-1]]
        best = 2 * len(path)
        for initial in range(4):
            costs = {initial: 2 - initial.bit_count()}
            for u, v in zip(path, path[1:]):
                updated = {}
                for state in range(4):
                    compatible = [cost for previous, cost in costs.items()
                                  if can_flatten(between[u, v], previous, state)]
                    if compatible:
                        updated[state] = min(compatible) + 2 - state.bit_count()
                costs = updated
            for last, cost in costs.items():
                if not cycle or can_flatten(between[path[-1], start], last, initial):
                    best = min(best, cost)
        total += best
    return total


def five_sentinel_placements(first, second):
    """List all flattening placements for the 18-wire, seven-gate second layers."""
    if len(first) != 9 or len(second) != 7:
        raise ValueError('The five-sentinel case uses a seven-gate second matching')
    between, _ = contacts(first, second)
    if sum(map(len, between.values())) != 2 * len(second):
        raise ValueError('A second comparison repeats a first comparison')
    # Four second-idle ports and five sentinels can protect at most
    # four full-real pairs. There must be four, so deletions are distinct.
    for pairs in combinations(range(len(first)), 5):
        for values in product((-1, 1), repeat=5):
            kept = [3] * len(first)
            for i, sign in zip(pairs, values, strict=True):
                kept[i] = 1 if sign == 1 else 2
            if any(not can_flatten(links, kept[u], kept[v]) for (u, v), links in between.items()):
                continue
            signs = [0] * WIDTH
            for pair, sign in zip(pairs, values, strict=True):
                signs[first[pair][sign == 1]] = sign
            yield tuple(signs)


def third_scope(prefix, signs, active):
    gates, tracks, functions = restriction_state(prefix, signs)
    touched = {wire for gate in gates for wire in gate}
    if len(touched) != 2 * len(gates):
        raise ValueError('A recorded signed restriction still has a dependency')
    scope = set()
    for a, b in active:
        u, v = tracks[a], tracks[b]
        if u in functions and v in functions and (u in touched or v in touched):
            low, high = functions[u], functions[v]
            if low & ~high and high & ~low:
                scope.add((a, b))
    return scope


def audit():
    histogram = Counter()
    total_placements = 0
    gains = {}
    for row in map(json.loads, COVER.read_bytes().splitlines()):
        prefix = row['layers']
        first, second = prefix
        needed = minimum_deletions(first, second)
        histogram[needed] += 1
        if needed > 5:
            continue
        if needed != 5:
            raise ValueError('Unexpected flattening with fewer than five sentinels')
        active = set(fastcore.nonredundant(WIDTH, fastcore.outputs(WIDTH, prefix)))
        placements = tuple(five_sentinel_placements(first, second))
        total_placements += len(placements)
        if not placements:
            raise ValueError('The minimum deletion count has no corresponding placement')
        rejected = set()
        for signs in placements:
            available = sorted(active - third_scope(prefix, signs, active))
            if covers_required_wires(adjacency(available), (1 << WIDTH) - 1):
                rejected.update(tuple(sorted(layer)) for layer in
                                required_matchings(WIDTH, available, set(range(WIDTH))))
        if rejected:
            gains[row['case_id']] = len(rejected)
    if (histogram, total_placements, gains) != (
            {5: 12, 6: 288, 7: 82, 8: 29}, 48, {'n18-r0402': 40, 'n18-r0404': 152}):
        raise ValueError('The full-cover signed-depth audit changed')
    print(f'Minimum deletions across the cover {dict(sorted(histogram.items()))}.')
    print(f'{total_placements} signed placements flatten the first two layers on thirteen wires.')
    print(f'The D(13) scopes exclude perfect thirds as follows {gains}.')


if __name__ == '__main__':
    audit()
