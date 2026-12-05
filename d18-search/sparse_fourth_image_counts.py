"""Derive fourth-matching counts from checked sparse two-layer images."""

from argparse import ArgumentParser
from collections import defaultdict
from functools import cache
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory

from cut_three_sparse_images import checked_images, compile_visitor, sparse_first
from d17_cut_four import D17CutBank, unordered_pairs
from preparation_comparisons import minimal_scopes, minimum_comparisons
from r0381_obligation_cover import WIDTH, fastcore, layers_key
from r0381_sparse_thirds import cut_three_symmetry_orders
from signed_branch_replay import compile_fiber_counter
from signed_fourth_cover import BITS, screen_fourths
from sparse_fourth_slots import fourth_frontier
from sparse_merger_scopes import D17_CAPS, require_sparse_suffix
from sparse_third_projections import write_records


@cache
def template_scope(width, second):
    image = fastcore.outputs(width, (sparse_first(D17_CAPS[width]), second))
    return unordered_pairs(width, image)


def witness_count_scope(row):
    """Apply the capped-depth and preparation-count bounds to a checked placement."""
    width, order = row['width'], tuple(row['order'])
    second = layers_key((row['second'],))[0]
    cap = D17_CAPS[width]
    floor = max(cap + 1, minimum_comparisons(width) - cap - len(second))
    scope = sum(BITS[tuple(sorted((order[a], order[b])))] for a, b in template_scope(width, second))
    return scope, floor


def checked_count_scopes(paths):
    require_sparse_suffix(6)
    by_prefix = defaultdict(set)
    for path in paths:
        for layers, row in checked_images(path).items():
            by_prefix[layers].add(witness_count_scope(row))
    return by_prefix


def census(layers, scopes, visitor, counter, bank, screen):
    prefix, third = layers[:2], layers[2]
    frontier = fourth_frontier(prefix, third, visitor, counter, bank)
    legal_mask = sum(BITS[edge] for edge in frontier.legal)
    symmetries = cut_three_symmetry_orders(frontier.image)
    prior = minimal_scopes((*frontier.counts, *((scope, 1) for scope in frontier.direct_hits)), symmetries)
    extra = [(scope & legal_mask, need) for scope, need in scopes]
    combined = minimal_scopes((*prior, *extra), symmetries)
    header = '1\n0 1 0\n0\n'

    def count(counts):
        # An impossible ambient requirement has zero completions.
        if any(scope.bit_count() < need for scope, need in counts):
            return 0
        result, _ = screen_fourths(screen, header, frontier.states, frontier.legal, counts,
                                   count_only=True, symmetries=symmetries)
        return result

    before = count(prior)
    after = count(combined)
    if not 0 <= after <= before:
        raise ValueError('Adding sparse-witness requirements increased the fourth count')
    return dict(layers=layers, scopes=sorted(extra), fourths_before=before, fourths_after=after)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--images', type=Path, action='append', required=True)
    parser.add_argument('--sample', type=int, default=8)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    scopes = checked_count_scopes(args.images)
    if not 0 < args.sample <= len(scopes):
        parser.error('Sample size must fit the checked archive')
    selected = Random(184103).sample(sorted(scopes), args.sample)
    rows = []
    with TemporaryDirectory(prefix='d18-sparse-fourth-image-counts-') as temporary:
        directory = Path(temporary)
        visitor = compile_visitor(directory)
        counter = compile_fiber_counter(directory)
        bank = D17CutBank(directory)
        screen = directory / 'mate_screen'
        subprocess.run(['c++', '-O3', '-std=c++17', str(Path(__file__).with_name('signed_mate_screen.cpp')),
                        '-o', str(screen)], check=True)
        for layers in selected:
            row = census(layers, scopes[layers], visitor, counter, bank, screen)
            rows.append(row)
            print(layers[2], row['fourths_before'], row['fourths_after'], flush=True)
    if args.output:
        write_records(args.output, rows)


if __name__ == '__main__':
    main()
