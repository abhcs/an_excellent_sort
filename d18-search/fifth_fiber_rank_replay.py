"""Replay fifth catalogues from checked narrow fibres and rank proofs on their residual."""

from argparse import ArgumentParser
from functools import cache
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from d17_cut_four import D17CutBank, fibers, unordered_pairs
from diamond_block_replay import compile_token
from fastcore import apply_layer, outputs
from fifth_slice_families import checked_layers
from late_layer_rules import matchings
from r0381_sparse_thirds import CERTIFICATE, COVER, HERE, WIDTH, edge_bits, image_lookup
from rank_activity import bit_positions
from rank_layer_projection import fifth_track_scopes
from rank_tail_replay import rank_tail
from signed_branch_replay import (
    compile_fiber_counter, enumerate_shifted_fifths, merge_catalogue, prepare_fifth_problems, replay_catalogues,
)
from signed_fourth_cover import BITS


PROOF = HERE / 'results' / 'r0169-4047-dense-fourths-rank.json'
NARROW = 9


def local_catalogues(bank):
    """Reuse a projected matching table when the narrow image and legal scope agree."""
    bits = edge_bits(NARROW)
    layers = [(sum(bits[edge] for edge in layer), tuple(layer)) for layer in matchings(tuple(range(NARROW)))]

    @cache
    def accepted(image, scope):
        return tuple(mask for mask, layer in layers if not mask & ~scope
                     and not bank.excludes_image(apply_layer(NARROW, image, layer)))

    def checked_view(image, active, real, fixed):
        if (type(real) is not int or not 0 < real < 1 << WIDTH or real.bit_count() != NARROW
                or type(fixed) is not int or not 0 <= fixed < 1 << WIDTH or fixed & real):
            raise ValueError('Invalid signed fibre placement')
        wires = tuple(bit_positions(real))
        source = fibers(image, real).get(fixed)
        if not source:
            raise ValueError('A recorded signed fibre is absent from the fourth image')
        narrow = frozenset(sum(1 << i for i, wire in enumerate(wires) if word >> wire & 1) for word in source)
        scope = sum(bits[a, b] for a, b in unordered_pairs(NARROW, narrow) if BITS[wires[a], wires[b]] & active)
        return wires, (scope, accepted(narrow, scope))

    return checked_view


def replay_fifths(directory, checkpoints, proof):
    cover = COVER.read_bytes()
    stock = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    if sha256(cover).hexdigest() != stock['cover_sha256']:
        raise ValueError('The checked two-layer cover changed')
    raw = next((row['layers'] for row in map(json.loads, cover.splitlines())
                if row['case_id'] == proof['case']), None)
    if raw is None:
        raise ValueError('The two-layer start is absent from the cover')
    prefix = checked_layers(WIDTH, raw, 2)
    third, = checked_layers(WIDTH, (proof['third'],), 1)
    fourths = checked_layers_for_fifths(proof['branches'])
    token = compile_token(directory, replay_cache=None if checkpoints is None else checkpoints / 'narrow-replays')
    counter = compile_fiber_counter(directory)
    screen = directory / 'matching_atlas_screen'
    subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / f'{screen.name}.cpp'), '-o', str(screen)], check=True)
    templates, atlas = replay_catalogues(token, stock['templates'], 2, 1)
    mergers = {shape: merge_catalogue(token, shape, 1)[:2] for shape in (3, 4)}
    refs = {shape: len(atlas) + i for i, shape in enumerate(mergers)}
    jobs = prepare_fifth_problems(prefix, [(third, fourth) for fourth in fourths], counter,
                                 image_lookup(templates, allow_missing=True), refs, rich_slices=True,
                                 fixed_sixth_products=None, saved_fibers=None)
    atlas = [*atlas, *mergers.values()]
    bank = D17CutBank(directory)
    checked_view = local_catalogues(bank.five_layer_bank(NARROW))
    one_hits = fifth_track_scopes(bank, counter, outputs(WIDTH, (*prefix, third)))
    for (fourth, row), job in zip(fourths.items(), jobs, strict=True):
        if job[1] != fourth:
            raise ValueError('The prepared fourth matching changed')
        projected, remaining = residual_fifths(job, atlas, screen, checked_view, one_hits, row['slices'])
        yield row, job[2], projected, remaining


def checked_layers_for_fifths(branches):
    fourths = {}
    for row in branches:
        fourth, = checked_layers(WIDTH, (row['fourth'],), 1)
        if fourth in fourths:
            raise ValueError('The archive lists a fourth matching twice')
        fourths[fourth] = row
    return fourths


def residual_fifths(job, atlas, screen, checked_view, one_hits, slices):
    _, _, image, _, _, views, edges = job
    atlas = list(atlas)
    views = set(views)
    active = sum(BITS[edge] for edge in edges)
    for row in slices:
        wires, catalogue = checked_view(image, active, row['real'], row['fixed'])
        if len(catalogue[1]) != row['allowed']:
            raise ValueError('The narrow rank replay catalogue changed')
        if not catalogue[1]:
            return 0, []
        views.add((len(atlas), wires))
        atlas.append(catalogue)
    projected = enumerate_shifted_fifths(screen, atlas, views, edges)
    scopes = one_hits(job)
    remaining = []
    for fifth in projected:
        mask = sum(BITS[edge] for edge in fifth)
        if all(mask & scope for scope in scopes):
            remaining.append(mask)
    return len(projected), sorted(remaining)


def fifth_identity(remaining):
    size = (len(BITS) + 7) // 8
    return sha256(b''.join(mask.to_bytes(size, 'little') for mask in remaining)).hexdigest()


def replay_ranks(image, remaining):
    edges = tuple(BITS)
    checked = 0
    for i, mask in enumerate(remaining, 1):
        fifth = tuple(edges[j] for j in bit_positions(mask))
        child = apply_layer(WIDTH, image, fifth)
        proof = rank_tail(WIDTH, child, 5)
        if not proof.excludes:
            raise ValueError(f'Rank checks retain the fifth {fifth}')
        checked += proof.matchings
        if i % 2048 == 0:
            print(f'Checked {i:,} of {len(remaining):,} rank tails.', flush=True)
    return checked


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--fourth-checkpoints', type=Path, help='reuse checked narrow catalogues')
    parser.add_argument('--catalogues-only', action='store_true', help='verify the residual fifth set')
    args = parser.parse_args()
    proof = json.loads(PROOF.read_bytes())
    with TemporaryDirectory(prefix='d18-fifth-fiber-rank-') as temp:
        for record, image, projected, remaining in replay_fifths(Path(temp), args.fourth_checkpoints, proof):
            if (projected, len(remaining), fifth_identity(remaining)) != (
                record['projected'], record['remaining'], record['fifths_sha256'],
            ):
                raise ValueError('The projected fifth census changed')
            print(f'Fourth {record["fourth"]}. {len(record["slices"])} checked nine-wire catalogues leave '
                  f'{projected:,} fifths. {len(remaining):,} pass the one-hit requirements.', flush=True)
            if not args.catalogues_only:
                inspected = replay_ranks(image, remaining)
                if inspected != record['candidate_sixths']:
                    raise ValueError('The number of inspected sixth matchings changed')
                print(f'Excluded all {len(remaining):,} fifth branches. '
                      f'The rank tests inspected {inspected:,} candidate sixth matchings.', flush=True)


if __name__ == '__main__':
    main()
