"""Join comparison budgets across the fifth and sixth matchings."""

from argparse import ArgumentParser
from collections import Counter
from dataclasses import dataclass
from functools import cache
from itertools import combinations
from pathlib import Path

from four_layer_preparation import minimum_four_layer_comparisons
from half_blind_sixth_scopes import matching_graph, scoped_matching
from matching_omission_budgets import matchable, patterns_fit
from nine_wire_prefix_cover import WIDTH, budget_prefixes, normalized_placements
from prefix_compression import restriction_state
from preparation_comparisons import minimum_comparisons, minimum_five_layer_comparisons
from signed_fourth_cover import edges_in
from wide_fourth_catalogue import save_results


@dataclass(frozen=True)
class View:
    types: tuple
    first: int
    total: int


class SearchLimit(Exception):
    pass


def compress_views(views, sizes, *, free_routing):
    """Remove pairs of identical columns beyond the crossing-edge budget."""
    cap = 4 + 2 * sum(size - view.total for size, view in zip(sizes, views, strict=True))
    if cap >= len(views[0].types):
        return views
    columns = zip(*(view.types for view in views), strict=True)
    if free_routing:
        columns = (tuple(map(bool, column)) for column in columns)
    retained = []
    removed = [0] * len(views)
    for column, count in Counter(columns).items():
        pairs = max(0, (count - cap) // 2)
        retained.extend([column] * (count - 2 * pairs))
        for i, sign in enumerate(column):
            if not sign:
                removed[i] += pairs
    return tuple(View(tuple(column), view.first - pairs, view.total - 2 * pairs)
                 for column, view, pairs in zip(zip(*retained, strict=True), views, removed, strict=True))


def routing_options(left, right, left_membership, right_membership, free_routing):
    """Return the unordered memberships of the routed endpoint pairs."""
    if not free_routing:
        signs = tuple(zip(left, right, strict=True))
        low = sum(1 << i for i, pair in enumerate(signs) if min(pair) == 0)
        high = sum(1 << i for i, pair in enumerate(signs) if max(pair) == 0)
        yield tuple(sorted((low, high)))
        return
    common = left_membership & right_membership
    crossing = left_membership ^ right_membership
    # Fix the orientation of one differing bit to avoid listing each pair twice.
    variable = crossing & (crossing - 1)
    left_bits = variable
    while True:
        yield tuple(sorted((common | left_bits, common | (crossing ^ left_bits))))
        if not left_bits:
            return
        left_bits = (left_bits - 1) & variable


def pair_budget_check(views, *, node_limit=None, free_routing=False, compress=True):
    """Decide the two-matching relaxation on a complete mate graph.

    Count every real-real comparison, and require the second matching to
    avoid repetitions from the first. Each view demands a minimum in
    the first matching and a minimum across both matchings.
    With free routing, each crossing independently assigns its real
    endpoint in each view, without looking at the sign of the sentinel.
    """
    width = len(views[0].types)
    if width < 1 or any(len(view.types) != width for view in views):
        raise ValueError('Expected equally wide signed views')
    initial_supports = tuple(sum(1 << v for v, sign in enumerate(view.types) if not sign) for view in views)
    sizes = tuple(mask.bit_count() for mask in initial_supports)
    budgets = tuple(size - 2 * max(0, view.first) for size, view in zip(sizes, views, strict=True))
    if not matchable(width, initial_supports, budgets):
        return dict(outcome='first matching', nodes=0, routings=0)
    if any(view.total > 2 * (size // 2) for size, view in zip(sizes, views, strict=True)):
        return dict(outcome='both matchings', nodes=0, routings=0)

    if compress:
        views = compress_views(views, sizes, free_routing=free_routing)
        width = len(views[0].types)
        sizes = tuple(view.types.count(0) for view in views)
        budgets = tuple(size - 2 * max(0, view.first) for size, view in zip(sizes, views, strict=True))

    columns = zip(*(view.types for view in views), strict=True)
    types = Counter(tuple(map(bool, column)) for column in columns) if free_routing else Counter(columns)
    ordered = sorted(types, key=lambda row: (-row.count(0), row))
    populations = [types[row] for row in ordered]
    memberships = [sum(1 << i for i, sign in enumerate(row) if not sign) for row in ordered]
    edges, _ = matching_graph(width)
    bits = {edge: 1 << i for i, edge in enumerate(edges)}
    legal = (1 << len(edges)) - 1
    neighbours = [[] for _ in ordered]
    for a, b in combinations(range(len(ordered)), 2):
        crossing = memberships[a] ^ memberships[b]
        if not crossing:
            continue
        neighbours[a].append((b, tuple(edges_in(crossing))))

    nodes = routings = 0
    kept = [0] * len(ordered)
    spent = [0] * len(views)
    boundary = []

    def first_still_possible():
        limits = [allowed - used for allowed, used in zip(budgets, spent, strict=True)]
        active = Counter()
        remaining = Counter()
        for code, free, reserved in zip(memberships, populations, kept, strict=True):
            active[code] += free
            remaining[code] += free + reserved
        odd = set()
        for code, count in remaining.items():
            if not count & 1:
                continue
            if active[code]:
                odd.add(code)
            else:
                # This class can no longer cross. Its last wire will stay idle.
                for i in edges_in(code):
                    limits[i] -= 1
                    if limits[i] < 0:
                        return False
        if len(odd) & 1:
            odd.symmetric_difference_update((0,))
        return patterns_fit(tuple(sorted(odd)), tuple(limits))

    @cache
    def finish(pairs, remaining_types, crossings):
        nonlocal routings
        remaining = Counter()
        for code, count in zip(memberships, remaining_types, strict=True):
            remaining[code] += count
        omissions = list(crossings)
        for code, count in remaining.items():
            if count & 1:
                for i in edges_in(code):
                    omissions[i] += 1
                    if omissions[i] > budgets[i]:
                        return False

        routed = []
        first = 0
        # Boundary endpoints already have their routed membership patterns.
        # Every remaining group can pair all but at most one of its wires.
        for a, b in pairs:
            first |= bits[len(routed), len(routed) + 1]
            routed.extend((a, b))
        for code, count in sorted(remaining.items()):
            for _ in range(count // 2):
                first |= bits[len(routed), len(routed) + 1]
                routed.extend((code, code))
            if count & 1:
                routed.append(code)
        if len(routed) != width:
            raise ValueError('The representative matching lost an endpoint')
        supports = tuple(sum(1 << v for v, code in enumerate(routed) if code >> i & 1)
                         for i in range(len(views)))
        if tuple(mask.bit_count() for mask in supports) != sizes:
            raise ValueError('Routing changed the number of real wires')
        need = tuple(view.total - (size - omitted) // 2
                     for view, size, omitted in zip(views, sizes, omissions, strict=True))
        limits = tuple(size - 2 * count for size, count in zip(sizes, need, strict=True))
        routings += 1
        if not matchable(width, supports, limits):
            return False
        requirements = []
        for support, count in zip(supports, need, strict=True):
            if count > 0:
                scope = sum(bits[edge] for edge in combinations(edges_in(support), 2))
                requirements.append((scope & ~first, count))
        return scoped_matching(legal & ~first, requirements, width=width) is not None

    def search(index, minimum_mate):
        nonlocal nodes
        nodes += 1
        if node_limit is not None and nodes > node_limit:
            raise SearchLimit
        if not first_still_possible():
            return False
        while index < len(ordered) and not populations[index]:
            index += 1
            minimum_mate = 0
        if index == len(ordered):
            return finish(tuple(sorted(boundary)), tuple(kept), tuple(spent))
        for mate, hits in neighbours[index]:
            if mate < minimum_mate or not populations[mate] or any(spent[i] == budgets[i] for i in hits):
                continue
            populations[index] -= 1
            populations[mate] -= 1
            for i in hits:
                spent[i] += 1
            for routed in routing_options(ordered[index], ordered[mate], memberships[index], memberships[mate],
                                          free_routing):
                boundary.append(routed)
                result = search(index, mate)
                boundary.pop()
                if result:
                    break
            for i in hits:
                spent[i] -= 1
            populations[index] += 1
            populations[mate] += 1
            if result:
                return True
        kept[index] = populations[index]
        populations[index] = 0
        result = search(index + 1, 0)
        populations[index] = kept[index]
        kept[index] = 0
        return result

    try:
        found = search(0, 0)
    except SearchLimit:
        outcome = 'limit'
    else:
        outcome = 'survives' if found else 'both matchings'
    finally:
        finish.cache_clear()
    return dict(outcome=outcome, nodes=nodes, routings=routings)


def placed_counts(start, prefix, *, release_one=False, upper_nine=3):
    earlier_failure = False
    retained = {}
    placements = set(normalized_placements(start[0], WIDTH))
    if release_one:
        placements |= {(*signs[:v], 0, *signs[v + 1:]) for signs in placements
                       for v, sign in enumerate(signs) if sign}
    for signs in sorted(placements):
        gates, tracks, values = restriction_state(prefix, signs)
        width = len(values)
        g = len(gates)
        if g < minimum_comparisons(width):
            earlier_failure = True
        elif g <= (upper_nine if width == 9 else 4):
            typed = tuple(signs[track] for track in tracks)
            retained[typed] = min(g, retained.get(typed, g))
    return earlier_failure, retained


def budgets(retained, *, sharp=True):
    rows = []
    for types, g in retained.items():
        width = types.count(0)
        rows.append(View(types, minimum_five_layer_comparisons(width) - g,
                         minimum_four_layer_comparisons(width) - g - (not sharp)))
    return rows


def census(*, release_one=False, upper_nine=3, node_limit=None):
    rows = []
    tally = Counter()
    for name, start, middle, _ in budget_prefixes():
        earlier_failure, retained = placed_counts(start, (*start, *middle), release_one=release_one,
                                                  upper_nine=upper_nine)
        if earlier_failure:
            row = dict(outcome='earlier comparison count')
        elif not retained:
            row = dict(outcome='no applicable views')
        else:
            row = pair_budget_check(budgets(retained), node_limit=node_limit)
            if row['outcome'] == 'both matchings':
                row['with_earlier_bound'] = pair_budget_check(budgets(retained, sharp=False),
                                                              node_limit=node_limit)['outcome']
        tally[row['outcome']] += 1
        rows.append(dict(case=name, views=len(retained), **row))
        if len(rows) % 50 == 0:
            print(len(rows), dict(tally), flush=True)
    print(dict(tally), flush=True)
    return rows


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--release-one', action='store_true')
    parser.add_argument('--upper-nine', type=int, choices=(3, 4, 5), default=3)
    parser.add_argument('--node-limit', type=int)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    rows = census(release_one=args.release_one, upper_nine=args.upper_nine, node_limit=args.node_limit)
    if args.output:
        save_results(args.output, rows)


if __name__ == '__main__':
    main()
