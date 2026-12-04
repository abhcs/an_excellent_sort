"""Refute prefix families specified by allowed comparisons, without scheduling them."""

import argparse
import json
from functools import cache
from itertools import combinations
from pathlib import Path

from extreme_wire_prefix import ending_rank_obstruction
from netsat import named_prefix, prefix_images
from prefix_compression import variable_tables
from rank_activity import bit_positions


def stationary_rows(width, comparators):
    """Every word in this image is fixed by every allowed comparator."""
    columns = variable_tables(width)
    rows = (1 << (1 << width)) - 1
    for a, b in comparators:
        if not 0 <= a < b < width:
            raise ValueError('Use standard comparators of the given width')
        rows &= ~columns[a] | columns[b]
    return frozenset(bit_positions(rows))


def stationary_edges(width, rows):
    return tuple((a, b) for a, b in combinations(range(width), 2)
                 if all(not (word >> a & 1 and not word >> b & 1) for word in rows))


def deterministic_transport(ordered, layers, placement):
    """Follow labels when every comparison has a fixed routing on the support."""
    tracks = list(placement)
    for layer in layers:
        for a, b in layer:
            left, right = tracks[a], tracks[b]
            if (left, right) in ordered:
                continue
            if (right, left) not in ordered:
                return None
            tracks[a], tracks[b] = right, left
    return tuple(tracks)


def ordinary_relations(layers, cut):
    return frozenset(tuple(gate) for layer in layers[:cut] for gate in layer)


def check_template(width, comparators, contacts, remaining, *, joint_limit=None):
    edges = set(comparators) | {(wire, width) for wire in contacts}
    rows = stationary_rows(width + 1, edges)
    proof = ending_rank_obstruction(width + 1, rows, remaining, True, joint_limit=joint_limit)
    return {
        'result': 'excluded' if proof is not None else 'inconclusive',
        'proof': proof,
        'stationary_rows': len(rows),
        'allowed_comparisons': len(stationary_edges(width + 1, rows)),
    }


def check_green():
    """Verify the exact image needed to transport the archived e18_4 proof."""
    width, layers = named_prefix('e18_4')
    rows = stationary_rows(width, ordinary_relations(layers, len(layers)))
    if rows != prefix_images(width, layers):
        raise ValueError('The Green reference image does not equal the stationary rows')
    return {'result': 'reference image verified', 'stationary_rows': len(rows),
            'allowed_comparisons': len(stationary_edges(width, rows))}


def check_starts(width, rows, placements, starts):
    ordered = frozenset(stationary_edges(width, rows))
    identity = list(range(width))
    if len(placements) != len(starts) or {row['case_id'] for row in starts} != placements.keys():
        raise ValueError('The placements must cover the entire two-layer census')
    for row in starts:
        placement = placements[row['case_id']]
        if sorted(placement) != identity or len(row['layers']) != 2:
            raise ValueError(f"Invalid placement or prefix for {row['case_id']}")
        if deterministic_transport(ordered, row['layers'], placement) is None:
            raise ValueError(f"An incomparable comparison occurs at {row['case_id']}")
    return len(starts)


def compatible_perfect_matchings(width, relations):
    neighbors = [0] * width
    for a, b in relations:
        neighbors[a] |= 1 << b
        neighbors[b] |= 1 << a

    @cache
    def count(free):
        if not free:
            return 1
        lowest = free & -free
        a = lowest.bit_length() - 1
        rest = free ^ lowest
        return sum(count(rest ^ (1 << b)) for b in bit_positions(neighbors[a] & rest))

    return count((1 << width) - 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('network', nargs='?', type=Path)
    parser.add_argument('--cut', type=int)
    parser.add_argument('--depth', type=int)
    parser.add_argument('--contacts', type=int, nargs='*', default=())
    parser.add_argument('--dual', action='store_true')
    parser.add_argument('--green', action='store_true')
    parser.add_argument('--start-cover', type=Path, help='check the stored placements against the complete D(18) cover')
    args = parser.parse_args()
    if args.green:
        print(json.dumps(check_green()))
        return
    if args.network is None or args.cut is None or args.depth is None:
        parser.error('supply a network, cut and depth, or --green')
    data = json.loads(args.network.read_text())
    width, layers = data['n'], data['layers']
    if not 0 <= args.cut <= len(layers) or args.depth <= args.cut:
        parser.error('the cut must be in the network and before the target depth')
    if args.dual:
        layers = [[(width - 1 - b, width - 1 - a) for a, b in layer] for layer in layers]
    comparators = ordinary_relations(layers, args.cut)
    result = check_template(width, comparators, args.contacts, args.depth - args.cut)
    if args.start_cover is not None:
        if result['result'] != 'excluded' or width != 17 or args.cut <= 2:
            parser.error('the cover replay requires a refuted 18-wire support at a cut after layer two')
        cover = Path(__file__).parent / 'prefixes' / 'complete18.jsonl'
        starts = [json.loads(line) for line in cover.read_text().splitlines()]
        if len(starts) != 411:
            raise ValueError('Expected the complete 411-start cover')
        placements = json.loads(args.start_cover.read_text())
        rows = stationary_rows(width + 1, comparators | {(wire, width) for wire in args.contacts})
        result['checked_starts'] = check_starts(width + 1, rows, placements, starts)
        result['compatible_perfect_matchings'] = compatible_perfect_matchings(
            width + 1, stationary_edges(width + 1, rows),
        )
    print(json.dumps(result))


if __name__ == '__main__':
    main()
