#!/usr/bin/env python3
"""Count larger third matchings after static augmentation and sentinel screening."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import cache
import json
from multiprocessing import get_all_start_methods, get_context

from augmentation_cover import adjacency, independent_sets
from r0381_sparse_thirds import COVER, WIDTH, edge_bits, edges_in, fastcore, single_sentinel_scopes
from r0381_third_cover import FULL, augmentable_pairs


EXPECTED = (172_335_832, 6_853_847_263, 31_964_182_782, 4_838_237_579)
NO_SIX = {'n18-r0170', 'n18-r0381', 'n18-r0382'}


def census(case):
    image = fastcore.outputs(WIDTH, case['layers'])
    active = set(fastcore.nonredundant(WIDTH, image))
    neighbours = adjacency(active)
    safe = adjacency(augmentable_pairs(image, active))
    scopes = sorted(single_sentinel_scopes(case['layers']))
    bits = edge_bits(WIDTH)
    hits = {edge: sum(1 << i for i, scope in enumerate(scopes) if scope & bits[edge])
            for edge in active}
    unmet = (1 << len(scopes)) - 1

    @cache
    def count(free, needed):
        if not free:
            return int(needed == 0)
        a = (free & -free).bit_length() - 1
        rest = free ^ (1 << a)
        return sum(count(rest ^ (1 << b), needed & ~hits[a, b]) for b in edges_in(neighbours[a] & rest))

    results = []
    for size in range(6, 10):
        before = after = 0
        for idle in independent_sets(FULL, safe, WIDTH - 2 * size):
            free = FULL ^ idle
            before += count(free, 0)
            after += count(free, unmet)
        results.append((before, after))
    return case['case_id'], tuple(results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', action='append')
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    rows = list(map(json.loads, COVER.read_text().splitlines()))
    if args.case:
        wanted = set(args.case)
        rows = [row for row in rows if row['case_id'] in wanted]
        if len(rows) != len(wanted):
            parser.error('unknown case ID')
    method = 'fork' if 'fork' in get_all_start_methods() else 'spawn'
    with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context(method)) as pool:
        by_case = dict(pool.map(census, rows))
    totals = tuple(tuple(map(sum, zip(*(row[i] for row in by_case.values())))) for i in range(4))
    no_six = {case for case, counts in by_case.items() if counts[0][1] == 0}
    if not args.case and (totals != tuple((value, value) for value in EXPECTED) or no_six != NO_SIX):
        raise ValueError('The larger third-layer census changed')
    for size, (augmented, screened) in enumerate(totals, start=6):
        print(f'{size} comparisons. {augmented:,} labelled candidates after static augmentation. '
              f'{screened:,} survive the single-sentinel test.')
    if no_six:
        print('Cases with zero size-six candidates', ', '.join(sorted(no_six)))


if __name__ == '__main__':
    main()
