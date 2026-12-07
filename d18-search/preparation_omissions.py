"""Combine preparation bounds into exclusions of fourth-matching families."""

from argparse import ArgumentParser
from collections import Counter
from functools import cache
from itertools import combinations
import json
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory

from augmentation_cover import adjacency
from d17_cut_four import unordered_pairs
from dense_third_census import perfect_masks
from diamond_classes import mapped_image
from matching_omission_budgets import matchable
from prefix_compression import restriction_state
from preparation_comparisons import placement_bank
from r0381_sparse_thirds import COVER, HERE, WIDTH, fastcore
from rank_activity import bit_positions
from replay_fourth_frontier import check_archive_coverage
from signed_fourth_cover import BITS
from ten_wire_peak_scopes import preparation_view, ten_wire_views


DEFAULT_ARCHIVE = HERE / 'results' / 'r0169-4047-fourth-frontier.json'
ALL_EDGES = (1 << len(BITS)) - 1
ALL_WIRES = (1 << WIDTH) - 1
ENDPOINTS = tuple((1 << a) | (1 << b) for a, b in BITS)


def cut_two_banks(prefix):
    nine = placement_bank(prefix, (9,), include_nine_wire_equality=True)
    ten = placement_bank(prefix, (10,), include_ten_wire_equality=True)
    return nine, tuple((state, signs) for state, signs in ten.items() if not state.repeated)


def cut_three_views(banks, third):
    nine, ten = banks
    selected = sum(BITS[edge] for edge in third)
    views = ten_wire_views(ten, third, ALL_EDGES)
    for state, signs in nine.items():
        needed = 4 - state.comparisons - (state.effective & selected).bit_count()
        if needed > 0:
            view = preparation_view(state, third, ALL_EDGES, needed)
            views.setdefault(view, signs)
    return dict(sorted(views.items()))


def fourth_limits(views, fourth, *, slack):
    """Find the tightest omission limit per routed support."""
    limits = {}
    for view in views:
        extra = (fourth & view.scope).bit_count() - view.minimum + 1
        if extra > slack:
            continue
        budget = (view.real.bit_count() & 1) + 2 * extra
        support = view.real
        for index in bit_positions(view.swaps & fourth):
            support ^= ENDPOINTS[index]
        if support not in limits or budget < limits[support][0]:
            limits[support] = budget, view
    return limits


def fits(limits):
    return matchable(WIDTH, tuple(limits), tuple(limit for limit, _ in limits.values()))


def minimal_core(limits):
    """Delete any one view whose omission bound is redundant in the contradiction."""
    core = dict(sorted(limits.items(), key=lambda row: (row[1][0], row[0])))
    for real in reversed(tuple(core)):
        saved = core.pop(real)
        if fits(core):
            core[real] = saved
    return tuple(view for _, view in core.values())


def proof_family(views, seed):
    """Fix only the fourth comparisons that can alter a count or pattern parity."""
    sensitive = sentinels_move = sentinels_stay = 0
    for view in views:
        sensitive |= view.scope
        sentinels_move |= view.swaps
        sentinels_stay |= view.crossing & ~view.swaps
    sensitive |= sentinels_move & sentinels_stay
    return sensitive, seed & sensitive


def family_counts(active, scope, required):
    """Count legal matchings by size with this fixed projection."""
    used = sum(ENDPOINTS[index] for index in bit_positions(required))
    graph = adjacency(edge for edge in active if not BITS[edge] & scope)

    @cache
    def count(free):
        if not free:
            return (1,)
        first = free & -free
        rest = free ^ first
        counts = list(count(rest))
        counts.extend([0] * (1 + free.bit_count() // 2 - len(counts)))
        for mate in bit_positions(graph[first.bit_length() - 1] & rest):
            for size, amount in enumerate(count(rest ^ (1 << mate)), start=1):
                counts[size] += amount
        return tuple(counts)

    counts = (0,) * required.bit_count() + count(ALL_WIRES ^ used)
    return counts + (0,) * (1 + WIDTH // 2 - len(counts))


def transport_scope(prefix, placements):
    """Find sensitive third edges and the common swaps on the other edges."""
    compares = swaps = stays = 0
    for placement in placements:
        _, tracks, functions = restriction_state(prefix, placement)
        columns = tuple(functions.get(track) for track in tracks)
        signs = tuple(placement[track] for track in tracks)
        for (a, b), bit in BITS.items():
            left, right = columns[a], columns[b]
            if left is None or right is None:
                if signs[a] > signs[b]:
                    swaps |= bit
                if signs[a] < signs[b]:
                    stays |= bit
            elif left != right:
                if not left & ~right:
                    stays |= bit
                elif not right & ~left:
                    swaps |= bit
                else:
                    compares |= bit
    sensitive = compares | (swaps & stays)
    return sensitive, swaps & ~sensitive


def signed_rows(prefix, signs):
    """Build one restricted image directly, independently of the routing tables."""
    high = sum(1 << v for v, sign in enumerate(signs) if sign > 0)
    reals = sum(1 << v for v, sign in enumerate(signs) if sign == 0)
    image = {high}
    word = reals
    while word:
        image.add(word | high)
        word = (word - 1) & reals
    for layer in prefix:
        image = fastcore.apply_layer(WIDTH, image, layer)
    return image


def transported_family_counts(prefix, third, views, placements, family):
    """Count a uniform family of legal fourths at every compatible third."""
    signed = tuple(placements[view] for view in views)
    third_scope, _ = transport_scope(prefix, signed)
    third_pattern = sum(BITS[edge] for edge in third) & third_scope
    original = fastcore.outputs(WIDTH, prefix)
    active = fastcore.nonredundant(WIDTH, original)
    thirds = family_counts(active, third_scope, third_pattern)
    signed_union = set().union(*(signed_rows((*prefix, third), signs) for signs in signed))
    # Both bit orders persist when the common transport reverses an edge.
    common = unordered_pairs(WIDTH, signed_union)
    available = sum(BITS[edge] for edge in common)
    if family[1] & ~available:
        raise ValueError('The transported fourth family forces an unavailable comparison')
    return thirds, family_counts(common, *family)


def transported_thirds(prefix, third, signs, size):
    """Yield third matchings with the same signed effects up to a common relabelling."""
    scope, swaps = transport_scope(prefix, signs)
    seed = sum(BITS[edge] for edge in third)
    required = seed & scope
    original = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, original))
    graph = adjacency(edge for edge in active if not BITS[edge] & scope)
    edges = tuple(BITS)
    used = sum(ENDPOINTS[index] for index in bit_positions(required))
    free = ALL_WIRES ^ used
    undo = list(range(WIDTH))
    for index in bit_positions(seed & swaps):
        a, b = edges[index]
        undo[a], undo[b] = b, a
    for idle in combinations(bit_positions(free), WIDTH - 2 * size):
        occupied = free ^ sum(1 << v for v in idle)
        for optional in perfect_masks(occupied, graph, BITS):
            choice = required | optional
            target = tuple(edges[index] for index in bit_positions(choice))
            route = list(range(WIDTH))
            for index in bit_positions(optional & swaps):
                a, b = edges[index]
                route[a], route[b] = b, a
            yield target, tuple(route[v] for v in undo)


def transported_seed_fourths(prefix, third, fourth, core, placements):
    """Check that a selected dense fourth stays legal on other compatible thirds."""
    signs = tuple(placements[view] for view in core)
    original = fastcore.outputs(WIDTH, prefix)
    source_rows = tuple(signed_rows((*prefix, third), placement) for placement in signs)
    source_gates = tuple(len(restriction_state((*prefix, third, fourth), placement)[0])
                         for placement in signs)
    stats = {}
    for size in (8, 9):
        tested = legal = 0
        candidates = []
        for target, permutation in transported_thirds(prefix, third, signs, size):
            if target != third:
                candidates.append((target, permutation))
            moved = tuple(sorted(tuple(sorted((permutation[a], permutation[b]))) for a, b in fourth))
            images = fastcore.apply_layer(WIDTH, original, target)
            if tested < 8:
                output_order = list(permutation)
                for a, b in fourth:
                    if permutation[a] > permutation[b]:
                        output_order[a], output_order[b] = permutation[b], permutation[a]
                for source, placement, gates in zip(source_rows, signs, source_gates, strict=True):
                    actual = signed_rows((*prefix, target), placement)
                    if set(mapped_image(source, permutation, False)) != actual:
                        raise ValueError('The transported signed image changed')
                    expected = fastcore.apply_layer(WIDTH, source, fourth)
                    if set(mapped_image(expected, output_order, False)) != fastcore.apply_layer(
                            WIDTH, actual, moved):
                        raise ValueError('The signed fourth image changed under transport')
                    if len(restriction_state((*prefix, target, moved), placement)[0]) != gates:
                        raise ValueError('The transported preparation count changed')
            tested += 1
            legal += set(moved) <= set(fastcore.nonredundant(WIDTH, images))
        sample = Random(180404700 + size).sample(candidates, min(8, len(candidates)))
        stats[size] = tested, legal, sample
    return stats


def exclusions(views, fourths):
    counts = Counter()
    families = {}
    for fourth in fourths:
        seed = sum(BITS[edge] for edge in fourth)
        limits = fourth_limits(views, seed, slack=1)
        if fits(limits):
            continue
        if any(limit < 0 for limit, _ in limits.values()):
            counts['single count'] += 1
        elif fits(fourth_limits(views, seed, slack=0)):
            counts['peak and relaxed limits'] += 1
        else:
            counts['peak limits'] += 1
        core = minimal_core(limits)
        families.setdefault(proof_family(core, seed), (fourth, core))
    return counts, families


def count_after_earlier_scopes(prefix, third, family, states, counter, screen):
    from preparation_comparisons import fourth_comparison_scopes, minimal_scopes
    from r0381_sparse_thirds import cut_three_symmetry_orders
    from signed_branch_replay import cut_three
    from signed_fourth_cover import fourth_scopes, screen_fourths

    scope, required = family
    image, ordinary, fibers, _ = cut_three(prefix, third, counter, rich_slices=True)
    legal, prior = fourth_scopes(prefix, third, image, ordinary, fibers, fixed_third=True)
    counts, equality = fourth_comparison_scopes(third, legal, states)
    orders = cut_three_symmetry_orders(image)
    base = minimal_scopes((*prior, *counts.items(), *equality.items()), orders)
    eligible = tuple(edge for edge in legal if BITS[edge] & (required | ~scope))
    available = sum(BITS[edge] for edge in eligible)
    if required & ~available:
        return 0, 0
    bounds = tuple((mask & available, need) for mask, need in base)
    bounds += tuple((1 << bit, 1) for bit in bit_positions(required))
    if any(mask.bit_count() < need for mask, need in bounds):
        return 0, 0
    # The fixed projection need not be invariant under cut-three symmetry.
    totals = []
    for extra in ((), ((available, WIDTH // 2 - 1),)):
        count, _ = screen_fourths(screen, '1\n0 1 0\n0\n', (), eligible, (*bounds, *extra),
                                  count_only=True)
        totals.append(count)
    return tuple(totals)


def transport_controls(prefix, third, family, stats):
    from signed_branch_replay import compile_fiber_counter

    states = placement_bank(prefix)
    edges = tuple(BITS)
    with TemporaryDirectory(prefix='d18-omission-family-') as temporary:
        directory = Path(temporary)
        counter = compile_fiber_counter(directory)
        screen = directory / 'signed_mate_screen'
        subprocess.run(['c++', '-std=c++17', '-O3', str(HERE / 'signed_mate_screen.cpp'),
                        '-o', str(screen)], check=True)
        earlier, dense = count_after_earlier_scopes(prefix, third, family, states, counter, screen)
        print(f'At the source third, the family excludes {earlier:,} labelled fourths that pass '
              f'the earlier count scopes, including {dense:,} of sizes eight and nine.')
        for size, (_, _, sample) in stats.items():
            if not sample:
                continue
            counts = []
            for target, order in sample:
                relabel = tuple(BITS[tuple(sorted((order[a], order[b])))] for a, b in edges)
                moved = tuple(sum(relabel[i] for i in bit_positions(mask)) for mask in family)
                _, count = count_after_earlier_scopes(prefix, target, moved, states, counter, screen)
                counts.append(count)
            print(f'Size {size}. The proof excludes {sum(counts):,} size-eight or size-nine fourths '
                  f'after earlier count scopes on {sum(bool(c) for c in counts)} of '
                  f'{len(sample)} sampled thirds.')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, default=DEFAULT_ARCHIVE)
    parser.add_argument('--check-transport', action='store_true')
    args = parser.parse_args()
    manifest = json.loads(args.archive.read_text())
    start = next(row['layers'] for row in map(json.loads, COVER.read_text().splitlines())
                 if row['case_id'] == manifest['case'])
    prefix = tuple(tuple(map(tuple, layer)) for layer in start)
    third = tuple(map(tuple, manifest['third']))
    views = cut_three_views(cut_two_banks(prefix), third)
    fourths = sorted(check_archive_coverage(manifest, args.archive.parent))
    counts, families = exclusions(views, fourths)
    print(f'{len(views):,} views tested on {len(fourths):,} archived fourths. Exclusions {dict(counts)}.')
    if families:
        image = fastcore.outputs(WIDTH, (*prefix, third))
        active = set(fastcore.nonredundant(WIDTH, image))
        sizes = {family: sum(family_counts(active, *family)) for family in families}
        largest = max(sizes, key=sizes.get)
        fourth, core = families[largest]
        thirds, fourth_counts = transported_family_counts(prefix, third, core, views, largest)
        print(f'{len(families):,} checked families. The largest covers {sizes[largest]:,} '
              f'legal fourths before earlier scopes, fixing {largest[1].bit_count()} '
              f'comparisons in a scope of {largest[0].bit_count()}. Its seed is {fourth}.')
        print(f'That proof applies at {thirds[8]:,} labelled size-eight thirds and {thirds[9]:,} '
              f'labelled size-nine thirds. At each, it excludes at least {sum(fourth_counts):,} '
              f'nonredundant fourths before the earlier scopes, including {fourth_counts[8]:,} '
              f'of size eight and {fourth_counts[9]:,} of size nine.')
        mixed = [family for family, (fourth, core) in families.items()
                 if fits(fourth_limits(core, sum(BITS[edge] for edge in fourth), slack=0))]
        if args.check_transport and mixed:
            chosen = max(mixed, key=sizes.get)
            fourth, core = families[chosen]
            expected, _ = transported_family_counts(prefix, third, core, views, chosen)
            stats = transported_seed_fourths(prefix, third, fourth, core, views)
            if any(total != expected[size] for size, (total, _, _) in stats.items()):
                raise ValueError('The dense third enumeration changed the family count')
            print(f'The largest family using relaxed limits fixes {chosen[1].bit_count()} comparisons. '
                  f'Its size-{len(fourth)} seed {fourth} stays legal after common transport as follows.')
            for size, (total, legal, _) in stats.items():
                print(f'Size {size}. {legal:,} of {total:,} compatible thirds have this legal fourth.')
            transport_controls(prefix, third, chosen, stats)


if __name__ == '__main__':
    main()
