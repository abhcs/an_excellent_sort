"""Verify a single eight-layer merger obligation shared by 206 D(18) starts."""

from argparse import ArgumentParser
from collections import defaultdict
import json
from pathlib import Path

from common_endpoint_merger import (
    ENDPOINTS, EXTRA, HIGH, LOW, MAJORITY_ROWS, ORDINARY, SYMMETRIC_ROWS, WIDTH,
    full_words, ordinary_words,
)
from common_merger_host_cover import SORTERS, align, census, replay_sorters
from diamond_classes import mapped_image
from preparation_image_cover import fastcore
from two_layer_cover import network


WITNESS = Path(__file__).with_name('results') / 'common-merger-majority-1449.json'


def check_fixed_alignment(data, accepted):
    """Every common core reaching a majority in either fixed alignment sorts."""
    reach = defaultdict(int)
    for i, projections in enumerate(data['witnesses'].values()):
        for _, _, shape in projections:
            reach[shape] |= 1 << i
    for size, required, row_count in ((945, SYMMETRIC_ROWS, 334), (1122, MAJORITY_ROWS, 374)):
        hosts = align(data, required)
        membership = defaultdict(int)
        for shape, (rows, _, _) in hosts.items():
            for word in rows:
                membership[word] |= reach[shape]
        majority = {word for word, cases in membership.items() if cases.bit_count() >= 206}
        if len(majority) != row_count or any(not (accepted >> word & 1) for word in majority):
            raise ValueError('The fixed-alignment limit for majority cores changed')
        print(f'The 1122-row control sorts all {3 * row_count} majority-frequency rows '
              f'in the fixed {size}-row alignment.')


def replay(*, fixed_alignments=False):
    proof = json.loads(WITNESS.read_text())
    data = census()
    if proof['cover_sha256'] != data['cover_sha256']:
        raise ValueError('The certificate describes a different cover')

    ordinary = frozenset(proof['ordinary'])
    original = ordinary_words(HIGH, LOW, ENDPOINTS, EXTRA) | set(MAJORITY_ROWS)
    if len(ordinary) != 483 or not original < ordinary:
        raise ValueError('The strengthened row family changed')
    sorted_chain = {(1 << WIDTH) - (1 << i) for i in range(WIDTH + 1)}
    if not sorted_chain <= full_words(ordinary):
        raise ValueError('The standardization requires the whole sorted chain')

    checked = set()
    for entry in proof['placements']:
        shape, order, dual = entry['shape'], entry['order'], entry['dual']
        if (not 0 <= shape < len(data['shapes']) or shape in checked
                or sorted(order) != list(range(ORDINARY)) or type(dual) is not bool):
            raise ValueError('Invalid relabelling of a projected two-layer image')
        ordinary_shape = list(data['shapes'][shape])
        ordinary_shape.remove(('S', '12'))
        image = fastcore.outputs(ORDINARY, network(tuple(ordinary_shape)))
        if not mapped_image(ordinary, order, dual) <= image:
            raise ValueError(f'The placement in shape {shape} omits a required row')
        checked.add(shape)
    covered = {case for case, projections in data['witnesses'].items()
               if any(shape in checked for _, _, shape in projections)}
    if len(covered) != 206 or covered != set(proof['cases']):
        raise ValueError('The placements do not cover the saved majority of the 411 starts')

    controls = replay_sorters()
    missed = tuple(sum(not (accepted >> word & 1) for word in ordinary) for accepted in controls.values())
    if missed != (15, 14):
        raise ValueError('The two saved mergers no longer separate the row families')
    print(f'Verified 1449 rows in signed projections of {len(covered)} starts via {len(checked)} shapes.')
    print('The 945- and 1122-row mergers fail on 15 and 14 ordinary words, respectively.')
    if fixed_alignments:
        check_fixed_alignment(data, controls['1122'])
    return dict(ordinary=sorted(ordinary), cases=sorted(covered))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--fixed-alignments', action='store_true', help='also check the previous alignments')
    parser.add_argument('--search-seconds', type=float, help='test the single shared merger with a time limit')
    args = parser.parse_args()
    if args.search_seconds is not None and args.search_seconds <= 0:
        parser.error('--search-seconds must be positive')
    core = replay(fixed_alignments=args.fixed_alignments)
    if args.search_seconds is not None:
        from common_merger_host_search import search

        controls = tuple(json.loads(SORTERS.read_text()).values())
        print(search((core,), controls, seconds=args.search_seconds, solver='cadical195', endgame=True,
                     rank_paths=True, paired_rank_paths=True, first_rank_paths=True, shared_ending=True))


if __name__ == '__main__':
    main()
