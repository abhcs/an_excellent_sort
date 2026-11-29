#!/usr/bin/env python3
"""Add two idle comparisons whose joint image is contained in the cut image."""

from functools import cache
from itertools import combinations
import json

from r0381_third_cover import (
    COVER, WIDTH, fastcore, pack_image, packed_augmentable_pairs, packed_layer, variable_tables,
)
from two_layer_path_shift import relabel_word


def shift(mask, distance):
    return mask << distance if distance >= 0 else mask >> -distance


def paired_augmentation(states, idle, active):
    """Find an oriented idle pair of comparisons that only augments jointly."""
    ones = variable_tables(WIDTH)

    @cache
    def inversion(a, b):
        distance = (1 << b) - (1 << a)
        swaps = states & ones[a] & ~ones[b]
        escaping = swaps & shift(~states, -distance)
        return swaps, distance, escaping

    for a in idle:
        for b in idle:
            if a == b or tuple(sorted((a, b))) not in active:
                continue
            swaps, distance, escaping = inversion(a, b)
            if not escaping:
                continue
            rest = [v for v in idle if v not in (a, b)]
            high = [v for v in rest if not escaping & ~ones[v]]
            low = [v for v in rest if not escaping & ones[v]]
            for c in high:
                for d in low:
                    if (c, d) <= (a, b) or tuple(sorted((c, d))) not in active:
                        continue
                    other, offset, other_escaping = inversion(c, d)
                    if not other_escaping or other_escaping & ~swaps:
                        continue
                    if not shift(swaps & other, distance + offset) & ~states:
                        return (a, b), (c, d)
    return None


def joint_third_augmentation(image):
    """Prepare the paired augmentation check for one two-layer image."""
    state = pack_image(image)
    active = set(fastcore.nonredundant(WIDTH, image))

    def witness(third):
        idle = sorted(set(range(WIDTH)) - {v for e in third for v in e})
        if len(idle) < 4:
            return None
        return paired_augmentation(packed_layer(state, third), idle, active)

    return witness


def fourth_augmentation_rules(image, legal, conflicts, *, targets=None):
    """Require an idle pair to be used when selected fourth comparisons make it augmentable."""
    active = set(fastcore.nonredundant(WIDTH, image))
    candidates = active if targets is None else active & targets
    packed = pack_image(image)
    fresh = candidates - packed_augmentable_pairs(packed, candidates)
    if not fresh:
        return []
    effects = {edge: packed_layer(packed, (edge,)) for edge in sorted(legal)}
    remaining = {}
    rules = []
    for edge, output in effects.items():
        disjoint = {pair for pair in fresh if not set(edge).intersection(pair)}
        adds = packed_augmentable_pairs(output, disjoint)
        rules.extend((pair, (edge,)) for pair in sorted(adds))
        remaining[edge] = disjoint - adds
    for a, b in combinations(effects, 2):
        if set(a).intersection(b) or (a, b) in conflicts:
            continue
        targets = remaining[a] & remaining[b]
        if targets:
            output = packed_layer(effects[a], (b,))
            rules.extend((pair, (a, b)) for pair in sorted(packed_augmentable_pairs(output, targets)))
    return rules


def main():
    examples = (
        ('n18-r0002', ((0, 4), (1, 5), (8, 12), (9, 16), (13, 17)), ((2, 6), (3, 7)), (2430, 1620)),
        ('n18-r0136', ((0, 3), (1, 5), (8, 12), (9, 14), (13, 16)), ((2, 4), (7, 6)), (3240, 2106)),
    )
    prefixes = {row['case_id']: row['layers'] for row in map(json.loads, COVER.read_text().splitlines())}
    for case, third, expected, sizes in examples:
        image = fastcore.outputs(WIDTH, prefixes[case])
        oriented = joint_third_augmentation(image)(third)
        if oriented != expected:
            raise ValueError(f'{case}: the joint addition changed')
        before = fastcore.apply_layer(WIDTH, image, third)
        order = list(range(WIDTH))
        for a, b in oriented:
            part = fastcore.apply_layer(WIDTH, before, (tuple(sorted((a, b))),))
            if a > b:
                order[a], order[b] = b, a
                part = {relabel_word(w, order) for w in part}
                order[a], order[b] = a, b
            if part <= before:
                raise ValueError(f'{case}: the single comparison already augments the image')
        for a, b in oriented:
            if a > b:
                order[a], order[b] = b, a
        larger = third + tuple(tuple(sorted(edge)) for edge in oriented)
        after = fastcore.apply_layer(WIDTH, image, larger)
        if (len(before), len(after)) != sizes or not {relabel_word(w, order) for w in after} <= before:
            raise ValueError(f'{case}: the larger third matching must have its image inside the original image')
        print(f'{case}. Adding {oriented} reduces the cut-three image from {len(before):,} '
              f'to {len(after):,} states.', flush=True)


if __name__ == '__main__':
    main()
