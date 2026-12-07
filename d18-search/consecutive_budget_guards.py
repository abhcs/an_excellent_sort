"""Transport a two-layer comparison obstruction through families of fourths."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import cache
from itertools import combinations
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from consecutive_matching_budgets import budgets, pair_budget_check
from diamond_block_replay import compile_token
from half_blind_equality_fifths import EqualityCatalogue, checked_view
from nine_wire_prefix_cover import WIDTH, budget_prefixes, normalized_placements
from prefix_compression import restriction_state
from preparation_comparisons import effective_edges
from r0381_obligation_cover import fastcore
from r0381_third_cover import single_sentinel_scopes
from signed_fourth_cover import BITS, edges_in, screen_fourths
from sparse_third_projections import read_records
from wide_fourth_catalogue import save_results


EMPTY_CATALOGUE = '1\n0 1 0\n0\n'
UNCHANGED = (), ()


def tight_placements(prefix):
    """Keep one input placement for each ternary column vector at cut four."""
    witnesses = {}
    for signs in normalized_placements(prefix[0], WIDTH):
        gates, tracks, _ = restriction_state(prefix, signs)
        if len(gates) == 3:
            witnesses.setdefault(tuple(signs[v] for v in tracks), signs)
    return witnesses


def rejects_both(placements):
    return pair_budget_check(budgets(dict.fromkeys(placements, 3)))['outcome'] == 'both matchings'


def minimal_views(placements):
    remaining = sorted(placements)
    if not remaining or not rejects_both(remaining):
        raise ValueError('The seed has no two-matching obstruction on the tight views')
    for types in tuple(remaining):
        smaller = [row for row in remaining if row != types]
        if smaller and rejects_both(smaller):
            remaining = smaller
    return tuple(remaining)


def edge_effect(columns, scopes, edge):
    """Record a multiset change and the views that charge this comparison."""
    a, b = edge
    left, right = columns[a], columns[b]
    pairs = tuple(zip(left, right, strict=True))
    low = tuple(min(pair) for pair in pairs)
    high = tuple(max(pair) for pair in pairs)
    change = Counter((low, high))
    change.subtract((left, right))
    charged = tuple(i for i, scope in enumerate(scopes) if edge in scope)
    return tuple(sorted((row, count) for row, count in change.items() if count)), charged


def cut_three_views(prefix, placements):
    columns, scopes, counts = [], [], []
    for signs in placements:
        gates, tracks, values = restriction_state(prefix, signs)
        columns.append(tuple(signs[track] for track in tracks))
        scopes.append(set(effective_edges(tuple(values.get(track) for track in tracks))))
        counts.append(len(gates))
    return tuple(zip(*columns, strict=True)), scopes, counts


def edge_families(groups, required):
    """Choose the required nonzero effects and leave zero-effect edges free."""
    classes = sorted(required, key=lambda effect: len(groups[effect]))

    def choose(index, used, selected):
        if index == len(classes):
            yield selected, used
            return
        effect = classes[index]
        for block in combinations(groups[effect], required[effect]):
            wires = {v for edge in block for v in edge}
            if len(wires) != 2 * len(block):
                continue
            mask = sum(1 << v for v in wires)
            if not mask & used:
                yield from choose(index + 1, used | mask, (*selected, *block))

    return choose(0, 0, ())


def size_count(available):
    neighbours = [0] * WIDTH
    for a, b in available:
        neighbours[a] |= 1 << b
        neighbours[b] |= 1 << a

    @cache
    def count(free):
        if not free:
            return (1,)
        a = (free & -free).bit_length() - 1
        rest = free ^ (1 << a)
        totals = list(count(rest))
        totals.extend([0] * (free.bit_count() // 2 + 1 - len(totals)))
        for b in edges_in(neighbours[a] & rest):
            for size, value in enumerate(count(rest ^ (1 << b))):
                totals[size + 1] += value
        return tuple(totals)

    return count


def earlier_scopes(prefix, active):
    usable = sum(BITS[edge] for edge in active)
    scopes = {(scope & usable, 1) for scope in single_sentinel_scopes(prefix)}
    for signs in normalized_placements(prefix[0], WIDTH):
        gates, tracks, values = restriction_state(prefix, signs)
        needed = 3 - len(gates)
        if needed > 0:
            edges = effective_edges(tuple(values.get(track) for track in tracks))
            scopes.add((sum(BITS[edge] for edge in edges if edge in active), needed))
    return scopes


def count_with_scopes(screen, selected, used, silent, scopes, size):
    allowed = {edge for edge in silent if not any(used >> v & 1 for v in edge)}
    legal = sum(BITS[edge] for edge in allowed)
    fixed = sum(BITS[edge] for edge in selected)
    needed = [(scope & legal, quota - (scope & fixed).bit_count()) for scope, quota in scopes]
    needed.append((legal, size - len(selected)))
    required = [(scope, quota) for scope, quota in needed if quota > 0]
    if any(scope.bit_count() < quota for scope, quota in required):
        return 0
    total, _ = screen_fourths(screen, EMPTY_CATALOGUE, (), allowed, required, count_only=True)
    return total + (not required)


def verify_projections(prefix, seed, active):
    fourth = tuple(edge for edge in seed if edge in active)
    parent = fastcore.outputs(WIDTH, prefix)
    if fastcore.apply_layer(WIDTH, parent, fourth) != fastcore.apply_layer(WIDTH, parent, seed):
        raise ValueError('Removing redundant seed comparisons changed the image')
    return fourth


def verify_fifth(start, middle, fifth, bank):
    """Replay one shared fifth against all tight signed restrictions."""
    prefix = (*start, *middle)
    fifth = tuple(map(tuple, fifth))
    active = set(fastcore.nonredundant(WIDTH, fastcore.outputs(WIDTH, prefix)))
    if not set(fifth) <= active or len({v for edge in fifth for v in edge}) != 2 * len(fifth):
        raise ValueError('The proposed fifth is not a matching of effective comparisons')
    extended = (*prefix, fifth)
    checked = 0
    for signs in normalized_placements(start[0], WIDTH):
        gates, _, _ = restriction_state(prefix, signs)
        if len(gates) != 3:
            continue
        gates, tracks, _ = restriction_state(extended, signs)
        image, narrow = checked_view(extended, signs, tracks, blind_layers=0)
        if len(gates) != 7 or not bank.has_tail(image, narrow):
            raise ValueError('The shared fifth fails a tight five-layer test')
        checked += 1
    if not checked:
        raise ValueError('The fifth witness has no tight placements')
    return checked


def guards(start, middle, screen=None):
    third, seed = middle
    prefix = (*start, third)
    active = set(fastcore.nonredundant(WIDTH, fastcore.outputs(WIDTH, prefix)))
    seed = verify_projections(prefix, seed, active)
    witnesses = tight_placements((*prefix, seed))
    core = minimal_views(witnesses)
    placements = tuple(witnesses[types] for types in core)
    columns, scopes, counts = cut_three_views(prefix, placements)
    effects = {edge: edge_effect(columns, scopes, edge) for edge in active}
    required = Counter(effects[edge] for edge in seed if effects[edge] != UNCHANGED)
    post = Counter(columns)
    for edge in seed:
        change, hits = effects[edge]
        post.update(dict(change))
        for i in hits:
            counts[i] += 1
    if any(n < 0 for n in post.values()) or +post != Counter(zip(*core, strict=True)) or counts != [3] * len(core):
        raise ValueError('The edge effects do not reconstruct the checked seed')

    groups = defaultdict(list)
    for edge in sorted(active):
        groups[effects[edge]].append(edge)
    silent = groups[UNCHANGED]
    count = size_count(silent)
    total = [0] * (WIDTH // 2 + 1)
    tails = [0, 0, 0]
    previous = earlier_scopes(prefix, active) if screen is not None else ()
    checked = 0
    for selected, used in edge_families(groups, required):
        for size, number in enumerate(count(((1 << WIDTH) - 1) ^ used), start=len(selected)):
            total[size] += number
        if screen is not None:
            for i, size in enumerate((7, 8, 9)):
                tails[i] += count_with_scopes(screen, selected, used, silent, previous, size)
        checked += 1
    count.cache_clear()
    return dict(placements=placements, choices=checked, by_size=total,
                after_earlier=None if screen is None else (tails[0] - tails[1], tails[1] - tails[2], tails[2]))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--case', action='append', required=True)
    parser.add_argument('--earlier-scopes', action='store_true')
    parser.add_argument('--fifth-witness', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    cases = dict((name, (start, middle)) for name, start, middle, _ in budget_prefixes())
    if not set(args.case) <= cases.keys():
        parser.error('Unknown two-layer start')
    report = []
    fifths = read_records(args.fifth_witness) if args.fifth_witness else {}
    with TemporaryDirectory(prefix='d18-consecutive-guards-') as temporary:
        directory = Path(temporary)
        screen = None
        if args.earlier_scopes:
            screen = directory / 'signed_mate_screen'
            source = Path(__file__).with_name('signed_mate_screen.cpp')
            subprocess.run(['c++', '-O3', '-std=c++17', str(source), '-o', str(screen)], check=True)
        bank = EqualityCatalogue(compile_token(directory)) if fifths else None
        for name in sorted(set(args.case)):
            row = dict(case=name, **guards(*cases[name], screen))
            if name in fifths:
                row['exact_fifth_views'] = verify_fifth(*cases[name], fifths[name], bank)
            report.append(row)
            print({key: value for key, value in row.items() if key != 'placements'}, flush=True)
    if args.output:
        save_results(args.output, report)


if __name__ == '__main__':
    main()
