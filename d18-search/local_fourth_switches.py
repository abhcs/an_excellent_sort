"""Lift unconditional fourth exclusions through local fifth comparisons."""

from collections import defaultdict
from functools import cache, lru_cache
from itertools import combinations

from late_layer_rules import matchings
from r0381_obligation_cover import map_image
from r0381_sparse_thirds import WIDTH, fastcore, generators, validate_generators
from signed_branch_replay import shifted_edges
from signed_fourth_cover import BITS
from two_layer_path_shift import apply_local_layer, local_output_inclusion


LOCAL_MATCHINGS = {width: tuple(matchings(list(range(width)))) for width in (2, 3, 4)}


def relabel_matching(matching, order):
    return tuple(sorted(tuple(sorted((order[a], order[b]))) for a, b in matching))


def relabel_output(matching, order, dual):
    after = list(order)
    for a, b in matching:
        if (order[a] > order[b]) != dual:
            after[a], after[b] = after[b], after[a]
    return tuple(after)


@lru_cache(maxsize=4)
def checked_cut_three_group(parent):
    found, complete = fastcore.automorphisms(parent, WIDTH, maxg=512, budget=200_000)
    group = set(found) if complete else {(tuple(range(WIDTH)), False)}
    validate_generators(parent, generators(group), group)
    return tuple(sorted(group))


def switched_matchings(fourth):
    for first, second in combinations(fourth, 2):
        a, b = first
        c, d = second
        rest = set(fourth) - {first, second}
        for replacement in (((a, c), (b, d)), ((a, d), (b, c))):
            yield tuple(sorted(rest | {tuple(sorted(edge)) for edge in replacement}))


@cache
def local_replacements(width, layer):
    old_wires = occupied(layer)
    old = set(layer)
    return tuple(replacement for replacement in LOCAL_MATCHINGS[width]
                 if (old_wires | occupied(replacement)) == (1 << width) - 1
                 and old.isdisjoint(replacement))


def edited_matching_masks(fourth):
    """Change the matching on at most four wires, counting wires idle on one side."""
    mask = sum(BITS[edge] for edge in fourth)
    idle = tuple(sorted(set(range(WIDTH)) - {v for edge in fourth for v in edge}))
    for removed_count in range(3):
        for removed in combinations(fourth, removed_count):
            retained = mask ^ sum(BITS[edge] for edge in removed)
            endpoints = tuple(v for edge in removed for v in edge)
            for idle_count in range(max(0, 2 - len(endpoints)), 5 - len(endpoints)):
                for extra in combinations(idle, idle_count):
                    wires = tuple(sorted(endpoints + extra))
                    positions = {v: i for i, v in enumerate(wires)}
                    local = tuple((positions[a], positions[b]) for a, b in removed)
                    for replacement in local_replacements(len(wires), local):
                        yield retained | sum(BITS[wires[a], wires[b]] for a, b in replacement)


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
def local_inclusions(width, fibers, source_fourth, target_fourth, triggers, allow_idle_source):
    source = tuple(apply_local_layer(width, rows, source_fourth) for rows in fibers)
    target = tuple(apply_local_layer(width, rows, target_fourth) for rows in fibers)
    inclusions = []
    for trigger in triggers:
        target_fifth = tuple(apply_local_layer(width, rows, trigger) for rows in target)
        used = occupied(trigger)
        allowed = (sum(1 << mask for mask in range(1 << width) if not mask & ~used)
                   if allow_idle_source else 1 << used)
        for before in LOCAL_MATCHINGS[width]:
            if len(before) > len(trigger) or (not allow_idle_source and len(before) != len(trigger)):
                continue
            source_fifth = tuple(apply_local_layer(width, rows, before) for rows in source)
            domains = (*zip(target_fifth, source_fifth, strict=True), (allowed, 1 << occupied(before)))
            if order := local_output_inclusion(width, domains):
                inclusions.append((trigger, before, order))
                break
        if inclusions and not trigger:
            break
    return tuple(inclusions)


def switch_rules(parent, fourths, closed, *, local_edits=False):
    """Find and verify local signed-inclusion rules against all closed fourths."""
    if not local_edits and any(len(fourth) * 2 != WIDTH for fourth in closed):
        raise ValueError('Switch transfers require unconditional perfect-fourth proofs')
    group = checked_cut_three_group(parent)
    identity = tuple(range(WIDTH))
    shadows = {}
    for fourth in sorted(closed):
        for order, dual in group:
            shadow = relabel_matching(fourth, order)
            shadows.setdefault(shadow, (fourth, relabel_output(fourth, order, dual), dual))

    candidates = fourths - closed
    if local_edits:
        by_mask = {sum(BITS[edge] for edge in shadow): shadow for shadow in shadows}
        neighbors = ((fourth, [by_mask[mask] for mask in edited_matching_masks(fourth) if mask in by_mask])
                     for fourth in sorted(candidates))
    else:
        candidates = {fourth for fourth in candidates if len(fourth) * 2 == WIDTH}
        neighbors = ((fourth, sorted(shadow for shadow in switched_matchings(fourth) if shadow in shadows))
                     for fourth in sorted(candidates))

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
    count = 0
    for fourth, options in neighbors:
        if not options:
            continue
        count += 1
        target = fastcore.apply_layer(WIDTH, parent, fourth)
        active = set(shifted_edges(target, fourth))
        for shadow in options:
            source_edges, target_edges = set(shadow), set(fourth)
            shared = tuple(sorted(source_edges & target_edges))
            wires = tuple(sorted({v for edge in source_edges ^ target_edges for v in edge}))
            positions = {v: i for i, v in enumerate(wires)}
            local_shadow = tuple((positions[a], positions[b]) for a, b in shadow if a in positions)
            local_fourth = tuple((positions[a], positions[b]) for a, b in fourth if a in positions)
            width = len(wires)
            triggers = tuple(layer for layer in LOCAL_MATCHINGS[width]
                             if all((wires[a], wires[b]) in active for a, b in layer))
            fibers = local_fibers(fastcore.apply_layer(WIDTH, parent, shared), wires)
            for trigger, before, permutation in local_inclusions(
                width, fibers, local_shadow, local_fourth, triggers, local_edits,
            ):
                sources = tuple((wires[a], wires[b]) for a, b in before)
                comparisons = tuple((wires[a], wires[b]) for a, b in trigger)
                if any(set(known) <= set(comparisons) for known in scoped[fourth]):
                    continue
                order = list(identity)
                for i, v in enumerate(wires):
                    order[v] = wires[permutation[i]]
                if not {order[v] for edge in sources for v in edge} <= {v for edge in comparisons for v in edge}:
                    raise ValueError('A source trigger wire remains free in the target fifth')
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
    return count, direct, {fourth: tuple(rules.values()) for fourth, rules in scoped.items() if rules}
