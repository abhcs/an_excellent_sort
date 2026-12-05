"""Lift incompatible fifth catalogues to families of fourth matchings."""

from collections import defaultdict
from functools import cache
from typing import NamedTuple

from fifth_pair_incompatibilities import overlap
from fourth_catalogue_join import occupied_wires
from late_layer_rules import matchings
from local_fourth_switches import relabel_matching
from narrow_fourth_catalogue import WIDTH as NARROW
from r0381_sparse_thirds import narrow_layers, signed_views
from signed_fourth_cover import BITS, INCIDENT, WIDTH, edge_bits, edges_in
from sparse_fourth_slots import CONFLICTS, matching_mask, routed_extension
from sparse_third_projections import route_placement


EDGES = tuple(BITS)


def incident_mask(matching):
    result = 0
    for wire in edges_in(occupied_wires(matching)):
        result |= INCIDENT[wire]
    return result


def projections(edges):
    """Enumerate matching intersections in a graph of relevant routing edges."""
    yield 0
    while edges:
        edge = edges & -edges
        edges ^= edge
        for rest in projections(edges & ~CONFLICTS[edge.bit_length() - 1]):
            yield edge | rest


def route_orders(first, second, left_swaps, right_swaps, selected):
    return (route_placement(0, first, selected & left_swaps)[1],
            route_placement(0, second, selected & right_swaps)[1])


def possible_overlaps(first, second, left_swaps, right_swaps, choices, patterns):
    destinations = []
    for order, swaps in ((first, left_swaps), (second, right_swaps)):
        graph = [1 << wire for wire in range(WIDTH)]
        for index in edges_in(choices & swaps):
            a, b = EDGES[index]
            graph[a] |= 1 << b
            graph[b] |= 1 << a
        destinations.append([graph[wire] for wire in order])
    left, right = destinations
    return any(all(left[a] & right[b] for a, b in shared) for shared in patterns)


class Preimage(NamedTuple):
    scope: int
    swaps: int
    rows: tuple


def eleven_preimages(placements, references, catalogues, legal):
    by_second = defaultdict(list)
    for ref in references:
        by_second[ref[0]].append(ref)

    @cache
    def orbit(reference):
        second, representative = reference
        _, group = catalogues.preparation(second)
        return tuple(sorted({relabel_matching(representative, order) for order, _ in group}))

    for prep, scope, swaps in placements:
        # A swap of two sentinels can change fixed values without changing any real position.
        real = 0
        for wire in prep.order:
            real |= INCIDENT[wire]
        for reference in by_second[prep.second]:
            rows = []
            for narrow in orbit(reference):
                selected = matching_mask(relabel_matching(narrow, prep.order))
                if selected & ~legal:
                    continue
                if selected & scope != selected:
                    raise ValueError('A transported fourth orbit uses an ordered pair')
                local, _, after = routed_extension(selected, 0, prep.order, prep.fixed, prep.complement)
                ref, order, _ = catalogues.canonical(prep.second, local)
                if ref != reference:
                    raise ValueError('The fourth orbit failed to recover its catalogue')
                rows.append((selected, tuple(after[wire] for wire in order)))
            if rows:
                yield (NARROW, reference), Preimage(scope & legal, swaps & real & legal, tuple(sorted(rows)))


def nine_preimages(states, locate, references, legal):
    narrow_bits = edge_bits(9)
    candidate_masks = tuple(sum(narrow_bits[edge] for edge in layer) for layer in matchings(list(range(9))))
    inverse = defaultdict(list)
    for size in {len(state[1]) for state in states}:
        repeated = sum(narrow_bits[i, i + 1] for i in range(0, 2 * size, 2))
        for second in candidate_masks:
            if second & repeated:
                continue
            match = locate(narrow_layers(size, second))
            if match is not None and match[0] in references:
                inverse[size].append((second, match[0]))

    for state in states:
        _, first, _, effects = state
        physical = {bit: BITS[edge] for edge, (bit, _, _) in effects.items() if bit and BITS[edge] & legal}
        active = sum(physical)
        scope = sum(physical.values())
        swaps = sum(BITS[edge] for edge, (bit, a, _) in effects.items() if not bit and a >= 0) & legal
        rows = defaultdict(list)
        for mask, ref in inverse[len(first)]:
            if mask & ~active:
                continue
            selected = sum(physical[1 << index] for index in edges_in(mask))
            layer = tuple(EDGES[index] for index in edges_in(selected))
            (actual, order), = signed_views(layer, (state,), locate)
            if actual != ref:
                raise ValueError('A nine-wire projection failed to recover its catalogue')
            rows[ref].append((selected, order))
        for ref, patterns in rows.items():
            yield (9, ref), Preimage(scope, swaps, tuple(sorted(patterns)))


def joined_guards(left, right, patterns, legal):
    common = left.scope & right.scope
    relevant = left.scope | right.scope | left.swaps | right.swaps
    keyed = defaultdict(list)
    for mask, order in right.rows:
        keyed[mask & common].append((mask, order))

    for a, order_a in left.rows:
        shared = a & common
        for b, order_b in keyed.get(shared, ()):
            if occupied_wires(a) & occupied_wires(b) != occupied_wires(shared):
                continue
            base = a | b
            available = legal & ~incident_mask(base) & ~(left.scope | right.scope)
            choices = available & (left.swaps | right.swaps)
            first, second = route_orders(order_a, order_b, left.swaps, right.swaps, base)
            if not possible_overlaps(first, second, left.swaps, right.swaps, choices, patterns):
                continue
            for move in projections(choices):
                first_after, second_after = route_orders(first, second, left.swaps, right.swaps, move)
                if overlap(first_after, second_after) in patterns:
                    required = base | move
                    forbidden = (legal & relevant) & ~incident_mask(required)
                    yield required, forbidden


def fourth_guards(placements, pairs, catalogues, legal, *, states=(), locate=None):
    """Compile exact projection preimages, keeping only edges that can affect either view."""
    references = set(pairs.rules)
    references.update(right for rules in pairs.rules.values() for right in rules)
    by_reference = defaultdict(set)
    for ref, preimage in eleven_preimages(placements, {ref for width, ref in references if width == NARROW},
                                          catalogues, legal):
        by_reference[ref].add(preimage)
    if locate is not None:
        for ref, preimage in nine_preimages(states, locate, {ref for width, ref in references if width == 9}, legal):
            by_reference[ref].add(preimage)

    guards = set()
    for key_a, right_rules in pairs.rules.items():
        for key_b, patterns in right_rules.items():
            for left in by_reference[key_a]:
                for right in by_reference[key_b]:
                    guards.update(joined_guards(left, right, patterns, legal))
    return tuple(sorted(guards))


def forced_edge_guards(placements, donors, catalogues, legal):
    """Learn two-wire conflicts while leaving routing on other wires free."""
    pairs = tuple(edge_bits(NARROW))

    @cache
    def comparison_sets(ref):
        catalogues.replay(ref)
        rows = catalogues.rows[ref]
        if not rows:
            return (), ()
        scope = sum(bit for _, _, bit in catalogues.edges[ref])
        required, possible = scope, 0
        for row in rows:
            required &= row
            possible |= row
        return (tuple(pairs[i] for i in edges_in(required)),
                tuple(pairs[i] for i in edges_in(scope & ~possible)))

    guards = set()
    for donor in donors:
        selected = matching_mask(donor)
        if selected & ~legal:
            raise ValueError('A donor uses an edge outside the legal fourth graph')
        required, forbidden = defaultdict(set), defaultdict(set)
        for prep, scope, swaps in placements:
            effective = selected & scope
            narrow, _, before = routed_extension(effective, 0, prep.order, prep.fixed, prep.complement)
            ref, order, _ = catalogues.canonical(prep.second, narrow)
            before = tuple(before[i] for i in order)
            after = route_placement(0, before, selected & swaps)[1]
            for table, edges in zip((required, forbidden), comparison_sets(ref), strict=True):
                for a, b in edges:
                    edge = BITS[tuple(sorted((after[a], after[b])))]
                    routing = swaps & (INCIDENT[before[a]] | INCIDENT[before[b]])
                    table[edge].add((effective | (selected & routing), scope | routing))

        for edge in required.keys() & forbidden.keys():
            for first, scope_a in required[edge]:
                for second, scope_b in forbidden[edge]:
                    trigger = first | second
                    omitted = legal & (scope_a | scope_b) & ~incident_mask(trigger)
                    guards.add((trigger, omitted))
    return tuple(sorted(guards))
