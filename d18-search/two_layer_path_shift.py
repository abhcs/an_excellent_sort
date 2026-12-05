#!/usr/bin/env python3
"""Local image-inclusion rewrites for pairs of comparison layers."""

from collections import Counter
from functools import lru_cache
from itertools import combinations, permutations, product
import json

from block_merger_transfer import components
from r0381_third_cover import COVER, FULL, WIDTH, edges_in, fastcore, pack_image, variable_tables
from late_layer_rules import matchings
from two_layer_cover import reflection, signature


LOCAL = tuple(range(4))
LAYERS = tuple(tuple(layer) for layer in matchings(LOCAL))
PERFECT = tuple(layer for layer in LAYERS if len(layer) == 2)
PERMUTATIONS = tuple(permutations(LOCAL))
SIX_LAYERS = tuple(tuple(layer) for layer in matchings(list(range(6))))
SIX_PERFECT = tuple(layer for layer in SIX_LAYERS if len(layer) == 3)
EIGHT_LAYERS = tuple(sorted((tuple(layer) for layer in matchings(list(range(8)))),
                            key=lambda layer: (-len(layer), layer)))
LOCAL_LAYERS = {4: LAYERS, 6: SIX_LAYERS, 8: EIGHT_LAYERS}


@lru_cache(maxsize=None)
def local_word_masks(width):
    words = range(1 << width)
    ranks = tuple(sum(1 << word for word in words if word.bit_count() == rank) for rank in range(width + 1))
    ones = tuple(sum(1 << word for word in words if word >> wire & 1) for wire in range(width))
    moves = {(a, b): (ones[a] & ~ones[b], (1 << b) - (1 << a))
             for a, b in combinations(range(width), 2)}
    return ranks, ones, moves


@lru_cache(maxsize=4096)
def local_layer_options(width, old):
    if width in LOCAL_LAYERS:
        return LOCAL_LAYERS[width]
    if width < 8:
        return tuple(sorted((tuple(layer) for layer in matchings(list(range(width)))),
                            key=lambda layer: (-len(layer), layer)))
    # On wider supports, retain all but at most two old comparisons.
    layers = set()
    for kept in combinations(old, max(0, len(old) - 2)):
        used = {wire for edge in kept for wire in edge}
        free = [wire for wire in range(width) if wire not in used]
        layers.update(tuple(sorted((*kept, *part))) for part in matchings(free))
    return tuple(sorted(layers, key=lambda layer: (-len(layer), layer)))


def relabel_word(word, order):
    return sum(1 << order[i] for i in edges_in(word))


def fiber_image(rows, mask):
    result = 0
    for word in edges_in(mask):
        result |= 1 << rows[word]
    return result


@lru_cache(maxsize=None)
def path_map(third, fourth, order):
    rows = []
    for word in range(16):
        for a, b in (*third, *fourth):
            if word >> a & 1 and not word >> b & 1:
                word ^= (1 << a) | (1 << b)
        rows.append(relabel_word(word, order))
    return tuple(rows)


def local_input_fibers(prefix, image):
    """Build local fibers conditioned on every assignment of the outside wires."""
    blocks = []
    for wires in components(prefix):
        mask = sum(1 << wire for wire in wires)
        blocks.append((set(wires), {word & mask for word in image}))

    @lru_cache(maxsize=None)
    def fibers(wires):
        patterns = {1}
        for block, block_image in blocks:
            real = [(i, wire) for i, wire in enumerate(wires) if wire in block]
            if not real:
                continue
            local_mask = sum(1 << wire for _, wire in real)
            groups = {}
            for word in block_image:
                outside = word & ~local_mask
                local = sum(1 << i for i, wire in real if word >> wire & 1)
                groups[outside] = groups.get(outside, 0) | (1 << local)
            # The block factors have disjoint local coordinates.
            patterns = {
                sum(1 << (x | y) for x, y in product(edges_in(left), edges_in(right)))
                for left, right in product(patterns, set(groups.values()))
            }
        return tuple(sorted(patterns))

    return fibers


@lru_cache(maxsize=None)
def equivalent_local_prefixes(width, first, second):
    """Enumerate two-layer realizations with the same image on up to six wires."""
    if width > 6:
        return ((first, second),)
    image = fastcore.outputs(width, (first, second))
    layers = tuple(tuple(layer) for layer in matchings(list(range(width))))
    first_layers = (layer for layer in layers if len(layer) == len(first))
    second_layers = tuple(layer for layer in layers if len(layer) == len(second))
    return tuple((a, b) for a in first_layers for b in second_layers
                 if fastcore.outputs(width, (a, b)) == image)


def equivalent_component_prefixes(prefix):
    """Combine equal-image realizations on the independent two-layer components."""
    prefix = tuple(tuple(map(tuple, layer)) for layer in prefix)
    choices = []
    for wires in components(prefix):
        position = {wire: i for i, wire in enumerate(wires)}
        first, second = (tuple((position[a], position[b]) for a, b in layer if a in position)
                         for layer in prefix)
        realizations = equivalent_local_prefixes(len(wires), first, second)
        choices.append(tuple(tuple(tuple((wires[a], wires[b]) for a, b in layer) for layer in pair)
                             for pair in realizations))

    yield prefix
    for layers in product(*choices):
        first, second = (tuple(sorted(edge for layer in layer_number for edge in layer))
                         for layer_number in zip(*layers, strict=True))
        if (first, second) != prefix:
            yield first, second


@lru_cache(maxsize=8192)
def replacement(fibers, first_options, old_third, old_fourth, second_options=LAYERS):
    old = path_map(old_third, old_fourth, LOCAL)
    targets = tuple(fiber_image(old, mask) for mask in fibers)
    for order, first, second in product(PERMUTATIONS, first_options, second_options):
        new = path_map(first, second, order)
        if all(fiber_image(new, mask) & ~target == 0
               for mask, target in zip(fibers, targets, strict=True)):
            return first, second, order
    return None


def earlier_cover_targets(first, at_one, case, *, target_case=None):
    earlier = {}
    for row in map(json.loads, COVER.read_text().splitlines()):
        if row['case_id'] < case and (target_case is None or row['case_id'] == target_case):
            earlier[tuple(map(tuple, row['sentence']))] = row

    @lru_cache(maxsize=None)
    def earlier_case(new_second):
        sentence = signature(WIDTH, first, new_second)
        return earlier.get(min(sentence, reflection(sentence)))

    @lru_cache(maxsize=None)
    def target(new_second):
        row = earlier_case(new_second)
        new_image = fastcore.apply_layer(WIDTH, at_one, new_second)
        representative = fastcore.outputs(WIDTH, row['layers'])
        result = fastcore.equivalent(new_image, representative, WIDTH, budget=120_000)
        if result is None:
            return None
        order, dual = result
        flip = FULL if dual else 0
        if {relabel_word(word ^ flip, order) for word in new_image} != set(representative):
            raise ValueError('An earlier two-layer image map failed direct replay')
        return row['case_id'], new_image

    return earlier_case, target


def extend_third_transfer(new_third, permutation, remainder):
    """Conjugate the remaining comparisons and correct their output orientations."""
    undo = [0] * WIDTH
    for wire, placed in enumerate(permutation):
        undo[placed] = wire
    continued = list(new_third)
    routing = list(range(WIDTH))
    for a, b in remainder:
        left, right = undo[a], undo[b]
        if left > right:
            routing[a], routing[b] = b, a
        continued.append(tuple(sorted((left, right))))
    if len({wire for edge in continued for wire in edge}) != 2 * len(continued):
        raise ValueError('A third replacement uses an open port twice')
    return tuple(sorted(continued)), tuple(routing[wire] for wire in permutation)


def verified_third_transfer(at_two, third, earlier, new_second, new_third, wires, order, *,
                            fourth=(), remainder=()):
    name, new_image = earlier
    permutation = list(range(WIDTH))
    for wire, i in zip(wires, order, strict=True):
        permutation[wire] = wires[i]
    if remainder:
        new_third, permutation = extend_third_transfer(new_third, permutation, remainder)
        third = tuple(sorted((*third, *remainder)))
    original = set(fastcore.apply_layer(WIDTH, at_two, third))
    revised = {relabel_word(word, permutation) for word in fastcore.apply_layer(WIDTH, new_image, new_third)}
    if fourth:
        original = fastcore.apply_layer(WIDTH, original, fourth)
        revised = fastcore.apply_layer(WIDTH, revised, fourth)
    if not set(original).issuperset(revised):
        raise ValueError('An earlier two-layer replacement failed full image inclusion')
    return name, new_second, new_third, tuple(permutation)


def earlier_cover_replacement(prefix, case, *, width=4):
    """Find a cut-three replacement whose first two layers have an earlier cover case."""
    if width not in (4, 6, 8, 10, 12):
        raise ValueError('Earlier cover replacements use four, six, eight, ten, or twelve wires')
    first, second = (tuple(map(tuple, layer)) for layer in prefix)
    at_one = fastcore.outputs(WIDTH, (first,))
    at_two = fastcore.apply_layer(WIDTH, at_one, second)
    fibers = local_input_fibers((first,), at_one)
    earlier_case, target = earlier_cover_targets(first, at_one, case)

    @lru_cache(maxsize=None)
    def local_problem(wires):
        position = {wire: i for i, wire in enumerate(wires)}
        inside = tuple(edge for edge in second if edge[0] in position)
        outside = set(second).difference(inside)
        old = tuple((position[a], position[b]) for a, b in inside)
        candidates = []
        for layer in local_layer_options(width, old):
            if layer == old:
                continue
            updated = tuple(sorted(outside | {(wires[a], wires[b]) for a, b in layer}))
            if earlier_case(updated) is not None:
                candidates.append((layer, updated))
        return position, old, tuple(candidates)

    def replace(third, supports, *, permute):
        for wires in supports:
            position, local_second, candidates = local_problem(wires)
            inside_third = tuple(edge for edge in third if edge[0] in position)
            outside_third = set(third).difference(inside_third)
            local_third = tuple((position[a], position[b]) for a, b in inside_third)
            for layer, new_second in candidates:
                if width == 4:
                    proof = replacement(fibers(wires), (layer,), local_second, local_third)
                elif permute:
                    proof = relabeled_local_replacement(width, fibers(wires), layer, local_second, local_third)
                else:
                    fixed = six_wire_replacement(fibers(wires), (layer,), local_second, local_third)
                    proof = (*fixed, tuple(range(6))) if fixed is not None else None
                if proof is None or (earlier_image := target(new_second)) is None:
                    continue
                _, following, order = proof
                new_third = tuple(sorted(outside_third | {(wires[a], wires[b]) for a, b in following}))
                return verified_third_transfer(at_two, third, earlier_image, new_second, new_third,
                                               wires, order)
        return None

    def witness(third):
        blocks = components((second, third))
        if width != 6:
            return replace(third, (block for block in blocks if len(block) == width), permute=True)
        small = [block for block in blocks if len(block) <= 6]
        supports = tuple(tuple(sorted(v for block in parts for v in block))
                         for count in range(1, min(6, len(small)) + 1)
                         for parts in combinations(small, count) if sum(map(len, parts)) == 6)
        return replace(third, supports, permute=False) or replace(third, supports, permute=True)

    return witness


def shared_second_problems(prefix, case, target_case, max_width):
    first, second = (tuple(map(tuple, layer)) for layer in prefix)
    at_one = fastcore.outputs(WIDTH, (first,))
    at_two = fastcore.apply_layer(WIDTH, at_one, second)
    earlier_case, target = earlier_cover_targets(first, at_one, case, target_case=target_case)
    candidates = []
    old_second = set(second)
    for layer in local_layer_options(WIDTH, second):
        if layer != second and (row := earlier_case(layer)) is not None:
            changed = frozenset(wire for edge in old_second.symmetric_difference(layer) for wire in edge)
            candidates.append((len(changed), row['case_id'], layer, changed))
    candidates.sort()

    @lru_cache(maxsize=48)
    def fibers_after(fixed):
        image = fastcore.apply_layer(WIDTH, at_one, fixed)
        return local_input_fibers((first, fixed), image)

    @lru_cache(maxsize=32_768)
    def local_problem(wires, new_second):
        fixed = tuple(edge for edge in second if edge in new_second)
        position = {wire: i for i, wire in enumerate(wires)}
        old, new = (tuple((position[a], position[b]) for a, b in layer if (a, b) not in fixed)
                    for layer in (second, new_second))
        return position, fibers_after(fixed)(wires), old, new

    def problems(third, *, extra_third_block=False):
        mates = {wire: other for a, b in third for wire, other in ((a, b), (b, a))}
        blocks = ()
        if extra_third_block:
            blocks = (*map(frozenset, third), *(frozenset((v,)) for v in range(WIDTH) if v not in mates))
        for _, _, new_second, changed in candidates:
            base = changed | {mates[wire] for wire in changed if wire in mates}
            if len(base) > max_width:
                continue
            extensions = (frozenset(), *(block for block in blocks
                                         if base.isdisjoint(block) and len(base) + len(block) <= max_width))
            for extra in extensions:
                support = base | extra
                wires = tuple(sorted(support))
                position, fibers, old, new = local_problem(wires, new_second)
                local_third = tuple((position[a], position[b]) for a, b in third if a in support)
                yield new_second, wires, position, fibers, old, new, local_third, extra

    return at_two, target, problems


def shared_second_replacement(prefix, case, *, target_case=None, max_width=10):
    """Try second-layer edits after applying every shared second comparison."""
    at_two, target, problems = shared_second_problems(prefix, case, target_case, max_width)

    def witness(third):
        for new_second, wires, position, fibers, old, new, local_third, _ in problems(third):
            proof = relabeled_local_replacement(len(wires), fibers, new, old, local_third)
            if proof is None or (earlier_image := target(new_second)) is None:
                continue
            _, following, order = proof
            revised = [(a, b) for a, b in third if a not in position]
            revised.extend((wires[a], wires[b]) for a, b in following)
            revised = tuple(sorted(revised))
            return verified_third_transfer(at_two, third, earlier_image, new_second, revised, wires, order)
        return None

    return witness


def earlier_fourth_replacements(prefix, case, *, target_case=None, pairs=False, extra_third_block=False):
    """Find fourth comparisons or disjoint pairs that allow an earlier-start transfer."""
    at_two, target, problems = shared_second_problems(prefix, case, target_case, 8)

    def witnesses(third, legal):
        found = {}
        for new_second, wires, position, fibers, old, new, local_third, extra in problems(
                third, extra_third_block=extra_third_block):
            edges = tuple((a, b) for a, b in sorted(legal) if a in position and b in position)
            if pairs:
                fourths = (pair for pair in combinations(edges, 2)
                           if pair not in found and not set(pair[0]).intersection(pair[1])
                           and (not extra or not extra.isdisjoint((*pair[0], *pair[1]))))
            else:
                fourths = ((edge,) for edge in edges if edge not in found and (not extra or not extra.isdisjoint(edge)))
            local_fourths = tuple(tuple((position[a], position[b]) for a, b in fourth) for fourth in fourths)
            if not local_fourths:
                continue
            proofs = local_fourth_transfers(len(wires), fibers, old, new, local_third, local_fourths)
            if not proofs or (earlier_image := target(new_second)) is None:
                continue
            outside = [(a, b) for a, b in third if a not in position]
            for local_fourth, following, order in proofs:
                fourth = tuple((wires[a], wires[b]) for a, b in local_fourth)
                revised = tuple(sorted(outside + [(wires[x], wires[y]) for x, y in following]))
                found[fourth if pairs else fourth[0]] = verified_third_transfer(
                    at_two, third, earlier_image, new_second, revised, wires, order, fourth=fourth)
        return found

    return witnesses


def shared_second_transfers(prefix, case, thirds, *, target_case=None, record=None):
    witness = shared_second_replacement(prefix, case, target_case=target_case)
    counts = Counter()
    retained = []
    for third in thirds:
        if proof := witness(third):
            counts[len(third), proof[0]] += 1
            if record is not None:
                record(prefix, third, proof)
        else:
            retained.append(third)
    return counts, retained


def transfer_thirds(prefix, case, thirds, *, widths, record=None):
    """Count transfers by width, third size, and earlier two-layer case."""
    witnesses = [earlier_cover_replacement(prefix, case, width=width) for width in widths]
    counts = tuple(Counter() for _ in witnesses)
    retained = []
    for third in thirds:
        for witness, count in zip(witnesses, counts, strict=True):
            if proof := witness(third):
                count[len(third), proof[0]] += 1
                if record is not None:
                    record(prefix, third, proof)
                break
        else:
            retained.append(third)
    return counts, retained


def available_perfect(wires, active):
    return tuple(layer for layer in PERFECT
                 if all((wires[a], wires[b]) in active for a, b in layer))


def local_third_replacement(prefix, image):
    """Check a third comparison together with two idle wires."""
    active = set(fastcore.nonredundant(WIDTH, image))
    fibers = local_input_fibers(prefix, image)

    @lru_cache(maxsize=None)
    def witness(bridge, extra):
        wires = tuple(sorted((*bridge, *extra)))
        first_options = available_perfect(wires, active)
        if not first_options:
            return None
        old = (tuple(wires.index(v) for v in bridge),)
        proof = replacement(fibers(wires), first_options, old, (), ((),))
        if proof is None:
            return None
        first, _, order = proof
        return (tuple((wires[a], wires[b]) for a, b in first),
                {wire: wires[i] for wire, i in zip(wires, order, strict=True)})

    return witness


def third_replacement(prefix, image):
    """Find a one-layer replacement of one third comparison by two."""
    local = local_third_replacement(prefix, image)

    def witness(third):
        idle = sorted(set(range(WIDTH)) - {v for edge in third for v in edge})
        for bridge, extra in product(third, combinations(idle, 2)):
            proof = local(bridge, extra)
            if proof is not None:
                return bridge, *proof
        return None

    return witness


def local_six_wire_layer_replacement(prefix, image, active):
    """Replace two comparisons and two idle wires by three comparisons."""
    fibers = local_input_fibers(prefix, image)

    @lru_cache(maxsize=16_384)
    def local_problem(wires):
        options = tuple(layer for layer in SIX_PERFECT
                        if all((wires[a], wires[b]) in active for a, b in layer))
        return (fibers(wires), options) if options else ((), ())

    @lru_cache(maxsize=16_384)
    def outputs(words, options):
        return tuple((layer, tuple(apply_local_layer(6, mask, layer) for mask in words)) for layer in options)

    @lru_cache(maxsize=32_768)
    def replacement(words, old, options):
        targets = tuple(apply_local_layer(6, mask, old) for mask in words)
        for layer, candidate in outputs(words, options):
            if order := local_output_inclusion(6, tuple(zip(targets, candidate, strict=True))):
                return layer, order
        return None

    def witness(removed, idle):
        wires = tuple(sorted((*idle, *(v for edge in removed for v in edge))))
        old = tuple((wires.index(a), wires.index(b)) for a, b in removed)
        words, options = local_problem(wires)
        if proof := replacement(words, old, options):
            layer, order = proof
            return (tuple((wires[a], wires[b]) for a, b in layer),
                    {wire: wires[i] for wire, i in zip(wires, order, strict=True)})
        return None

    return witness


def six_wire_third_replacement(prefix, image):
    """Find a verified six-wire replacement of two third comparisons by three."""
    local = local_six_wire_layer_replacement(prefix, image, set(fastcore.nonredundant(WIDTH, image)))

    def witness(third):
        idle = sorted(set(range(WIDTH)) - {v for edge in third for v in edge})
        for removed, extra in product(combinations(third, 2), combinations(idle, 2)):
            if proof := local(removed, extra):
                added, mapping = proof
                order = tuple(mapping.get(v, v) for v in range(WIDTH))
                enlarged = tuple(sorted((*added, *(edge for edge in third if edge not in removed))))
                original = fastcore.apply_layer(WIDTH, image, third)
                revised = fastcore.apply_layer(WIDTH, image, enlarged)
                if not {relabel_word(word, order) for word in revised} <= original:
                    raise ValueError('A six-wire third replacement failed full image inclusion')
                return removed, added, order
        return None

    return witness


def shifted_path(bridge, fourth_edges, active, fibers):
    """Find a larger third matching on an isolated alternating four-wire path."""
    wires = tuple(sorted(v for edge in fourth_edges for v in edge))
    position = {wire: i for i, wire in enumerate(wires)}
    first_options = available_perfect(wires, active)
    if not first_options:
        return None
    third = (tuple(position[v] for v in bridge),)
    fourth = tuple(tuple(position[v] for v in edge) for edge in fourth_edges)
    proof = replacement(fibers(wires), first_options, third, fourth)
    if proof is None:
        return None
    first, second, order = proof
    return (tuple((wires[a], wires[b]) for a, b in first),
            tuple((wires[a], wires[b]) for a, b in second),
            {wire: wires[i] for wire, i in zip(wires, order, strict=True)})


def fourth_path_conflicts(prefix, third, legal):
    """List pairs of fourth edges incompatible with a maximum-size third."""
    image = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    fibers = local_input_fibers(prefix, image)
    idle = set(range(WIDTH)) - {v for edge in third for v in edge}
    neighbors = [set() for _ in range(WIDTH)]
    for a, b in legal:
        neighbors[a].add(b)
        neighbors[b].add(a)
    for a, b in third:
        for x, y in product(sorted(neighbors[a] & idle), sorted(neighbors[b] & idle)):
            if x == y:
                continue
            edges = tuple(sorted((tuple(sorted((a, x))), tuple(sorted((b, y))))))
            if shifted_path((a, b), edges, active, fibers) is not None:
                yield edges


def fourth_order_replacements(prefix, third, legal, *, order):
    """Find isolated four-wire paths and cycles that allow an earlier third matching."""
    if order not in ('lexicographic', 'mask'):
        raise ValueError(f'Unknown third-matching order {order}')
    direction = -1 if order == 'mask' else 1
    image = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    fibers = local_input_fibers(prefix, image)
    for pair in combinations(third, 2):
        wires = tuple(sorted(v for edge in pair for v in edge))
        position = {wire: i for i, wire in enumerate(wires)}
        old_third = tuple((position[a], position[b]) for a, b in pair)
        # The unchanged outside comparisons cancel in either order.
        earlier = tuple(layer for layer in available_perfect(wires, active)
                        if layer[::direction] < old_third[::direction])
        if not earlier:
            continue
        for old_fourth in LAYERS:
            if not old_fourth or set(old_fourth).intersection(old_third):
                continue
            fourth = tuple((wires[a], wires[b]) for a, b in old_fourth)
            if not set(fourth) <= legal:
                continue
            proof = replacement(fibers(wires), earlier, old_third, old_fourth)
            if proof is not None:
                first, second, permutation = proof
                new_third = tuple((wires[a], wires[b]) for a, b in first)
                new_fourth = tuple((wires[a], wires[b]) for a, b in second)
                output = {wire: wires[i] for wire, i in zip(wires, permutation, strict=True)}
                yield fourth, pair, new_third, new_fourth, output


def fourth_idle_rewrite_rules(rewrites, legal):
    """Forbid a selected middle edge when both ends of its path are idle."""
    for fourth, third, *_ in rewrites:
        if len(fourth) == 1 and fourth[0] in legal:
            yield tuple(sorted({v for edge in third for v in edge} - set(fourth[0]))), fourth


@lru_cache(maxsize=65_536)
def apply_local_layer(width, words, layer):
    _, _, moves = local_word_masks(width)
    for edge in layer:
        inversion, shift = moves[edge]
        moved = words & inversion
        words = (words ^ moved) | (moved << shift)
    return words


@lru_cache(maxsize=16384)
def six_wire_replacement(fibers, first_options, old_third, old_fourth):
    """Test a larger third on an isolated path using fixed output positions."""
    targets = [(words, apply_local_layer(6, apply_local_layer(6, words, old_third), old_fourth))
               for words in fibers]
    targets.sort(key=lambda row: (row[1].bit_count(), row[0].bit_count()))
    for first in first_options:
        cut_three = [(apply_local_layer(6, words, first), target) for words, target in targets]
        for second in SIX_LAYERS:
            if any(edge in first for edge in second):
                continue
            if all(apply_local_layer(6, words, second) & ~target == 0 for words, target in cut_three):
                return first, second
    return None


@lru_cache(maxsize=65_536)
def local_rank_counts(width, words):
    ranks, _, _ = local_word_masks(width)
    return tuple((words & rank).bit_count() for rank in ranks)


@lru_cache(maxsize=8192)
def local_wire_counts(width, words):
    _, ones, _ = local_word_masks(width)
    return tuple(local_rank_counts(width, words & wire) for wire in ones)


@lru_cache(maxsize=8192)
def local_permuted_words(order):
    words = [0]
    for wire in order:
        words += [word | (1 << wire) for word in words]
    return tuple(words)


@lru_cache(maxsize=131_072)
def local_rank_slack(width, old, new):
    return tuple(have - need for have, need in
                 zip(local_rank_counts(width, old), local_rank_counts(width, new), strict=True))


@lru_cache(maxsize=32_768)
def local_output_inclusion(width, fibers, occupied=None):
    """Embed every new fiber under one permutation, optionally preserving occupied ports."""
    possible = [set(range(width)) for _ in range(width)]
    if occupied is not None:
        old_used, new_used = occupied
        for wire, choices in enumerate(possible):
            if wire in new_used:
                choices.intersection_update(old_used)
            else:
                choices.difference_update(old_used)
    for old, new in fibers:
        spare = local_rank_slack(width, old, new)
        if min(spare) < 0:
            return None
        old_ones, new_ones = local_wire_counts(width, old), local_wire_counts(width, new)
        # On every rank, there must be room for both ones and zeros.
        for wire, choices in enumerate(possible):
            for dest in tuple(choices):
                if any(a < b or a - b > room
                       for a, b, room in zip(old_ones[dest], new_ones[wire], spare, strict=True)):
                    choices.remove(dest)
            if not choices:
                return None
    sequence = sorted(range(width), key=lambda wire: (len(possible[wire]), wire))
    order = [-1] * width

    def place(index, used):
        if index == width:
            permutation = tuple(order)
            mapped = local_permuted_words(permutation)
            if all(all(old >> mapped[word] & 1 for word in edges_in(new)) for old, new in fibers):
                return permutation
            return None
        wire = sequence[index]
        for dest in sorted(possible[wire] - used):
            order[wire] = dest
            result = place(index + 1, used | {dest})
            if result is not None:
                return result
        return None

    return place(0, set())


@lru_cache(maxsize=16384)
def relabeled_local_replacement(width, fibers, first, old_first, old_second, *, preserve_ports=False):
    old = [apply_local_layer(width, apply_local_layer(width, words, old_first), old_second)
           for words in fibers]
    middle = [apply_local_layer(width, words, first) for words in fibers]
    targets = sorted(set(zip(old, middle, strict=True)),
                     key=lambda pair: (-pair[1].bit_count() / pair[0].bit_count(), pair))
    first_edges = set(first)
    for second in local_layer_options(width, old_second):
        if first_edges.intersection(second) or (preserve_ports and len(second) != len(old_second)):
            continue
        pairs = []
        for target, words in targets:
            child = apply_local_layer(width, words, second)
            if min(local_rank_slack(width, target, child)) < 0:
                break
            pairs.append((target, child))
        else:
            if preserve_ports:
                occupied = (frozenset(v for edge in old_second for v in edge),
                            frozenset(v for edge in second for v in edge))
                order = local_output_inclusion(width, tuple(pairs), occupied)
            else:
                order = local_output_inclusion(width, tuple(pairs))
            if order is not None:
                return first, second, order
    return None


@lru_cache(maxsize=65_536)
def local_swap_closure(width, words, edge):
    a, b = edge
    _, ones, moves = local_word_masks(width)
    inverted, shift = moves[edge]
    ascending = ones[b] & ~ones[a]
    return words | ((words & inverted) << shift) | ((words & ascending) >> shift)


@lru_cache(maxsize=16_384)
def local_fourth_transfers(width, fibers, old_second, new_second, old_third, fourths, *, third_options=None):
    """Embed the revised third image in the swap closure of each partial fourth."""
    old = tuple(apply_local_layer(width, apply_local_layer(width, words, old_second), old_third)
                for words in fibers)
    middle = tuple(apply_local_layer(width, words, new_second) for words in fibers)
    options = {}
    for fourth in fourths:
        targets = old
        for edge in fourth:
            targets = tuple(local_swap_closure(width, words, edge) for words in targets)
        if targets != old:
            options[fourth] = targets
    new_edges, old_edges = set(new_second), set(old_third)
    found = []
    if third_options is None:
        third_options = local_layer_options(width, old_third)
    for third in third_options:
        if not options:
            break
        if not new_edges.isdisjoint(third) or len(old_edges.difference(third)) > 2:
            continue
        revised = tuple(apply_local_layer(width, words, third) for words in middle)
        for fourth, targets in tuple(options.items()):
            if order := local_output_inclusion(width, tuple(zip(targets, revised, strict=True))):
                found.append((fourth, third, order))
                del options[fourth]
    return tuple(found)


def fourth_conditioned_third_replacements(prefix, image, *, earlier=False):
    """Find a larger or lexicographically earlier third while keeping the fourth."""
    active = set(fastcore.nonredundant(WIDTH, image))
    fibers = local_input_fibers(prefix, image)

    def witnesses(third, legal):
        idle = sorted(set(range(WIDTH)) - {v for edge in third for v in edge})
        original = fastcore.apply_layer(WIDTH, image, third)
        found = {}
        if earlier:
            supports = ((pair, ()) for pair in combinations(third, 2))
        else:
            supports = (((bridge,), extra) for bridge, extra in product(third, combinations(idle, 2)))
        for removed, extra in supports:
            wires = tuple(sorted((*extra, *(v for edge in removed for v in edge))))
            position = {wire: i for i, wire in enumerate(wires)}
            old = tuple((position[a], position[b]) for a, b in removed)
            options = available_perfect(wires, active)
            if earlier:
                # The unchanged third comparisons cancel in the lexicographic comparison.
                options = tuple(layer for layer in options if layer < old)
            if not options:
                continue
            fourths = tuple(((i, j),) for i, j in combinations(LOCAL, 2)
                            if (wires[i], wires[j]) in legal and (wires[i], wires[j]) not in found)
            if not fourths:
                continue
            for ((i, j),), replacement, order in local_fourth_transfers(
                    4, fibers(wires), (), (), old, fourths, third_options=options):
                fourth = (wires[i], wires[j])
                added = tuple((wires[a], wires[b]) for a, b in replacement)
                revised = tuple(sorted((*added, *(edge for edge in third if edge not in removed))))
                mapping = list(range(WIDTH))
                for wire, dest in zip(wires, order, strict=True):
                    mapping[wire] = wires[dest]
                mapped = {relabel_word(word, mapping) for word in fastcore.apply_layer(WIDTH, image, revised)}
                if not (fastcore.apply_layer(WIDTH, mapped, (fourth,))
                        <= fastcore.apply_layer(WIDTH, original, (fourth,))):
                    raise ValueError('A fourth-conditioned third replacement failed full image inclusion')
                found[fourth] = revised, tuple(mapping)
        return found

    return witnesses


def six_wire_path_replacements(prefix, third, legal, shorter=()):
    """Yield fourth triples and their replacements on isolated six-wire paths."""
    image = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    fibers = local_input_fibers(prefix, image)
    shorter = {frozenset(pair) for pair in shorter}
    idle = set(range(WIDTH)) - {v for edge in third for v in edge}
    neighbors = [set() for _ in range(WIDTH)]
    for a, b in legal:
        if b in idle:
            neighbors[a].add(b)
        if a in idle:
            neighbors[b].add(a)

    @lru_cache(maxsize=None)
    def local_problem(wires):
        allowed = {(i, j) for i, j in combinations(range(6), 2) if (wires[i], wires[j]) in active}
        return fibers(wires), tuple(layer for layer in SIX_PERFECT if set(layer) <= allowed)

    for left, right in combinations(third, 2):
        for (a, b), (c, d) in product((left, left[::-1]), (right, right[::-1])):
            middle = tuple(sorted((b, c)))
            if middle not in legal:
                continue
            for x, y in product(sorted(neighbors[a]), sorted(neighbors[d])):
                if x == y:
                    continue
                fourth = tuple(sorted((tuple(sorted((a, x))), middle, tuple(sorted((d, y))))))
                if any(frozenset(pair) in shorter for pair in combinations(fourth, 2)):
                    continue
                wires = tuple(sorted((a, b, c, d, x, y)))
                position = {wire: i for i, wire in enumerate(wires)}
                local_third = tuple((position[u], position[v]) for u, v in (left, right))
                local_fourth = tuple((position[u], position[v]) for u, v in fourth)
                masks, first_options = local_problem(wires)
                proof = six_wire_replacement(masks, first_options, local_third, local_fourth)
                if proof is not None:
                    first, second = (tuple((wires[u], wires[v]) for u, v in layer) for layer in proof)
                    yield fourth, (left, right), first, second


def retained_fourth_additions(image, third, legal, conflicts):
    """Find fourth comparisons that permit a larger third while retaining the fourth."""
    states = pack_image(image)
    ones = variable_tables(WIDTH)
    idle = sorted(set(range(WIDTH)) - {v for edge in third for v in edge})
    escaping = {}
    for lo, hi in combinations(idle, 2):
        distance = (1 << hi) - (1 << lo)
        up = ((states & ones[lo] & ~ones[hi]) << distance) & ~states
        down = ((states & ones[hi] & ~ones[lo]) >> distance) & ~states
        if up:
            escaping[lo, hi] = up
        if down:
            escaping[hi, lo] = down
    if not escaping:
        return {}, {}

    moves = []
    singles = {}
    for a, b in sorted(legal):
        edge = a, b
        up = ones[a] & ~ones[b]
        down = ones[b] & ~ones[a]
        distance = (1 << b) - (1 << a)
        closure = states | ((states & up) << distance) | ((states & down) >> distance)
        added = next((e for e, words in escaping.items() if not words & ~closure), None)
        if added is None:
            moves.append((edge, (1 << a) | (1 << b), up, down, distance, closure))
        else:
            singles[edge] = added

    doubles = {}
    for i, (first, used, _, _, _, closure) in enumerate(moves[:-1]):
        outside = ~closure
        bitmap = closure.to_bytes(1 << (WIDTH - 3), 'little')
        choices = [(edge, endpoints, up, down, distance)
                   for edge, endpoints, up, down, distance, _ in moves[i + 1:]
                   if not used & endpoints and (first, edge) not in conflicts]
        repairs = {}
        found = set()
        for added, words in escaping.items():
            # A first comparison with a missing word cannot already be a single witness.
            # The second swap must send that word into the first swap closure.
            missing = words & outside
            witness = (missing & -missing).bit_length() - 1
            if witness not in repairs:
                candidates = []
                for edge, endpoints, up, down, distance in choices:
                    if (witness & endpoints) in (0, endpoints):
                        continue
                    restored = witness ^ endpoints
                    if bitmap[restored >> 3] >> (restored & 7) & 1:
                        candidates.append((edge, up, down, distance))
                repairs[witness] = candidates
            for edge, up, down, distance in repairs[witness]:
                if edge in found:
                    continue
                rising, falling = missing & up, missing & down
                if (rising | falling) != missing:
                    continue
                restored = (rising << distance) | (falling >> distance)
                if not restored & outside:
                    doubles[first, edge] = added
                    found.add(edge)
    return singles, dict(sorted(doubles.items()))


def main():
    controls = [
        ('n18-r0002', (9, 15), ((9, 10), (11, 15)), False),
        ('n18-r0116', (8, 10), ((8, 9), (10, 11)), True),
    ]
    prefixes = {row['case_id']: row['layers'] for row in map(json.loads, COVER.read_text().splitlines())}
    for name, bridge, fourth, requires_permutation in controls:
        prefix = prefixes[name]
        image = fastcore.outputs(WIDTH, prefix)
        active = set(fastcore.nonredundant(WIDTH, image))
        new_third, new_fourth, mapping = shifted_path(bridge, fourth, active, local_input_fibers(prefix, image))
        order = tuple(mapping.get(i, i) for i in range(WIDTH))
        old = fastcore.apply_layer(WIDTH, fastcore.apply_layer(WIDTH, image, (bridge,)), fourth)
        new = fastcore.apply_layer(WIDTH, fastcore.apply_layer(WIDTH, image, new_third), new_fourth)
        if (any(a != b for a, b in mapping.items()) != requires_permutation
                or not {relabel_word(word, order) for word in new} <= old
                or fourth not in set(fourth_path_conflicts(prefix, (bridge,), fourth))):
            raise ValueError(f'The four-wire path certificate changed in {name}')
        print(f'{name}: {len(new):,} mapped outputs lie in the original {len(old):,} outputs.')

    for name, third in [('n18-r0001', ((0, 1), (2, 6), (4, 7), (10, 14), (11, 15))),
                        ('n18-r0116', ((0, 1), (2, 4), (6, 7), (8, 10), (12, 13), (14, 16)))]:
        prefix = prefixes[name]
        image = fastcore.outputs(WIDTH, prefix)
        bridge, added, mapping = third_replacement(prefix, image)(third)
        larger = tuple(edge for edge in third if edge != bridge) + added
        order = tuple(mapping.get(i, i) for i in range(WIDTH))
        old = fastcore.apply_layer(WIDTH, image, third)
        new = fastcore.apply_layer(WIDTH, image, larger)
        if len(larger) != len(third) + 1 or not {relabel_word(word, order) for word in new} <= old:
            raise ValueError(f'The one-layer path expansion failed in {name}')
        print(f'{name}: a third matching grows from {len(third)} to {len(larger)} comparisons.')

    name = 'n18-r0156'
    third = ((0, 6), (1, 7), (3, 10), (11, 13), (14, 16))
    prefix = prefixes[name]
    image = fastcore.outputs(WIDTH, prefix)
    proof = six_wire_third_replacement(prefix, image)(third)
    if proof is None:
        raise ValueError('The six-wire third replacement example changed')
    removed, added, order = proof
    changed = {v: i for v, i in enumerate(order) if v != i}
    if (removed, added, changed) != (((3, 10), (11, 13)), ((3, 11), (10, 13), (12, 15)), {10: 11, 11: 10}):
        raise ValueError('The six-wire third replacement witness changed')
    print(f'{name}. The six-wire replacement grows the third matching from five to six comparisons.')


if __name__ == '__main__':
    main()
