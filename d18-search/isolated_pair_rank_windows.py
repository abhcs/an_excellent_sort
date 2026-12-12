"""Replay joint rank-window demands from an isolated first-layer pair."""

from collections import Counter, defaultdict
from functools import cache
from hashlib import sha256
from itertools import combinations
import json

from early_fanin_descent import support_trace
from isolated_pair_descent import COVER, HERE, isolated_pairs, project
from late_pair_acceptance import PAIR, RUN, VARIABLES, accepted_ordinary, maximal_chain_rows, weight_masks
from netsat import verify_all
from paired_rank_paths import pack_rows
from rank_activity import bit_positions
from r0381_obligation_cover import fastcore
from signed_landing_subsumption import has_matching
from sparse_third_projections import read_records
from two_layer_cover import network, signature
from two_layer_pair_acceptance import FACET_CONTROL, control_mergers, ordinary_prefix, profile


REAL_WIDTH = len(RUN)


def rank_mask(lo, hi):
    return ((1 << (hi + 1)) - 1) ^ ((1 << lo) - 1)


def required_windows(counts):
    """Ranks at which the two prepared values and one free value must merge."""
    return tuple(rank_mask(b - 1, REAL_WIDTH - a) for a, b in counts)


def edge_windows(image, weights):
    """Return the rank window of every wire with fixed spectators in the image."""
    masks = []
    for wire, bits in enumerate(VARIABLES):
        edges = image & (image >> (1 << wire)) & ~bits
        masks.append(sum(1 << rank for rank, weight in enumerate(reversed(weights[:-1])) if edges & weight))
    return tuple(masks)


def face_bases(image, dimension):
    """Find every fixed spectator assignment for each choice of free wires."""
    @cache
    def bases(axes):
        if not axes:
            return image
        wire = axes[-1]
        previous = bases(axes[:-1])
        return previous & (previous >> (1 << wire)) & ~VARIABLES[wire]

    return {axes: base for axes in combinations(range(REAL_WIDTH), dimension) if (base := bases(axes))}


def rank_faces(image, weights, dimension):
    """Find the possible first rank of each face."""
    ranks = tuple(reversed(weights[:-dimension]))
    return {axes: sum(1 << rank for rank, mask in enumerate(ranks) if base & mask)
            for axes, base in face_bases(image, dimension).items()}


def prepared_prefixes():
    raw = COVER.read_bytes()
    declared = read_records(COVER.with_suffix('.summary.json'))
    records = tuple(map(json.loads, raw.splitlines()))
    if len(records) != 411 or sha256(raw).hexdigest() != declared['sha256']:
        raise ValueError('The complete D(18) cover changed')
    ordinary = defaultdict(set)
    projections = set()
    for record in records:
        first, second = record['layers']
        if len(second) != 8:
            continue
        for deleted in {wire for edge in second for wire in edge}:
            prefix = project((first, second), deleted)
            if (len(prefix[0]), len(prefix[1])) != (8, 7):
                raise ValueError('The normalized single deletion changed size')
            for pair in isolated_pairs(prefix):
                ordinary[signature(REAL_WIDTH, *ordinary_prefix(prefix, pair))].add(record['case_id'])
                projections.add((record['case_id'], deleted))
    return ordinary, projections


def cover_profiles():
    by_prefix, projections = prepared_prefixes()
    weights = weight_masks()
    profiles = defaultdict(set)
    tested = Counter()
    spectators = Counter()
    shared_window = set()
    demands = {}
    for shape, starts in by_prefix.items():
        ordinary = network(shape)
        counts = profile(ordinary)
        image = pack_rows(REAL_WIDTH, fastcore.outputs(REAL_WIDTH, ordinary))
        if edge_windows(image, weights) != required_windows(counts):
            raise ValueError('An ordinary rank window disagrees with the direct Boolean image')
        supports = support_trace(REAL_WIDTH, ordinary)
        faces = {dimension: rank_faces(image, weights, dimension) for dimension in (2, 3)}
        for dimension, available in faces.items():
            for axes in combinations(range(REAL_WIDTH), dimension):
                if not any(supports[a] & supports[b] for a, b in combinations(axes, 2)):
                    low = sum(counts[wire][1] - 1 for wire in axes)
                    high = REAL_WIDTH - sum(counts[wire][0] for wire in axes)
                    if rank_mask(low, high) != available.get(axes, 0):
                        raise ValueError('A disjoint-support rank window disagrees with the direct Boolean image')
                    tested[dimension] += 1
        for base in face_bases(image, 6).values():
            spectators[sum(bool(base & bits) and bool(base & ~bits) for bits in VARIABLES)] += 1
            if all(base & weights[REAL_WIDTH - 6 - rank] for rank in (3, 4, 5)):
                shared_window.update(starts)
        profiles[tuple(sorted(counts))].update(starts)
        demands[shape] = (required_windows(counts), faces[2], faces[3])
    covered = set.union(*profiles.values())
    if len(covered) != 267 or shared_window != covered:
        raise ValueError('The projected whole-start cover or its common six-wire window changed')
    if spectators != {0: 13_476, 1: 30_472, 2: 22_218, 3: 4_826, 4: 498}:
        raise ValueError('The number of varying spectators for a six-wire face changed')
    witness = read_records(HERE / 'results' / 'twelve-wire-six-layer-preparation.json')
    sorter = (*witness['preparation'], *witness['suffix'])
    if len(sorter) != 8 or not verify_all(12, sorter):
        raise ValueError('The twelve-wire, eight-layer sorter failed')
    print(f'{len(covered)} starts, {len(projections):,} signed deletions, '
          f'{len(by_prefix)} ordinary prefixes and {len(profiles)} rank profiles.')
    print(f'Checked all ordinary single-wire windows and {tested[2]:,} two-wire and '
          f'{tested[3]:,} three-wire disjoint-support faces.')
    print(f'All {sum(spectators.values()):,} choices of six axes have at most '
          f'{max(spectators)} varying spectators over all allowed bases.')
    return profiles, weights, demands


def matches_profile(windows, available):
    domains = tuple(tuple(wire for wire, permitted in enumerate(available) if not needed & ~permitted)
                    for needed in windows)
    return has_matching(domains)


def fits_rank_faces(windows, rectangles, available, available_faces, triples=None, available_triples=None):
    """Check one common wire assignment for the rank-window demands."""
    full = (1 << REAL_WIDTH) - 1
    domains = tuple(sum(1 << wire for wire, permitted in enumerate(available) if not needed & ~permitted)
                    for needed in windows)
    if not all(domains):
        return False

    @cache
    def partners(mask):
        choices = [full ^ (1 << wire) if not mask else 0 for wire in range(REAL_WIDTH)]
        if mask:
            for (a, b), ranks in available_faces.items():
                if not mask & ~ranks:
                    choices[a] |= 1 << b
                    choices[b] |= 1 << a
        return tuple(choices)

    restrictions = tuple(tuple(
        partners(rectangles.get(tuple(sorted((a, b))), 0)) for b in range(REAL_WIDTH)
    ) for a in range(REAL_WIDTH))

    @cache
    def third_partners(mask, anchors):
        return sum(1 << v for v in range(REAL_WIDTH)
                   if v not in anchors and not mask & ~available_triples.get(tuple(sorted((*anchors, v))), 0))

    def propagate(pending):
        while True:
            narrowed = []
            for wire, domain in pending:
                supported = sum(1 << to for to in bit_positions(domain)
                                if all(restrictions[wire][other][to] & other_domain
                                       for other, other_domain in pending if other != wire))
                if not supported:
                    return None
                narrowed.append((wire, supported))
            reduced = tuple(narrowed)
            if reduced == pending:
                return reduced
            pending = reduced

    @cache
    def place(pending, placed):
        if not pending:
            return True
        ready = propagate(pending)
        if ready is None or not has_matching(tuple(tuple(bit_positions(domain)) for _, domain in ready)):
            return False
        wire, candidates = min(ready, key=lambda item: item[1].bit_count())
        remaining = tuple(item for item in ready if item[0] != wire)
        for to in bit_positions(candidates):
            child = []
            for other, domain in remaining:
                allowed = domain & restrictions[wire][other][to]
                for previous, destination in placed:
                    mask = triples.get(tuple(sorted((previous, wire, other))), 0)
                    if mask:
                        allowed &= third_partners(mask, tuple(sorted((destination, to))))
                if not allowed:
                    break
                child.append((other, allowed))
            else:
                assigned = (*placed, (wire, to)) if triples else ()
                if place(tuple(child), assigned):
                    return True
        return False

    return place(tuple(enumerate(domains)), ())


def check_mergers(profiles, weights, demands):
    mergers = set(control_mergers()) | {FACET_CONTROL}
    raw_passes = Counter()
    chain_passes = Counter()
    rectangle_passes = set()
    triple_passes = set()
    for suffix in sorted(mergers):
        image = accepted_ordinary(suffix, PAIR)
        raw = edge_windows(image, weights)
        chain_image = maximal_chain_rows(image)
        chain = edge_windows(chain_image, weights)
        faces = rank_faces(chain_image, weights, 2)
        triples = rank_faces(chain_image, weights, 3)
        for counts in profiles:
            needed = required_windows(counts)
            if matches_profile(needed, raw):
                raw_passes[counts] += 1
            if matches_profile(needed, chain):
                chain_passes[counts] += 1
        for shape, (windows, rectangles, wanted_triples) in demands.items():
            if shape in triple_passes or not fits_rank_faces(windows, rectangles, chain, faces):
                continue
            rectangle_passes.add(shape)
            if fits_rank_faces(windows, rectangles, chain, faces, wanted_triples, triples):
                triple_passes.add(shape)
    print(f'{len(mergers)} control mergers checked. '
          f'Rank profiles admitted by raw faces {len(raw_passes)} and by faces on chains {len(chain_passes)}.')
    print(f'Admissible merger/profile pairs {sum(raw_passes.values())} raw and {sum(chain_passes.values())} on chains.')
    print(f'{len(rectangle_passes)} of {len(demands)} ordinary prefixes allow a shared placement for two-wire faces.')
    print(f'{len(triple_passes)} ordinary prefixes allow a shared placement through three-wire faces.')


if __name__ == '__main__':
    profiles, weights, demands = cover_profiles()
    check_mergers(profiles, weights, demands)
