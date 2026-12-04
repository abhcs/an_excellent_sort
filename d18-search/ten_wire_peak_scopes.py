"""Couple fifth-layer saturation constraints before choosing a fourth."""

from argparse import ArgumentParser
from itertools import combinations
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from typing import NamedTuple

from augmentation_cover import third_symmetries
from preparation_comparisons import (after_matching, effective_edges, fourth_comparison_scopes,
                                     minimal_scopes, placement_bank)
from replay_fourth_frontier import check_archive_coverage
from r0381_sparse_thirds import COVER, HERE, WIDTH, cut_three_symmetry_orders, fastcore
from signed_branch_replay import compile_fiber_counter, cut_three
from signed_fourth_cover import BITS, fourth_scopes, screen_fourths
from two_layer_cover import type_step


class PeakView(NamedTuple):
    real: int
    crossing: int
    swaps: int
    scope: int
    minimum: int


class PeakPair(NamedTuple):
    left: PeakView
    right: PeakView
    parity_edges: int
    initially_odd: bool

    def excludes(self, fourth):
        return ((fourth & self.left.scope).bit_count() < self.left.minimum
                and (fourth & self.right.scope).bit_count() < self.right.minimum
                and bool((fourth & self.parity_edges).bit_count() & 1) != self.initially_odd)

    def count_scope(self):
        """Relax an odd intersection to an ordinary count scope using C_6(10)."""
        if not self.initially_odd:
            raise ValueError('An even intersection does not imply a count scope')
        scope = self.left.scope | self.right.scope | self.parity_edges
        left, right = self.left.minimum, self.right.minimum
        # A parity flip spends an edge outside both count scopes.
        return scope, min(max(left, right - 1), max(right, left - 1))


def preparation_view(state, third, available, minimum):
    columns, _ = after_matching(state.columns, state.signs, state.used, third)
    real = sum(1 << v for v, values in enumerate(columns) if values is not None)
    signs = type_step(state.signs, third)
    scope = sum(BITS[edge] for edge in effective_edges(columns)) & available
    crossing = sum(bit for (a, b), bit in BITS.items() if (real >> a ^ real >> b) & 1) & available
    swaps = sum(bit for (a, b), bit in BITS.items() if crossing & bit and signs[a] > signs[b])
    return PeakView(real, crossing, swaps, scope, minimum)


def ten_wire_views(states, third, available):
    """Project disjoint ten-real preparations from cut two to cut three."""
    chosen = sum(BITS[edge] for edge in third)
    views = {}
    for state, initial in states:
        effective = state.effective & chosen
        count = state.comparisons + effective.bit_count()
        # A total of four at cut four can only be attained with disjoint gates.
        if count > 4 or effective & state.touches:
            continue
        view = preparation_view(state, third, available, 5 - count)
        views.setdefault(view, initial)
    return views


def peak_pairs(views):
    for left, right in combinations(views, 2):
        # The common real count changes parity only if both reals cross
        # this pair's boundary and exactly one of them changes endpoint.
        parity = left.crossing & right.crossing & (left.swaps ^ right.swaps)
        odd = bool((left.real & right.real).bit_count() & 1)
        if parity or odd:
            yield PeakPair(left, right, parity, odd)


def count_family(prefix, third, states, prep_states, counter, screen):
    image, ordinary, fibers, _ = cut_three(prefix, third, counter, rich_slices=True)
    legal, prior = fourth_scopes(prefix, third, image, ordinary, fibers, fixed_third=True)
    orders = cut_three_symmetry_orders(image)
    counts, equality = fourth_comparison_scopes(third, legal, prep_states)
    existing = minimal_scopes((*prior, *counts.items(), *equality.items()), orders)
    views = ten_wire_views(states, third, sum(BITS[e] for e in legal))
    additions = {rule.count_scope() for rule in peak_pairs(views) if rule.initially_odd}
    combined = minimal_scopes((*existing, *additions), orders)
    base, _ = screen_fourths(screen, '1\n0 1 0\n0\n', (), legal, existing,
                             count_only=True, symmetries=orders)
    if combined == existing:
        return base, base, len(additions)
    reduced, _ = screen_fourths(screen, '1\n0 1 0\n0\n', (), legal, combined,
                                count_only=True, symmetries=orders)
    return base, reduced, len(additions)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--case')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--third-index', type=int, action='append',
                      help='count all fourths for this index in the perfect third cover')
    mode.add_argument('--archive', type=Path, help='check the exact parity predicate on an archived frontier')
    args = parser.parse_args()
    manifest = json.loads(args.archive.read_bytes()) if args.archive else None
    case = manifest['case'] if manifest else args.case or 'n18-r0000'
    if args.case is not None and args.case != case:
        parser.error('The archive belongs to another two-layer start')
    row = next((row for row in map(json.loads, COVER.read_bytes().splitlines())
                if row['case_id'] == case), None)
    if row is None:
        parser.error('Expected a known two-layer start')
    prefix = tuple(tuple(map(tuple, layer)) for layer in row['layers'])
    states = tuple((state, signs) for state, signs in placement_bank(
        prefix, (10,), include_ten_wire_equality=True).items() if not state.repeated)
    if manifest is not None:
        fourths = check_archive_coverage(manifest, args.archive.parent)
        third = tuple(map(tuple, manifest['third']))
        parent = fastcore.outputs(WIDTH, (*prefix, third))
        available = sum(BITS[edge] for edge in fastcore.nonredundant(WIDTH, parent))
        rules = tuple(peak_pairs(ten_wire_views(states, third, available)))
        masks = (sum(BITS[edge] for edge in fourth) for fourth in fourths)
        covered = sum(any(rule.excludes(mask) for rule in rules) for mask in masks)
        print(f'{case}. {len(rules):,} parity rules exclude {covered:,} of {len(fourths):,} archived fourths.')
        return
    image = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    thirds = fastcore.canonical_layers(WIDTH, active, 9, third_symmetries(image), requirements=((active, 9),))
    if args.third_index and any(not 0 <= index < len(thirds) for index in args.third_index):
        parser.error('The third index must be within the perfect third cover')
    if not args.third_index:
        with_views = with_pairs = with_unary = 0
        for third in thirds:
            views = ten_wire_views(states, third, (1 << len(BITS)) - 1)
            pairs = tuple(peak_pairs(views))
            with_views += bool(views)
            with_pairs += bool(pairs)
            with_unary += any(rule.initially_odd and rule.count_scope()[1] == 1 for rule in pairs)
        print(f'{case}. {len(thirds):,} perfect thirds, {with_views:,} with views, {with_pairs:,} with '
              f'a parity rule, {with_unary:,} with a parity rule expressible as an edge hit.')
        return
    prep_states = placement_bank(prefix)
    with TemporaryDirectory(prefix='d18-ten-wire-peaks-') as temporary:
        directory = Path(temporary)
        counter = compile_fiber_counter(directory)
        screen = directory / 'signed_mate_screen'
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'signed_mate_screen.cpp'),
                        '-o', str(screen)], check=True)
        for index in args.third_index:
            baseline, reduced, rules = count_family(prefix, thirds[index], states, prep_states, counter, screen)
            print(f'{case} third {index}. {baseline:,} to {reduced:,} fourths '
                  f'with {rules:,} parity count scopes.', flush=True)


if __name__ == '__main__':
    main()
