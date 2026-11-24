#!/usr/bin/env python3
"""Replay the cut-poset rules for the exceptional S14 diamond starts."""

import argparse
from functools import cache
from itertools import combinations, product
import json
import random

from late_layer_rules import (
    FourthMatchings, active_edges, deadline_rules, matching_bank, matchings,
    restrict_deadlines,
)
from prefix_compression import HAND, restrictions, variable_tables


WIDTH = 14
FULL = (1 << WIDTH) - 1
DIAMONDS = ((2, 3, 4, 5), (6, 7, 8, 9))
PAIRS = ((0, 1), (10, 11))
SECOND_ORDER = tuple(edge for lo, a, b, hi in DIAMONDS
                     for edge in ((lo, a), (lo, b), (a, hi), (b, hi), (lo, hi))) + PAIRS
FOURTH_TARGETS = ((13, ((6, 6, 6),)), (12, ((5, 5, 5),)),
                  (11, ((4, 4, 4),)), (9, ((2, 2, 2),)))


def reachable_orders(relations):
    order = [0] * WIDTH
    for low, high in relations:
        order[low] |= 1 << high
    for intermediate in range(WIDTH):
        for low in range(WIDTH):
            if order[low] & (1 << intermediate):
                order[low] |= order[intermediate]
    return tuple(order)


def third_order(third, swapped):
    route = list(range(WIDTH))
    for low, high in swapped:
        route[low], route[high] = high, low
    return reachable_orders([(route[a], route[b]) for a, b in SECOND_ORDER] + list(third))


def third_orders(third):
    """Return acyclic posets in the exact distinct-real image after layer 3."""
    orders = set()
    for swaps in product((False, True), repeat=len(third)):
        order = third_order(third, [edge for edge, swap in zip(third, swaps) if swap])
        if not any(row & (1 << i) for i, row in enumerate(order)):
            orders.add(order)
    return sorted(orders)


@cache
def second_cut_signs(reals):
    return tuple(signs for signs in restrictions(WIDTH, reals)
                 if all(signs[a] <= signs[b] for a, b in SECOND_ORDER))


@cache
def synthetic_second_cut(signs):
    """Realizations of the induced factors, in original cut-wire labels."""
    choices = []
    for low, a, b, high in DIAMONDS:
        vertices = (low, a, b, high)
        if all(signs[i] == 0 for i in vertices):
            choices.append((((low, a), (b, high), (low, b), (a, high)),
                            ((low, b), (a, high), (low, a), (b, high))))
        else:
            induced = tuple((u, v) for u, v in SECOND_ORDER
                            if u in vertices and v in vertices and signs[u] == signs[v] == 0)
            # Ordered signs preclude keeping both extremes and removing a middle.
            # The only three-real factors are forks, with either gate order valid.
            choices.append((induced, induced[::-1]) if len(induced) == 2 else (induced,))
    for a, b in PAIRS:
        choices.append((((a, b),),) if signs[a] == signs[b] == 0 else ((),))
    return tuple(sum(factors, ()) for factors in product(*choices))


def extend_third(synthetic, signs, third):
    tracks = list(range(WIDTH))
    reals = [i for i in tracks if signs[i] == 0]
    functions = dict(zip(reals, variable_tables(len(reals))))
    for a, b in synthetic:
        x, y = functions[a], functions[b]
        functions[a], functions[b] = x & y, x | y
    gates = list(synthetic)
    for a, b in third:
        if signs[a] or signs[b]:
            if signs[a] > signs[b]:
                tracks[a], tracks[b] = b, a
            continue
        x, y = functions[a], functions[b]
        if (x & ~y) == 0:
            continue
        if (y & ~x) == 0:
            tracks[a], tracks[b] = b, a
            continue
        functions[a], functions[b] = x & y, x | y
        gates.append((a, b))
    return gates, tracks, functions


def second_cut_rules(third, reals, capacities):
    ruled_out = set()
    for signs in second_cut_signs(reals):
        for synthetic in synthetic_second_cut(signs):
            gates, tracks, functions = extend_third(synthetic, signs, third)
            if len(gates) <= sum(capacities):
                ruled_out.update(deadline_rules(gates, tracks, active_edges(tracks, functions), capacities))
    return ruled_out


@cache
def real_sets(reals):
    return tuple(sum(1 << i for i in wires) for wires in combinations(range(WIDTH), reals))


def convex(order, real):
    above = 0
    for i, row in enumerate(order):
        if real & (1 << i):
            above |= row
    return not any((above & ~real) & (1 << i) and row & real for i, row in enumerate(order))


def components(order, mask):
    neighbors = [0] * WIDTH
    for a, b in combinations(range(WIDTH), 2):
        if mask & (1 << a) and mask & (1 << b) and (order[a] & (1 << b) or order[b] & (1 << a)):
            neighbors[a] |= 1 << b
            neighbors[b] |= 1 << a
    result = []
    while mask:
        found = agenda = mask & -mask
        while agenda:
            point = agenda & -agenda
            agenda ^= point
            more = neighbors[point.bit_length() - 1] & ~found
            found |= more
            agenda |= more
        mask ^= found
        result.append(found)
    return tuple(sorted(result, key=int.bit_count, reverse=True))


def partitions(components, sizes):
    """Group entire comparability components into the given template sizes."""
    if not sizes:
        yield ()
        return
    size, *tail = sizes
    for count in range(1, min(len(components), size) + 1):
        for group in combinations(components, count):
            mask = sum(group)
            if mask.bit_count() == size:
                rest = tuple(c for c in components if c not in group)
                for later in partitions(rest, tail):
                    yield (mask,) + later


def template_rules(third):
    """Edges a fourth matching must use somewhere to escape each template."""
    rules = set()
    templates = ((True, (4, 2, 2, 1)), (False, (4, 2, 1, 1, 1)),
                 (False, (3, 2, 2, 2)), (False, (3, 3, 1, 1, 1)))
    for order in third_orders(third):
        for real in real_sets(9):
            if not convex(order, real):
                continue
            parts = components(order, real)
            real_edges = set(combinations([i for i in range(WIDTH) if real & (1 << i)], 2))
            for has_diamond, sizes in templates:
                if parts[0].bit_count() > sizes[0] or len(parts) < len(sizes):
                    continue
                for blocks in partitions(parts, sizes):
                    cross = tuple(sorted((a, b) for a, b in real_edges
                                         if not any(block & (1 << a) and block & (1 << b) for block in blocks)))
                    if not has_diamond:
                        rules.add(cross)
                        continue
                    diamond = [i for i in range(WIDTH) if blocks[0] & (1 << i)]
                    for a, b in combinations(diamond, 2):
                        if order[a] & (1 << b) or order[b] & (1 << a):
                            continue
                        extremes = [i for i in diamond if i not in (a, b)]
                        for low, high in (extremes, extremes[::-1]):
                            if order[a] & (1 << low) or order[b] & (1 << low):
                                continue
                            if order[high] & ((1 << a) | (1 << b) | (1 << low)):
                                continue
                            rules.add(tuple(sorted(cross + ((a, b),))))
    return rules


def selected_matchings(candidates):
    mask = candidates.to_bytes((candidates.bit_length() + 7) // 8, 'little')
    for i, layer in enumerate(matchings(list(range(WIDTH)))):
        if i // 8 < len(mask) and mask[i // 8] & (1 << (i % 8)):
            yield layer


def remove_schedules(bank, live, rules):
    for rule in sorted(rules, key=lambda row: (len(row), sum(len(e) / (limit + 1) for limit, e in row), row)):
        absorbed = live
        for limit, edges in rule:
            absorbed = bank.at_most(absorbed, limit, edges)
            if not absorbed:
                break
        live ^= absorbed
        if not live:
            break
    return live


def fourth_frontier(index, data, previous_signs):
    third = tuple(map(tuple, data['L3s'][index]))
    prefix = [data['L1'], data['L2'], third]
    bank = matching_bank(WIDTH)
    live = bank.remove_deletable(prefix, WIDTH)
    counts = {'normalized_fourths': live.bit_count()}
    # The earlier pilot tests only sampled 9-real and 11-real input restrictions.
    live = restrict_deadlines(prefix, WIDTH, bank, live, FOURTH_TARGETS[2:], previous_signs)
    rows = list(selected_matchings(live))
    counts['after_previous_pilot'] = len(rows)
    bank = FourthMatchings(WIDTH, rows)
    live = bank.all
    for reals, profiles in FOURTH_TARGETS:
        live = remove_schedules(bank, live, second_cut_rules(third, reals, profiles[0]))
        counts[f'after_cuts_to_{reals}'] = live.bit_count()
    rules = template_rules(third)
    for forbidden in sorted(rules):
        live ^= bank.at_most(live, 0, forbidden)
    counts['after_third_order_templates'] = live.bit_count()
    return counts, rows, live


def fifth_case(data, rng):
    """Close the fixed fourth matching from representative 3 using only deadline rules."""
    fourth = ((0, 10), (1, 2), (3, 6), (4, 7), (5, 12), (8, 11), (9, 13))
    prefix = [data['L1'], data['L2'], data['L3s'][3], fourth]
    sampled = ((13, ((6, 6, 6, 6),)), (12, ((5, 5, 5, 6),)),
               (11, ((4, 4, 4, 5),)), (9, ((2, 2, 2, 4),)))
    signs = {r: rng.sample(restrictions(WIDTH, r), min(len(restrictions(WIDTH, r)), 144))
             for r, _ in sampled}
    bank = matching_bank(WIDTH)
    live = bank.remove_deletable(prefix, WIDTH)
    counts = {'normalized_fifths': live.bit_count()}
    live = restrict_deadlines(prefix, WIDTH, bank, live, sampled, signs)
    rows = list(selected_matchings(live))
    counts['after_sample'] = len(rows)
    bank = FourthMatchings(WIDTH, rows)
    live = bank.all
    full = ((13, ((6, 6, 6, 6),)), (12, ((6, 6, 6), (5, 5, 5, 6))),
            (11, ((5, 5, 5), (4, 4, 4, 5))), (10, ((5, 5), (4, 4, 5))),
            (9, ((3, 3, 4), (2, 4, 4), (2, 2, 2, 4))), (8, ((2, 2, 2),)))
    for reals, profiles in full:
        live = restrict_deadlines(prefix, WIDTH, bank, live, ((reals, profiles),))
        counts[f'after_cuts_to_{reals}'] = live.bit_count()
        if not live:
            break
    return {'representative': 3, 'fourth': fourth, **counts}


def hand_certificates(data):
    examples = (
        (0, ((11, 13),), (0, 10), (4, 5, 9),
         ((0, 7), (1, 9), (2, 8), (3, 6), (4, 13), (5, 12), (10, 11)),
         (((6, 3), (7, 8)), ((3, 8), (11, 13)), ((2, 3), (6, 7)))),
        (3, ((4, 8), (11, 13)), (10,), (5, 7, 8, 9),
         ((0, 2), (1, 3), (4, 10), (5, 6), (7, 11), (8, 13), (9, 12)),
         (((0, 1), (2, 3)), ((0, 2), (1, 3)), ((6, 4), (11, 13)))),
    )
    result = []
    for index, swapped, low, high, fourth, synthetic in examples:
        third = tuple(map(tuple, data['L3s'][index]))
        assert set(swapped) <= set(third)
        order = third_order(third, swapped)
        assert all(not row & (1 << i) for i, row in enumerate(order))
        signs = [-1 if i in low else 1 if i in high else 0 for i in range(WIDTH)]
        assert all(signs[a] <= signs[b] for a in range(WIDTH) for b in range(WIDTH) if order[a] & (1 << b))
        reals = [i for i in range(WIDTH) if signs[i] == 0]
        assert len(reals) == 9
        functions = dict(zip(reals, variable_tables(len(reals))))
        for layer in synthetic:
            assert len(layer) <= 2 and len({i for e in layer for i in e}) == 2 * len(layer)
            for a, b in layer:
                x, y = functions[a], functions[b]
                functions[a], functions[b] = x & y, x | y
        for a in reals:
            for b in reals:
                if order[a] & (1 << b):
                    assert (functions[a] & ~functions[b]) == 0
        assert set(active_edges(list(range(WIDTH)), functions)).isdisjoint(fourth)
        result.append({'representative': index, 'fourth': fourth, 'synthetic': synthetic})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('indices', type=int, nargs='*', default=[0, 1, 2, 3])
    parser.add_argument('--fifth-case', action='store_true', help='replay the fixed fourth matching through layer five')
    parser.add_argument('--hand-cases', action='store_true', help='verify the two explicit recomposition certificates')
    parser.add_argument('--matchings', action='store_true', help='include the surviving fourth matchings')
    args = parser.parse_args()
    data = json.loads((HAND / 'case0_exceptional.json').read_text())
    if args.hand_cases:
        print(json.dumps(hand_certificates(data)))
        return
    rng = random.Random(1714)
    signs = {r: rng.sample(restrictions(WIDTH, r), 256) for r in (11, 9)}
    if args.fifth_case:
        print(json.dumps(fifth_case(data, rng)))
        return
    for index in args.indices:
        counts, rows, live = fourth_frontier(index, data, signs)
        if args.matchings:
            mask = live.to_bytes((len(rows) + 7) // 8, 'little')
            counts['fourths'] = [layer for i, layer in enumerate(rows) if mask[i // 8] & (1 << (i % 8))]
        print(json.dumps({'representative': index, **counts}), flush=True)


if __name__ == '__main__':
    main()
