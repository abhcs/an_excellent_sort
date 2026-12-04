"""Check three-layer completions by reducing the middle layer to a matching."""

from dataclasses import dataclass
from functools import cache
from itertools import combinations

from fastcore import apply_layer
from rank_activity import (
    bit_positions, final_matchings, final_support, matching_domains,
    rank_columns, required_matchings,
)
from three_layer_capacity import rows_by_rank, three_layer_capacity_support
from two_layer_topology import matching_blocks


@dataclass(frozen=True)
class EndingResult:
    suffix: tuple | None
    final_candidates: int
    search_nodes: int
    unresolved: int

    @property
    def excludes(self):
        return self.suffix is None and self.unresolved == 0


def first_layer_data(width, words, columns, interval):
    weight_rows = [0] * (width + 1)
    for row, word in enumerate(words):
        weight_rows[width - word.bit_count()] |= 1 << row
    ones, ones_so_far = [], 0
    for count in range(width):
        ones_so_far |= weight_rows[count]
        ones.append(ones_so_far)
    all_rows = (1 << len(words)) - 1
    zeros = [all_rows ^ mask for mask in ones]

    values = [{width: column} for column in columns]
    for a, b in combinations(range(width), 2):
        left, right = columns[a], columns[b]
        if left & ~right:
            values[a][b], values[b][a] = left & right, left | right
    intervals = [{mate: interval(column) for mate, column in options.items()} for options in values]
    return weight_rows, zeros, ones, values, intervals


def middle_constraints(width, final, data):
    weight_rows, zeros, ones, values, intervals = data
    blocks, owners = matching_blocks(width, final)
    zeros, ones = zeros.copy(), ones.copy()
    for a, b in final:
        keep = ~weight_rows[b]
        zeros[a] &= keep
        zeros[b] &= keep
        ones[a] &= keep
        ones[b] &= keep

    options = []
    for wire, bounds in enumerate(intervals):
        owner = owners[wire]
        block = blocks[owner]
        spans = [(block[0], block[-1])]
        if owner:
            spans.append((blocks[owner - 1][0], block[-1]))
        if owner + 1 < len(blocks):
            spans.append((block[0], blocks[owner + 1][-1]))
        options.append({mate: values[wire][mate] for mate, (lo, hi) in bounds.items()
                        if any(a <= lo <= hi <= b for a, b in spans)})
    domains = tuple(sum(1 << mate for mate in choices if mate == width or wire in options[mate])
                    for wire, choices in enumerate(options))
    if not all(domains):
        return None

    def valid(wire, column):
        return not (column & zeros[wire] or ~column & ones[wire])

    idle = [sum(1 << mate for mate in bit_positions(domains[wire]) if valid(wire, choices[mate]))
            for wire, choices in enumerate(options)]
    pairs = {}
    for left_block, right_block in zip(blocks, blocks[1:]):
        for a in left_block:
            for b in right_block:
                allowed = {}
                for m in bit_positions(domains[a]):
                    left = options[a][m]
                    right_activities = 0
                    for n in bit_positions(domains[b]):
                        if (m == b) != (n == a) or (m == n and m != width):
                            continue
                        right = options[b][n]
                        if valid(a, left & right) and valid(b, left | right):
                            right_activities |= 1 << n
                    if right_activities:
                        allowed[1 << m] = right_activities
                if allowed:
                    pairs[a, b] = allowed
    return domains, idle, pairs


def pin(domains, wire, partner):
    width = len(domains)
    removed = (1 << wire) | ((1 << partner) & ((1 << width) - 1))
    trial = [choices & ~removed for choices in domains]
    trial[wire] = 1 << partner
    if partner != width:
        trial[partner] = 1 << wire
    return tuple(trial)


def first_and_middle(width, constraints, node_limit):
    domains, idle, pairs = constraints
    nodes = 0
    capped = False

    @cache
    def search(choices):
        nonlocal nodes, capped
        if node_limit is not None and nodes == node_limit:
            capped = True
            return None
        nodes += 1
        checked = matching_domains(choices, idle, pairs)
        if checked is None:
            return None
        wire = min((i for i, mask in enumerate(checked) if mask.bit_count() > 1),
                   key=lambda i: checked[i].bit_count(), default=None)
        if wire is not None:
            for mate in bit_positions(checked[wire]):
                if (result := search(pin(checked, wire, mate))) is not None:
                    return result
                if capped:
                    break
            return None

        mates = [mask.bit_length() - 1 for mask in checked]
        first = tuple((a, b) for a, b in enumerate(mates) if a < b < width)
        required = {wire for wire, bit in enumerate(checked) if not bit & idle[wire]}
        edges = tuple((a, b) for (a, b), allowed in pairs.items() if allowed.get(checked[a], 0) & checked[b])
        second = next(required_matchings(width, edges, required), None)
        if second is None:
            raise ValueError('The middle-layer matching check was inconsistent')
        return first, second

    result = search(domains)
    return result, nodes, capped


def find_ending(width, image, *, node_limit=2_000, final_candidates=None, full_image=True):
    """Find a three-layer ending with normalized last two layers.

    The candidates mask, if given, must include every still-possible normal
    final layer for this image. A row subset must include all the sorted rows
    and pass full_image=False. The node limit is per final candidate.
    """
    image = frozenset(image)
    sorted_image = {((1 << k) - 1) << (width - k) for k in range(width + 1)}
    if not full_image and not sorted_image <= image:
        raise ValueError('The row subset must contain every sorted word')
    words = sorted(image, key=int.bit_count, reverse=True)
    columns, interval, _ = rank_columns(width, words)
    data = first_layer_data(width, words, columns, interval)
    finals = final_matchings(width)
    if final_candidates is None:
        final_candidates = (three_layer_capacity_support(tuple(map(len, rows_by_rank(width, image))))
                            if full_image else (1 << len(finals)) - 1)
    if full_image:
        for column in columns:
            final_candidates &= final_support(width, 3, *interval(column))
    count = final_candidates.bit_count()
    nodes, unresolved = 0, 0
    for index in bit_positions(final_candidates):
        final = tuple((a, a + 1) for a in bit_positions(finals[index]))
        constraints = middle_constraints(width, final, data)
        if constraints is None:
            continue
        result, used, capped = first_and_middle(width, constraints, node_limit)
        nodes += used
        unresolved += capped
        if result is not None:
            suffix = (*result, final)
            reached = image
            for layer in suffix:
                reached = apply_layer(width, reached, layer)
            if reached != sorted_image:
                raise ValueError('The three-layer witness failed direct replay')
            return EndingResult(suffix, count, nodes, unresolved)
    return EndingResult(None, count, nodes, unresolved)
