"""Comparison-count scopes for a prefix followed by six sorting layers."""

from argparse import ArgumentParser
from dataclasses import dataclass
import gzip
from itertools import combinations
import json
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory

from augmentation_cover import third_symmetries
from dense_third_switches import COVER, WIDTH, fastcore
from merger_rank_capacity import normalized_placements
from prefix_compression import restriction_state
from r0381_sparse_thirds import CERTIFICATE, cut_three_symmetry_orders
from replay_fourth_frontier import check_archive_coverage
from signed_branch_replay import compile_fiber_counter, cut_three, replay_catalogues
from signed_fourth_cover import BITS, check_fourth_list, fourth_scopes, projection_input, screen_fourths
from two_layer_cover import type_step


PROJECTED_CONTROL = ((0, 6), (1, 7), (2, 11), (3, 14), (4, 17), (5, 8), (9, 12), (10, 15), (13, 16))


def minimum_comparisons(width):
    """The nine- and ten-wire bases and the eight-comparison eleven-wire base."""
    if width >= 11:
        return 2 * width - 14
    return {9: 3, 10: 4}.get(width, 0)


def minimum_five_layer_comparisons(width):
    """Preparation lower bounds when the sorting suffix has five layers."""
    if width >= 11:
        return 2 * width - 10
    return {9: 7, 10: 9}[width]


@dataclass(frozen=True, slots=True)
class Placement:
    width: int
    comparisons: int
    repeated: bool
    effective: int
    touches: int
    used: int
    columns: tuple
    signs: tuple


def effective_edges(columns):
    reals = tuple(wire for wire, column in enumerate(columns) if column is not None)
    return tuple((a, b) for a, b in combinations(reals, 2)
                 if columns[a] & ~columns[b] and columns[b] & ~columns[a])


def placement_bank(prefix, widths=range(9, WIDTH + 1), *,
                   include_nine_wire_equality=False, include_ten_wire_equality=False):
    """Prepare the cut-two restrictions once for an entire third family."""
    first, second = prefix
    second = tuple(edge for edge in second if edge not in first)
    states = {}
    for width in widths:
        include_equality = width == 10 or (width == 9 and include_nine_wire_equality)
        bound = minimum_comparisons(width) - (not include_equality)
        second_minimum = max(0, len(second) - (WIDTH - width))
        for initial in normalized_placements(first, WIDTH, (width,)):
            first_count = sum(initial[a] == initial[b] == 0 for a, b in first)
            if first_count + second_minimum > bound:
                continue
            at_one = type_step(initial, first)
            second_count = sum(at_one[a] == at_one[b] == 0 for a, b in second)
            if first_count + second_count > bound:
                continue
            gates, tracks, functions = restriction_state(prefix, initial)
            if len(gates) != first_count + second_count:
                raise ValueError('The first two retained comparison counts disagree')
            columns = tuple(functions.get(track) for track in tracks)
            signs = tuple(initial[track] for track in tracks)
            used_tracks = {wire for edge in gates for wire in edge}
            occupied = sum(1 << wire for wire, track in enumerate(tracks) if track in used_tracks)
            repeated = len(used_tracks) < 2 * len(gates)
            if width == 10 and len(gates) == 4 and not repeated and not include_ten_wire_equality:
                continue
            raw = effective_edges(columns)
            effective = sum(BITS[edge] for edge in raw)
            touches = sum(BITS[edge] for edge in raw if any(occupied >> wire & 1 for wire in edge))
            state = Placement(width, len(gates), repeated, effective, touches, occupied, columns, signs)
            states.setdefault(state, initial)
    return states


def after_matching(columns, signs, used, layer):
    """Project a matching and route the earlier occupied-track marks."""
    columns = list(columns)
    signs = list(signs)
    for a, b in layer:
        left, right = columns[a], columns[b]
        if left is None or right is None:
            swap = signs[a] > signs[b]
        elif not left & ~right:
            continue
        elif not right & ~left:
            swap = True
        else:
            columns[a], columns[b] = left & right, left | right
            used |= (1 << a) | (1 << b)
            continue
        if swap:
            columns[a], columns[b] = right, left
            signs[a], signs[b] = signs[b], signs[a]
            if (used >> a ^ used >> b) & 1:
                used ^= (1 << a) | (1 << b)
    return columns, used


def add_scope(requirements, scope, minimum):
    if minimum > 0:
        requirements[scope] = max(minimum, requirements.get(scope, 0))


def terminal_pairs(gates, tracks):
    """Find preparation comparisons that can commute to the cut."""
    position = {track: i for i, track in enumerate(tracks)}
    used = set()
    terminal = []
    for a, b in reversed(gates):
        if a not in used and b not in used:
            terminal.append((1 << position[a]) | (1 << position[b]))
        used.update((a, b))
    return tuple(terminal), used


def signed_suffix_comparison_scopes(width, prefix, legal, suffix_minimum):
    """Return comparison count scopes and the extra terminal comparison scopes."""
    counts = {}
    terminal_scopes = set()
    for reals in range(9, width + 1):
        six, seven = minimum_comparisons(reals), suffix_minimum(reals)
        for signs in normalized_placements(prefix[0], width, (reals,)):
            gates, tracks, functions = restriction_state(prefix, signs)
            count = len(gates)
            if count < seven:
                return ((0, 1),), ()
            terminal, used = terminal_pairs(gates, tracks)
            repeated = len(used) < 2 * count
            need = six + (reals == 10 and repeated) - count
            movable = count - seven + 1
            if need <= 0 and movable > len(terminal):
                continue
            columns = tuple(functions.get(track) for track in tracks)
            charged = [(BITS[a, b], (1 << a) | (1 << b), a, b)
                       for a, b in effective_edges(columns) if (a, b) in legal]
            scope = sum(bit for bit, _, _, _ in charged)
            add_scope(counts, scope, need)
            if need > 0 and reals == 10 and not repeated:
                # Equality requires every added comparison to avoid the old tracks.
                for bit, _, a, b in charged:
                    if tracks[a] in used or tracks[b] in used:
                        add_scope(counts, scope ^ bit, need)
            for pairs in combinations(terminal, movable):
                wires = sum(pairs)
                terminal_scopes.add(sum(bit for bit, pair, _, _ in charged if wires & pair))
    return tuple(counts.items()), tuple((scope, 1) for scope in sorted(terminal_scopes))


def fourth_comparison_scopes(third, legal, states):
    """Return the count scopes and the extra ten-wire disjointness scopes."""
    chosen = sum(BITS[edge] for edge in third)
    available = sum(BITS[edge] for edge in legal)
    counts = {}
    equality = {}
    for state in states:
        comparisons = state.comparisons + (state.effective & chosen).bit_count()
        need = minimum_comparisons(state.width) - comparisons
        repeated = state.repeated or bool(state.touches & chosen)
        extra = state.width == 10 and repeated
        if need + extra <= 0:
            continue
        columns, used = after_matching(state.columns, state.signs, state.used, third)
        edges = tuple(edge for edge in effective_edges(columns) if BITS[edge] & available)
        scope = sum(BITS[edge] for edge in edges)
        add_scope(counts, scope, need)
        if extra:
            add_scope(equality, scope, need + 1)
        elif state.width == 10:
            for edge in edges:
                if any(used >> wire & 1 for wire in edge):
                    add_scope(equality, scope ^ BITS[edge], need)
    return counts, equality


def minimal_scopes(rows, orders=()):
    requirements = {}
    for scope, minimum in rows:
        add_scope(requirements, scope, minimum)
    base = tuple(requirements.items())
    for order in orders:
        moved = {bit: BITS[tuple(sorted((order[a], order[b])))] for (a, b), bit in BITS.items()}
        for scope, minimum in base:
            new = 0
            pending = scope
            while pending:
                bit = pending & -pending
                new |= moved[bit]
                pending ^= bit
            add_scope(requirements, new, minimum)
    result = []
    ordered = sorted(requirements.items(), key=lambda row: (row[0].bit_count() / row[1], -row[1], row[0]))
    for scope, minimum in ordered:
        if not any(other_min >= minimum and not other & ~scope for other, other_min in result):
            result.append((scope, minimum))
    return result


def count_fourths(prefix, third, states, counter, screen):
    image, ordinary, fibers, _ = cut_three(prefix, third, counter, rich_slices=True)
    legal, prior = fourth_scopes(prefix, third, image, ordinary, fibers, fixed_third=True)
    orders = cut_three_symmetry_orders(image)
    counts, equality = fourth_comparison_scopes(third, legal, states)
    ordinary = minimal_scopes(prior, orders)
    counts = minimal_scopes((*ordinary, *counts.items()), orders)
    all_scopes = minimal_scopes((*counts, *equality.items()), orders)
    results = {}
    for scopes in (ordinary, counts, all_scopes):
        key = tuple(scopes)
        if key not in results:
            # The native count mode accepts an empty projection table.
            results[key], _ = screen_fourths(screen, '1\n0 1 0\n0\n', (), legal, scopes,
                                             count_only=True, symmetries=orders)
    return tuple(results[tuple(scopes)] for scopes in (ordinary, counts, all_scopes)), all_scopes


def fails_scope(mask, scopes):
    return any((mask & scope).bit_count() < minimum for scope, minimum in scopes)


def projected_control(prefix, states, counter, screen, directory, replay_cache):
    """Check a preset sample from the region newly rejected by the early scopes."""
    from diamond_block_replay import compile_token

    token = compile_token(directory, replay_cache=replay_cache)
    stock = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    templates, atlas = replay_catalogues(token, stock['templates'], 2, 1)
    header = projection_input(templates, atlas, require_complete=True)
    third = PROJECTED_CONTROL
    image, ordinary, fibers, views = cut_three(prefix, third, counter, rich_slices=True)
    legal, prior = fourth_scopes(prefix, third, image, ordinary, fibers, fixed_third=True)
    orders = cut_three_symmetry_orders(image)
    prior = minimal_scopes(prior, orders)
    counts, equality = fourth_comparison_scopes(third, legal, states)
    additional = minimal_scopes((*counts.items(), *equality.items()), orders)
    nine, _ = fourth_comparison_scopes(third, legal, (state for state in states if state.width == 9))
    nine = minimal_scopes(nine.items(), orders)
    rng = Random(181470)
    for size in (8, 9):
        chosen = {}
        for _ in range(1_000_000):
            order = rng.sample(range(WIDTH), 2 * size)
            fourth = tuple(sorted(tuple(sorted(pair)) for pair in zip(order[::2], order[1::2], strict=True)))
            if all(edge in legal for edge in fourth):
                mask = sum(BITS[edge] for edge in fourth)
                if not fails_scope(mask, prior) and fails_scope(mask, additional):
                    chosen[fourth] = mask
                    if len(chosen) == 1024:
                        break
        if len(chosen) != 1024:
            raise ValueError('The projected control sample is incomplete')
        fourths = sorted(chosen)
        flags = check_fourth_list(screen, header, views, fourths, omissions=False)
        surviving = [chosen[fourth] for fourth, keep in zip(fourths, flags, strict=True) if keep]
        wider = sum(not fails_scope(mask, nine) for mask in surviving)
        print(f'Size {size}. {len(surviving):,} of {len(fourths):,} newly rejected fourths '
              f'pass the previous projected join. {wider:,} require a width above nine.', flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--case', default='n18-r0000')
    parser.add_argument('--sample', type=int, default=24)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--archive', type=Path)
    mode.add_argument('--projected-control', action='store_true')
    parser.add_argument('--narrow-replay-cache', type=Path)
    args = parser.parse_args()
    cases = {row['case_id']: tuple(tuple(map(tuple, layer)) for layer in row['layers'])
             for row in map(json.loads, COVER.read_bytes().splitlines())}
    if args.archive:
        manifest = json.loads(args.archive.read_bytes())
        name = manifest['case']
        thirds = [tuple(map(tuple, manifest['third']))]
        archived = check_archive_coverage(manifest, args.archive.parent)
    elif args.projected_control:
        name = 'n18-r0000'
        archived = ()
    else:
        name = args.case
        if name not in cases or args.sample < 1:
            parser.error('Expected a known two-layer start and a positive sample size')
        image = fastcore.outputs(WIDTH, cases[name])
        active = set(fastcore.nonredundant(WIDTH, image))
        group = third_symmetries(image)
        all_thirds = fastcore.canonical_layers(WIDTH, active, 9, group, requirements=((active, 9),))
        if args.sample > len(all_thirds):
            parser.error('Sample size exceeds the perfect-third cover of this start')
        thirds = Random(184717).sample(all_thirds, args.sample)
        archived = ()
    prefix = cases[name]
    states = placement_bank(prefix)
    print(f'{name} has {len(states):,} distinct relevant cut-two restrictions.', flush=True)
    with TemporaryDirectory(prefix='d18-preparation-comparisons-') as temporary:
        directory = Path(temporary)
        counter = compile_fiber_counter(directory)
        screen = directory / 'signed_mate_screen'
        source = Path(__file__).with_name('signed_mate_screen.cpp')
        subprocess.run(['c++', '-O3', '-std=c++17', str(source), '-o', str(screen)], check=True)
        if args.projected_control:
            projected_control(prefix, states, counter, screen, directory, args.narrow_replay_cache)
            return
        totals = []
        for i, third in enumerate(thirds, 1):
            row, scopes = count_fourths(prefix, third, states, counter, screen)
            totals.append(row)
            print(f'{i}. {row[0]:,} to {row[1]:,} by count, then {row[2]:,} with disjointness.', flush=True)
        if archived:
            masks = (sum(BITS[edge] for edge in fourth) for fourth in archived)
            rejected = sum(fails_scope(mask, scopes) for mask in masks)
            print(f'{rejected:,} of {len(archived):,} archived fourths fail the combined scopes.')
    print(f'Combined counts {tuple(sum(column) for column in zip(*totals, strict=True))}.')


if __name__ == '__main__':
    main()
