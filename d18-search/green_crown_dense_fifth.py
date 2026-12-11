"""Join nine-wire crown catalogues allowing effective middle comparisons."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from tempfile import TemporaryDirectory

from d17_fifth_intersection import edge_bits, matching_masks, nonredundant_mask
from d17_fourth_compatibility import join, lift
from diamond_block_replay import compile_token
from diamond_classes import mapped_image
from green_crown_descent import SIGNS, green18_legal_edges, green_block_image
from green_crown_fifth import (ALL_AMBIENT, DELETIONS, FORK_AND_PAIR, REFERENCE_PREFIXES,
                              matchings, reference_symmetries, template)
from green_crown_placements import OUTER, REAL, cut_two_supports, unordered_comparisons
from half_blind_equality_fifths import EqualityCatalogue
from nine_wire_prefix_cover import WIDTH, budget_prefixes, normalized_placements
from prefix_compression import restriction_state, variable_tables
from preparation_comparisons import minimum_five_layer_comparisons
from preparation_image_cover import fastcore, image_signature


NARROW = 9
COMPARISONS = tuple(edge_bits(NARROW))
MATCHING_ROWS = tuple((mask, tuple(edge for i, edge in enumerate(COMPARISONS) if mask >> i & 1))
                      for mask in matching_masks(NARROW))


class FifthCatalogues:
    """Reuse fifth-matching catalogues on checked signed-equivalent images."""

    def __init__(self, token):
        self.tails = EqualityCatalogue(token)
        self.parents = defaultdict(list)

    @cache
    def for_prefix(self, reference, extra):
        prefix = (*REFERENCE_PREFIXES[reference], *((edge,) for edge in extra))
        image = fastcore.outputs(NARROW, prefix)
        # For two middle comparisons, check equality and allow all larger counts.
        equality_only = len(extra) == 2
        bucket = self.parents[equality_only, image_signature(NARROW, image)]
        for previous, active, rows in bucket:
            transport = fastcore.equivalent(previous, image, NARROW, budget=1_000_000)
            if transport is not None:
                if mapped_image(previous, *transport) != image:
                    raise ValueError('The catalogue transport changes the nine-wire image')
                return active, rows, transport[0]
        active = nonredundant_mask(NARROW, image)
        preparation = sum(map(len, prefix))
        bound = minimum_five_layer_comparisons(NARROW)
        need = bound - preparation
        rows = tuple(mask for mask, layer in MATCHING_ROWS
                     if not mask & ~active and mask.bit_count() >= need
                     and (equality_only and preparation + mask.bit_count() > bound
                          or self.tails.has_tail(fastcore.apply_layer(NARROW, image, layer), (*prefix, layer))))
        bucket.append((image, active, rows))
        return active, rows, tuple(range(NARROW))


@cache
def reference_columns(reference):
    columns = list(variable_tables(NARROW))
    for layer in REFERENCE_PREFIXES[reference]:
        for a, b in layer:
            x, y = columns[a], columns[b]
            columns[a], columns[b] = x & y, x | y
    return tuple(columns)


@dataclass(frozen=True, slots=True)
class Projection:
    reference: int
    dual: bool
    tracks: tuple
    columns: tuple
    extra: tuple = ()

    def advance(self, layer, *, maximum=1):
        tracks = list(self.tracks)
        columns = list(self.columns)
        extra = self.extra
        for a, b in layer:
            left, right = tracks[a], tracks[b]
            if not (0 <= left < NARROW and 0 <= right < NARROW):
                swap = left > right
            else:
                x, y = columns[left], columns[right]
                if x == y:
                    continue
                if x & ~y and y & ~x:
                    if len(extra) >= maximum:
                        return None
                    low, high = sorted((left, right))
                    columns[low], columns[high] = x & y, x | y
                    tracks[a], tracks[b] = (high, low) if self.dual else (low, high)
                    extra = (*extra, (low, high))
                    continue
                swap = bool(x & ~y) != self.dual
            if swap:
                tracks[a], tracks[b] = right, left
        return Projection(self.reference, self.dual, tuple(tracks), tuple(columns), extra)

    def view(self):
        return self.reference, self.extra, tuple(self.tracks.index(v) for v in range(NARROW))


@cache
def prepared_tracks(pins):
    reference, order = template({v: v for v in REAL.difference(pins)})
    dual = reference == FORK_AND_PAIR and order[0] > order[1]
    return reference, dual, dict(zip(order, range(NARROW), strict=True))


def initial_projection(labels, signs, pins):
    reference, dual, positions = prepared_tracks(pins)
    fixed = signs | {v: SIGNS[v] for v in pins}
    track = {v: s if s < 0 else NARROW - 1 + s for v, s in fixed.items()}
    track.update(positions)
    return Projection(reference, dual, tuple(track[v] for v in labels), reference_columns(reference))


def cut_three_projections(start, third, *, maximum=1):
    """Prepare the same nine-wire states once for all fourth matchings of a third."""
    projections = set()
    for labels, signs in cut_two_supports(start):
        scopes = unordered_comparisons(labels, signs, third)
        if len(scopes) > len(DELETIONS[0]) + maximum:
            continue
        for pins in DELETIONS:
            if sum(a not in pins and b not in pins for a, b in scopes) > maximum:
                continue
            projection = initial_projection(labels, signs, pins).advance(third, maximum=maximum)
            if projection is None:
                raise ValueError('The third has more effects than its crown comparison scope predicts')
            projections.add(projection)
    return projections


def cut_four_views(projections, fourth, *, maximum=1):
    return {routed.view() for state in projections
            if (routed := state.advance(fourth, maximum=maximum)) is not None}


def common_fifth(views, catalogues):
    lifted = []
    for reference, extra, order in views:
        active, rows, transport = catalogues.for_prefix(reference, extra)
        if not rows:
            return False
        lifted.append(lift(active, rows, tuple(order[v] for v in transport), ambient=WIDTH))
    lifted.sort(key=lambda view: len(view[1]))
    return bool(join(lifted, ALL_AMBIENT)[1])


def saved_continuations(catalogues):
    counted = Counter()
    for _, start, (third, fourth), _ in budget_prefixes():
        projections = cut_three_projections(start, third, maximum=2)
        by_count = (set(), set(), set())
        for view in cut_four_views(projections, fourth, maximum=2):
            by_count[len(view[1])].add(view)
        unchanged, once, twice = by_count
        counted['starts with a one-comparison view'] += bool(once)
        counted['one-comparison views'] += len(once)
        counted['starts with a two-comparison view'] += bool(twice)
        counted['two-comparison views'] += len(twice)
        if unchanged and not common_fifth(unchanged, catalogues):
            counted['excluded by unchanged views'] += 1
        elif once and not common_fifth(unchanged | once, catalogues):
            counted['additional exclusions with one comparison'] += 1
            prefix = (*start, third, fourth)
            if all(len(restriction_state(prefix, signs)[0]) >= 3
                   for signs in normalized_placements(start[0], WIDTH)):
                counted['one-comparison exclusions passing the normalized nine-wire cut-four counts'] += 1
        elif twice and not common_fifth(unchanged | once | twice, catalogues):
            counted['additional exclusions with two comparisons'] += 1
    return counted


def green_perfect_fourths(catalogues):
    """Count the Green perfect fourths with six effective crown comparisons."""
    legal = green18_legal_edges(green_block_image())
    neighbors = {v: {b for a, b in legal if a == v and b in REAL} for v in REAL}
    outer_neighbors = {v: {b for a, b in legal if a == v and (a in OUTER or b in OUTER)}
                       for v in range(WIDTH)}
    symmetries = tuple(reference_symmetries())
    signs = {1: -2, 8: 2, 9: -2, 16: 2}
    initial = {pins: initial_projection(tuple(range(WIDTH)), signs, pins) for pins in DELETIONS}
    counted = Counter()
    verdicts = {}

    @cache
    def lifts(unused):
        return tuple(matchings(tuple(sorted(OUTER | unused)), 3, outer_neighbors))

    for fourth in matchings(tuple(sorted(REAL)), 6, neighbors):
        unused = REAL - {v for edge in fourth for v in edge}
        extensions = lifts(frozenset(unused))
        if not extensions:
            continue
        result = verdicts.get(fourth)
        if result is None:
            full = (*fourth, *extensions[0])
            views = cut_four_views(initial.values(), full)
            if not views:
                result = 'no nine-wire views'
            elif common_fifth(views, catalogues):
                result = 'joint fifth exists'
            else:
                result = 'excluded'
            counted[result, 'orbits'] += 1
            for order in symmetries:
                mapped = tuple(sorted(tuple(sorted((order[a], order[b]))) for a, b in fourth))
                verdicts[mapped] = result
        counted[result, 'projections'] += 1
        counted[result, 'perfect fourths'] += len(extensions)
    return counted


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--green', action='store_true', help='check the six-comparison perfect fourths of e18_3')
    parser.add_argument('--replay-cache', type=Path, help='reuse completed narrow replays from this directory')
    args = parser.parse_args()
    with TemporaryDirectory(prefix='green-crown-dense-fifth-') as directory:
        catalogues = FifthCatalogues(compile_token(Path(directory), replay_cache=args.replay_cache))
        print(dict(green_perfect_fourths(catalogues) if args.green else saved_continuations(catalogues)))
        print('Distinct nine-wire preparations', sum(map(len, catalogues.parents.values())))
        print('Five-layer image replays', dict(catalogues.tails.counts))


if __name__ == '__main__':
    main()
