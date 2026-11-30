#!/usr/bin/env python3
"""Find the D(18) cover cases that share the sorted-block merger obligation."""

from itertools import combinations, product
import json

from r0381_block_merger import BLOCKS, CLOSED_MERGER_IDLES, THIRD, chain_product
from r0381_sparse_thirds import fourth_group, generators, validate_generators
from r0381_third_cover import COVER, WIDTH, augmentable_pairs, fastcore, single_sentinel_scopes, symmetry_group
from d17_fifth_intersection import edge_bits
from late_layer_rules import matchings


def components(prefix):
    by_wire = [frozenset({wire}) for wire in range(WIDTH)]
    for layer in prefix:
        for a, b in layer:
            merged = by_wire[a] | by_wire[b]
            for wire in merged:
                by_wire[wire] = merged
    return sorted(map(tuple, map(sorted, set(by_wire))))


def sorted_words(block):
    return {sum(1 << wire for wire in block[i:]) for i in range(len(block) + 1)}


def review(row, blocks):
    prefix = row['layers']
    image = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    choices = [[tuple(layer) for layer in matchings(list(block)) if set(layer) <= active]
               for block in blocks]
    merged = []
    for block, options in zip(blocks, choices, strict=True):
        mask = sum(1 << wire for wire in block)
        projected = {word & mask for word in image}
        target = sorted_words(block)
        candidates = [layer for layer in options
                      if set(fastcore.apply_layer(WIDTH, projected, layer)) == target]
        if not candidates:
            raise ValueError('A block has no sorting third matching')
        merged.extend(min(candidates, key=lambda layer: (len(layer), layer)))
    if set(fastcore.apply_layer(WIDTH, image, merged)) != chain_product():
        raise ValueError('The sorting third matching does not produce the chain product')

    bits = edge_bits(WIDTH)
    scopes = single_sentinel_scopes(prefix)
    total = viable = 0
    for parts in product(*choices):
        mask = sum(bits[edge] for layer in parts for edge in layer)
        total += 1
        viable += all(scope & mask for scope in scopes)
    return total, viable, tuple(sorted(merged))


def verify_idle_cover():
    """Check that the proved merger orbits cover every maximal size-eight idle pair."""
    _, root = symmetry_group()
    group = fourth_group(THIRD, root)
    image = chain_product()
    validate_generators(image, generators(group), group)
    augmentable = augmentable_pairs(image, set(fastcore.nonredundant(WIDTH, image)))
    maximal = set(combinations(range(WIDTH), 2)) - augmentable
    representatives = (*CLOSED_MERGER_IDLES, (2, 4), (1, 4))
    covered = set()
    for a, b in representatives:
        orbit = {tuple(sorted((order[a], order[b]))) for order, _ in group}
        if covered & orbit or not orbit <= maximal:
            raise ValueError('A proved idle orbit overlaps another or contains an augmentable pair')
        covered.update(orbit)
    if covered != maximal or (len(representatives), len(covered), len(augmentable)) != (13, 133, 20):
        raise ValueError('The proved idle orbits do not cover the size-eight merger')
    print('The 13 proved size-eight orbits cover all 133 nonaugmentable idle pairs.')


def main():
    verify_idle_cover()
    totals = [0, 0]
    for row in map(json.loads, COVER.read_text().splitlines()):
        prefix = row['layers']
        if {v for edge in prefix[0] for v in edge} != set(range(WIDTH)):
            raise ValueError('The first layer is not saturated')
        blocks = components(prefix)
        if any(len(block) > 4 for block in blocks):
            continue
        if tuple(blocks) != BLOCKS:
            raise ValueError('The small-component census changed')
        total, viable, third = review(row, blocks)
        totals[0] += total
        totals[1] += viable
        print(row['case_id'], total, viable, third)
    if totals != [496, 471]:
        raise ValueError('The internal-third merger census changed')
    print('The seven-layer merger exclusion applies to all 496 internal thirds, including 471 passing sentinel tests.')


if __name__ == '__main__':
    main()
