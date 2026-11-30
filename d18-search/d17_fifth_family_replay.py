#!/usr/bin/env python3
"""Replay checked cut-five families as constraints on the fifth matching."""

import argparse
from collections import defaultdict
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from d17_cut_four import (
    D17CutBank, archived_five_layer_templates, archived_fourth_families, checked_fifth_pattern, fibers,
)
from d17_fifth_intersection import matching_masks
from diamond_slice_replay import check_layers
from nine_wire_merge_atlas import merge_catalogue
from r0381_block_merger import compile_fiber_counter, compile_token, replay_catalogues
from r0381_obligation_cover import map_image
from r0381_sparse_thirds import CERTIFICATE, COVER, HERE, WIDTH, edge_bits, edges_in, fastcore, image_lookup
from signed_branch_replay import FIXED_THIRD_LEMMAS, enumerate_shifted_fifths_batch, prepare_fifth_problems
from signed_fourth_cover import BITS


PROOF = HERE / 'results' / 'r0381-d17-fifth-families.json'
NARROW = 9
NARROW_BITS = edge_bits(NARROW)
WIDE_EDGES = tuple(edge_bits(WIDTH))


def matching(layer):
    check_layers([layer], set(range(WIDTH)))
    if any(a >= b for a, b in layer):
        raise ValueError('Expected a min-first matching in the family proof')
    return tuple(sorted(map(tuple, layer)))


@lru_cache(maxsize=1024)
def allowed_rows(scope, excluded):
    return tuple(row for row in matching_masks(NARROW) if row & ~scope == 0 and row not in excluded)


def narrow_projections(image, recipes, bank):
    groups = defaultdict(set)
    for real, fixed, fifth, (ref, high, dual, order) in recipes:
        if not (0 <= real < 1 << WIDTH and 0 <= fixed < 1 << WIDTH and 0 <= high < 1 << WIDTH
                and not real & fixed and real.bit_count() == NARROW
                and type(dual) is bool and len(set(order)) == len(order) == NARROW
                and all(0 <= wire < WIDTH for wire in order) and not any(high >> wire & 1 for wire in order)):
            raise ValueError('Invalid signed placement in the family proof')
        source = fibers(image, real).get(fixed, ())
        template = bank.five_layer_templates[NARROW][ref]
        flip = (1 << NARROW) - 1 if dual else 0
        mapped = {high | sum(1 << order[v] for v in edges_in(word ^ flip))
                  for word in fastcore.outputs(NARROW, template)}
        checked = checked_fifth_pattern(source, matching(fifth), mapped)
        if checked is None:
            raise ValueError('The archived image does not occur in the claimed fifth-layer family')
        dest = tuple(edges_in(real))
        index = {wire: i for i, wire in enumerate(dest)}
        scope, pattern = checked
        narrow_scope = narrow_pattern = 0
        for k in edges_in(scope):
            a, b = WIDE_EDGES[k]
            bit = NARROW_BITS[index[a], index[b]]
            narrow_scope |= bit
            if pattern >> k & 1:
                narrow_pattern |= bit
        groups[dest, narrow_scope].add(narrow_pattern)
    return groups


def replay_families(records, prefixes, counter, screen, templates, atlas, mergers, bank):
    base_atlas = [*atlas, *mergers.values()]
    refs = {k: len(atlas) + i for i, k in enumerate(mergers)}
    locate = image_lookup(templates, allow_missing=True)
    for name, expected, recipes in records:
        case, third, _ = FIXED_THIRD_LEMMAS[name]
        fourths = {matching(fourth): rows for fourth, rows in recipes}
        if len(fourths) != len(recipes):
            raise ValueError('The family proof repeats a fourth matching')
        prepared = prepare_fifth_problems(prefixes[case], [(third, fourth) for fourth in fourths],
                                          counter, locate, refs, rich_slices=True,
                                          fixed_sixth_products=None, saved_fibers=None)
        enlarged = base_atlas.copy()
        references = {}
        problems = []
        images = []
        for _, fourth, image, _, _, views, active in prepared:
            resolved = False
            for (dest, scope), excluded in narrow_projections(image, fourths[fourth], bank).items():
                key = scope, frozenset(excluded)
                rows = allowed_rows(*key)
                if not rows:
                    resolved = True
                    break
                if key not in references:
                    references[key] = len(enlarged)
                    enlarged.append((scope, rows))
                views.add((references[key], dest))
            if not resolved:
                images.append(image)
                problems.append((views, active))
        candidates = enumerate_shifted_fifths_batch(screen, enlarged, problems)
        total = sum(map(len, candidates))
        if total != expected:
            raise ValueError(f'The family proof leaves {total} fifths for {name}')
        for image, fifths in zip(images, candidates, strict=True):
            for fifth in fifths:
                cut_five = fastcore.apply_layer(WIDTH, image, fifth)
                if bank.fifth_witness(counter, cut_five, widths=(NARROW,)) is None:
                    raise ValueError(f'The family proof retains fifth {fifth} in {name}')
        print(f'{name}. {total:,} fifths generated after the family cuts. All are excluded.', flush=True)


def paired_idle_image(prefix):
    second = (*prefix[1][:6], (12, 15), (13, 17), (14, 16))
    third = ((0, 1), (2, 4), (3, 5), (6, 8), (7, 10), (9, 17), (11, 15), (12, 14), (13, 16))
    return fastcore.outputs(WIDTH, [prefix[0], second, third])


def replay_cross_fourth_example(prefix):
    seed_fourth = ((0, 10), (1, 8), (2, 13), (3, 17), (4, 5), (6, 9), (7, 14), (11, 16))
    seed_fifth = ((0, 3), (1, 11), (2, 15), (4, 8), (5, 10), (6, 7), (9, 13), (14, 16))
    target_fourth = ((0, 10), (1, 8), (2, 13), (4, 5), (6, 9), (7, 14), (11, 16), (15, 17))
    target_fifth = ((0, 7), (1, 13), (2, 6), (3, 15), (4, 8), (5, 10), (9, 11), (14, 16))
    real = sum(1 << wire for wire in (4, 7, 8, 10, 11, 12, 13, 14, 17))
    ones = (1 << 15) | (1 << 16)
    base = fibers(paired_idle_image(prefix), real).get(ones, ())
    complement = (1 << WIDTH) - 1
    swaps = set(fastcore.nonredundant(WIDTH, base))
    rises = set(fastcore.nonredundant(WIDTH, {word ^ complement for word in base}))
    unordered = swaps & rises
    if len(base) != 144 or set(seed_fourth) & unordered != set(target_fourth) & unordered:
        raise ValueError('The fourths disagree on the unordered pairs of the cut-three fiber')

    fixed_swaps = swaps - rises
    routes = []
    for fourth in (seed_fourth, target_fourth):
        route = list(range(WIDTH))
        for a, b in set(fourth) & fixed_swaps:
            route[a], route[b] = b, a
        routes.append(route)
    order = tuple(routes[1][wire] for wire in routes[0])
    seed = fastcore.apply_layer(WIDTH, base, seed_fourth)
    target = fastcore.apply_layer(WIDTH, base, target_fourth)
    if len(seed) != 128 or map_image(seed, order, False) != target:
        raise ValueError('The fourth-layer route fails to carry the whole signed source')

    template = archived_five_layer_templates()[NARROW][2915]
    real_order = (10, 8, 11, 17, 13, 14, 12, 5, 7)
    hard = {ones | sum(1 << real_order[i] for i in edges_in(word ^ ((1 << NARROW) - 1)))
            for word in fastcore.outputs(NARROW, template)}
    pattern = checked_fifth_pattern(seed, seed_fifth, hard)
    if len(hard) != 104 or pattern is None:
        raise ValueError('The seed fifth does not contain the checked D(17) refutation')
    scope, forbidden = pattern
    relabelled = [BITS[tuple(sorted((order[a], order[b])))] for a, b in WIDE_EDGES]
    target_scope = sum(relabelled[i] for i in edges_in(scope))
    target_pattern = sum(relabelled[i] for i in edges_in(forbidden))
    if sum(BITS[edge] for edge in target_fifth) & target_scope != target_pattern:
        raise ValueError('The target fifth misses the transported forbidden projection')
    print('Target 11858. The second fourth and fifth inherit the 104-state D(17) exclusion.')


def replay_ten_wire_example(prefix):
    fourth = ((0, 12), (1, 7), (2, 3), (4, 5), (6, 9), (10, 17), (11, 16), (13, 14))
    fifth = ((1, 3), (4, 10), (5, 11), (6, 13), (7, 16), (8, 14), (9, 12))
    real = sum(1 << w for w in (4, 5, 7, 8, 9, 10, 11, 12, 13, 14))
    ones = sum(1 << w for w in (15, 16, 17))
    cut_four = fastcore.apply_layer(WIDTH, paired_idle_image(prefix), fourth)
    source = fibers(cut_four, real).get(ones, ())
    if len(source) != 278:
        raise ValueError('The ten-wire source fiber changed')

    after = fastcore.apply_layer(WIDTH, source, fifth)
    reference = fastcore.outputs(NARROW, archived_five_layer_templates()[NARROW][2985])
    order = (10, 11, 7, 5, 14, 8, 4, 13, 12)
    for flip in (0, (1 << NARROW) - 1):
        hard = {ones | sum(1 << order[i] for i in edges_in(word ^ flip)) for word in reference}
        if hard <= after:
            break
    else:
        raise ValueError('The fifth does not contain the archived image on the output fiber with wire 9 zero')
    for sign in (0, 1):
        single = [word for word in source if (word >> 12 & 1) == sign]
        if hard <= fastcore.apply_layer(WIDTH, single, fifth):
            raise ValueError('The example must use both input signs on wire 12')
    print('Target 11858. A 278-state ten-wire fiber produces the 90-state D(17) refutation after the fifth.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--cross-fourth-example', action='store_true',
                        help='verify the shared D(17) fifth projection for two fourth matchings')
    parser.add_argument('--ten-wire-example', action='store_true',
                        help='verify a nine-wire D(17) exclusion formed by a fifth on ten real wires')
    parser.add_argument('--verify-fourth-families', action='store_true',
                        help='verify the archived D(17) exclusions for families of fourth matchings')
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    cover = COVER.read_bytes()
    if sha256(cover).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    prefixes = {row['case_id']: row['layers'] for row in map(json.loads, cover.splitlines())}
    if args.cross_fourth_example:
        replay_cross_fourth_example(prefixes['n18-r0381'])
    if args.ten_wire_example:
        replay_ten_wire_example(prefixes['n18-r0381'])
    if args.verify_fourth_families:
        with TemporaryDirectory(prefix='d18-fourth-families-') as temporary:
            bank = D17CutBank(temporary)
            for raw in archived_fourth_families():
                layers = tuple(matching(layer) for layer in raw)
                families = bank.checked_fourth_families(fastcore.outputs(WIDTH, layers), layers)
                patterns = sum(len(forbidden) for _, forbidden in families)
                print(f'{patterns:,} fourth projections checked on {len(families)} signed fibers for third {layers[-1]}.')
    if args.cross_fourth_example or args.ten_wire_example or args.verify_fourth_families:
        return
    with TemporaryDirectory(prefix='d18-fifth-families-') as temporary:
        directory = Path(temporary)
        token = compile_token(directory)
        counter = compile_fiber_counter(directory)
        screen = directory / 'matching-atlas-screen'
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / f'{screen.name}.cpp'), '-o', str(screen)], check=True)
        templates, atlas = replay_catalogues(token, proof['templates'], 2, args.jobs)
        mergers = {k: merge_catalogue(token, k, args.jobs)[:2] for k in (3, 4)}
        replay_families(json.loads(PROOF.read_text()), prefixes, counter, screen, templates, atlas,
                        mergers, D17CutBank(directory))


if __name__ == '__main__':
    main()
