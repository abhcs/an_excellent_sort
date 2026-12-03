"""Reduce dense thirds by strict image inclusion on four occupied wires."""

from argparse import ArgumentParser
from collections import defaultdict
from functools import cache
from itertools import combinations
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from augmentation_cover import third_symmetries
from r0381_sparse_thirds import COVER, WIDTH, fastcore
from r0381_third_cover import FULL, augmentable_pairs
from rank_activity import bit_positions
from two_layer_path_shift import local_input_fibers, replacement


PAIRINGS = (((0, 1), (2, 3)), ((0, 2), (1, 3)), ((0, 3), (1, 2)))
EDGE_NUMBER = {edge: i for i, edge in enumerate(combinations(range(WIDTH), 2))}
IDENTITY = tuple(range(WIDTH))


@cache
def pair_sums(fibre, pairing):
    """Encode the attained ordered pairs of comparator sums as nine bits."""
    (a, b), (c, d) = pairing
    values = 0
    for word in bit_positions(fibre):
        left = (word >> a & 1) + (word >> b & 1)
        right = (word >> c & 1) + (word >> d & 1)
        values |= 1 << (3 * left + right)
    return values


@cache
def possible_switches(fibres):
    combined = 0
    for fibre in fibres:
        combined |= fibre
    sizes = [pair_sums(combined, pairing).bit_count() for pairing in PAIRINGS]
    for_switch = []
    for old, before in enumerate(PAIRINGS):
        for new, after in enumerate(PAIRINGS):
            if sizes[new] >= sizes[old]:
                continue
            for ordered in (after, after[::-1]):
                if all(not pair_sums(fibre, ordered) & ~pair_sums(fibre, before) for fibre in fibres):
                    for_switch.append((old, new))
                    break
    return tuple(for_switch)


def native_fibres(binary, image):
    request = f'{len(image)}\n' + ' '.join(map(str, image)) + '\n'
    run = subprocess.run([str(binary), '--fibres'], input=request, capture_output=True, text=True, check=True)
    for wires, line in zip(combinations(range(WIDTH), 4), run.stdout.splitlines(), strict=True):
        length, *rows = map(int, line.split())
        if (length != len(rows) or not rows or any(not 0 < row < 1 << 16 for row in rows)
                or tuple(rows) != tuple(sorted(set(rows)))):
            raise ValueError('Invalid four-wire fibre list')
        yield wires, tuple(rows)


@cache
def can_augment(fibres, available, old):
    return replacement(fibres, available, (old,), (), ((),)) is not None


def checked_switches(binary, prefix, image, active, safe, *, after_replacements):
    """Return verified pair bans and earlier one-to-two replacements by idle pair."""
    family = local_input_fibers(prefix, image)
    bans = set()
    augmenting = defaultdict(set)
    for wires, fibres in native_fibres(binary, image):
        wide = tuple(tuple((wires[a], wires[b]) for a, b in matching) for matching in PAIRINGS)
        available = tuple(i for i, matching in enumerate(wide) if all(edge in active for edge in matching))
        if not available:
            continue
        selected = tuple((old, new) for old, new in possible_switches(fibres)
                         if old in available and new in available)
        if selected:
            original = family(wires)
            if original != fibres:
                raise ValueError('A native fibre list disagrees with the component calculation')
            bans.update(wide[old] for old, _ in selected)
        if after_replacements:
            choices = tuple(PAIRINGS[i] for i in available)
            for a, b in combinations(range(4), 2):
                bridge = wires[a], wires[b]
                idle = tuple(wires[j] for j in range(4) if j not in (a, b))
                if bridge in active and idle not in safe and can_augment(fibres, choices, (a, b)):
                    augmenting[idle].add(bridge)
    return tuple(sorted(bans)), augmenting


def count_line(index, active, bans, free_sets):
    edges = tuple(sorted(EDGE_NUMBER[edge] for edge in active))
    return (
        f'{index} {len(edges)} {len(bans)} {len(free_sets)}\n'
        + ' '.join(map(str, edges)) + '\n'
        + ''.join(f'{EDGE_NUMBER[a]} {EDGE_NUMBER[b]}\n' for a, b in bans)
        + ' '.join(map(str, free_sets)) + '\n'
    )


def native_counts(binary, requests, *, mode='--count'):
    run = subprocess.run([str(binary), mode], input=''.join(requests),
                         capture_output=True, text=True, check=True)
    lines = run.stdout.splitlines()
    if len(lines) != len(requests):
        raise ValueError('The native counter returned an incomplete census')
    counts = []
    for i, line in enumerate(lines):
        index, before, after = map(int, line.split())
        if index != i or not 0 <= after <= before:
            raise ValueError('Invalid constrained matching census')
        counts.append((before, after))
    return counts


def compile_switch_counter(directory):
    binary = Path(directory) / 'dense_third_switches'
    source = Path(__file__).with_suffix('.cpp')
    subprocess.run(['c++', '-O3', '-std=c++17', str(source), '-o', str(binary)], check=True)
    return binary


def permute_edge(edge, order):
    a, b = edge
    return tuple(sorted((order[a], order[b])))


def fixed_perfect_counts(active, bans, order):
    """Count perfect matchings fixed by selecting entire edge orbits."""
    pending = set(active)
    occupied_masks = []
    edge_owner = {}
    through = [[] for _ in order]
    while pending:
        edge = min(pending)
        orbit = set()
        while edge not in orbit:
            orbit.add(edge)
            edge = permute_edge(edge, order)
        pending.difference_update(orbit)
        wires = {wire for edge in orbit for wire in edge}
        if len(wires) != 2 * len(orbit):
            continue
        index = len(occupied_masks)
        occupied_masks.append(sum(1 << wire for wire in wires))
        for wire in wires:
            through[wire].append(index)
        for edge in orbit:
            edge_owner[edge] = index

    conflicts = [0] * len(occupied_masks)
    forbidden = 0
    for edge, other in bans:
        if edge not in edge_owner or other not in edge_owner:
            continue
        left, right = edge_owner[edge], edge_owner[other]
        if left == right:
            forbidden |= 1 << left
        elif not occupied_masks[left] & occupied_masks[right]:
            conflicts[left] |= 1 << right
            conflicts[right] |= 1 << left

    @cache
    def available_orbits(free):
        return sum(1 << index for index, used in enumerate(occupied_masks) if free & used == used)

    @cache
    def count(free, blocked, use_bans):
        if not free:
            return 1
        wire = (free & -free).bit_length() - 1
        total = 0
        for index in through[wire]:
            used = occupied_masks[index]
            if free & used != used or blocked >> index & 1:
                continue
            rest = free ^ used
            next_blocked = (blocked | conflicts[index]) & available_orbits(rest) if use_bans else 0
            total += count(rest, next_blocked, use_bans)
        return total

    before = count(FULL, 0, False)
    after = count(FULL, forbidden, True) if bans else before
    return before, after


def perfect_orbit_counts(prefix, active, bans, labelled, *, group=None):
    if group is None:
        group = third_symmetries(fastcore.outputs(WIDTH, prefix))
    if (IDENTITY, False) not in group:
        raise ValueError('The cut-two symmetry group is missing the identity')
    patterns = set(bans)
    before = after = 0
    for order, _ in group:
        if {permute_edge(edge, order) for edge in active} != active:
            raise ValueError('A cut-two symmetry changes the active edges')
        if {tuple(sorted(permute_edge(edge, order) for edge in ban)) for ban in bans} != patterns:
            raise ValueError('A cut-two symmetry changes the switch bans')
        initial, retained = labelled if order == IDENTITY else fixed_perfect_counts(active, bans, order)
        before += initial
        after += retained
    initial, before_remainder = divmod(before, len(group))
    retained, after_remainder = divmod(after, len(group))
    if before_remainder or after_remainder:
        raise ValueError('The fixed counts do not give whole symmetry classes')
    return initial, retained


def audit(binary, cases, *, after_replacements=False, perfect_orbits=False):
    requests = []
    labels = []
    rules = {}
    orbit_inputs = {}
    for case in cases:
        prefix = case['layers']
        name = case['case_id']
        image = fastcore.outputs(WIDTH, prefix)
        active = set(fastcore.nonredundant(WIDTH, image))
        safe = augmentable_pairs(image, active)
        bans, augmenting = checked_switches(binary, prefix, image, active, safe,
                                            after_replacements=after_replacements)
        rules[name] = len(bans)
        if perfect_orbits:
            orbit_inputs[name] = prefix, active, bans
        cases_by_graph = defaultdict(set)
        for idle in EDGE_NUMBER.keys() - safe:
            free = FULL ^ sum(1 << wire for wire in idle)
            graph = active - augmenting[idle]
            cases_by_graph[frozenset(graph)].add(free)
        requests.append(count_line(len(labels), active, bans, (FULL,)))
        labels.append((name, 9))
        for graph, free_sets in cases_by_graph.items():
            requests.append(count_line(len(labels), graph, bans, sorted(free_sets)))
            labels.append((name, 8))
    totals = defaultdict(lambda: [0, 0])
    for label, (before, after) in zip(labels, native_counts(binary, requests), strict=True):
        totals[label][0] += before
        totals[label][1] += after
    orbits = {name: perfect_orbit_counts(*inputs, totals[name, 9])
              for name, inputs in orbit_inputs.items()}
    return rules, totals, orbits


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--case', action='append')
    parser.add_argument('--after-replacements', action='store_true',
                        help='also require the earlier idle-pair replacement rules')
    parser.add_argument('--perfect-orbits', action='store_true',
                        help='count perfect thirds up to cut-two symmetry')
    args = parser.parse_args()
    cases = list(map(json.loads, COVER.read_bytes().splitlines()))
    if args.case:
        wanted = set(args.case)
        cases = [row for row in cases if row['case_id'] in wanted]
        if len(cases) != len(wanted):
            parser.error('An unknown case was requested')
    with TemporaryDirectory(prefix='d18-dense-switches-') as temporary:
        rules, counts, orbits = audit(compile_switch_counter(temporary), cases,
                                      after_replacements=args.after_replacements,
                                      perfect_orbits=args.perfect_orbits)
    for size in (8, 9):
        before = after = affected = empty = 0
        for name in rules:
            initial, retained = counts[name, size]
            before += initial
            after += retained
            affected += retained < initial
            empty += not retained
            if args.case:
                print(f'{name} size {size} with {rules[name]} switch bans. {initial:,} to {retained:,}.')
        print(f'Size {size}. {before:,} to {after:,} labelled matchings across {len(rules):,} starts. '
              f'{affected:,} starts reduced and {empty:,} empty.')
    print(f'{sum(rules.values()):,} strict switch bans in {sum(bool(n) for n in rules.values()):,} starts.')
    if args.perfect_orbits:
        for name, (before, after) in orbits.items():
            if args.case:
                print(f'{name} perfect thirds up to cut-two symmetry. {before:,} to {after:,}.')
        before = sum(initial for initial, _ in orbits.values())
        after = sum(retained for _, retained in orbits.values())
        print(f'Perfect thirds up to cut-two symmetry. {before:,} to {after:,} classes '
              f'across {len(orbits):,} starts.')


if __name__ == '__main__':
    main()
