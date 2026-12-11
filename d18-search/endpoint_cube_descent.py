"""Verify the cut-two image from jointly releasing path endpoints."""

from collections import Counter, defaultdict
from hashlib import sha256
from itertools import permutations, product
import json

from isolated_pair_descent import COVER, isolated_pairs, project
from late_pair_acceptance import RUN, WORDS, accepted_ordinary, maximal_chain_rows, weight_masks
from rank_activity import bit_positions
from sparse_third_projections import read_records
from two_layer_cover import type_step
from two_layer_pair_acceptance import ordinary_prefix, profile, requirements


CONTROL = (
    ((0, 1), (2, 12), (3, 5), (4, 6), (7, 14), (9, 15), (10, 16), (11, 13)),
    ((0, 6), (1, 5), (3, 7), (8, 10), (9, 12), (11, 14), (15, 16)),
    ((0, 1), (2, 4), (5, 7), (6, 11), (8, 9), (10, 12), (14, 15)),
    ((0, 3), (1, 8), (2, 5), (4, 6), (7, 9), (10, 16), (11, 14), (13, 15)),
    ((1, 4), (3, 5), (6, 7), (8, 11), (9, 13), (10, 14), (15, 16)),
    ((0, 2), (1, 3), (4, 6), (5, 8), (7, 10), (9, 11), (12, 13), (14, 15)),
    ((2, 3), (4, 5), (6, 8), (7, 9), (10, 11), (12, 14), (13, 15)),
    tuple((v, v + 1) for v in range(1, 16, 2)),
)
CONTROL_PROFILE = ((3, 1),) * 5 + ((4, 1),) + ((2, 2),) * 2 + ((1, 2),) * 2 + ((1, 3),) * 4 + ((1, 4),)


def masks(bits):
    yield 0
    subset = bits
    while subset:
        yield subset
        subset = (subset - 1) & bits


def bitmask(wires):
    return sum(1 << v for v in wires)


def components(prefix):
    first, second = prefix
    singleton, = set(range(len(RUN))) - {v for edge in first for v in edge}
    mate = {v: u for a, b in second for v, u in ((a, b), (b, a))}
    blocks = []
    incidence = defaultdict(list)
    for a, b in (*first, (singleton, singleton)):
        low, high = min(a, mate.get(a, a)), max(b, mate.get(b, b))
        index = len(blocks)
        blocks.append({low: (a, -1), high: (b, 1)})
        incidence[low].append(index)
        incidence[high].append(index)
    unseen = set(incidence)
    paths, cycles = [], []
    while unseen:
        start = min(unseen, key=lambda v: (len(incidence[v]), v))
        vertices, edges = [start], []
        current = start
        while True:
            options = [e for e in incidence[current] if not edges or e != edges[-1]]
            if not options:
                paths.append((tuple(vertices), tuple(edges)))
                break
            index = options[0]
            edges.append(index)
            other, = blocks[index].keys() - {current}
            if other == start:
                cycles.append((tuple(vertices), tuple(edges)))
                break
            vertices.append(other)
            current = other
        unseen.difference_update(vertices)
    return blocks, paths, cycles


def endpoint_placements(blocks, paths, cycles):
    """Yield the input signs and the released output ports."""
    cycle_marks = tuple(blocks[edge][v] for vertices, edges in cycles for v, edge in zip(vertices, edges, strict=True))
    choices = []
    for vertices, edges in paths:
        left = tuple(blocks[e][v] for v, e in zip(vertices[1:], edges, strict=True))
        right = tuple(blocks[e][v] for v, e in zip(vertices[:-1], edges, strict=True))
        choices.append(((vertices[0], left), (vertices[-1], right)))
    for selected in product(*choices):
        omitted = {v for v, _ in selected}
        signs = dict((*cycle_marks, *(pin for _, pins in selected for pin in pins)))
        yield tuple(signs.get(v, 0) for v in range(len(RUN))), omitted


def check_releases(prefix, counts):
    blocks, paths, cycles = components(prefix)
    if len(cycles) > 1 or any(len(vertices) != 2 for vertices, _ in cycles):
        raise ValueError('A majority-target projection has an unexpected cycle')
    ends = {v for vertices, _ in paths for v in (vertices[0], vertices[-1])}
    mixed = {edge for edge in prefix[1] if set(edge) <= ends and tuple(counts[v] for v in edge) == ((3, 1), (1, 3))}
    if {v for edge in mixed for v in edge} != {v for v in ends if sum(counts[v]) == 4}:
        raise ValueError('Mixed comparisons fail to pair the degree-one rank types')
    lows = {v for v, (_, b) in enumerate(counts) if b == 1}
    highs = {v for v, (a, _) in enumerate(counts) if a == 1}
    base = tuple(1 if v in highs else -1 if v in lows else 0 for v in range(len(RUN)))
    checked = 0
    for placed, omitted in endpoint_placements(blocks, paths, cycles):
        if any(placed[a] == placed[b] == 0 for a, b in prefix[0]):
            raise ValueError('The release leaves a first-layer comparison')
        placed = type_step(placed, prefix[0])
        actual = {edge for edge in prefix[1] if all(not placed[v] for v in edge)}
        if actual != {edge for edge in mixed if set(edge) <= omitted}:
            raise ValueError('The release leaves the wrong comparisons')
        if type_step(placed, prefix[1]) != tuple(0 if v in omitted else sign for v, sign in enumerate(base)):
            raise ValueError('The release has the wrong fixed output ports')
        if sum(sign == 0 for sign in placed) != 7:
            raise ValueError('The release does not have seven reals')
        checked += 1
    return len(cycles), checked


def audit():
    source = COVER.read_bytes()
    if sha256(source).hexdigest() != read_records(COVER.with_suffix('.summary.json'))['sha256']:
        raise ValueError('The D(18) cover changed')
    counts = Counter()
    covered = set()
    acyclic = set()
    classes = set()
    for row in map(json.loads, source.splitlines()):
        for deleted in range(len(RUN) + 3):
            restricted = project(row['layers'], deleted)
            for pair in isolated_pairs(restricted):
                prefix = ordinary_prefix(restricted, pair)
                types = profile(prefix)
                if types.count((2, 2)) > 3:
                    continue
                circuits, releases = check_releases(prefix, types)
                counts['projections'] += 1
                counts['releases'] += releases
                covered.add(row['case_id'])
                if not circuits:
                    acyclic.add(row['case_id'])
                normal = min(tuple(sorted(types)), tuple(sorted((b, a) for a, b in types)))
                classes.add((normal, circuits))
    return counts, len(covered), len(acyclic), len(classes)


def perfect_matching_masks(wires):
    if not wires:
        yield ()
        return
    a, *remaining = wires
    for b in remaining:
        for tail in perfect_matching_masks([v for v in remaining if v != b]):
            yield ((1 << a) | (1 << b), *tail)


def missing_supports(image, high, internal, endpoints):
    absent = []
    for changed in sorted(masks(endpoints), key=int.bit_count):
        if any(earlier & changed == earlier for earlier in absent):
            continue
        base = high ^ changed
        if any(not image >> (base | free) & 1 for free in masks(internal)):
            absent.append(changed)
    return tuple(absent)


def check_control():
    image = maximal_chain_rows(accepted_ordinary(CONTROL))
    needed = requirements(image, weight_masks())
    if any(a < c or b < d for (a, b), (c, d) in zip(CONTROL_PROFILE, needed, strict=True)):
        raise ValueError('The control fails the rank profile')
    high = bitmask(range(8, 15))
    low = bitmask(range(6))
    internal = bitmask((6, 7))
    mandatory = set(masks(high)) | {(WORDS - 1) ^ row for row in masks(low)}
    mandatory.update(high | free for free in masks(internal))
    for wire in bit_positions(high | low):
        base = high & ~(1 << wire)
        for added in masks(internal | (1 << wire)):
            row = base | added
            if wire == 5 and row >> wire & 1 and not row >> 6 & 1:
                continue
            if wire == 14 and row >> 7 & 1 and not row >> wire & 1:
                continue
            mandatory.add(row)
    if any(not image >> row & 1 for row in mandatory):
        raise ValueError('The control fails a required single-release image')
    ends = (0, 1, 2, 3, 8, 9, 10, 11, 12, 13)
    clauses = missing_supports(image, high, internal, bitmask(ends))
    by_size = Counter(mask.bit_count() for mask in clauses)
    baseline = tuple(mask for mask in clauses if mask.bit_count() <= 2)
    all_paths = tuple(perfect_matching_masks(ends))
    all_mixed = tuple(tuple((1 << a) | (1 << b) for a, b in zip(range(4), order, strict=True))
                      for order in permutations(range(10, 14)))
    paired = complete = 0
    for paths, mixed in product(all_paths, all_mixed):
        edges = (*paths, *mixed)
        paired += all(any(edge & clause == edge for edge in edges) for clause in baseline)
        complete += all(any(edge & clause == edge for edge in edges) for clause in clauses)
    if (image.bit_count(), sum(by_size.values()), paired, complete) != (12004, 49, 2520, 0):
        raise ValueError((image.bit_count(), dict(by_size), paired, complete))
    return len(all_paths) * len(all_mixed), paired, by_size


if __name__ == '__main__':
    counts, starts, acyclic, classes = audit()
    print(dict(counts), f'across {starts} starts. {acyclic} have an acyclic projection. {classes} profiles up to reflection and cycle count.')
    choices, paired, clauses = check_control()
    print(f'{choices:,} matching pairs checked. {paired:,} meet the two-endpoint tests and zero meet all releases.')
    print('Minimal missing release sets by size', dict(sorted(clauses.items())))
