"""Reduce seven-comparison preparations on thirteen wires to reusable images."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from dataclasses import dataclass
from itertools import combinations
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from catalogue_single_effect_census import count_profile_increase, open_six
from catalogue_single_effects import SevenLayerScreen
from cut_three_sparse_images import sparse_first
from d17_cut_four import SignedImageBank, unordered_pairs
from diamond_classes import mapped_image
from prefix_compression import structural_trace
from r0381_obligation_cover import COVER, WIDTH as AMBIENT, fastcore, layers_key, prefix_image
from saturated_seven_layer import replay_thirteen, third_count_profiles
from sentinel_path_packing import (
    admits_matching, checked_exact_tails, excludes_seven, landing_sets, placed_profiles, replay_thirteen_preparations,
    two_hit_paths,
)
from seven_layer_preparation import minimum_seven_layer_comparisons
from signed_fourth_cover import edges_in
from sparse_third_descent import compile_counter
from sparse_third_projections import read_records
from two_layer_cover import signature
from wide_fourth_catalogue import save_results


WIDTH = 13
COMPARISONS = 7
# These are the earlier bounds used to prove the new thirteen-wire base.
SOURCE_MINIMUM = {11: 3, 12: 4, 13: 7}


@dataclass(frozen=True)
class Component:
    image: frozenset
    gates: tuple


def evaluate(width, gates):
    return frozenset(fastcore.outputs(width, tuple((gate,) for gate in gates)))


def depth(width, gates):
    """Schedule disjoint comparisons as early as their dependencies permit."""
    last = [0] * width
    for a, b in gates:
        last[a] = last[b] = 1 + max(last[a], last[b])
    return max(last)


def singleton_paths(width, gates):
    for start in range(width):
        for sign in (-1, 1):
            wire, used = start, 0
            for i, edge in enumerate(gates):
                if wire in edge:
                    used |= 1 << i
                    wire = edge[sign > 0]
            yield wire, used, start, sign


def excludes_three_hit_paths(width, gates):
    """Check obstructions that persist under extension to seven comparisons."""
    triples = []
    for landing, used, start, sign in singleton_paths(width, gates):
        if used.bit_count() > 3:
            return True
        if used.bit_count() == 3:
            triples.append((landing, start, sign))
    if len({landing for landing, _, _ in triples}) > 1:
        return True
    for _, start, sign in triples:
        signs = tuple(sign if j == start else 0 for j in range(width))
        surviving, _ = structural_trace((gates,), signs)
        if len(surviving) != len(gates) - 3:
            raise ValueError('The singleton trace deleted the wrong number of comparisons')
        if len({v for edge in surviving for v in edge}) < 2 * len(surviving):
            return True
    return False


def image_invariant(width, image):
    ranks = Counter(x.bit_count() for x in image)
    histogram = tuple(ranks[i] for i in range(width + 1))
    columns = tuple(sorted(sum((word >> v) & 1 for word in image) for v in range(width)))
    return histogram, columns


def shift(gates, offset):
    return tuple((a + offset, b + offset) for a, b in gates)


def connected_catalogue():
    """Generate connected images by adding a comparison inside or between components."""
    bank = {(0, 1): (Component(frozenset((0, 1)), ()),)}
    for count in range(1, COMPARISONS + 1):
        for width in range(2, count + 2):
            buckets = defaultdict(list)

            def insert(prior, gates, edge):
                gates = gates + (edge,)
                if excludes_three_hit_paths(width, gates):
                    return
                image = frozenset(fastcore.apply_layer(width, prior, (edge,)))
                component = Component(image, gates)
                group = buckets[image_invariant(width, image)]
                for i, old in enumerate(group):
                    match = fastcore.equivalent(old.image, image, width, budget=100_000)
                    if match is None or match[1]:
                        continue
                    if mapped_image(old.image, *match) != image:
                        raise ValueError('The component image equivalence was not exact')
                    if depth(width, gates) < depth(width, old.gates):
                        group[i] = component
                    return
                group.append(component)

            for prior in bank.get((count - 1, width), ()):
                for edge in unordered_pairs(width, prior.image):
                    insert(prior.image, prior.gates, edge)
            for left_count in range(count):
                right_count = count - 1 - left_count
                for left_width in range(1, width):
                    right_width = width - left_width
                    left_key = left_count, left_width
                    right_key = right_count, right_width
                    if left_key > right_key:
                        continue
                    for left in bank.get(left_key, ()):
                        for right in bank.get(right_key, ()):
                            prior = frozenset(x | (y << left_width) for x in left.image for y in right.image)
                            gates = left.gates + shift(right.gates, left_width)
                            for a in range(left_width):
                                for b in range(left_width, width):
                                    insert(prior, gates, (a, b))
            representatives = tuple(component for group in buckets.values() for component in group)
            if any(evaluate(width, row.gates) != row.image for row in representatives):
                raise ValueError('A connected component no longer has its recorded image')
            bank[count, width] = representatives
    return bank


def component_products(bank):
    pieces = sorted((count, width, component.gates)
                    for (count, width), rows in bank.items() if count for component in rows)

    def extend(start, occupied, missing, gates):
        if not missing:
            yield gates
            return
        for i in range(start, len(pieces)):
            count, width, sequence = pieces[i]
            if count > missing:
                break
            if occupied + width <= WIDTH:
                yield from extend(i, occupied + width, missing - count, gates + shift(sequence, occupied))

    yield from extend(0, 0, COMPARISONS, ())


def excludes_packing(gates):
    triples = [(landing, used) for landing, used, _, _ in singleton_paths(WIDTH, gates)
               if used.bit_count() == 3]
    if not triples:
        return excludes_seven(WIDTH, gates)
    pairs = two_hit_paths(WIDTH, gates)
    if any(not (used & other) for _, used in triples for _, other in pairs):
        return True
    clauses = tuple(sorted(set(landing_sets(pairs, 2)) | {1 << triples[0][0]}))
    return not admits_matching(WIDTH, 6, clauses)


def matching_cover(gates, legal):
    """Complete forced pairs for each idle set permitted by the path lemma."""
    pairs = two_hit_paths(WIDTH, gates)
    omitted = {v for v, _ in pairs}
    forced = {v for v, used, _, _ in singleton_paths(WIDTH, gates) if used.bit_count() == 3}
    clauses = tuple(tuple(edges_in(mask)) for mask in landing_sets(pairs, 2))
    real = set(range(WIDTH))
    neighbors = [set() for _ in real]
    for a, b in legal:
        neighbors[a].add(b)
        neighbors[b].add(a)

    def perfect(free):
        if not free:
            yield ()
            return
        a = min(free, key=lambda v: (len(neighbors[v] & free), v))
        for b in sorted(neighbors[a] & free):
            for rest in perfect(free - {a, b}):
                yield ((min(a, b), max(a, b)), *rest)

    if not forced and len(omitted) <= 3:
        for idle in combinations(sorted(real - omitted), 3 - len(omitted)):
            yield from (tuple(sorted(fourth)) for fourth in perfect(real - omitted - set(idle)))
    for idle in sorted(forced or real):
        must = tuple(edge for edge in clauses if idle not in edge)
        used = {v for edge in must for v in edge}
        if len(used) == 2 * len(must) and all(edge in legal for edge in must):
            yield from (tuple(sorted(must + fourth)) for fourth in perfect(real - used - {idle}))


def residual_components():
    """Cover the remaining preparations by directly checked signed image classes."""
    stats = Counter()
    buckets = defaultdict(list)
    for gates in component_products(connected_catalogue()):
        stats['products'] += 1
        if depth(WIDTH, gates) <= 2:
            stats['two_layer'] += 1
        elif excludes_three_hit_paths(WIDTH, gates):
            stats['three_path'] += 1
        elif excludes_packing(gates):
            stats['packing'] += 1
        else:
            image = evaluate(WIDTH, gates)
            group = buckets[image_invariant(WIDTH, image)]
            for old in group:
                match = fastcore.equivalent(old.image, image, WIDTH, budget=120_000)
                if match is not None:
                    if mapped_image(old.image, *match) != image:
                        raise ValueError('The preparation image equivalence was not exact')
                    stats['equivalent'] += 1
                    break
            else:
                group.append(Component(image, gates))
    return stats, tuple(row for group in buckets.values() for row in group)


def checked_gates(width, raw, *, count=None):
    gates = tuple(map(tuple, raw))
    if ((count is not None and len(gates) != count)
            or any(len(edge) != 2 or not 0 <= edge[0] < edge[1] < width for edge in gates)):
        raise ValueError('Invalid gate sequence for a seven-layer preparation')
    return gates


def prove_inclusion(row, compact):
    target = evaluate(WIDTH, checked_gates(WIDTH, row['gates'], count=COMPARISONS))
    width = row['width']
    reference, fixed, dual, order = row['witness']
    kind, *parts = reference
    if (width not in (11, 12, 13) or len(order) != width or len(set(order)) != width
            or not all(0 <= v < WIDTH for v in order) or type(dual) is not bool
            or not 0 <= fixed < 1 << WIDTH or fixed & sum(1 << v for v in order)):
        raise ValueError('Invalid signed inclusion of a preparation')
    if kind == 'compact':
        size, second = parts
        if width != WIDTH or size not in (3, 4, 5, 6):
            raise ValueError('Invalid source for a two-layer preparation')
        first = sparse_first(size)
        second = checked_gates(width, second, count=COMPARISONS - size)
        if (len({wire for edge in second for wire in edge}) != 2 * len(second)
                or signature(width, first, second) not in compact.get((size, len(second)), ())):
            raise ValueError('The source two-layer preparation has no proof')
        source = fastcore.outputs(width, (first, second))
    else:
        gates = checked_gates(width, parts[0])
        if kind == 'comparison':
            valid = len(gates) < SOURCE_MINIMUM[width]
        else:
            valid = kind == 'even-equality' and width == 12 and len(gates) == 4 and depth(width, gates) > 1
        if not valid:
            raise ValueError('The source preparation does not violate a comparison bound')
        source = evaluate(width, gates)
    if not {word | fixed for word in mapped_image(source, order, dual)} <= target:
        raise ValueError('The source preparation image is absent')
    return target


def replay_general_bound(directory, proof, compact_proof, replay_cache):
    archive = read_records(proof)
    stats, remaining = residual_components()
    print(dict(stats), f'{len(remaining):,} residual image classes.', flush=True)
    screen = SevenLayerScreen(directory, replay_cache)
    tuple(replay_thirteen(directory, replay_cache, screen=screen))
    compact, complete, tails = replay_thirteen_preparations(directory, compact_proof, replay_cache, screen=screen)
    if not complete:
        raise ValueError('The two-layer thirteen-wire preparation proof is incomplete')
    if archive.get('tails'):
        tails = checked_exact_tails(directory, screen, replay_cache, read_records(compact_proof)['tails'] + archive['tails'])
    images = {}
    for index, row in enumerate(archive['included']):
        images[index] = prove_inclusion(row, compact)
    for row in archive['replays']:
        gates = checked_gates(WIDTH, row['gates'], count=COMPARISONS)
        image = evaluate(WIDTH, gates)
        counts = screen.screen_image(WIDTH, image, tail_limit=row['eleven'], check_cut_five=True,
                                     compact_symmetry=True, proved_tails=tails,
                                     preset_fourths=lambda legal: matching_cover(gates, legal))
        if counts['after_exact_tail'] != 0:
            raise ValueError('A compact seven-layer replay has an unresolved fifth matching')
        images[len(images)] = image
    if not images:
        raise ValueError('The preparation archive contains no replayed images')
    bank = SignedImageBank(screen.bank.search, images, WIDTH, None, min(map(len, images.values())), budget=120_000)
    uncovered = sum(not bank.excludes_image(row.image) for row in remaining)
    if uncovered:
        raise ValueError(f'{uncovered:,} seven-comparison preparation images lack a proof')
    print(f'All {len(remaining):,} residual images are covered.', flush=True)
    return compact


def stronger_minimum(width):
    """The thirteen-wire base extended by deleting a two-hit sentinel."""
    return 2 * width - 18 if width >= WIDTH else minimum_seven_layer_comparisons(width)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--proof', type=Path, required=True)
    parser.add_argument('--compact-proof', type=Path, required=True)
    parser.add_argument('--replay-cache', type=Path)
    parser.add_argument('--size', action='append', type=int, choices=(7, 8, 9))
    parser.add_argument('--case', action='append')
    parser.add_argument('--frontier', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    inputs = {path.resolve() for path in (args.proof, args.compact_proof, args.frontier) if path}
    if args.output and args.output.resolve() in inputs:
        parser.error('The input and output paths must be different')
    starts = {row['case_id']: layers_key(row['layers']) for row in map(json.loads, COVER.read_bytes().splitlines())}
    names = set(args.case or (name for name, layers in starts.items() if len(layers[1]) < 8))
    frontier_case = None
    if args.frontier:
        frontier, = read_records(args.frontier)
        frontier_case = frontier['case']
        names.add(frontier_case)
    if not names <= starts.keys():
        parser.error('Unknown two-layer start')
    sizes = set(args.size or ())
    with TemporaryDirectory(prefix='d18-seven-gate-preparations-') as temporary:
        directory = Path(temporary)
        compact = replay_general_bound(directory, args.proof, args.compact_proof, args.replay_cache)
        if not sizes and not args.frontier:
            return
        counter = compile_counter(directory) if sizes else None
        cache = {}
        report = dict(census=[], residual=None)
        for name in sorted(names):
            prefix = starts[name]
            parent = prefix_image(prefix)
            active = set(fastcore.nonredundant(AMBIENT, parent))
            requested = sizes | ({6} if name == frontier_case else set())
            strong = third_count_profiles(prefix, active, requested, minimum_for_width=stronger_minimum)
            if name == frontier_case:
                row = open_six(args.frontier, name, parent, strong[6])
                report['residual'] = row
                print({key: value for key, value in row.items() if key != 'open_thirds'}, flush=True)
            if any(strong[size] for size in sizes):
                paths = placed_profiles(prefix, active, sizes, cache, compact, complete_thirteen=True)
                earlier = third_count_profiles(prefix, active, sizes)
            for size in sorted(sizes):
                new, before, excluded = set(), 0, 0
                if strong[size]:
                    old = paths[size] | earlier[size]
                    new = strong[size] - old
                    if new:
                        before, excluded = count_profile_increase(prefix, old, new, counter, size)
                row = dict(case=name, size=size, new_profiles=len(new), excluded_in_addition=excluded,
                           previous_on_counted_orbits=before)
                report['census'].append(row)
                print(row, flush=True)
            if args.output:
                save_results(args.output, report)


if __name__ == '__main__':
    main()
