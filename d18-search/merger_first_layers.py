"""Reduce first matchings on a product of sorted runs."""

from functools import cache
from itertools import accumulate, combinations, permutations, product
from typing import NamedTuple

from dense_third_census import idle_orbit_jobs
from late_layer_rules import matchings
from r0381_third_cover import WIDTH, fastcore, fixed_matchings
from two_layer_path_shift import (
    SIX_PERFECT, apply_local_layer, fiber_image, local_input_fibers, local_output_inclusion,
    local_permuted_words, local_rank_counts, relabel_word,
)


def rename(matching, order):
    return tuple(sorted(tuple(sorted((order[a], order[b]))) for a, b in matching))


def run_product_words(blocks):
    return sum(1 << sum(words) for words in product(*(
        [sum(1 << v for v in block[k:]) for k in range(len(block) + 1)] for block in blocks
    )))


@cache
def isolated_replacements(left, right):
    """Grow an isolated two-run matching or strictly shrink its output image."""
    width = left + right
    image = run_product_words((range(left), range(left, width)))
    layers = [
        tuple(zip(early, order, strict=True))
        for size in range(1, min(left, right) + 1)
        for early, late in product(combinations(range(left), size), combinations(range(left, width), size))
        for order in permutations(late)
    ]
    layers.sort(key=lambda layer: (-len(layer), layer))
    images = {layer: apply_local_layer(width, image, layer) for layer in layers}
    bad = {}
    for old in layers:
        for new in layers:
            if len(new) < len(old):
                break
            if len(new) == len(old) and images[new].bit_count() >= images[old].bit_count():
                continue
            if order := local_output_inclusion(width, ((images[old], images[new]),)):
                if fiber_image(local_permuted_words(order), images[new]) & ~images[old]:
                    raise ValueError('An isolated run image inclusion failed direct replay')
                bad[old] = new, order
                break
    return bad


@cache
def isolated_three_run_replacements(lengths):
    """Find isolated three-run matchings that can grow by image inclusion."""
    width = sum(lengths)
    offsets = tuple(accumulate((0, *lengths)))
    blocks = tuple(range(a, b) for a, b in zip(offsets, offsets[1:]))
    run = {wire: i for i, block in enumerate(blocks) for wire in block}
    image = run_product_words(blocks)
    orders = [order for order in permutations(range(3))
              if tuple(lengths[i] for i in order) == lengths]
    plain = [tuple(v for i in order for v in blocks[i]) for order in orders]
    dual = [tuple(v for i in order for v in reversed(blocks[i])) for order in orders]

    images = {}
    for layer in matchings(list(range(width))):
        if len(layer) < 3 or any(run[a] == run[b] for a, b in layer):
            continue
        if len({(run[a], run[b]) for a, b in layer}) < 2:
            continue
        if any(rename(layer, order) < layer for order in plain):
            continue
        images[layer] = apply_local_layer(width, image, layer)
    ranks = {layer: local_rank_counts(width, words) for layer, words in images.items()}
    targets = sorted(images, key=lambda layer: (-len(layer), images[layer].bit_count(), layer))
    bad = set()
    for old in sorted(images):
        if len(old) * 2 == width or any(rename(old, order) < old for order in dual):
            continue
        for new in targets:
            if len(new) <= len(old):
                break
            if any(have < need for have, need in zip(ranks[old], ranks[new], strict=True)):
                continue
            if mapping := local_output_inclusion(width, ((images[old], images[new]),)):
                if fiber_image(local_permuted_words(mapping), images[new]) & ~images[old]:
                    raise ValueError('An isolated three-run replacement failed direct replay')
                bad.update(rename(old, order) for order in (*plain, *dual))
                break
    return bad


def isolated_patterns(blocks, idle, allowed):
    patterns = {}
    for left, right in combinations(blocks, 2):
        wires = (*left, *right)
        needed = {v for v in wires if not idle >> v & 1}
        choices = set()
        for layer in isolated_replacements(len(left), len(right)):
            old = tuple((wires[a], wires[b]) for a, b in layer)
            if {v for e in old for v in e} == needed and set(old) <= allowed:
                choices.add(old)
        if choices:
            patterns[frozenset(wires)] = choices
    for triple in combinations(blocks, 3):
        lengths = tuple(map(len, triple))
        if lengths != (4, 4, 2):
            continue
        wires = tuple(v for block in triple for v in block)
        used = {v for v in wires if not idle >> v & 1}
        if len(used) == len(wires) or any(used.isdisjoint(block) for block in triple):
            continue
        choices = set()
        for layer in isolated_three_run_replacements(lengths):
            if len(layer) * 2 != len(used):
                continue
            old = tuple((wires[a], wires[b]) for a, b in layer)
            if {v for e in old for v in e} == used and set(old) <= allowed:
                choices.add(old)
        if choices:
            patterns[frozenset(wires)] = choices
    return patterns


def omitted_isolated_count(size, idle, allowed, stabilizer, patterns):
    """Count orbits containing an isolated replacement pattern."""
    events = list(patterns.items())
    total = 0
    for order in stabilizer:
        for wires, choices in events:
            target = frozenset(order[v] for v in wires)
            if {rename(layer, order) for layer in choices} != patterns.get(target):
                raise ValueError('A stabilizer changed the isolated run replacements')

        @cache
        def remaining_count(mask, selected):
            free_edges = {e for e in allowed if not any(mask >> v & 1 for v in e)}
            return fixed_matchings(free_edges, order, idle_sets=[idle | mask])[size - selected]

        def count_event(layer):
            forced = set(layer)
            while True:
                image = set(rename(forced, order))
                if image <= forced:
                    break
                forced.update(image)
            vertices = {v for e in forced for v in e}
            if len(vertices) != 2 * len(forced) or not forced <= allowed:
                return 0
            return remaining_count(sum(1 << v for v in vertices), len(forced))

        total += sum(count_event(layer) for _, choices in events for layer in choices)
        # Distinct connected components are disjoint, and each uses at least two runs.
        total -= sum(count_event((*a, *b)) for (left, A), (right, B) in combinations(events, 2)
                     if left.isdisjoint(right) for a, b in product(A, B))
    if total % len(stabilizer):
        raise ValueError('The isolated replacement orbit count is not integral')
    return total // len(stabilizer)


def six_wire_replacements(prefix, image, active):
    """Find two comparisons that can grow to three with the two idle wires."""
    fibers = local_input_fibers(prefix, image)

    @cache
    def replacement(words, old, candidates):
        targets = tuple(apply_local_layer(6, mask, old) for mask in words)
        for layer in candidates:
            outputs = tuple(apply_local_layer(6, mask, layer) for mask in words)
            if order := local_output_inclusion(6, tuple(zip(targets, outputs, strict=True))):
                return layer, order
        return None

    def patterns(idle, allowed):
        idle_wires = [v for v in range(WIDTH) if idle >> v & 1]
        forbidden = set()
        for matching in combinations(sorted(allowed), 2):
            used = {v for edge in matching for v in edge}
            if len(used) != 4:
                continue
            wires = tuple(sorted((*used, *idle_wires)))
            old = tuple((wires.index(a), wires.index(b)) for a, b in matching)
            candidates = tuple(layer for layer in SIX_PERFECT
                               if all((wires[a], wires[b]) in active for a, b in layer))
            if not candidates:
                continue
            if proof := replacement(fibers(wires), old, candidates):
                layer, order = proof
                added = tuple((wires[a], wires[b]) for a, b in layer)
                permutation = list(range(WIDTH))
                for wire, index in zip(wires, order, strict=True):
                    permutation[wire] = wires[index]
                revised = fastcore.apply_layer(WIDTH, image, added)
                if not {relabel_word(word, permutation) for word in revised} <= fastcore.apply_layer(
                        WIDTH, image, matching):
                    raise ValueError('A six-wire first matching replacement failed full image inclusion')
                forbidden.add(matching)
        return forbidden

    return patterns


class FirstMatchingJob(NamedTuple):
    size: int
    allowed: frozenset
    stabilizer: tuple
    forbidden: tuple


def first_matching_jobs(prefix, image, blocks, group, sizes, *, idle_set=None):
    """Return reduced idle-set matching problems and their exact orbit counts."""
    active = set(fastcore.nonredundant(WIDTH, image))
    orders = {order for order, _ in group}
    six_wire = six_wire_replacements(prefix, image, active)
    jobs = []
    totals = {}
    for size in sizes:
        base = after_local = after_isolated = after_six = 0
        for idle, multiplicity, graph, stabilizer in idle_orbit_jobs(image, prefix, size):
            if idle_set is not None and idle != idle_set:
                continue
            matched_orders = {order for order in orders
                              if sum(1 << order[v] for v in range(WIDTH) if idle >> v & 1) == idle}
            if set(stabilizer) != matched_orders or multiplicity * len(stabilizer) != len(orders):
                raise ValueError('The run symmetry group changed an idle-set orbit')
            allowed = {e for e in active if graph[e[0]] >> e[1] & 1}

            def orbit_count(edges):
                count = sum(fixed_matchings(edges, order, idle_sets=[idle])[size] for order in stabilizer)
                if count % len(stabilizer):
                    raise ValueError('The local replacement orbit count is not integral')
                return count // len(stabilizer)

            original = orbit_count(active)
            local = orbit_count(allowed)
            patterns = isolated_patterns(blocks, idle, allowed)
            isolated = local - omitted_isolated_count(size, idle, allowed, stabilizer, patterns)
            forbidden = tuple(frozenset(layer) for choices in patterns.values() for layer in choices)
            six = six_wire(idle, allowed) if size == 8 else set()
            six_patterns = tuple(frozenset(layer) for layer in six)
            retained = isolated
            if six:
                if {rename(layer, order) for layer in six for order in stabilizer} != six:
                    raise ValueError('A stabilizer changed the six-wire replacements')
                layers = fastcore.canonical_layers(WIDTH, allowed, size, [(order, False) for order in stabilizer],
                                                   requirements=[(allowed, size)])
                if len(layers) != local:
                    raise ValueError('The six-wire replacement count changed the four-wire census')
                retained -= sum(any(p.issubset(layer) for p in six_patterns)
                                and not any(p.issubset(layer) for p in forbidden) for layer in layers)
            base += original
            after_local += local
            after_isolated += isolated
            after_six += retained
            jobs.append(FirstMatchingJob(size, frozenset(allowed), tuple(stabilizer),
                                         (*forbidden, *six_patterns)))
        totals[size] = base, after_local, after_isolated, after_six
    return jobs, totals
