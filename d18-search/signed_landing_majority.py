"""Replay a shared eight-layer obligation from full same-landing images."""

from argparse import ArgumentParser
from functools import cache
import gzip
from hashlib import sha256
import json
from pathlib import Path

from diamond_classes import fastcore, mapped_image
from netsat import apply_layers, sorted_mask
from nine_wire_prefix_cover import COVER, WIDTH
from signed_landing_union import same_role_path_edges


ARCHIVE = Path(__file__).with_name('results') / 'signed-landing-majority.json.gz'
PROJECTED_WIDTH = WIDTH - 1
SORTED_CHAIN = frozenset(sorted_mask(PROJECTED_WIDTH, weight) for weight in range(WIDTH))


@cache
def first_image(first):
    return fastcore.outputs(WIDTH, (first,))


def landing_branches(prefix, edge, permutation, dual):
    """Project each possible sentinel origin into one fixed output layout."""
    first, second = prefix
    if edge not in same_role_path_edges(prefix):
        raise ValueError('The landing edge is missing from the alternating-path cover')
    high = edge[0] in {b for _, b in first}
    if dual != high:
        raise ValueError('The saved relabeling must use the low-sentinel orientation')
    landing = edge[high]
    below = (1 << landing) - 1
    for deleted in edge:
        inputs = frozenset(row for row in first_image(first) if bool(row >> deleted & 1) == high)
        image = fastcore.apply_layer(WIDTH, inputs, second)
        if any(bool(row >> landing & 1) != high for row in image):
            raise ValueError('The sentinel failed to reach the common port')
        compact = {(row & below) | ((row >> (landing + 1)) << landing) for row in image}
        transported = mapped_image(compact, permutation, dual)
        if not SORTED_CHAIN <= transported:
            raise ValueError('The relabeling lost a branch of the common sorted chain')
        yield frozenset(transported)


def replay(path=ARCHIVE):
    raw = COVER.read_bytes()
    starts = {row['case_id']: tuple(tuple(map(tuple, layer)) for layer in row['layers'])
              for line in raw.splitlines() if (row := json.loads(line))}
    saved = json.loads(gzip.decompress(path.read_bytes()))
    if len(starts) != 411 or sha256(raw).hexdigest() != saved['cover_sha256']:
        raise ValueError('The complete eighteen-wire cover changed')

    core = frozenset(saved['rows'])
    bundle = frozenset(saved['row_clause'])
    if len(core) != 762 or not SORTED_CHAIN <= core or len(bundle) != 2 or core & bundle:
        raise ValueError('The common rows or the additional clause changed')
    bank = {}
    for case, edge, permutation, dual in saved['placements']:
        if case in bank or sorted(permutation) != list(range(PROJECTED_WIDTH)) or type(dual) is not bool:
            raise ValueError('Invalid alignment for a full landing image')
        left, right = landing_branches(starts[case], tuple(edge), tuple(permutation), dual)
        rows = left | right
        if left == rows or right == rows or not core <= rows or not bundle & rows:
            raise ValueError(f'The row cover failed on {case}')
        bank[case] = rows
    if len(bank) != 206 or frozenset.intersection(*bank.values()) != core:
        raise ValueError('The common full-image intersection changed')
    probes = frozenset(saved['probes'])
    if len(probes) != 418 or probes & core or not probes <= frozenset.union(*bank.values()):
        raise ValueError('The saved probes are outside the aligned images')

    tail = tuple(tuple(map(tuple, layer)) for layer in saved['core_sorter'])
    if len(tail) != 8 or any(
        any(not 0 <= a < b < PROJECTED_WIDTH for a, b in layer)
        or len({wire for edge in layer for wire in edge}) != 2 * len(layer)
        for layer in tail
    ):
        raise ValueError('The core control must be eight standard matchings')
    if any(apply_layers(tail, word) != sorted_mask(PROJECTED_WIDTH, word.bit_count()) for word in core):
        raise ValueError('The control no longer sorts the common rows')
    if any(apply_layers(tail, word) == sorted_mask(PROJECTED_WIDTH, word.bit_count()) for word in bundle):
        raise ValueError('A witness row no longer rejects the core control')
    return core, bundle, bank, tail, probes


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--seconds', type=float, default=0,
                        help='Try the shared full-image obligation for this many solver seconds')
    args = parser.parse_args()
    core, bundle, bank, tail, probes = replay()
    print(f'{len(bank)} full landing images share {len(core)} rows and one of {sorted(bundle)}.')
    print('The eight-layer control sorts the intersection and fails on both extra rows.')
    if args.seconds:
        from common_merger_host_search import search

        hosts = tuple(dict(case=case, rows=rows) for case, rows in bank.items())
        result = search(hosts, (tail,), seconds=args.seconds, solver='cadical195',
                        endgame=True, interval_cuts=True, rank_paths=True,
                        host_first_intervals=True, initial_rows=tuple(sorted(core | probes | bundle)))
        print(result['outcome'])
        if 'layers' in result:
            print(json.dumps(dict(case=result['host']['case'], layers=result['layers'])))


if __name__ == '__main__':
    main()
