"""Check a two-layer replacement with one matching per layer and free output labels."""

from collections import defaultdict
from dataclasses import dataclass
from functools import cache, lru_cache
from itertools import combinations

import fastcore

from convex_prefix_rewrite import apply_gates
from prefix_compression import variable_tables
from rank_activity import bit_positions


@dataclass(frozen=True, slots=True)
class CoverResult:
    status: str
    options: int
    nodes: int
    witness: tuple | None = None

    @property
    def excludes(self):
        return self.status in ('paired-output', 'shared-matching', 'transported')


@dataclass(frozen=True, slots=True)
class Activity:
    first: int
    inputs: int
    slots: int
    targets: int
    outputs: tuple


def compact_data(width, source, target):
    """Index source rows densely, with one mask per weight and per wire."""
    rows = sorted(bit_positions(source), key=int.bit_count)
    size = (len(rows) + 7) // 8
    columns = [bytearray(size) for _ in range(width)]
    ranks = [bytearray(size) for _ in range(width + 1)]
    for i, word in enumerate(rows):
        q, r = divmod(i, 8)
        ranks[word.bit_count()][q] |= 1 << r
        for wire in bit_positions(word):
            columns[wire][q] |= 1 << r
    columns = tuple(int.from_bytes(mask, 'little') for mask in columns)
    ranks = tuple(int.from_bytes(mask, 'little') for mask in ranks)
    target_rows = tuple((word, ranks[word.bit_count()]) for word in bit_positions(target)
                        if ranks[word.bit_count()])
    return len(rows), columns, target_rows


def first_slots(columns):
    activities = [(1 << wire, ((wire, value),)) for wire, value in enumerate(columns)]
    activities += [((1 << a) | (1 << b), ((a, columns[a] & columns[b]), (b, columns[a] | columns[b])))
                   for a, b in combinations(range(len(columns)), 2)]
    slot_masks = []
    slots = []
    for i, (wires, outputs) in enumerate(activities):
        slot_masks.append(((1 << len(outputs)) - 1) << len(slots))
        slots.extend((i, wires, wire, value) for wire, value in outputs)
    return tuple(wires for wires, _ in activities), tuple(slot_masks), tuple(slots)


def relabel(word, destinations):
    return sum(1 << destinations[wire] for wire in bit_positions(word))


def two_layer_cover(width, source, target, *, source_pairs=(), node_limit=500, option_limit=200_000):
    """Decide inclusion, retaining any case that reaches a search limit."""
    if source_pairs:
        full = (1 << (1 << width)) - 1
        paired_wires = [wire for edge in source_pairs for wire in edge]
        if (len(set(paired_wires)) != len(paired_wires)
                or any(not 0 <= wire < width for wire in paired_wires)
                or apply_gates(full, source_pairs, variable_tables(width)) != source):
            raise ValueError('Source pairs must give the entire incoming image')
    wire_mask = (1 << width) - 1
    row_count, columns, target_rows = compact_data(width, source, target)
    first_wires, slot_masks, slots = first_slots(columns)
    pair_blocks = tuple((1 << a) | (1 << b) for a, b in source_pairs)

    @lru_cache(maxsize=48)
    def projection(mask):
        allowed = {}
        for word, rows in target_rows:
            value = word & mask
            allowed[value] = allowed.get(value, 0) | rows
        return allowed

    requirements = tuple((projection(1 << wire).get(0, 0), projection(1 << wire).get(1 << wire, 0))
                         for wire in range(width))
    all_rows = (1 << row_count) - 1

    @cache
    def destinations(column):
        return tuple(i for i, (zero, one) in enumerate(requirements)
                     if not (column & ~one or (all_rows ^ column) & ~zero))

    choices = []
    for i, (activity, wires, _, column) in enumerate(slots):
        choices.extend(Activity(1 << activity, wires, 1 << i, 1 << dest, ((dest, column),))
                       for dest in destinations(column))
        if len(choices) >= option_limit:
            return CoverResult('open', len(choices), 0)

    @cache
    def pair_masks(a, b):
        left, right = 1 << a, 1 << b
        possible = projection(left | right)
        return tuple(possible.get(pattern, 0) for pattern in (0, right, left | right))

    for i, j in combinations(range(len(slots)), 2):
        first, left_wires, _, left_col = slots[i]
        other, right_wires, _, right_col = slots[j]
        # Two outputs of the same first gate are already ordered. Independent
        # columns in a fixed order can also be left idle and relabeled.
        if left_wires & right_wires or not (left_col & ~right_col and right_col & ~left_col):
            continue
        lo, hi = left_col & right_col, left_col | right_col
        highs = destinations(hi)
        for a in destinations(lo):
            for b in highs:
                if a == b:
                    continue
                zero, one, two = pair_masks(a, b)
                if (all_rows ^ hi) & ~zero or (hi & ~lo) & ~one or lo & ~two:
                    continue
                choices.append(Activity((1 << first) | (1 << other), left_wires | right_wires,
                                        (1 << i) | (1 << j), (1 << a) | (1 << b), ((a, lo), (b, hi))))
                if len(choices) >= option_limit:
                    return CoverResult('open', len(choices), 0)

    sizes = len(first_wires), width, len(slots), width
    ports = [[bytearray((len(choices) + 7) // 8) for _ in range(size)] for size in sizes]
    for index, option in enumerate(choices):
        q, r = divmod(index, 8)
        for mask, tables in zip((option.first, option.inputs, option.slots, option.targets), ports, strict=True):
            for bit in bit_positions(mask):
                tables[bit][q] |= 1 << r
    by_first, by_input, by_slot, by_target = (
        tuple(int.from_bytes(mask, 'little') for mask in tables) for tables in ports
    )
    if not all(by_target) or not all(by_input):
        return CoverResult('paired-output', len(choices), 0)

    @cache
    def first_conflicts(activity):
        result = 0
        for i, wires in enumerate(first_wires):
            if i != activity and wires & first_wires[activity]:
                result |= by_first[i]
        return result

    @cache
    def blocked(index):
        option = choices[index]
        result = 0
        for activity in bit_positions(option.first):
            result |= first_conflicts(activity)
        for slot in bit_positions(option.slots):
            result |= by_slot[slot]
        for target in bit_positions(option.targets):
            result |= by_target[target]
        return result

    def assign(fragments, outputs, target_mask):
        for wire, value in outputs:
            split = {}
            for word, rows in fragments.items():
                if zero := rows & ~value:
                    split[word] = zero
                if one := rows & value:
                    split[word | 1 << wire] = one
            fragments = split
        allowed = projection(target_mask)
        if all(not rows & ~allowed.get(word, 0) for word, rows in fragments.items()):
            return fragments
        return None

    nodes = 0

    class NodeLimit(Exception):
        pass

    def visit(targets, inputs, pending, pool, first, selected, fragments):
        nonlocal nodes
        if nodes == node_limit:
            raise NodeLimit
        nodes += 1
        if not targets:
            if inputs or pending:
                raise ValueError('The target cover left an unmatched physical port')
            return selected
        options = [(by_target[i] & pool, 0) for i in bit_positions(targets)]
        options.extend((by_input[i] & pool, 1 << i) for i in bit_positions(inputs))
        options.extend((by_slot[i] & pool, 0) for i in bit_positions(pending))
        allowed, pinned_input = min(options, key=lambda pair: pair[0].bit_count())
        free_blocks = tuple(block for block in pair_blocks if not block & ((wire_mask ^ inputs) | pinned_input))
        for index in bit_positions(allowed):
            option = choices[index]
            touched = tuple(block for block in free_blocks if block & option.inputs)
            if touched != free_blocks[:len(touched)]:
                continue
            left = targets ^ option.targets
            refined = assign(fragments, option.outputs, wire_mask ^ left)
            if refined is None:
                continue
            owed = pending
            for activity in bit_positions(option.first & ~first):
                owed |= slot_masks[activity]
            child = visit(left, inputs & ~option.inputs, owed & ~option.slots, pool & ~blocked(index),
                          first | option.first, (*selected, index), refined)
            if child is not None:
                return child
        return None

    try:
        result = visit(wire_mask, wire_mask, 0, (1 << len(choices)) - 1, 0, (), {0: all_rows})
    except NodeLimit:
        return CoverResult('open', len(choices), nodes)
    if result is None:
        return CoverResult('shared-matching', len(choices), nodes)

    first = set()
    second = []
    destinations_by_wire = [None] * width
    for index in result:
        option = choices[index]
        first.update(tuple(bit_positions(first_wires[i])) for i in bit_positions(option.first)
                     if first_wires[i].bit_count() == 2)
        wires = tuple(sorted(slots[i][2] for i in bit_positions(option.slots)))
        if len(wires) == 2:
            second.append(wires)
        for wire, (destination, _) in zip(wires, option.outputs, strict=True):
            destinations_by_wire[wire] = destination
    first, second = tuple(sorted(first)), tuple(sorted(second))
    destinations_by_wire = tuple(destinations_by_wire)
    reached = apply_gates(source, (*first, *second), variable_tables(width))
    if any(not (target >> relabel(row, destinations_by_wire) & 1) for row in bit_positions(reached)):
        raise ValueError('The replacement failed direct replay')
    return CoverResult('replacement', len(choices), nodes, (first, second, destinations_by_wire))


def equivalent_rows(left, right, width):
    if left == right:
        return True
    if not fastcore.available:
        return False
    proposal = fastcore.equivalent(left, right, width)
    if proposal is None:
        return False
    order, dual = proposal
    return not dual and {relabel(word, order) for word in left} == right


class PairCoverBank:
    """Reuse exclusions under independent input and output relabelings."""

    def __init__(self, *, node_limit=500):
        self.node_limit = node_limit
        self.roots = defaultdict(list)

    def check(self, width, source, target, *, source_pairs=()):
        incoming = set(bit_positions(source))
        accepted = set(bit_positions(target))
        key = width, len(incoming), len(accepted)
        for old_incoming, old_accepted in self.roots[key]:
            if equivalent_rows(old_accepted, accepted, width) and equivalent_rows(old_incoming, incoming, width):
                return CoverResult('transported', 0, 0)
        result = two_layer_cover(width, source, target, source_pairs=source_pairs, node_limit=self.node_limit)
        if result.excludes:
            self.roots[key].append((incoming, accepted))
        return result
