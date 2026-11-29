#!/usr/bin/env python3
"""Move fourth-layer comparisons along a four-wire path into layer three."""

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
SIX_MOVES = {
    (a, b): (sum(1 << word for word in range(64) if word >> a & 1 and not word >> b & 1),
             (1 << b) - (1 << a))
    for a, b in combinations(range(6), 2)
}
SIX_RANKS = tuple(sum(1 << word for word in range(64) if word.bit_count() == rank) for rank in range(7))
SIX_ONES = tuple(sum(1 << word for word in range(64) if word >> v & 1) for v in range(6))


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


def earlier_cover_replacement(prefix, case, *, width=4):
    """Find a cut-three replacement whose first two layers have an earlier cover case."""
    if width not in (4, 6):
        raise ValueError('Earlier cover replacements use four or six wires')
    first, second = (tuple(map(tuple, layer)) for layer in prefix)
    earlier = {}
    for row in map(json.loads, COVER.read_text().splitlines()):
        if row['case_id'] < case:
            earlier[tuple(map(tuple, row['sentence']))] = row
    at_one = fastcore.outputs(WIDTH, (first,))
    at_two = fastcore.apply_layer(WIDTH, at_one, second)
    fibers = local_input_fibers((first,), at_one)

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

    @lru_cache(maxsize=None)
    def local_problem(wires):
        position = {wire: i for i, wire in enumerate(wires)}
        inside = tuple(edge for edge in second if edge[0] in position)
        outside = set(second).difference(inside)
        old = tuple((position[a], position[b]) for a, b in inside)
        candidates = []
        for layer in LAYERS if width == 4 else SIX_LAYERS:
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
                    proof = relabeled_six_wire_replacement(fibers(wires), layer, local_second, local_third)
                else:
                    fixed = six_wire_replacement(fibers(wires), (layer,), local_second, local_third)
                    proof = (*fixed, tuple(range(6))) if fixed is not None else None
                if proof is None or (earlier_image := target(new_second)) is None:
                    continue
                name, new_image = earlier_image
                _, following, order = proof
                new_third = tuple(sorted(outside_third | {(wires[a], wires[b]) for a, b in following}))
                permutation = list(range(WIDTH))
                for wire, i in zip(wires, order, strict=True):
                    permutation[wire] = wires[i]
                original = set(fastcore.apply_layer(WIDTH, at_two, third))
                revised = fastcore.apply_layer(WIDTH, new_image, new_third)
                if not original.issuperset(relabel_word(word, permutation) for word in revised):
                    raise ValueError('An earlier two-layer replacement failed full cut-three inclusion')
                return name, new_second, new_third, tuple(permutation)
        return None

    def witness(third):
        blocks = components((second, third))
        if width == 4:
            return replace(third, (block for block in blocks if len(block) == 4), permute=True)
        small = [block for block in blocks if len(block) <= 6]
        supports = tuple(tuple(sorted(v for block in parts for v in block))
                         for count in range(1, min(6, len(small)) + 1)
                         for parts in combinations(small, count) if sum(map(len, parts)) == 6)
        return replace(third, supports, permute=False) or replace(third, supports, permute=True)

    return witness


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


def apply_six_layer(words, layer):
    for edge in layer:
        inversion, shift = SIX_MOVES[edge]
        moved = words & inversion
        words = (words ^ moved) | (moved << shift)
    return words


@lru_cache(maxsize=16384)
def six_wire_replacement(fibers, first_options, old_third, old_fourth):
    """Test a larger third on an isolated path using fixed output positions."""
    targets = [(words, apply_six_layer(apply_six_layer(words, old_third), old_fourth))
               for words in fibers]
    targets.sort(key=lambda row: (row[1].bit_count(), row[0].bit_count()))
    for first in first_options:
        cut_three = [(apply_six_layer(words, first), target) for words, target in targets]
        for second in SIX_LAYERS:
            if any(edge in first for edge in second):
                continue
            if all(apply_six_layer(words, second) & ~target == 0 for words, target in cut_three):
                return first, second
    return None


@lru_cache(maxsize=4096)
def six_wire_profile(words):
    ranks = tuple(words & rank for rank in SIX_RANKS)
    counts = tuple(rank.bit_count() for rank in ranks)
    ones = tuple(tuple((rank & wire).bit_count() for rank in ranks) for wire in SIX_ONES)
    return counts, ones


@lru_cache(maxsize=720)
def six_wire_permutation_words(order):
    words = [0]
    for wire in order:
        words += [word | (1 << wire) for word in words]
    return tuple(words)


@lru_cache(maxsize=32768)
def six_wire_output_inclusion(fibers):
    """Find one output permutation that embeds the new image of every fiber."""
    possible = [set(range(6)) for _ in range(6)]
    for old, new in fibers:
        old_counts, old_ones = six_wire_profile(old)
        new_counts, new_ones = six_wire_profile(new)
        spare = tuple(a - b for a, b in zip(old_counts, new_counts, strict=True))
        if min(spare) < 0:
            return None
        # On every rank, there must be room for both ones and zeros.
        for wire, choices in enumerate(possible):
            for dest in tuple(choices):
                if any(a < b or a - b > room
                       for a, b, room in zip(old_ones[dest], new_ones[wire], spare, strict=True)):
                    choices.remove(dest)
            if not choices:
                return None
    sequence = sorted(range(6), key=lambda wire: (len(possible[wire]), wire))
    order = [-1] * 6

    def place(index, used):
        if index == 6:
            permutation = tuple(order)
            mapped = six_wire_permutation_words(permutation)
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
def relabeled_six_wire_replacement(fibers, first, old_first, old_second):
    old = [apply_six_layer(apply_six_layer(words, old_first), old_second) for words in fibers]
    middle = [apply_six_layer(words, first) for words in fibers]
    for second in SIX_LAYERS:
        if any(edge in first for edge in second):
            continue
        child = [apply_six_layer(words, second) for words in middle]
        pairs = tuple(sorted(set(zip(old, child, strict=True)),
                             key=lambda pair: (pair[0].bit_count() - pair[1].bit_count(), pair)))
        order = six_wire_output_inclusion(pairs)
        if order is not None:
            return first, second, order
    return None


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
        allowed = {(i, j) for i, j in SIX_MOVES if (wires[i], wires[j]) in active}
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

    def swap_closure(words, edge):
        a, b = edge
        distance = (1 << b) - (1 << a)
        return words | ((words & ones[a] & ~ones[b]) << distance) | ((words & ones[b] & ~ones[a]) >> distance)

    def addition(closure):
        outside = ~closure
        return next((edge for edge, words in escaping.items() if not words & outside), None)

    closures = {f: swap_closure(states, f) for f in sorted(legal)}
    singles = {f: e for f, words in closures.items() if (e := addition(words)) is not None}
    doubles = {}
    for f, g in combinations((f for f in closures if f not in singles), 2):
        if (f, g) in conflicts or set(f).intersection(g):
            continue
        if (e := addition(swap_closure(closures[f], g))) is not None:
            doubles[f, g] = e
    return singles, doubles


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


if __name__ == '__main__':
    main()
