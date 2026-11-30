#!/usr/bin/env python3
"""Replay shared D(18) obstructions built from signed nine-wire images."""

import argparse
from collections import defaultdict
from functools import reduce
import gzip
from itertools import combinations
import json
from operator import and_, or_
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from d13_fourth_families import family_counts
from d17_cut_four import D17CutBank, archived_five_layer_templates, checked_fifth_pattern, unordered_pairs
from d17_fourth_compatibility import lift
from late_layer_rules import matchings
from nine_wire_merge_atlas import merge_catalogue
from r0381_block_merger import compile_fiber_counter, compile_token, replay_catalogues
from r0381_obligation_cover import IDENTITY, layers_key, map_image, third_image
from r0381_sparse_thirds import CERTIFICATE, COVER, HERE, WIDTH, edge_bits, edges_in, fastcore
from signed_branch_replay import cut_three
from signed_fourth_cover import BITS, fourth_scopes, screen_fourths
from signed_row_cover import matching_mask, pairwise_rows
from two_layer_path_shift import fourth_path_conflicts


RECORD = HERE / 'results' / 'r0105-cut-four-catalogue-cores.json'
THIRD = RECORD.with_name('r0105-shared-size-seven-third.json')
SECOND_RECORD = RECORD.with_name('r0105-second-cut-four-catalogue-cores.json')
SECOND_THIRD = RECORD.with_name('r0105-second-shared-size-seven-third.json')
SHARED_TAIL = RECORD.with_name('r0105-fifth-shared-tail.json')
FIFTH_THIRD = RECORD.with_name('r0105-fifth-shared-size-seven-third.json')
NARROW = 9


def three_edge_rows(catalogue, excluded):
    """Keep local matchings whose triples extend to a row of the same size."""
    scope, rows = catalogue
    by_size = defaultdict(set)
    for mask in rows:
        count = mask.bit_count()
        by_size[count].update(combinations(edges_in(mask), min(count, 3)))
    bits = edge_bits(NARROW)
    allowed = []
    for matching in matchings(list(range(NARROW))):
        mask = sum(bits[edge] for edge in matching)
        if mask & ~scope or mask in excluded:
            continue
        count = len(matching)
        if all(group in by_size[count] for group in combinations(edges_in(mask), min(count, 3))):
            allowed.append(mask)
    return scope, allowed


def checked_row_exclusions(exclusions, references):
    """Check full-row tests by reusing five-layer D(17) exclusions."""
    narrower = archived_five_layer_templates()[NARROW]
    removed = defaultdict(set)
    for ref, mask, residual, dual, order in exclusions:
        if (ref not in references or residual not in narrower or type(dual) is not bool
                or tuple(sorted(order)) != tuple(range(NARROW))):
            raise ValueError('Invalid D(17) transfer for a catalogue row')
        image, catalogue = references[ref]
        scope, rows = catalogue
        if mask.bit_count() != 4 or mask & ~scope or mask in rows:
            raise ValueError('Invalid four-edge exclusion for a projected catalogue')
        matching = tuple(edge for edge, bit in edge_bits(NARROW).items() if mask & bit)
        if len({wire for edge in matching for wire in edge}) != 2 * len(matching):
            raise ValueError('The excluded row is not a matching')
        child = fastcore.apply_layer(NARROW, image, matching)
        smaller = fastcore.outputs(NARROW, narrower[residual])
        flip = (1 << NARROW) - 1 if dual else 0
        if not map_image((word ^ flip for word in smaller), tuple(order), False) <= child:
            raise ValueError('The five-layer D(17) exclusion is absent from the projected row')
        removed[ref].add(mask)
        print(f'Reference {residual} from the D(17) five-layer bank excludes the extra catalogue row.')
    return removed


def checked_cores(records, references):
    """Check the catalogue contradiction without any wide fifth-edge restrictions."""
    supports = []
    for index, record in enumerate(records):
        rows = []
        support = set()
        catalogues = {}
        if excluded := record.get('four_edge_exclusions'):
            by_reference = checked_row_exclusions(excluded, references)
            used = {ref for ref, *_ in record['views']}
            if not by_reference.keys() <= used:
                raise ValueError('Unused four-edge exclusion in a catalogue core')
            catalogues = {ref: three_edge_rows(references[ref][1], by_reference[ref]) for ref in used}
        for ref, fixed, dual, order in record['views']:
            if (type(ref) is not int or ref not in references or type(fixed) is not int
                    or not 0 <= fixed < 1 << WIDTH or type(dual) is not bool
                    or len(order) != NARROW or len(set(order)) != NARROW
                    or any(type(w) is not int or not 0 <= w < WIDTH or fixed >> w & 1 for w in order)):
                raise ValueError('Invalid signed placement of a nine-wire catalogue')
            image, catalogue = references[ref]
            flip = (1 << NARROW) - 1 if dual else 0
            support.update(word | fixed for word in map_image((word ^ flip for word in image), tuple(order), False))
            rows.append(lift(*catalogues.get(ref, catalogue), order, ambient=WIDTH))
        if not rows:
            raise ValueError('A catalogue core has no signed placements')
        domains, sweeps = pairwise_rows(rows)
        if all(domains):
            raise ValueError('Pairwise pruning did not exclude a fifth matching')
        varying = reduce(and_, support) ^ reduce(or_, support)
        width = varying.bit_count()
        if width != record['width']:
            raise ValueError('The core has an unexpected number of varying wires')
        supports.append(frozenset(support))
        print(f'Core {index} has {len(support):,} states on {width} varying wires. '
              f'Pairwise pruning empties a catalogue in {sweeps} sweeps.')
    return supports


def checked_fourths(layers, records, supports):
    image = third_image(layers)
    covered = set()
    for raw_fourth, ref, dual, order in records:
        fourth = layers_key((raw_fourth,))[0]
        matching_mask(fourth)
        if (fourth in covered or type(ref) is not int or not 0 <= ref < len(supports)
                or type(dual) is not bool or tuple(sorted(order)) != IDENTITY):
            raise ValueError('Invalid placement of a cut-four catalogue core')
        if not map_image(supports[ref], tuple(order), dual) <= fastcore.apply_layer(WIDTH, image, fourth):
            raise ValueError('The catalogue core is absent from the cut-four image')
        covered.add(fourth)
    print(f'The checked catalogue cores exclude {len(covered)} fourth matchings.')
    return covered


def checked_preimage_pattern(image, fourth, support, record):
    real, fixed = record['real'], record['fixed']
    packed = int(record['words'], 16)
    if (not 0 < real < 1 << WIDTH or not 0 <= fixed < 1 << WIDTH or real & fixed
            or not 0 < packed.bit_length() <= 1 << real.bit_count() or packed < 0):
        raise ValueError('Invalid signed catalogue preimage')
    source = {word | fixed for word in map_image(edges_in(packed), tuple(edges_in(real)), False)}
    if not source <= image or len(source) != len(support):
        raise ValueError('The signed catalogue preimage is absent or has an unexpected size')
    projected = checked_fifth_pattern(source, fourth, support)
    if projected is None:
        raise ValueError('The seed fourth does not carry its preimage to the catalogue core')
    return projected


def checked_preimages(layers, placements, supports, records, directory):
    """Move a verified cut-four obstruction back to a projection of the fourth."""
    counter = compile_fiber_counter(directory)
    prefix, third = layers[:2], layers[2]
    image, ordinary, slices, _ = cut_three(prefix, third, counter, rich_slices=True)
    legal, bounds = fourth_scopes(prefix, third, image, ordinary, slices, fixed_third=True)
    bank = D17CutBank(directory)
    bounds.extend((scope, 1) for scope in bank.fourth_scopes(counter, image, legal))
    for record in records:
        index = record['fourth']
        if type(index) is not int or not 0 <= index < len(placements):
            raise ValueError('Invalid fourth placement in a catalogue preimage')
        raw_fourth, ref, dual, order = placements[index]
        fourth = layers_key((raw_fourth,))[0]
        support = map_image(supports[ref], tuple(order), dual)
        projected = checked_preimage_pattern(image, fourth, support, record)
        scope, pattern = projected
        count, passing = family_counts((projected,), legal, bounds, ())
        if [count, passing] != record['counts']:
            raise ValueError('The checked catalogue preimage family changed')
        print(f'{pattern.bit_count()} effective comparisons in a scope of {scope.bit_count()} pairs. '
              f'Excluded {count:,} fourths, including {passing:,} after the count and D(17) tests.')


def checked_transfers(record, supports):
    ref = record['core']
    if type(ref) is not int or not 0 <= ref < len(supports):
        raise ValueError('Unknown catalogue core for signed transfers')
    support = supports[ref]
    varying = tuple(edges_in(reduce(and_, support) ^ reduce(or_, support)))
    narrow = {sum((word >> wire & 1) << index for index, wire in enumerate(varying)) for word in support}
    prefixes = {row['case_id']: layers_key(row['layers'])
                for row in map(json.loads, COVER.read_text().splitlines())}
    preimages = {row['fourth']: row for row in record.get('preimages', ())}
    if (len(preimages) != len(record.get('preimages', ()))
            or any(type(index) is not int or not 0 <= index < len(record['placements']) for index in preimages)):
        raise ValueError('Invalid transferred preimage placement index')
    covered = set()
    families = []
    for index, (case, raw_third, raw_fourth, fixed, dual, order) in enumerate(record['placements']):
        third, fourth = layers_key((raw_third, raw_fourth))
        matching_mask(third)
        matching_mask(fourth)
        key = case, third, fourth
        if (key in covered or not 0 <= fixed < 1 << WIDTH or type(dual) is not bool
                or len(order) != len(varying) or len(set(order)) != len(order)
                or any(not 0 <= wire < WIDTH or fixed >> wire & 1 for wire in order)):
            raise ValueError('Invalid transfer of a signed catalogue core')
        flip = (1 << len(varying)) - 1 if dual else 0
        mapped = {word | fixed for word in map_image((word ^ flip for word in narrow), tuple(order), False)}
        layers = (*prefixes[case], third)
        image = third_image(layers)
        child = fastcore.apply_layer(WIDTH, image, fourth)
        if not mapped <= child:
            raise ValueError('The transferred catalogue core is absent from the fourth image')
        if index in preimages:
            preimage = preimages[index]
            scope, pattern = checked_preimage_pattern(image, fourth, mapped, preimage)
            families.append((case, layers, scope, pattern, preimage['counts']))
        covered.add(key)
    print(f'The same {len(varying)}-wire core excludes {len(covered):,} fourths '
          f'across {len({case for case, _, _ in covered}):,} other starts.')
    if families:
        print(f'{len(families)} of those witnesses also give cut-three projection families. '
              f'{sum(not pattern for _, _, _, pattern, _ in families)} need only an effective fourth comparison.')
    return families


def replay_transfer_census(families, directory):
    """Count the certified fourths after the existing scope and path tests."""
    if len({(case, layers) for case, layers, *_ in families}) != len(families):
        raise ValueError('Transfer census needs disjoint fourth families')
    mate = directory / 'signed_mate_screen'
    subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / f'{mate.name}.cpp'), '-o', str(mate)], check=True)
    counter = compile_fiber_counter(directory)
    bank = D17CutBank(directory)
    # The count-only mode needs a catalogue header but does not use its rows.
    count_header = '1\n0 1\n0\n0\n'
    counts = []
    for case, layers, scope, pattern, expected in families:
        prefix, third = layers[:2], layers[2]
        image, ordinary, slices, _ = cut_three(prefix, third, counter, rich_slices=True)
        legal, bounds = fourth_scopes(prefix, third, image, ordinary, slices)
        early = bank.fourth_scopes(counter, image, legal)
        edges = {edge for edge in legal if not BITS[edge] & (scope & ~pattern)}
        available = sum(BITS[edge] for edge in edges)
        if pattern & ~available:
            observed = [0, 0]
        else:
            required = [(1 << edge, 1) for edge in edges_in(pattern)]
            bounds = [(mask & available, minimum) for mask, minimum in bounds]
            conflicts = [(a, b) for a, b in fourth_path_conflicts(prefix, third, legal)
                         if a in edges and b in edges]
            observed = [screen_fourths(mate, count_header, (), edges, [*bounds, *required],
                                       conflicts=conflicts, count_only=True, one_hit_scopes=hits)[0]
                        for hits in ((), sorted({mask & available for mask in early}))]
        if observed != expected:
            raise ValueError('The transferred catalogue family census changed')
        counts.append(observed)
        print(f'{case} {third}. {observed[0]:,} excluded fourths, '
              f'{observed[1]:,} after the D(17) scopes.', flush=True)
    print(f'{sum(row[0] for row in counts):,} excluded fourths across all families, '
          f'{sum(row[1] for row in counts):,} after the D(17) scopes.')


def checked_shared_tail():
    """Check a single cut-three support for the fifth target's surviving tails."""
    record = json.loads(SHARED_TAIL.read_bytes())
    layers = layers_key(json.loads(FIFTH_THIRD.read_bytes()))
    source = frozenset(record['source'])
    if (not source or len(source) != len(record['source']) or not source <= third_image(layers)
            or (reduce(and_, source) ^ reduce(or_, source)).bit_count() != NARROW):
        raise ValueError('The shared tail support is absent from the cut-three image')
    ref = record['reference']
    order = tuple(record['order'])
    if len(order) != NARROW or len(set(order)) != NARROW or any(not 0 <= v < WIDTH for v in order):
        raise ValueError('Invalid signed placement of the shared tail reference')
    narrow = fastcore.outputs(NARROW, archived_five_layer_templates()[NARROW][ref])
    target = map_image(narrow, order, False)
    scope = unordered_pairs(WIDTH, source)
    swaps = set(fastcore.nonredundant(WIDTH, source))
    pattern = set(layers_key((record['fifth_pattern'],))[0])
    covered = set()
    for tail in record['tails']:
        fourth, fifth = layers_key(tail)
        matching_mask(fourth)
        matching_mask(fifth)
        if (fourth, fifth) in covered or set(fourth) & scope:
            raise ValueError('The shared tail needs a fourth that only routes the support')
        route = list(range(WIDTH))
        for a, b in set(fourth) & swaps:
            route[a], route[b] = b, a
        middle = fastcore.apply_layer(WIDTH, source, fourth)
        effective = set(fifth) & unordered_pairs(WIDTH, middle)
        if {tuple(sorted((route[a], route[b]))) for a, b in effective} != pattern:
            raise ValueError('The fifth does not have the same effective projection')
        if fastcore.apply_layer(WIDTH, middle, fifth) != target:
            raise ValueError('The two layers do not produce the same D(17) reference')
        covered.add((fourth, fifth))
    print(f'One {len(source)}-state support transfers all {len(covered)} tails '
          f'to D(17) reference {ref}.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    target = parser.add_mutually_exclusive_group()
    target.add_argument('--second-target', action='store_true',
                        help='check the second shared size-seven target')
    target.add_argument('--shared-fifth-tail', action='store_true',
                        help='check the common tail support of the fifth size-seven target')
    parser.add_argument('--count-transferred-families', action='store_true',
                        help='recount the transferred fourth families of the second target')
    parser.add_argument('--narrow-replay-cache', type=Path)
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    if args.count_transferred_families and not args.second_target:
        parser.error('--count-transferred-families requires --second-target')
    if args.shared_fifth_tail:
        checked_shared_tail()
        return
    record_path, third_path = (SECOND_RECORD, SECOND_THIRD) if args.second_target else (RECORD, THIRD)
    record = json.loads(record_path.read_bytes())
    layers = layers_key(json.loads(third_path.read_bytes()))
    proof = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    stored = proof['templates']
    wanted = sorted({ref for core in record['cores'] for ref, *_ in core['views']})
    ordinary = [ref for ref in wanted if 0 <= ref < len(stored)]
    with TemporaryDirectory(prefix='d18-cut-four-cores-') as tmp:
        directory = Path(tmp)
        token = compile_token(directory, replay_cache=args.narrow_replay_cache)
        templates, atlas = replay_catalogues(token, stored, 2, args.jobs, selection=ordinary)
        references = {ref: (fastcore.outputs(NARROW, template), catalogue)
                      for ref, template, catalogue in zip(ordinary, templates, atlas, strict=True)}
        for ref in wanted:
            if ref in references:
                continue
            pairs = ref - len(stored) + 3
            if pairs not in (3, 4):
                raise ValueError('Unknown sorted-pair catalogue')
            layer = tuple((i, i + 1) for i in range(0, 2 * pairs, 2))
            catalogue = merge_catalogue(token, pairs, args.jobs)[:2]
            references[ref] = fastcore.outputs(NARROW, (layer,)), catalogue
        supports = checked_cores(record['cores'], references)
        checked_fourths(layers, record['fourths'], supports)
        if preimages := record.get('preimages'):
            checked_preimages(layers, record['fourths'], supports, preimages, directory)
        if transfers := record.get('transfers'):
            families = checked_transfers(transfers, supports)
            if args.count_transferred_families:
                replay_transfer_census(families, directory)


if __name__ == '__main__':
    main()
