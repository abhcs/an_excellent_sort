"""Reuse sentinel preparation-count bounds on consecutive fourth and fifth layers."""

from argparse import ArgumentParser
from dataclasses import dataclass
import gzip
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from d17_cut_four import D17CutBank, shared_track_fifths
from diamond_block_replay import compile_token
from fifth_slice_families import checked_layers
from prefix_compression import restriction_state
from preparation_comparisons import effective_edges
from r0381_sparse_thirds import CERTIFICATE, COVER, HERE, WIDTH, image_lookup
from signed_branch_replay import (compile_fiber_counter, cut_three, fifth_candidates, merge_catalogue,
                                  prepare_fifth_problems, replay_catalogues)
from signed_fourth_cover import BITS


CERTIFICATE_PATH = HERE / 'results' / 'r0169-8033-preparation-landings.json'


def matching_mask(layer):
    return sum(BITS[edge] for edge in layer)


def advance_landings(lows, highs, a, b):
    """Keep the longest low and high singleton paths at the gate outputs."""
    low, high = max(lows[a], lows[b]), max(highs[a], highs[b])
    lows[a], lows[b] = (low + 1 if low >= 0 else -1), -1
    highs[a], highs[b] = -1, (high + 1 if high >= 0 else -1)


@dataclass(frozen=True, slots=True)
class FifthRequirement:
    scope: int
    minimum: int
    guarded_edges: int

    def excludes(self, matching):
        needed = self.minimum + bool(matching & self.guarded_edges)
        return (matching & self.scope).bit_count() < needed


@dataclass(frozen=True, slots=True)
class Preparation:
    width: int
    comparisons: int
    columns: tuple
    lows: tuple
    highs: tuple
    effective: int
    swaps: int

    def fifth_requirement(self, fourth):
        columns, lows, highs = list(self.columns), list(self.lows), list(self.highs)
        comparisons = self.comparisons
        for edge in fourth:
            a, b = edge
            choice = BITS[edge]
            if choice & self.effective:
                comparisons += 1
                x, y = columns[a], columns[b]
                columns[a], columns[b] = x & y, x | y
                advance_landings(lows, highs, a, b)
            elif choice & self.swaps:
                columns[a], columns[b] = columns[b], columns[a]
                lows[a], lows[b] = lows[b], lows[a]
                highs[a], highs[b] = highs[b], highs[a]
        return fifth_requirement(self.width, comparisons, columns, lows, highs)


def prepare(prefix, signs):
    """Compute retained gates, routed Boolean functions and singleton paths."""
    if (len(signs) != WIDTH or any(type(x) is not int or x not in (-1, 0, 1) for x in signs)
            or signs.count(0) < 10):
        raise ValueError('Expected a signed restriction to at least ten real inputs')
    width = signs.count(0)
    gates, order, functions = restriction_state(prefix, signs)
    columns = tuple(functions.get(track) for track in order)
    lows = [0 if sign == 0 else -1 for sign in signs]
    highs = lows[:]
    for a, b in gates:
        advance_landings(lows, highs, a, b)
    routed_signs = tuple(signs[track] for track in order)
    swaps = 0
    for (a, b), bit in BITS.items():
        left, right = columns[a], columns[b]
        if left is None or right is None:
            reverse = routed_signs[a] > routed_signs[b]
        else:
            reverse = left != right and not right & ~left
        if reverse:
            swaps |= bit
    return Preparation(width, len(gates), columns, tuple(lows[track] for track in order),
                       tuple(highs[track] for track in order), matching_mask(effective_edges(columns)), swaps)


def fifth_requirement(width, comparisons, columns, lows, highs):
    # C_5(r) >= 2r - 11 for r >= 9, including the once-pruned width.
    base = 2 * width - 11
    visits = tuple(map(max, lows, highs))
    longest = max(visits)
    bound = max(base, base - 2 + longest)
    marked = {v for v, length in enumerate(visits) if length == longest} if longest >= 2 else set()
    scope = guarded = 0
    for a, b in effective_edges(columns):
        bit = BITS[a, b]
        scope |= bit
        if a in marked or b in marked:
            guarded |= bit
    return FifthRequirement(scope, bound - comparisons, guarded)


def replay(manifest, directory, replay_cache):
    root = next(row['layers'] for row in map(json.loads, COVER.read_bytes().splitlines())
                if row['case_id'] == manifest['case'])
    prefix = checked_layers(WIDTH, root, 2)
    third, = checked_layers(WIDTH, (manifest['third'],), 1)
    preparations = tuple(prepare((*prefix, third), tuple(signs)) for signs in manifest['placements'])
    if len(set(preparations)) != len(preparations):
        raise ValueError('Repeated preparation placement')
    branches = {}
    for row in manifest['branches']:
        fourth, = checked_layers(WIDTH, (row['fourth'],), 1)
        if fourth in branches or row['fifths'] <= 0:
            raise ValueError('Expected distinct branches with nonempty fifth domains')
        branches[fourth] = row['fifths']

    token = compile_token(directory, replay_cache=replay_cache)
    stock = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    templates, atlas = replay_catalogues(token, stock['templates'], 2, 1)
    mergers = {shape: merge_catalogue(token, shape, 1)[:2] for shape in (3, 4)}
    refs = {shape: len(atlas) + i for i, shape in enumerate(mergers)}
    counter = compile_fiber_counter(directory)
    screen = directory / 'matching_atlas_screen'
    subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'matching_atlas_screen.cpp'),
                    '-o', str(screen)], check=True)
    image, _, _, _ = cut_three(prefix, third, counter, rich_slices=True)
    hard = D17CutBank(directory).hard_slices(counter, image)
    locate = image_lookup(templates, allow_missing=True)
    problems = prepare_fifth_problems(prefix, [(third, fourth) for fourth in branches], counter,
                                     locate, refs, rich_slices=True, fixed_sixth_products=None,
                                     saved_fibers=None)
    checked = {}
    for (_, fourth, *_), fifths, _ in fifth_candidates(counter, screen, [*atlas, *mergers.values()],
                                                       problems, None):
        fifths = shared_track_fifths(fourth, fifths, hard)
        rules = [preparation.fifth_requirement(fourth) for preparation in preparations]
        for fifth in fifths:
            mask = matching_mask(fifth)
            if not any(rule.excludes(mask) for rule in rules):
                raise ValueError(f'An uncovered fifth remains at fourth {fourth}')
        checked[fourth] = len(fifths)
    if checked != branches:
        raise ValueError('The checked fifth domains differ from the saved counts')
    print(f'{len(preparations):,} placements close {len(checked):,} normalized fourths '
          f'and all {sum(checked.values()):,} fifths left by the earlier join and track scopes.')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--proof', type=Path, default=CERTIFICATE_PATH)
    parser.add_argument('--narrow-replay-cache', type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.proof.read_bytes())
    with TemporaryDirectory(prefix='d18-preparation-landings-') as directory:
        replay(manifest, Path(directory), args.narrow_replay_cache)


if __name__ == '__main__':
    main()
