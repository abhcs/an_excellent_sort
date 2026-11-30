"""Bound the remaining depth by replacing independent restricted components."""

from argparse import ArgumentParser
from itertools import combinations
import json
from pathlib import Path

from d17_fifth_intersection import edge_bits
from merger_rank_capacity import normalized_placements
from prefix_compression import restriction_state


# Entries 1 through 17 are the known depths. At 18 use monotonicity
# for the lower bound and the checked depth-11 network for the upper.
LOWER = (0, 0, 1, 3, 3, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 9, 9, 10, 10)
UPPER = (*LOWER[:-1], 11)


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


def prefix_components(prefix, signs, *, exact=False):
    """Return each component's physical wires, dependency depth, and replacement depth."""
    if exact:
        gates, tracks, _ = restriction_state(prefix, signs)
    else:
        gates, tracks = structural_trace(prefix, signs)
    width = len(signs)
    parent = list(range(width))
    height = [0] * width
    peak = [0] * width

    def root(wire):
        while parent[wire] != wire:
            wire = parent[wire]
        return wire

    for u, v in gates:
        level = 1 + max(height[u], height[v])
        height[u] = height[v] = level
        a, b = root(u), root(v)
        parent[b] = a
        peak[a] = max(peak[a], peak[b], level)

    groups = {}
    for wire, track in enumerate(tracks):
        if signs[track] == 0:
            groups.setdefault(root(track), []).append(wire)
    return tuple((tuple(wires), peak[r], min(peak[r], UPPER[len(wires)]))
                 for r, wires in groups.items())


def obstruction(prefix, width, depth, *, min_reals=13, exact=False):
    """Find a signed restriction that would sort below a known depth bound."""
    first = prefix[0] if prefix else ()
    remaining = depth - len(prefix)
    for reals in range(width, min_reals - 1, -1):
        required = LOWER[reals] - remaining
        if required <= 0:
            continue
        for signs in normalized_placements(first, width, (reals,)):
            components = prefix_components(prefix, signs, exact=exact)
            if max(row[2] for row in components) < required:
                return signs, components, required
    return None


def next_crossing_requirements(prefix, width, depth, *, min_reals=13):
    """Require enough joins for a component capable of using the next depth."""
    first = prefix[0] if prefix else ()
    remaining = depth - len(prefix) - 1
    bits = edge_bits(width)
    requirements = {}
    seen = set()
    for reals in range(width, min_reals - 1, -1):
        required = LOWER[reals] - remaining
        if required <= 1:
            continue
        threshold = next(size for size in range(1, reals + 1) if UPPER[size] >= required)
        for signs in normalized_placements(first, width, (reals,)):
            groups = tuple(wires for wires, _, _ in prefix_components(prefix, signs))
            sizes = sorted(map(len, groups), reverse=True)
            if sizes[0] >= threshold:
                continue
            key = groups, threshold
            if key in seen:
                continue
            seen.add(key)
            total = minimum = 0
            for size in sizes:
                total += size
                if total >= threshold:
                    break
                minimum += 1
            scope = sum(bits[tuple(sorted((a, b)))] for left, right in combinations(groups, 2)
                        for a in left for b in right)
            requirements[scope] = max(minimum, requirements.get(scope, 0))
    return requirements


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('prefix', type=Path)
    parser.add_argument('--width', type=int, required=True)
    parser.add_argument('--depth', type=int, required=True)
    parser.add_argument('--min-reals', type=int)
    parser.add_argument('--exact', action='store_true', help='also delete deterministic real comparisons')
    args = parser.parse_args()
    raw = json.loads(args.prefix.read_bytes())
    prefix = raw['layers'] if isinstance(raw, dict) else raw
    minimum = args.min_reals if args.min_reals is not None else max(2, args.width - 5)
    if not 2 <= minimum <= args.width < len(LOWER) or args.depth < len(prefix):
        parser.error('Expected 2 to 18 wires and a depth cap at least the prefix length')
    witness = obstruction(prefix, args.width, args.depth, min_reals=minimum, exact=args.exact)
    if witness is None:
        print('The checked restrictions pass the component-depth bound.')
        return
    signs, components, required = witness
    print(json.dumps(dict(signs=signs, components=components, required_prefix_depth=required)))


if __name__ == '__main__':
    main()
