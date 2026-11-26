#!/usr/bin/env python3
"""Find the D(18) cover cases that share the sorted-block merger obligation."""

from itertools import product
import json

from r0381_block_merger import BLOCKS, chain_product
from r0381_third_cover import COVER, WIDTH, fastcore, single_sentinel_scopes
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


def main():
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
        print(row['case_id'], total, viable, third)


if __name__ == '__main__':
    main()
