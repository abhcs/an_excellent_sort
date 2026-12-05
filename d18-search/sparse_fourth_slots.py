"""Carry checked two-layer preparations forward to constrain the fourth matching."""

from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from typing import NamedTuple

from balanced_eleven_views import comparison_scopes, product_views, sample_fourths
from cut_three_sparse_images import compile_visitor, sparse_first
from d17_cut_four import D17CutBank, unordered_pairs
from diamond_classes import mapped_image
from fifth_slice_families import checked_layers
from r0381_obligation_cover import COVER, WIDTH, fastcore, layers_key, prefix_image
from signed_branch_replay import compile_fiber_counter, cut_three
from signed_fourth_cover import BITS, edges_in, fourth_scopes
from sparse_merger_scopes import D17_CAPS
from sparse_third_projections import (EDGES, checked_families, covered_slot_rows, merge_families,
                                     read_records, route_placement, slot_profile, write_records)


class Preparation(NamedTuple):
    second: tuple
    third: tuple
    fixed: int
    order: tuple
    complement: bool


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


def carried_profiles(rules, third, image):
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
        profile = slot_profile(scope, 0, order, third_layer)
        if profile not in profiles:
            preparation = Preparation(rule.second, third_layer, fixed, order, rule.complement)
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


def audit(prefix, thirds, rules, visitor, counter, bank, sample, rng):
    for third in thirds:
        image, ordinary, fibers, _ = cut_three(prefix, third, counter, rich_slices=True)
        profiles = carried_profiles(rules, third, image)
        legal, counts = fourth_scopes(prefix, third, image, ordinary, fibers, fixed_third=True)
        prior = (*counts, *comparison_scopes(product_views(visitor, image), legal),
                 *((scope, 1) for scope in bank.fourth_scopes(counter, image, legal)))
        eligible = []
        for rows in sample_fourths(legal, (7, 8, 9), sample, rng).values():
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
            proof = verify_fourth(fourth, image, profile, preparation)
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


def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--cover', type=Path)
    mode.add_argument('--replay', type=Path)
    parser.add_argument('--families', type=Path, action='append')
    parser.add_argument('--parents', type=int, default=4)
    parser.add_argument('--sample', type=int, default=1400)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.replay:
        print(f'{replay(args.replay):,} signed cut-four images verified.')
        return
    if not args.families:
        parser.error('--cover requires at least one --families archive')
    cover = json.loads(args.cover.read_bytes())
    bank = merge_families(args.families, keep_slot_profiles=True)
    if cover['start'] != bank['start']:
        parser.error('The cover and families belong to different starts')
    prefix = next(layers_key(row['layers']) for row in map(json.loads, COVER.read_bytes().splitlines())
                  if row['case_id'] == cover['start'])
    thirds = [layers_key((row['third'],))[0] for row in cover['coverage']]
    if not 0 < args.parents <= len(thirds) or args.sample < 1:
        parser.error('Choose a positive sample and an available number of parents')
    rng = Random(419)
    selected = rng.sample(thirds, args.parents)
    rules = tuple(checked_families(bank['rules'], prefix_image(prefix)))
    with TemporaryDirectory(prefix='d18-sparse-fourth-slots-') as temporary:
        directory = Path(temporary)
        rows = list(audit(prefix, selected, rules, compile_visitor(directory), compile_fiber_counter(directory),
                          D17CutBank(directory), args.sample, rng))
    if args.output is not None:
        write_records(args.output, rows)


if __name__ == '__main__':
    main()
