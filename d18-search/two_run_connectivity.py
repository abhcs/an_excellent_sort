#!/usr/bin/env python3
"""Check the signed connectivity rule from the two-run merger depth bound."""

from functools import cache
from itertools import combinations
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from r0381_third_cover import WIDTH, fastcore
from d17_fifth_intersection import edge_bits
from d17_fourth_compatibility import edges_in
from prefix_compression import restrictions, structural_trace


def component_masks(prefix, placement):
    """Find exact interaction components without propagating Boolean rows."""
    gates, tracks = structural_trace(prefix, placement)
    parent = {v: v for v, sign in enumerate(placement) if not sign}

    def root(v):
        while parent[v] != v:
            v = parent[v]
        return v

    for a, b in gates:
        parent[root(a)] = root(b)
    positions = {}
    for wire, track in enumerate(tracks):
        if track in parent:
            component = root(track)
            positions[component] = positions.get(component, 0) | (1 << wire)
    return tuple(sorted(positions.values()))


@cache
def near_full_placements(width, remaining):
    return tuple(signs for reals in (width, width - 1) if reals > 1 << remaining
                 for signs in restrictions(width, reals))


def connectable(groups, available):
    group_at = {wire: i for i, mask in enumerate(groups) for wire in edges_in(mask)}
    parent = list(range(len(groups)))

    def root(v):
        while parent[v] != v:
            v = parent[v]
        return v

    for a, b in available:
        if a in group_at and b in group_at:
            parent[root(group_at[a])] = root(group_at[b])
    return len({root(i) for i in range(len(groups))}) <= 1


def possible_next_connection(prefix, banned, width=WIDTH, remaining=4):
    available = [edge for edge, bit in edge_bits(width).items() if not bit & banned]
    for placement in near_full_placements(width, remaining):
        groups = component_masks(prefix, placement)
        if len(groups) > 1 and not connectable(groups, available):
            return False
    return True


def verify_rank_intervals():
    for m, n in ((1, 8), (2, 7), (3, 6), (4, 5), (8, 9), (6, 12), (7, 11), (8, 10), (9, 9)):
        results = [[(set(), set()) for _ in range(n)] for _ in range(m)]
        for first in combinations(range(m + n), m):
            remainder = sorted(set(range(m + n)) - set(first))
            for i, a in enumerate(first):
                for j, b in enumerate(remainder):
                    low, high = results[i][j]
                    low.add(min(a, b))
                    high.add(max(a, b))
        for i, row in enumerate(results):
            for j, (low, high) in enumerate(row):
                if low != set(range(min(i, j), i + j + 1)) or high != set(range(i + j + 1, max(i + n, j + m) + 1)):
                    raise ValueError('The first-comparison rank intervals changed')


def run_collector(binary, directory, layers):
    path = directory / 'prefix.txt'
    with path.open('w') as stream:
        print(WIDTH, len(layers), file=stream)
        for layer in layers:
            partners = [-1] * WIDTH
            for a, b in layer:
                partners[a], partners[b] = b, a
            print(*partners, file=stream)
    result = subprocess.run([str(binary), str(path), 'disconnected'], capture_output=True, text=True, check=True)
    report = json.loads(result.stdout)
    for witness in report['witnesses']:
        if len(component_masks(layers, tuple(witness['initial']))) < 2:
            raise ValueError('The disconnected collector produced a connected witness')
    return report


def main():
    verify_rank_intervals()
    here = Path(__file__).resolve().parent
    layers = json.loads((here / 'results' / 'dobbelaere18-78-11.json').read_text())['layers']
    sorted_words = {((1 << WIDTH) - 1) ^ ((1 << k) - 1) for k in range(WIDTH + 1)}
    if fastcore.outputs(WIDTH, layers) != sorted_words:
        raise ValueError('The positive sorter failed')
    if any(len(component_masks(layers[:7], signs)) > 1 for signs in near_full_placements(WIDTH, 4)):
        raise ValueError('The positive sorter has a disconnected near-full restriction')
    planted = [
        [(a, a + 1) for a in range(0, WIDTH, 2)],
        [(a, a + 1) for a in range(1, WIDTH - 1, 2) if a != 7],
        [], [], [], [], [],
    ]
    chosen = {0, 1, 2, 3, 8, 9, 10, 11, 12}
    if len(component_masks(planted, tuple(0 if v in chosen else 1 for v in range(WIDTH)))) != 2:
        raise ValueError('The planted restriction should have two components')
    with TemporaryDirectory(prefix='d18-connectivity-') as temporary:
        directory = Path(temporary)
        binary = directory / 'components'
        subprocess.run(['c++', '-O3', '-std=c++17', str(here / 'merge_component_states.cpp'), '-o', str(binary)],
                       check=True)
        negative = run_collector(binary, directory, planted)
        positive = run_collector(binary, directory, layers[:8])
        if negative['accepted_placements'] <= 0 or positive['accepted_placements'] != 0:
            raise ValueError('The nine-real positive and negative controls changed')
        print(f"Verified rank intervals and {len(near_full_placements(WIDTH, 4))} near-full restrictions")
        print(f"The planted prefix has {negative['accepted_placements']:,} disconnected nine-real restrictions")
        print(f"At cut eight of the sorter, all {positive['normalized_placements']:,} are connected")


if __name__ == '__main__':
    main()
