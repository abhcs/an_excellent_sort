"""Turn three-support obstructions into requirements on unfinished fourths."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from dataclasses import dataclass
from functools import cache, partial
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from consecutive_budget_guards import EMPTY_CATALOGUE, cut_three_views
from consecutive_budget_guards import earlier_scopes as signed_count_scopes
from consecutive_incidence import TIGHT, catalogue
from diamond_classes import mapped_image
from half_blind_sixth_scopes import scoped_matching
from nine_wire_prefix_cover import WIDTH, budget_prefixes, normalized_placements
from prefix_compression import restriction_state
from preparation_comparisons import fourth_comparison_scopes, minimal_scopes, placement_bank
from preparation_omissions import signed_rows, transported_thirds
from r0381_sparse_thirds import cut_three_symmetry_orders, fastcore
from signed_branch_replay import compile_fiber_counter, cut_three
from signed_fourth_cover import BITS, edges_in, fourth_scopes, screen_fourths
from sparse_third_projections import read_records
from wide_fourth_catalogue import save_results


SOURCE = Path(__file__).with_name('results') / 'consecutive-incidence-census.json.gz'
INTERSECTIONS = (3, 5, 6, 7)
ENDPOINTS = tuple((1 << a) | (1 << b) for a, b in BITS)


@dataclass(frozen=True)
class EffectGroup:
    changes: tuple
    edges: int
    capacity: int


def vertex_capacity(edges):
    vertices = 0
    for index in edges_in(edges):
        vertices |= ENDPOINTS[index]
    return min(edges.bit_count(), vertices.bit_count() // 2)


def overlap_column(types):
    membership = sum(1 << i for i, sign in enumerate(types) if not sign)
    return tuple(int((membership & views) == views) for views in INTERSECTIONS)


def fourth_effects(prefix, placements, active):
    columns, scopes, count = cut_three_views(prefix, placements)
    intersections = tuple(map(overlap_column, columns))
    base = (*count, *map(sum, zip(*intersections, strict=True)))
    groups = defaultdict(int)
    for a, b in active:
        pairs = tuple(zip(columns[a], columns[b], strict=True))
        low = overlap_column(tuple(map(min, pairs)))
        high = overlap_column(tuple(map(max, pairs)))
        delta = (x + y - u - v for x, y, u, v in zip(low, high, intersections[a], intersections[b], strict=True))
        effect = (*(int((a, b) in scope) for scope in scopes), *delta)
        if any(effect):
            groups[effect] |= BITS[a, b]
    ordered = sorted(groups.items(), key=lambda row: (not any(row[0][:3]), row[1].bit_count(), row[0]))
    return base, tuple(EffectGroup(effect, mask, vertex_capacity(mask)) for effect, mask in ordered)


def is_obstructed(state, widths, floors, blocked):
    if any(actual < required for actual, required in zip(state[:3], floors, strict=True)):
        return True
    if state[:3] != floors:
        return False
    ab, ac, bc, abc = state[3:]
    key = abc, tuple(sorted(zip(widths, (bc - abc, ac - abc, ab - abc), strict=True)))
    return key in blocked


def bounds_checker(base, widths, groups, blocked):
    """Verify bounded count profiles without enumerating physical fourths."""
    floors = tuple(TIGHT[r][0] for r in widths)
    legal = sum(group.edges for group in groups)

    @cache
    def attainable(profile):
        # The scopes partition the edges. Trim surplus edges from each class
        # to turn an at-least-quota witness into a witness for this profile.
        return scoped_matching(legal, ((mask, n) for mask, n in profile if n)) is not None

    def blocked_bounds(ranges):
        local = tuple((group, low, high) for group, (low, high) in zip(groups, ranges, strict=True) if high)
        tail = [(0, 0, 0)] * (len(local) + 1)
        for i in reversed(range(len(local))):
            group, _, high = local[i]
            tail[i] = tuple(future + high * gain for future, gain in zip(tail[i + 1], group.changes[:3], strict=True))
        profile = [None] * len(local)

        def visit(i, state, capacity):
            if any(g + future < floor for g, future, floor in zip(state[:3], tail[i], floors, strict=True)):
                return True
            if i == len(local):
                return is_obstructed(state, widths, floors, blocked) or not attainable(tuple(profile))
            group, low, high = local[i]
            for use in range(low, min(high, capacity) + 1):
                profile[i] = group.edges, use
                child = tuple(x + use * d for x, d in zip(state, group.changes, strict=True))
                if not visit(i + 1, child, capacity - use):
                    return False
            return True

        return visit(0, base, WIDTH // 2)

    return blocked_bounds


def widen_bounds(groups, initial, proves):
    if not proves(initial):
        raise ValueError('The seed profile is not obstructed')
    bounds = list(initial)
    for i, (low, high) in enumerate(initial):
        if low:
            bounds[i] = (0, high)
            if not proves(bounds):
                bounds[i] = (low, high)
    order = sorted(range(len(groups)), key=lambda i: (-groups[i].capacity, groups[i].changes))
    for i in order:
        low, high = bounds[i]
        while high < groups[i].capacity:
            bounds[i] = (low, high + 1)
            if not proves(bounds):
                bounds[i] = (low, high)
                break
            high += 1
    return tuple(bounds)


def escape_quotas(groups, bounds, selected, remaining):
    """At least one returned quota must hold once the lower bounds are met."""
    options = []
    for group, (low, high) in zip(groups, bounds, strict=True):
        taken = (selected & group.edges).bit_count()
        if not low <= taken <= high:
            return None
        candidates = group.edges & remaining
        need = high + 1 - taken
        if vertex_capacity(candidates) >= need:
            options.append((candidates, need))
    return tuple(options)


def escape_scope(quotas):
    """Use the disjunction as one ordinary matching requirement."""
    if quotas is None:
        return None
    if not quotas:
        return 0, 1
    return sum(scope for scope, _ in quotas), min(need for _, need in quotas)


def find_placements(prefix, seed, witness):
    support_set = set(witness)
    candidates = set(normalized_placements(prefix[0], WIDTH))
    if any(support.bit_count() == 10 for support in support_set):
        candidates |= {(*signs[:i], 0, *signs[i + 1:]) for signs in candidates for i, sign in enumerate(signs) if sign}
    placements = {}
    for signs in sorted(candidates):
        gates, tracks, values = restriction_state((*prefix, seed), signs)
        support = sum(1 << i for i, track in enumerate(tracks) if not signs[track])
        if support in support_set and len(gates) == TIGHT[len(values)][0]:
            placements.setdefault(support, signs)
    if placements.keys() != support_set:
        raise ValueError('The archived triple is not a tight placement on the seed')
    return tuple(placements.values()), tuple(mask.bit_count() for mask in placements)


def guard(prefix, hit, active, blocked):
    seed = tuple(map(tuple, hit['fourth']))
    if not set(seed) <= active:
        # Ordered wide comparisons have zero effect on every signed support.
        source = fastcore.outputs(WIDTH, prefix)
        reduced = tuple(edge for edge in seed if edge in active)
        if fastcore.apply_layer(WIDTH, source, seed) != fastcore.apply_layer(WIDTH, source, reduced):
            raise ValueError('Removing ordered comparisons changed the seed image')
        seed = reduced
    placements, widths = find_placements(prefix, seed, hit['supports'])
    base, groups = fourth_effects(prefix, placements, active)
    selected = sum(BITS[edge] for edge in seed)
    profile = tuple((selected & group.edges).bit_count() for group in groups)
    initial = tuple((count, count) for count in profile)
    checker = bounds_checker(base, widths, groups, blocked)
    bounds = widen_bounds(groups, initial, checker)
    partial = 0
    for group, (low, _) in zip(groups, bounds, strict=True):
        for index in tuple(edges_in(group.edges & selected))[:low]:
            partial |= 1 << index
    edges = tuple(BITS)
    used = {wire for index in edges_in(partial) for wire in edges[index]}
    remaining = sum(BITS[edge] for edge in active if used.isdisjoint(edge))
    quotas = escape_quotas(groups, bounds, partial, remaining)
    if quotas is None:
        raise ValueError('The partial matching does not meet the guard lower bounds')
    return placements, groups, initial, bounds, partial, quotas


def exact_counts(screen, legal, earlier, bounds, *, observed=None):
    """Count labelled fourths of each dense size that satisfy the bounds."""
    banned = 0
    for scope, _, high in bounds:
        if not high:
            banned |= scope
    available = sum(BITS[edge] for edge in legal) & ~banned
    eligible = tuple(edge for edge in legal if BITS[edge] & available)
    result = []
    for size in (7, 8, 9):
        scopes = [(mask & available, quota) for mask, quota in earlier]
        for mask, low, high in bounds:
            mask &= available
            if low:
                scopes.append((mask, low))
            if high < size:
                scopes.append((available ^ mask, size - high))
        if any(scope.bit_count() < quota for scope, quota in scopes):
            result.append(0)
            continue
        scopes = minimal_scopes(scopes)

        def query(minimum, *, count_only=True):
            return screen_fourths(screen, EMPTY_CATALOGUE, (), eligible, (*scopes, (available, minimum)),
                                  count_only=count_only)

        if observed is None:
            # Hold the complement quotas fixed when subtracting the larger sizes.
            result.append(query(size)[0] - (query(size + 1)[0] if size < 9 else 0))
        else:
            _, matchings = query(size, count_only=False)
            exact = tuple(fourth for fourth in matchings if len(fourth) == size)
            for fourth in exact:
                observed(fourth)
            result.append(len(exact))
    return tuple(result)


def earlier_scopes(prefix, counter, states):
    start, third = prefix[:2], prefix[2]
    image, ordinary, fibers, _ = cut_three(start, third, counter, rich_slices=True)
    legal, scopes = fourth_scopes(start, third, image, ordinary, fibers, fixed_third=True)
    counts, equality = fourth_comparison_scopes(third, legal, states)
    return legal, minimal_scopes((*scopes, *counts.items(), *equality.items()), cut_three_symmetry_orders(image))


def compile_screen(directory):
    screen = directory / 'signed_mate_screen'
    if not screen.exists():
        source = Path(__file__).with_name('signed_mate_screen.cpp')
        subprocess.run(['c++', '-O3', '-std=c++17', str(source), '-o', str(screen)], check=True)
    return screen


def partial_census(screen, legal, earlier, scopes, groups, bounds):
    """Check how soon each excluded fourth can be rejected in edge order."""
    pruned = Counter()
    nodes = set()

    def observe(fourth):
        selected = 0
        used = set()
        for depth, edge in enumerate(sorted(fourth), start=1):
            selected |= BITS[edge]
            used.update(edge)
            remaining = 0
            if depth < len(fourth):
                remaining = sum(BITS[e] for e in legal if e > edge and used.isdisjoint(e))
            if escape_quotas(groups, bounds, selected, remaining) == ():
                pruned[depth, len(fourth)] += 1
                if depth < len(fourth):
                    nodes.add(selected)
                return
        raise ValueError('A guarded fourth was not refuted when complete')

    totals = exact_counts(screen, legal, earlier, scopes, observed=observe)
    return totals, dict(by_depth=[[depth, size, count] for (depth, size), count in sorted(pruned.items())],
                        partial_nodes=len(nodes))


def inspect(prefix, hits, blocked, *, screen=None, full_scopes=None, partials=False):
    active = set(fastcore.nonredundant(WIDTH, fastcore.outputs(WIDTH, prefix)))
    if full_scopes is not None:
        legal, earlier = full_scopes(prefix)
        print(f'{len(earlier)} earlier scopes on {len(legal)} legal edges.', flush=True)
    rows = []
    for index, hit in hits:
        placements, groups, initial, bounds, partial, quotas = guard(prefix, hit, active, blocked)
        scopes = tuple((g.edges, low, high) for g, (low, high) in zip(groups, bounds, strict=True))
        row = dict(index=index, fourth=hit['fourth'], placements=placements, bounds=scopes,
                   partial=partial, escape_quotas=quotas, escape=escape_scope(quotas))
        if full_scopes is not None:
            fixed = tuple((g.edges, low, high) for g, (low, high) in zip(groups, initial, strict=True))
            row['fixed_after_earlier'] = exact_counts(screen, legal, earlier, fixed)
            if partials:
                counts, census = partial_census(screen, legal, earlier, scopes, groups, bounds)
                row['guard_after_earlier'] = counts
                row['pruning'] = census
            else:
                row['guard_after_earlier'] = exact_counts(screen, legal, earlier, scopes)
            mask, quota = row['escape']
            fixed_edges = tuple((1 << i, 1, WIDTH // 2) for i in edges_in(partial))
            row['escape_after_earlier'] = exact_counts(screen, legal, earlier, (*fixed_edges, (mask, 0, quota - 1)))
        rows.append(row)
        print({key: value for key, value in row.items() if key not in ('placements', 'bounds', 'escape_quotas')}, flush=True)
    return rows


def moved_edges(mask, order):
    pairs = tuple(BITS)
    return sum(BITS[tuple(sorted(order[v] for v in pairs[i]))] for i in edges_in(mask))


def transport(prefix, guard_row, screen, *, full_scopes=None):
    """Verify and count the same guard on compatible thirds of the given size."""
    start, third = prefix[:2], prefix[2]
    placements = guard_row['placements']
    rows = tuple(signed_rows(prefix, signs) for signs in placements)
    original = fastcore.outputs(WIDTH, start)
    active = fastcore.nonredundant(WIDTH, fastcore.outputs(WIDTH, prefix))
    base, groups = fourth_effects(prefix, placements, active)
    transferred = []
    for target, order in transported_thirds(start, third, placements, len(third)):
        if target == third:
            continue
        moved = (*start, target)
        for source, signs in zip(rows, placements, strict=True):
            if set(mapped_image(source, order, False)) != signed_rows(moved, signs):
                raise ValueError('The transported signed rows changed')
        legal = fastcore.nonredundant(WIDTH, fastcore.apply_layer(WIDTH, original, target))
        target_base, target_groups = fourth_effects(moved, placements, legal)
        if (target_base != base or {g.changes: g.edges for g in target_groups} !=
                {g.changes: moved_edges(g.edges, order) for g in groups}):
            raise ValueError('The transported edge effects changed')
        bounds = tuple((moved_edges(scope, order), low, high) for scope, low, high in guard_row['bounds'])
        after = exact_counts(screen, legal, signed_count_scopes(moved, set(legal)), bounds)
        row = dict(third=target, relabelling=order, after_signed_counts=after)
        if full_scopes is not None:
            structural, earlier = full_scopes(moved)
            row['after_earlier'] = exact_counts(screen, structural, earlier, bounds)
        transferred.append(row)
        print(target, 'after earlier screens', row.get('after_earlier', after), flush=True)
    return transferred


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--case')
    parser.add_argument('--hit', type=int, action='append')
    parser.add_argument('--count', action='store_true')
    parser.add_argument('--partials', action='store_true')
    parser.add_argument('--transport', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    audit = read_records(SOURCE)
    cases = {name: (start, third) for name, start, (third, _), _ in budget_prefixes()}
    if args.case:
        if not audit['saved_pairs'].get(args.case, {}).get('hits'):
            parser.error('No saved incidence witness for that case')
        case = args.case
        start, third = cases[case]
        data = audit['saved_pairs'][case]
    else:
        data = audit['archive']
        case = data['case']
        start, _ = cases[case]
        third = tuple(map(tuple, data['third']))
    indices = set(args.hit) if args.hit else set(range(len(data['hits'])))
    if not indices <= set(range(len(data['hits']))):
        parser.error('Unknown incidence witness index')
    hits = [(i, data['hits'][i]) for i in sorted(indices)]
    if args.transport and len(hits) != 1:
        parser.error('Select one witness to transport')
    if args.partials and not args.count:
        parser.error('The partial census needs --count')
    blocked, _ = catalogue(WIDTH)
    with TemporaryDirectory(prefix='d18-fourth-overlap-scopes-') as temporary:
        directory = Path(temporary)
        prefix = (*start, third)
        screen = compile_screen(directory) if args.count or args.transport else None
        full_scopes = None
        if args.count:
            full_scopes = partial(earlier_scopes, counter=compile_fiber_counter(directory), states=placement_bank(start))
        rows = inspect(prefix, hits, blocked, screen=screen, full_scopes=full_scopes, partials=args.partials)
        if args.transport:
            rows[0]['transports'] = transport(prefix, rows[0], screen, full_scopes=full_scopes)
            print(f"Verified transports to {len(rows[0]['transports'])} other thirds.", flush=True)
    if args.output:
        save_results(args.output, dict(case=case, third=third, guards=rows))


if __name__ == '__main__':
    main()
