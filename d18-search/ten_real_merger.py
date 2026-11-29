#!/usr/bin/env python3
"""Verify the next-matching rule for ten-real fibers with four sorted pairs."""

from functools import cache
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from nine_wire_merge_atlas import merge_catalogue
from r0381_sparse_thirds import (
    COVER, HAND, HERE, WIDTH, edge_bits, fastcore, image_lookup, mate_constraints, nonredundant_mask,
    signed_prefix_view, suffix_matchings,
)
from signed_fourth_cover import matching_slices


FIRST = ((0, 1), (2, 3), (4, 5), (6, 7))
CYCLE = ((0, 2), (1, 5), (3, 7), (4, 6), (8, 9))
TEMPLATE = (((1, 2), (3, 4), (5, 6)), ((0, 4), (2, 6), (3, 5), (7, 8)))
CYCLE_ROWS = (134_758_416, 135_274_512)
CASE = 'n18-r0010'
THIRD = ((1, 5), (3, 11), (7, 13), (9, 15), (14, 17))
FOURTH = ((0, 1), (2, 3), (4, 11), (5, 6), (7, 12), (8, 13), (9, 16), (10, 15))
EXAMPLE = (
    (87_862, 174_152, ((4, 5), (8, 10), (9, 16), (12, 14))),
    (71_606, 190_536, ((4, 5), (7, 12), (8, 10), (9, 16))),
)
BASIC_PAIRINGS = (((0, 1), (2, 3)), ((0, 2), (1, 3)), ((0, 3), (1, 2)))
BITS = edge_bits(WIDTH)
FULL = (1 << WIDTH) - 1


def role_groups(real, pairs):
    low, high = (sum(1 << pair[i] for pair in pairs) for i in range(2))
    return low, high, real ^ low ^ high


def matching_rows(real, pairs):
    """Lift the three aligned pairings of the four runs to physical wires."""
    singles = role_groups(real, pairs)[2]
    singleton = tuple(v for v in range(WIDTH) if singles >> v & 1)
    fixed = BITS[singleton]
    return tuple(fixed | sum(BITS[tuple(sorted((pairs[i][role], pairs[j][role])))]
                             for i, j in pairing for role in (0, 1))
                 for pairing in BASIC_PAIRINGS)


def ten_real_obstruction(views, *, previous=None):
    """Return a contradiction from ten-real products and an optional layer shift."""
    products = set()
    parts = [FULL]
    required = 0
    for real, _, pairs in views:
        if len(pairs) < 4:
            return 'pair-count'
        if (real, pairs) in products:
            continue
        products.add((real, pairs))
        required |= real
        for group in role_groups(real, pairs):
            parts = [part for old in parts for part in (old & group, old & ~group) if part]
        if any(part & required and part.bit_count() % 2 for part in parts):
            return 'odd-cell'
    if not products:
        return None

    blocks = {v: part for part in parts for v in range(WIDTH) if part >> v & 1}
    used = None if previous is None else {v for edge in previous for v in edge}
    allowed = sum(bit for (a, b), bit in BITS.items() if blocks[a] == blocks[b]
                  and (used is None or a in used or b in used))
    domains = []
    for real, pairs in sorted(products):
        incident = sum(bit for (a, b), bit in BITS.items() if real & ((1 << a) | (1 << b)))
        rows = tuple(row for row in matching_rows(real, pairs) if not row & ~allowed)
        if not rows:
            return 'pairing'
        domains.append((incident, rows))
    domains.sort(key=lambda entry: len(entry[1]))

    @cache
    def join(index, chosen):
        if index == len(domains):
            return True
        incident, rows = domains[index]
        return any(not chosen & incident & ~row and join(index + 1, chosen | row) for row in rows)

    return None if join(0, 0) else 'pairing'


def check_cycle(token):
    # Two opposite sentinels on the same input lead to this one narrow catalogue.
    rows = suffix_matchings(token, 9, TEMPLATE)
    if rows != CYCLE_ROWS:
        raise ValueError('The two-row cycle catalogue changed')
    atlas = [(nonredundant_mask(9, fastcore.outputs(9, TEMPLATE)), rows)]
    locate = image_lookup([TEMPLATE], allow_missing=True)
    views = [signed_prefix_view((FIRST, CYCLE), (sign,) + (0,) * 9, locate) for sign in (-1, 1)]
    if any(view is None for view in views) or mate_constraints(atlas)(views) is not None:
        raise ValueError('The two signed views no longer rule out the cycle')


def check_example(counter):
    prefix = next(row['layers'] for row in map(json.loads, COVER.read_text().splitlines())
                  if row['case_id'] == CASE)
    image = fastcore.outputs(WIDTH, [*prefix, THIRD, FOURTH])
    views = list(matching_slices(counter, image, 4, oriented=True, width=10))
    if not set(EXAMPLE).issubset(views) or ten_real_obstruction(EXAMPLE) != 'odd-cell':
        raise ValueError('The odd intersection witness changed')


def main():
    with TemporaryDirectory(prefix='d18-ten-real-') as temporary:
        directory = Path(temporary)
        token = directory / 'tokcore2'
        counter = directory / 'signed-fibers'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(token)], check=True)
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'nine_real_fibers.cpp'),
                        '-o', str(counter)], check=True)
        merge_catalogue(token, 3, 2)
        check_cycle(token)
        check_example(counter)
    print(f'Verified the three-pair catalogue, the two-view cycle exclusion, and the {CASE} witness.')


if __name__ == '__main__':
    main()
