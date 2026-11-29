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

from d17_cut_four import D17CutBank, checked_fifth_pattern, fibers
from d17_fifth_intersection import matching_masks
from diamond_slice_replay import check_layers
from nine_wire_merge_atlas import merge_catalogue
from r0381_block_merger import compile_fiber_counter, compile_token, replay_catalogues
from r0381_sparse_thirds import CERTIFICATE, COVER, HERE, WIDTH, edge_bits, edges_in, fastcore, image_lookup
from signed_branch_replay import FIXED_THIRD_LEMMAS, enumerate_shifted_fifths_batch, prepare_fifth_problems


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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    cover = COVER.read_bytes()
    if sha256(cover).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    prefixes = {row['case_id']: row['layers'] for row in map(json.loads, cover.splitlines())}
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
