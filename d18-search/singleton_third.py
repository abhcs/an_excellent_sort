#!/usr/bin/env python3
"""Check the singleton third-layer rule on all saturated D(18) prefixes."""

from concurrent.futures import ProcessPoolExecutor
from itertools import combinations
import json
from multiprocessing import get_all_start_methods, get_context

from r0381_third_cover import COVER, WIDTH, fastcore, single_sentinel_scopes
from d17_fifth_intersection import edge_bits


def hidden_wires(prefix):
    first, second = prefix
    lower = {a for a, _ in first}
    upper = {b for _, b in first}
    return {b for a, b in second if a in lower and b in lower} | {
        a for a, b in second if a in upper and b in upper}


def replay(row):
    prefix = row['layers']
    hidden = hidden_wires(prefix)
    scopes = single_sentinel_scopes(prefix)
    active = fastcore.nonredundant(WIDTH, fastcore.outputs(WIDTH, prefix))
    bits = edge_bits(WIDTH)
    surviving = {edge for edge in active if all(scope & bits[edge] for scope in scopes)}
    if surviving != set(combinations(sorted(hidden), 2)):
        raise ValueError(f"The singleton rule disagrees with the replay for {row['case_id']}")
    return len(active), len(surviving)


def main():
    rows = list(map(json.loads, COVER.read_text().splitlines()))
    method = 'fork' if 'fork' in get_all_start_methods() else 'spawn'
    with ProcessPoolExecutor(max_workers=5, mp_context=get_context(method)) as pool:
        counts = list(pool.map(replay, rows, chunksize=2))
    print(f'{len(rows)} cover cases, {sum(not live for _, live in counts)} without a surviving singleton')
    print(f'{sum(live for _, live in counts):,} of {sum(active for active, _ in counts):,} singleton '
          'third matchings survive the single-sentinel test')


if __name__ == '__main__':
    main()
