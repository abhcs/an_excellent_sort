"""Lift closed perfect fourths through local fifth comparisons."""

from collections import defaultdict
from functools import cache
from itertools import combinations

from late_layer_rules import matchings
from r0381_obligation_cover import map_image
from r0381_sparse_thirds import WIDTH, fastcore, generators, validate_generators
from signed_branch_replay import shifted_edges
from signed_fourth_cover import BITS
from two_layer_path_shift import apply_local_layer, local_output_inclusion


LOCAL_MATCHINGS = tuple(matchings(list(range(4))))


def relabel_matching(matching, order):
    return tuple(sorted(tuple(sorted((order[a], order[b]))) for a, b in matching))


def switched_matchings(fourth):
    for first, second in combinations(fourth, 2):
        a, b = first
        c, d = second
        rest = set(fourth) - {first, second}
        for replacement in (((a, c), (b, d)), ((a, d), (b, c))):
            yield tuple(sorted(rest | {tuple(sorted(edge)) for edge in replacement}))


def local_fibers(image, wires):
    mask = sum(1 << v for v in wires)
    fibers = defaultdict(int)
    for word in image:
        projected = sum(1 << i for i, wire in enumerate(wires) if word >> wire & 1)
        fibers[word & ~mask] |= 1 << projected
    return tuple(sorted(set(fibers.values())))


def occupied(layer):
    return sum((1 << a) | (1 << b) for a, b in layer)


@cache
def local_inclusions(fibers, source_fourth, target_fourth, triggers):
    source = tuple(apply_local_layer(4, rows, source_fourth) for rows in fibers)
    target = tuple(apply_local_layer(4, rows, target_fourth) for rows in fibers)
    inclusions = []
    for trigger in triggers:
        target_fifth = tuple(apply_local_layer(4, rows, trigger) for rows in target)
        for before in LOCAL_MATCHINGS:
            if len(before) != len(trigger):
                continue
            source_fifth = tuple(apply_local_layer(4, rows, before) for rows in source)
            same_occupied_wires = (1 << occupied(trigger), 1 << occupied(before))
            domains = (*zip(target_fifth, source_fifth, strict=True), same_occupied_wires)
            if order := local_output_inclusion(4, domains):
                inclusions.append((trigger, before, order))
                break
        if inclusions and not trigger:
            break
    return tuple(inclusions)


def switch_rules(parent, fourths, closed):
    """Find and verify local signed-inclusion rules against all closed fourths."""
    if any(len(fourth) * 2 != WIDTH for fourth in closed):
        raise ValueError('Switch transfers require unconditional perfect-fourth proofs')
    group, complete = fastcore.automorphisms(parent, WIDTH, maxg=512, budget=200_000)
    identity = tuple(range(WIDTH))
    group = set(group) if complete else {(identity, False)}
    validate_generators(parent, generators(group), group)
    shadows = {}
    for fourth in sorted(closed):
        for order, dual in sorted(group):
            shadow = relabel_matching(fourth, order)
            after = list(order)
            for a, b in fourth:
                if (order[a] > order[b]) != dual:
                    after[a], after[b] = after[b], after[a]
            shadows.setdefault(shadow, (fourth, tuple(after), dual))

    candidates = {fourth for fourth in fourths - closed if len(fourth) * 2 == WIDTH}
    neighbors = defaultdict(list)
    for shadow in sorted(shadows):
        for fourth in switched_matchings(shadow):
            if fourth in candidates:
                neighbors[fourth].append(shadow)

    @cache
    def checked_shadow(shadow):
        fourth, order, dual = shadows[shadow]
        source = fastcore.apply_layer(WIDTH, parent, fourth)
        image = fastcore.apply_layer(WIDTH, parent, shadow)
        if map_image(source, order, dual) != image:
            raise ValueError('The signed fourth symmetry failed its full-image check')
        return image

    direct = set()
    scoped = defaultdict(dict)
    for fourth, options in sorted(neighbors.items()):
        target = fastcore.apply_layer(WIDTH, parent, fourth)
        active = set(shifted_edges(target, fourth))
        for shadow in options:
            shared = tuple(sorted(set(shadow) & set(fourth)))
            wires = tuple(sorted(v for edge in set(shadow) - set(shared) for v in edge))
            positions = {v: i for i, v in enumerate(wires)}
            local_shadow = tuple((positions[a], positions[b]) for a, b in shadow if a in positions)
            local_fourth = tuple((positions[a], positions[b]) for a, b in fourth if a in positions)
            triggers = tuple(layer for layer in LOCAL_MATCHINGS
                             if all((wires[a], wires[b]) in active for a, b in layer))
            fibers = local_fibers(fastcore.apply_layer(WIDTH, parent, shared), wires)
            for trigger, before, permutation in local_inclusions(fibers, local_shadow, local_fourth, triggers):
                sources = tuple((wires[a], wires[b]) for a, b in before)
                comparisons = tuple((wires[a], wires[b]) for a, b in trigger)
                if any(set(known) <= set(comparisons) for known in scoped[fourth]):
                    continue
                order = list(identity)
                for i, v in enumerate(wires):
                    order[v] = wires[permutation[i]]
                if {order[v] for edge in sources for v in edge} != {v for edge in comparisons for v in edge}:
                    raise ValueError('The source and target triggers do not occupy the same wires after relabeling')
                source_fifth = fastcore.apply_layer(WIDTH, checked_shadow(shadow), sources)
                target_fifth = fastcore.apply_layer(WIDTH, target, comparisons)
                if not map_image(source_fifth, tuple(order), False) <= target_fifth:
                    raise ValueError('The local fifth inclusion failed its full-image check')
                if not comparisons:
                    direct.add(fourth)
                    scoped.pop(fourth, None)
                    break
                for known in tuple(scoped[fourth]):
                    if set(comparisons) < set(known):
                        del scoped[fourth][known]
                mask = sum(BITS[edge] for edge in comparisons)
                scoped[fourth][comparisons] = target, mask, mask
            if fourth in direct:
                break
    return len(neighbors), direct, {fourth: tuple(rules.values()) for fourth, rules in scoped.items() if rules}
