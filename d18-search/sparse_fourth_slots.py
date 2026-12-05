"""Carry checked two-layer preparations forward to constrain the fourth matching."""

from argparse import ArgumentParser
from functools import lru_cache
import gzip
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory
from typing import NamedTuple

from balanced_eleven_views import comparison_scopes, product_views, sample_fourths
from cut_three_sparse_images import compile_visitor, sparse_first
from d17_cut_four import D17CutBank, unordered_pairs
from d17_cut_two_transport import additional_fourth_scopes
from diamond_classes import mapped_image
from fifth_slice_families import checked_layers
from r0381_obligation_cover import COVER, WIDTH, fastcore, layers_key, prefix_image
from r0381_sparse_thirds import CERTIFICATE, cut_three_symmetry_orders
from signed_branch_replay import compile_fiber_counter, cut_three, replay_catalogues
from signed_fourth_cover import BITS, INCIDENT, edges_in, fourth_scopes, projection_input, screen_fourths
from sparse_merger_scopes import D17_CAPS
from sparse_third_projections import (EDGES, checked_families, covered_slot_rows, merge_families,
                                     read_records, route_placement, slot_profile, write_records)


class Preparation(NamedTuple):
    second: tuple
    third: tuple
    fixed: int
    order: tuple
    complement: bool


class FourthFrontier(NamedTuple):
    image: frozenset
    states: tuple
    legal: set
    counts: tuple
    direct_hits: tuple
    eleven: tuple


CONFLICTS = tuple(INCIDENT[a] | INCIDENT[b] for a, b in EDGES)


def matching_mask(matching):
    return sum(BITS[edge] for edge in matching)


def routed_extension(effective, swaps, order, fixed, complement):
    """Append a real matching and untangle its output directions and fixed swaps."""
    positions = {wire: i for i, wire in enumerate(order)}
    after = list(order)
    added = []
    for index in edges_in(effective):
        a, b = EDGES[index]
        i, j = positions[a], positions[b]
        if (i > j) != complement:
            after[i], after[j] = after[j], after[i]
        added.append(tuple(sorted((i, j))))
    fixed, after = route_placement(fixed, after, swaps & ~effective)
    return tuple(sorted(added)), fixed, after


@lru_cache(maxsize=4096)
def narrow_image(width, second, third):
    words = fastcore.outputs(width, (sparse_first(D17_CAPS[width]), second, third))
    return words, unordered_pairs(width, words)


def placed_image(preparation):
    words, _ = narrow_image(len(preparation.order), preparation.second, preparation.third)
    return {preparation.fixed | word for word in mapped_image(words, preparation.order, preparation.complement)}


def advanced_preparations(second, third, cap):
    """Move as many disjoint third comparisons as possible into the second layer."""
    busy = {wire for edge in second for wire in edge}
    movable = tuple(edge for edge in third if busy.isdisjoint(edge))
    count = min(len(movable), cap - len(second))
    for moved in combinations(movable, count):
        yield tuple(sorted((*second, *moved))), tuple(edge for edge in third if edge not in moved)


def carried_profiles(rules, third, image, *, advance=False):
    """Check the three-layer narrow preparations embedded after this third."""
    selected = matching_mask(third)
    profiles = {}
    for rule in rules:
        effective = selected & (rule.scope ^ rule.required)
        width = len(rule.order)
        if selected & rule.required != rule.required or effective.bit_count() > D17_CAPS[width]:
            continue
        real = set(rule.order)
        if any(not real.issuperset(EDGES[i]) for i in edges_in(effective)):
            continue
        third_layer, fixed, order = routed_extension(effective, selected & rule.swaps, rule.order,
                                                      rule.fixed, rule.complement)
        _, unordered = narrow_image(width, rule.second, third_layer)
        scope = matching_mask(tuple(tuple(sorted((order[a], order[b]))) for a, b in unordered))
        plans = (advanced_preparations(rule.second, third_layer, D17_CAPS[width]) if advance
                 else ((rule.second, third_layer),))
        for second, last in plans:
            profile = slot_profile(scope, 0, order, last)
            if profile not in profiles:
                preparation = Preparation(second, last, fixed, order, rule.complement)
                if not placed_image(preparation) <= image:
                    raise ValueError('The carried preparation fails its cut-three inclusion')
                profiles[profile] = preparation
    return profiles


def verify_fourth(fourth, image, profile, preparation):
    """Independently replay the resulting signed cut-four inclusion."""
    mask = matching_mask(fourth)
    _, forbidden, chargeable, slots = profile
    effective = mask & chargeable
    if mask & forbidden or effective.bit_count() > slots:
        raise ValueError('The fourth exceeds the carried preparation budget')
    witness = placed_image(preparation)
    swaps = matching_mask(fastcore.nonredundant(WIDTH, witness)) & mask
    narrow, fixed, order = routed_extension(effective, swaps, preparation.order, preparation.fixed,
                                            preparation.complement)
    last = tuple(sorted((*preparation.third, *narrow)))
    width = len(order)
    occupied = {wire for edge in last for wire in edge}
    if len(last) > D17_CAPS[width] or len(occupied) != 2 * len(last):
        raise ValueError('The absorbed third preparation is outside the sparse D(17) cap')
    child = fastcore.apply_layer(WIDTH, image, fourth)
    if not placed_image(Preparation(preparation.second, last, fixed, order, preparation.complement)) <= child:
        raise ValueError('The carried preparation fails its cut-four inclusion')
    return dict(width=width, second=preparation.second, third=last, fixed=fixed, order=order,
                complement=preparation.complement)


@lru_cache(maxsize=8192)
def maximal_charge_matchings(chargeable, capacity):
    """Enumerate the inclusion-maximal charge matchings within the slot cap."""
    def visit(remaining, choices, matching, slots):
        if not remaining or not slots:
            yield matching
            return
        while choices:
            edge = choices & -choices
            choices ^= edge
            disjoint = ~CONFLICTS[edge.bit_length() - 1]
            yield from visit(remaining & disjoint, choices & disjoint, matching | edge, slots - 1)

    return tuple(visit(chargeable, chargeable, 0, capacity))


def compile_slot_scopes(profiles, legal, counts, direct_hits):
    """Express the carried slot rules as ordinary one-hit requirements."""
    legal_mask = matching_mask(legal)
    prior = set(counts) | {(scope, 1) for scope in direct_hits}
    ordered = sorted(prior, key=lambda row: (-row[1], row[0].bit_count(), row[0]))
    projected = set()
    for required, forbidden, chargeable, slots in profiles:
        if required:
            raise ValueError('A carried fourth profile must have its earlier gates already applied')
        projected.add((forbidden & legal_mask, chargeable & legal_mask, slots))
    ordinary = set()
    expanded = set()
    for forbidden, chargeable, slots in projected:
        scope = forbidden | chargeable
        if any((mask & ~forbidden).bit_count() < need or (mask & ~scope).bit_count() + slots < need
               for mask, need in ordered):
            continue
        ordinary.add(scope)
        for matching in maximal_charge_matchings(chargeable, slots):
            expanded.add(scope ^ matching)
    known = {scope for scope, _ in prior}
    basic = additional_fourth_scopes(known, ordinary)
    complete = additional_fourth_scopes(known, expanded)
    return basic, complete, len(expanded)


def fourth_frontier(prefix, third, visitor, counter, bank):
    image, ordinary, fibers, states = cut_three(prefix, third, counter, rich_slices=True)
    legal, counts = fourth_scopes(prefix, third, image, ordinary, fibers, fixed_third=True)
    eleven = product_views(visitor, image)
    counts = (*counts, *comparison_scopes(eleven, legal))
    return FourthFrontier(image, states, legal, counts, tuple(bank.fourth_scopes(counter, image, legal)), eleven)


def census(prefix, thirds, rules, visitor, counter, bank, screen, *, advance=False, join_header=None):
    # Count-only runs with no supplied catalogue have no fixed-view atlas pruning.
    header = '1\n0 1 0\n0\n' if join_header is None else join_header
    for third in thirds:
        frontier = fourth_frontier(prefix, third, visitor, counter, bank)
        profiles = carried_profiles(rules, third, frontier.image, advance=advance)
        basic, complete, expanded = compile_slot_scopes(profiles, frontier.legal, frontier.counts,
                                                        frontier.direct_hits)
        symmetries = cut_three_symmetry_orders(frontier.image)

        def run(extra, *, join=False):
            hits = sorted(set(frontier.direct_hits) | set(extra), key=lambda scope: (scope.bit_count(), scope))
            return screen_fourths(screen, header, frontier.states, frontier.legal, frontier.counts,
                                  count_only=not join, catalogue_join=join, fixed_views=join_header is not None,
                                  symmetries=symmetries, one_hit_scopes=hits, eleven_slices=frontier.eleven if join else ())

        before, _ = run(())
        with_hits, _ = run(basic)
        with_slots, survivors = run(complete, join=join_header is not None)
        if not 0 <= with_slots <= with_hits <= before:
            raise ValueError('The compiled slot requirements increased the fourth census')
        joined = f' {len(survivors):,} survive the projected join.' if join_header is not None else ''
        print(third, f'{before:,} baseline, {with_hits:,} with new hits, {with_slots:,} with spare slots.{joined}',
              flush=True)
        result = dict(layers=(*prefix, third), profiles=len(profiles), expanded_scopes=expanded,
                      ordinary_scopes=len(basic), slot_scopes=len(complete), baseline=before,
                      ordinary=with_hits, slots=with_slots, advance=advance)
        if join_header is not None:
            result['survivors'] = survivors
        yield result


def audit(prefix, thirds, rules, visitor, counter, bank, sample, rng, *, advance=False):
    for third in thirds:
        frontier = fourth_frontier(prefix, third, visitor, counter, bank)
        profiles = carried_profiles(rules, third, frontier.image, advance=advance)
        prior = (*frontier.counts, *((scope, 1) for scope in frontier.direct_hits))
        eligible = []
        for rows in sample_fourths(frontier.legal, (7, 8, 9), sample, rng).values():
            for fourth in rows:
                mask = matching_mask(fourth)
                if all((scope & mask).bit_count() >= need for scope, need in prior):
                    eligible.append(fourth)
        covered = sorted(covered_slot_rows(eligible, profiles))
        proofs = []
        for i in covered:
            fourth = eligible[i]
            mask = matching_mask(fourth)
            profile, preparation = next((p, w) for p, w in profiles.items()
                                        if not mask & p.forbidden and (mask & p.chargeable).bit_count() <= p.capacity)
            proof = verify_fourth(fourth, frontier.image, profile, preparation)
            proofs.append(dict(fourth=fourth, **proof))
        print(third, f'{len(profiles):,} carried profiles, {len(eligible):,} sampled baseline survivors, '
                     f'{len(proofs):,} further exclusions.', flush=True)
        yield dict(layers=(*prefix, third), baseline=len(eligible), proofs=proofs)


def replay(path):
    seen = set()
    for row in read_records(path):
        layers = checked_layers(WIDTH, row['layers'], 3)
        image = prefix_image(layers)
        for record in row['proofs']:
            fourth, = checked_layers(WIDTH, (record['fourth'],), 1)
            width, order, fixed, dual = record['width'], tuple(record['order']), record['fixed'], record['complement']
            if (type(width) is not int or width not in D17_CAPS or len(order) != width or len(set(order)) != width
                    or type(dual) is not bool or type(fixed) is not int or not 0 <= fixed < 1 << WIDTH
                    or any(type(v) is not int or not 0 <= v < WIDTH or fixed >> v & 1 for v in order)
                    or (*layers, fourth) in seen):
                raise ValueError('Invalid or repeated signed cut-four proof')
            second, third = checked_layers(width, (record['second'], record['third']), 2)
            if max(len(second), len(third)) > D17_CAPS[width]:
                raise ValueError('A signed cut-four preparation exceeds the sparse D(17) cap')
            preparation = Preparation(second, third, fixed, order, dual)
            if not placed_image(preparation) <= fastcore.apply_layer(WIDTH, image, fourth):
                raise ValueError('A signed cut-four preparation is absent from the actual image')
            seen.add((*layers, fourth))
    return len(seen)


def checked_join_header(directory, replay_cache):
    from diamond_block_replay import compile_token

    stock = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    if stock['cover_sha256'] != sha256(COVER.read_bytes()).hexdigest():
        raise ValueError('The nine-wire atlas belongs to a different two-layer cover')
    token = compile_token(directory, replay_cache=replay_cache)
    templates, atlas = replay_catalogues(token, stock['templates'], 2, 1)
    return projection_input(templates, atlas, require_complete=True)


def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--cover', type=Path)
    mode.add_argument('--census', type=Path, help='count all fourth matchings for the listed three-layer parents')
    mode.add_argument('--replay', type=Path)
    parser.add_argument('--families', type=Path, action='append')
    parser.add_argument('--parents', type=int, default=4)
    parser.add_argument('--sample', type=int, default=1400)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--join', action='store_true', help='replay the checked fifth-layer atlas after the fourth census')
    parser.add_argument('--narrow-replay-cache', type=Path, help='reuse verified narrow catalogues in the join')
    parser.add_argument('--advance-comparisons', action='store_true',
                        help='use spare second-layer slots to free wires for the fourth comparison test')
    args = parser.parse_args()
    if args.join and args.census is None:
        parser.error('--join requires --census')
    if args.replay:
        print(f'{replay(args.replay):,} signed cut-four images verified.')
        return
    if not args.families:
        parser.error('A search requires at least one --families archive')
    bank = merge_families(args.families, keep_slot_profiles=True)
    prefix = next(layers_key(row['layers']) for row in map(json.loads, COVER.read_bytes().splitlines())
                  if row['case_id'] == bank['start'])
    rng = Random(419)
    if args.census:
        parents = [checked_layers(WIDTH, row['layers'], 3) for row in read_records(args.census)]
        if not parents or len(parents) != len(set(parents)) or any(layers[:2] != prefix for layers in parents):
            parser.error('The census requires distinct three-layer parents from the family start')
        selected = [layers[2] for layers in parents]
    else:
        cover = json.loads(args.cover.read_bytes())
        if cover['start'] != bank['start']:
            parser.error('The cover and families belong to different starts')
        thirds = [layers_key((row['third'],))[0] for row in cover['coverage']]
        if not 0 < args.parents <= len(thirds) or args.sample < 1:
            parser.error('Choose a positive sample and an available number of parents')
        selected = rng.sample(thirds, args.parents)
    rules = tuple(checked_families(bank['rules'], prefix_image(prefix)))
    with TemporaryDirectory(prefix='d18-sparse-fourth-slots-') as temporary:
        directory = Path(temporary)
        visitor = compile_visitor(directory)
        counter = compile_fiber_counter(directory)
        cut_bank = D17CutBank(directory)
        if args.census:
            screen = directory / 'mate_screen'
            source = Path(__file__).with_name('signed_mate_screen.cpp')
            subprocess.run(['c++', '-std=c++17', '-O3', str(source), '-o', str(screen)], check=True)
            join_header = checked_join_header(directory, args.narrow_replay_cache) if args.join else None
            rows = list(census(prefix, selected, rules, visitor, counter, cut_bank, screen,
                               advance=args.advance_comparisons, join_header=join_header))
        else:
            rows = list(audit(prefix, selected, rules, visitor, counter, cut_bank, args.sample, rng,
                              advance=args.advance_comparisons))
    if args.output is not None:
        write_records(args.output, rows)


if __name__ == '__main__':
    main()
