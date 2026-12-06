"""Exclude seven-layer completions by joining disjoint signed singleton paths."""

from argparse import ArgumentParser
from functools import cache
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from catalogue_single_effect_census import count_increase, open_six
from catalogue_single_effects import SevenLayerScreen
from cut_three_sparse_images import sparse_first, sparse_two_layer_images
from merger_rank_capacity import normalized_placements
from prefix_compression import restriction_state, structural_trace
from preparation_comparisons import minimum_comparisons
from r0381_obligation_cover import COVER, WIDTH, fastcore, layers_key, prefix_image
from saturated_seven_layer import add_third_profile
from seven_layer_preparation import minimum_seven_layer_comparisons
from signed_fourth_cover import edges_in
from sparse_third_descent import compile_counter
from sparse_third_projections import read_records
from two_layer_cover import signature, type_step
from wide_fourth_catalogue import save_results


def two_hit_paths(width, preparation):
    paths = set()
    for start in range(width):
        for high in (False, True):
            wire, hits = start, 0
            for index, edge in enumerate(preparation):
                if wire in edge:
                    hits |= 1 << index
                    wire = edge[high]
            if hits.bit_count() == 2:
                paths.add((wire, hits))
    return tuple(sorted(paths))


def landing_sets(paths, count):
    """Record endpoint sets with pairwise disjoint witnesses in the preparation."""
    def extend(start, used, landings, missing):
        if not missing:
            yield landings
            return
        for i in range(start, len(paths) - missing + 1):
            wire, hits = paths[i]
            if not used & hits and not landings >> wire & 1:
                yield from extend(i + 1, used | hits, landings | (1 << wire), missing - 1)

    return tuple(sorted(set(extend(0, 0, 0, count))))


def admits_matching(width, size, clauses):
    """Each landing set must contain an idle wire or an internal comparison."""
    membership = tuple(sum(1 << i for i, row in enumerate(clauses) if row >> wire & 1)
                       for wire in range(width))

    @cache
    def complete(free, idle, pending):
        if not pending:
            return True
        pairs = (free.bit_count() - idle) // 2

        def choice_count(index):
            available = (clauses[index] & free).bit_count()
            return (available if idle else 0) + (available * (available - 1) // 2 if pairs else 0)

        target = clauses[min(edges_in(pending), key=choice_count)] & free
        for a in edges_in(target):
            if idle and complete(free ^ (1 << a), idle - 1, pending & ~membership[a]):
                return True
            if pairs:
                for b in edges_in(target >> (a + 1)):
                    b += a + 1
                    if complete(free ^ (1 << a) ^ (1 << b), idle, pending & ~(membership[a] & membership[b])):
                        return True
        return False

    return complete((1 << width) - 1, width - 2 * size, (1 << len(clauses)) - 1)


def needed_paths(width, comparisons, size):
    return next((count for count in range(1, min(comparisons // 2, size, width - 9) + 1)
                 if comparisons + size - 3 * count < minimum_comparisons(width - count)), None)


def excludes_seven(width, preparation):
    """The next matching must satisfy all certificates on its size."""
    comparisons = len(preparation)
    paths = two_hit_paths(width, preparation)
    minimum = max(0, minimum_comparisons(width) - comparisons)
    for size in range(width // 2, minimum - 1, -1):
        count = needed_paths(width, comparisons, size)
        if count is None or admits_matching(width, size, landing_sets(paths, count)):
            return False
    return True


def fourth_packing_filter(width, preparation):
    comparisons = len(preparation)
    paths = two_hit_paths(width, preparation)
    minimum = max(0, minimum_comparisons(width) - comparisons)
    clauses = {}
    for size in range(minimum, width // 2 + 1):
        count = needed_paths(width, comparisons, size)
        clauses[size] = () if count is None else landing_sets(paths, count)

    def accept(fourth):
        if len(fourth) not in clauses:
            return False
        pairs = tuple((1 << a) | (1 << b) for a, b in fourth)
        occupied = sum(pairs)
        return all(row & ~occupied or any(pair & row == pair for pair in pairs) for row in clauses[len(fourth)])

    return accept


def replay_four_three(directory, proof, replay_cache):
    """Verify the compact hard images before using their component signatures."""
    first = sparse_first(4)
    library = sparse_two_layer_images(13, 4, second_cap=3)
    screen = SevenLayerScreen(directory, replay_cache)
    verified = set()
    for row in read_records(proof):
        second = tuple(map(tuple, row['second']))
        if len(second) != 3 or second not in library or second in verified or row['after_join'] != 0:
            raise ValueError('Expected distinct proved thirteen-wire four-by-three preparations')
        accept = fourth_packing_filter(13, first + second) if 'after_packing' in row else None
        limit = row.get('after_packing', row['eleven'])
        image = library[second]
        counts = screen.screen_image(13, image, tail_limit=limit, accept_fourth=accept)
        replayed = dict(second=row['second'], states=len(image), **counts)
        if replayed != row:
            raise ValueError('The compact four-by-three proof disagrees with its archive')
        verified.add(second)
        print(f'Checked the thirteen-wire preparation with second layer {second}.', flush=True)
    return {(13, signature(13, first, second)) for second in verified}


def candidate_counts(width, first_size, second_size):
    """Skip counts that permit a full next matching regardless of path geometry."""
    missing = WIDTH - width
    maximum = width // 2
    result = set()
    for first in range(max(0, first_size - missing), min(first_size, maximum) + 1):
        for second in range(max(0, second_size - missing), min(second_size, maximum) + 1):
            if first + second < minimum_seven_layer_comparisons(width):
                continue
            needed = needed_paths(width, first + second, maximum)
            if needed is not None and needed <= min(first, second):
                result.add((first, second))
    return result


def placed_profiles(prefix, active, sizes, shapes, narrow_proofs=()):
    first, second = prefix
    if (len(first) != WIDTH // 2 or len({wire for edge in first for wire in edge}) != WIDTH
            or set(first) & set(second)):
        raise ValueError('The path census requires a perfect first layer with no repeated gate')
    profiles = {size: set() for size in sizes}
    for width in range(13, WIDTH + 1):
        counts = candidate_counts(width, len(first), len(second))
        if width == 13 and narrow_proofs:
            counts.add((4, 3))
        if not counts:
            continue
        by_first = {a for a, _ in counts}
        for signs in normalized_placements(first, WIDTH, (width,)):
            first_count = sum(signs[a] == signs[b] == 0 for a, b in first)
            if first_count not in by_first:
                continue
            at_one = type_step(signs, first)
            second_count = sum(at_one[a] == at_one[b] == 0 for a, b in second)
            if (first_count, second_count) not in counts:
                continue
            gates, _ = structural_trace(prefix, signs)
            indices = {wire: i for i, wire in enumerate(wire for wire, sign in enumerate(signs) if sign == 0)}
            compact = tuple((indices[a], indices[b]) for a, b in gates)
            key = width, signature(width, compact[:first_count], compact[first_count:])
            if key not in narrow_proofs:
                if key not in shapes:
                    shapes[key] = excludes_seven(width, compact)
                if not shapes[key]:
                    continue
            actual, tracks, functions = restriction_state(prefix, signs)
            if gates != actual:
                raise ValueError('The signed cut-two gate trace changed')
            columns = tuple(functions.get(track) for track in tracks)
            add_third_profile(profiles, active, columns, 0)
    return profiles


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--size', action='append', type=int, choices=(7, 8, 9))
    parser.add_argument('--case', action='append')
    parser.add_argument('--frontier', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--compact-proof', type=Path)
    parser.add_argument('--replay-cache', type=Path)
    args = parser.parse_args()
    if args.output and args.output.resolve() in {path.resolve() for path in (args.frontier, args.compact_proof) if path}:
        parser.error('The input and output must be different files')
    cases = {row['case_id']: layers_key(row['layers']) for row in map(json.loads, COVER.read_bytes().splitlines())}
    sizes = set(args.size or (7, 8, 9))
    names = set(args.case or cases)
    frontier_case = None
    if args.frontier:
        frontier, = read_records(args.frontier)
        frontier_case = frontier['case']
        names.add(frontier_case)
    if not names <= cases.keys():
        parser.error('Unknown two-layer start')
    with TemporaryDirectory(prefix='d18-sentinel-paths-') as temporary:
        directory = Path(temporary)
        narrow_proofs = replay_four_three(directory, args.compact_proof, args.replay_cache) if args.compact_proof else set()
        counter = compile_counter(directory)
        shapes = {}
        report = dict(census=[], residual=None)
        for name in sorted(names):
            prefix = cases[name]
            parent = prefix_image(prefix)
            active = set(fastcore.nonredundant(WIDTH, parent))
            profiles = placed_profiles(prefix, active, sizes | ({6} if name == frontier_case else set()),
                                       shapes, narrow_proofs)
            if name == frontier_case:
                row = open_six(args.frontier, name, parent, profiles[6])
                report['residual'] = row
                print({key: value for key, value in row.items() if key != 'open_thirds'}, flush=True)
            for size in sorted(sizes):
                excluded = count_increase(prefix, (), profiles[size], counter, size)[1] if profiles[size] else 0
                row = dict(case=name, size=size, profiles=len(profiles[size]), excluded=excluded)
                report['census'].append(row)
                print(row, flush=True)
            if args.output:
                save_results(args.output, report)
        print(f'{len(shapes):,} checked preparation shapes, {sum(shapes.values()):,} excluded.', flush=True)


if __name__ == '__main__':
    main()
