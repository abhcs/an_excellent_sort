"""Check seven-layer suffixes of thirteen-wire four-by-four preparations."""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from catalogue_single_effect_census import count_profile_increase
from catalogue_single_effects import SevenLayerScreen
from cut_three_sparse_images import sparse_first, sparse_two_layer_images
from d17_cut_four import unordered_pairs
from merger_rank_capacity import normalized_placements
from prefix_compression import restriction_state, structural_trace
from preparation_comparisons import signed_suffix_comparison_scopes
from r0381_obligation_cover import COVER, WIDTH as AMBIENT, fastcore, layers_key, prefix_image
from saturated_seven_layer import add_third_profile
from seven_gate_preparation import stronger_minimum
from six_layer_preparation import sparse_eleven_sorter
from signed_fourth_cover import BITS, screen_fourths
from sparse_third_descent import compile_counter
from two_layer_cover import reflection, signature, type_step
from wide_fourth_catalogue import save_results


WIDTH = 13
FIRST = sparse_first(4)
EMPTY_CATALOGUE = '1\n0 1 0\n0\n'


def check_eleven_control():
    """The sharp eleven-wire sorter must satisfy the projected scopes."""
    first, second, *_ = sparse_eleven_sorter()
    legal = unordered_pairs(11, fastcore.outputs(11, (first,)))
    chosen = sum(BITS[edge] for edge in second if edge in legal)
    for count in range(1, len(first) + 1):
        prefix = tuple(layer for layer in (first[:count], first[count:]) if layer)
        counts, terminal = signed_suffix_comparison_scopes(11, prefix, legal, stronger_minimum)
        if any((scope & chosen).bit_count() < minimum for scope, minimum in (*counts, *terminal)):
            raise ValueError('The signed scope excluded the sharp eleven-wire sorter')


def shape_images():
    candidates = sparse_two_layer_images(WIDTH, len(FIRST), second_cap=len(FIRST))
    return sorted(((second, image) for second, image in candidates.items() if len(second) == len(FIRST)),
                  key=lambda row: (len(row[1]), row[0]))


def shape_key(first, second):
    word = signature(WIDTH, first, second)
    return min(word, reflection(word))


def perfect_second_placements(prefix):
    first, second = prefix
    for signs in normalized_placements(first, AMBIENT, (WIDTH,)):
        if sum(signs[a] == signs[b] == 0 for a, b in first) != len(FIRST):
            continue
        after_first = type_step(signs, first)
        if sum(after_first[a] == after_first[b] == 0 for a, b in second) != len(FIRST):
            continue
        gates, _ = structural_trace(prefix, signs)
        if len(gates) != 2 * len(FIRST):
            raise ValueError('The signed two-layer trace lost a comparison')
        relabel = {wire: i for i, wire in enumerate(v for v, sign in enumerate(signs) if not sign)}
        compact = tuple((relabel[a], relabel[b]) for a, b in gates)
        yield signs, shape_key(compact[:len(FIRST)], compact[len(FIRST):])


def placement_census(images):
    references = {shape_key(FIRST, second): i for i, (second, _) in enumerate(images, 1)}
    if len(references) != len(images):
        raise ValueError('The sparse cover has duplicate alternating signatures')
    rows = {}
    for row in map(json.loads, COVER.read_bytes().splitlines()):
        prefix = layers_key(row['layers'])
        if len(prefix[1]) == AMBIENT // 2:
            rows[row['case_id']] = Counter(references[key] for _, key in perfect_second_placements(prefix))
    return rows


def shortened_pair_count(prefix, signs):
    """Bound disjoint newly ordered third edges by their intact first pairs."""
    first, second = prefix
    types = type_step(signs, first)
    mate = {a: b for edge in second for a, b in (edge, edge[::-1])}
    return sum(signs[a] == signs[b] == 0 and (types[mate[a]] < 0 or types[mate[b]] > 0) for a, b in first)


def projection_reach(counter, images):
    """Count thirds that could make no effective comparison at equality."""
    references = {shape_key(FIRST, second): i for i, (second, _) in enumerate(images, 1)}
    rows = []
    missing = AMBIENT - WIDTH
    for row in map(json.loads, COVER.read_bytes().splitlines()):
        prefix = layers_key(row['layers'])
        if len(prefix[1]) != AMBIENT // 2:
            continue
        image = prefix_image(prefix)
        active = set(fastcore.nonredundant(AMBIENT, image))
        if active != unordered_pairs(AMBIENT, image):
            raise ValueError('The perfect-second start has a deterministic swap')
        profiles = {7: set(), 8: set(), 9: set()}
        perfect_shapes = Counter()
        for signs, key in perfect_second_placements(prefix):
            upper = missing + shortened_pair_count(prefix, signs)
            possible = {size: scopes for size, scopes in profiles.items() if size <= upper}
            if not possible:
                continue
            gates, tracks, functions = restriction_state(prefix, signs)
            if len(gates) != 2 * len(FIRST):
                raise ValueError('A four-by-four restriction needs eight effective comparisons')
            columns = tuple(functions.get(track) for track in tracks)
            perfect_scopes = set()
            if 9 in possible:
                possible[9] = perfect_scopes
            add_third_profile(possible, active, columns, 0)
            if perfect_scopes:
                perfect_shapes[references[key]] += 1
                profiles[9].update(perfect_scopes)
        _, perfect = count_profile_increase(prefix, set(), profiles[9], counter, 9) if profiles[9] else (0, 0)
        counts = {size: len(scopes) for size, scopes in profiles.items()}
        rows.append(dict(case=row['case_id'], profiles=counts, eligible_perfect=perfect, perfect_shapes=perfect_shapes))
    return rows


def study_shape(screen, second, image, tail_limit):
    legal = set(unordered_pairs(WIDTH, image))
    prefix = FIRST, second
    counts_only, terminal = signed_suffix_comparison_scopes(WIDTH, prefix, legal, stronger_minimum)
    with_terminal = (*counts_only, *terminal)
    first, _ = screen_fourths(screen.screen, EMPTY_CATALOGUE, (), legal, counts_only, count_only=True)
    second_count, _ = screen_fourths(screen.screen, EMPTY_CATALOGUE, (), legal, with_terminal, count_only=True)
    if second_count > first:
        raise ValueError('Terminal comparison scopes added an allowed matching')
    result = screen.screen_image(WIDTH, image, tail_limit=tail_limit, extra_scopes=with_terminal,
                                 compact_symmetry=True, check_cut_five=tail_limit > 0)
    return dict(second=second, states=len(image), before_terminal=first, after_terminal=second_count, **result)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--shape', type=int, action='append', help='one-based index in increasing image size')
    parser.add_argument('--tail-limit', type=int, default=0)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--placement-census', action='store_true')
    mode.add_argument('--projection-reach', action='store_true')
    parser.add_argument('--replay-cache', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    images = shape_images()
    if len(images) != 130:
        raise ValueError('The four-by-four cover changed')
    if args.projection_reach:
        if args.shape or args.tail_limit:
            parser.error('The projection reach census uses the entire shape cover')
        with TemporaryDirectory(prefix='d18-four-four-reach-') as temporary:
            rows = projection_reach(compile_counter(Path(temporary)), images)
        starts = sum(row['eligible_perfect'] > 0 for row in rows)
        total = sum(row['eligible_perfect'] for row in rows)
        shapes = {index for row in rows if row['eligible_perfect'] for index in row['perfect_shapes']}
        print(f'{total:,} perfect thirds in {starts} starts can leave one of {len(shapes)} four-by-four shapes.')
        if args.output:
            save_results(args.output, rows)
        return
    if args.placement_census:
        if args.shape or args.tail_limit:
            parser.error('The placement census uses the entire shape cover')
        rows = placement_census(images)
        counts = Counter()
        for row in rows.values():
            counts.update(row)
        print(f'{len(rows)} perfect-second starts have {counts.total():,} placements of {len(counts)} shapes.')
        print(f'Largest shape counts: {counts.most_common(10)}')
        if args.output:
            save_results(args.output, rows)
        return
    picked = set(args.shape or range(1, len(images) + 1))
    if min(picked) < 1 or max(picked) > len(images) or args.tail_limit < 0:
        parser.error('Invalid shape index or tail limit')
    check_eleven_control()
    rows = []
    with TemporaryDirectory(prefix='d18-four-four-') as temporary:
        screen = SevenLayerScreen(Path(temporary), args.replay_cache)
        for index, (second, image) in enumerate(images, 1):
            if index not in picked:
                continue
            row = dict(index=index, **study_shape(screen, second, image, args.tail_limit))
            rows.append(row)
            print(row, flush=True)
            if args.output:
                save_results(args.output, rows)


if __name__ == '__main__':
    main()
