"""Replay counterexamples to the ordered rank-interval relaxation without SAT."""

from itertools import combinations, product
import gzip
import json
from pathlib import Path

from common_endpoint_merger import SYMMETRIC_ROWS, WIDTH, full_words
from common_merger_first_ranks import activity_intervals, rank_masks
from common_merger_host_cover import align, census, select
from netsat import apply_layers, sorted_mask
from rank_activity import bit_positions, rank_columns


WITNESSES = Path(__file__).with_name('results') / 'merger-rank-marginal-controls.json.gz'
DEPTH = 6


def check_matchings(layers, image):
    active = {(a, b) for a, b in combinations(range(WIDTH), 2)
              if any(row >> a & 1 and not row >> b & 1 for row in image)}
    previous = set()
    previous_wires = set()
    for t, layer in enumerate(layers):
        used = {wire for edge in layer for wire in edge}
        if (len(used) != 2 * len(layer)
                or any(not 0 <= a < b < WIDTH for a, b in layer)):
            raise ValueError('An interval control has an invalid matching')
        if t and (previous.intersection(layer)
                  or any({a, b}.isdisjoint(previous_wires) for a, b in layer)):
            raise ValueError('An interval control violates the layer-shift constraints')
        if not t:
            if not set(layer) <= active:
                raise ValueError('An interval control starts with a redundant comparison')
            for a, b in active:
                if used.isdisjoint((a, b)) and all(apply_layers((((a, b),),), row) in image for row in image):
                    raise ValueError('An interval control can safely add a first comparison')
        previous, previous_wires = set(layer), used
    for t in range(DEPTH - 3, DEPTH):
        for ranks in rank_masks(WIDTH, layers[t:]):
            lo, hi = next(bit_positions(ranks)), ranks.bit_length() - 1
            if ranks.bit_count() != hi - lo + 1:
                raise ValueError('An interval control violates the transported endgame')


def check_cut(cut, time, structural):
    reach = []
    for wire, domain in enumerate(cut):
        lo, hi = min(domain), max(domain)
        if wire not in domain or (WIDTH - hi) * (lo + 1) > 1 << (2 + time):
            raise ValueError('An interval control violates an anchor or a formula bound')
        mask = (1 << (hi + 1)) - (1 << lo)
        if mask & ~structural[wire]:
            raise ValueError('An interval control requires an absent structural route')
        reach.append(mask)
    for middle in range(WIDTH):
        for source in range(WIDTH):
            if reach[source] >> middle & 1:
                reach[source] |= reach[middle]
    for wire, domain in enumerate(cut):
        if any(not reach[rank] >> wire & 1 for rank in domain):
            raise ValueError('An interval incidence cannot occur in a permutation')


def check_transition(before, after, layer):
    used = {wire for edge in layer for wire in edge}
    if any(before[w] != after[w] for w in range(WIDTH) if w not in used):
        raise ValueError('An idle wire changed its attainable ranks')
    for a, b in layer:
        projections = tuple(set() for _ in range(4))
        for x, y in product(before[a], before[b]):
            low, high = sorted((x, y))
            if low != high and low in after[a] and high in after[b]:
                for seen, rank in zip(projections, (x, y, low, high), strict=True):
                    seen.add(rank)
        if projections != (before[a], before[b], after[a], after[b]):
            raise ValueError('A comparison lacks local support for one of its ranks')


def check_witness(host, witness):
    image = full_words(host['ordinary'])
    layers = tuple(tuple(map(tuple, layer)) for layer in witness['layers'])
    cuts = tuple(tuple(frozenset(range(lo, hi + 1)) for lo, hi in cut) for cut in witness['intervals'])
    if len(layers) != DEPTH or len(cuts) != DEPTH + 1 or any(len(cut) != WIDTH for cut in cuts):
        raise ValueError('Incorrect dimensions for a rank-interval control')
    check_matchings(layers, image)
    bounds = activity_intervals(WIDTH, image)
    mates = {a: b for edge in layers[0] for a, b in (edge, edge[::-1])}
    for t in range(2):
        for wire in range(WIDTH):
            mate = mates.get(wire, wire) if t else wire
            lo, hi = bounds[wire, mate]
            if cuts[t][wire] != set(range(lo, hi + 1)):
                raise ValueError('A rank-interval control has an inexact initial interval')
    if cuts[-1] != tuple(frozenset((wire,)) for wire in range(WIDTH)):
        raise ValueError('A rank-interval control does not end in singleton ranks')
    for t, cut in enumerate(cuts):
        check_cut(cut, t, rank_masks(WIDTH, layers[t:]))
    for t, layer in enumerate(layers):
        check_transition(cuts[t], cuts[t + 1], layer)
    columns, interval, _ = rank_columns(WIDTH, {apply_layers(layers[:2], value) for value in image})
    if all(cuts[2][wire] == set(range(lo, hi + 1))
           for wire, (lo, hi) in enumerate(map(interval, columns))):
        raise ValueError('The control is missing its second-layer interval discrepancy')
    term = (1 << 3) | (1 << 6) | (1 << 11)
    if not any(value & term == term and value.bit_count() <= 7 for value in image):
        raise ValueError('A host is missing the shared three-wire rank witness')
    row = witness['failing_row']
    if row not in image or apply_layers(layers, row) == sorted_mask(WIDTH, row.bit_count()):
        raise ValueError('The claimed unsorted row does not witness an abstraction gap')


def main():
    data = census()
    covered, bank, _ = select(data, align(data, SYMMETRIC_ROWS))
    witnesses = {row['shape']: row for row in json.loads(gzip.decompress(WITNESSES.read_bytes()))}
    if witnesses.keys() != {host['shape'] for host in bank}:
        raise ValueError('The rank-interval controls do not cover the selected hosts')
    for host in bank:
        check_witness(host, witnesses[host['shape']])
    print(f'Verified six-layer interval counterexamples for {len(bank)} hosts covering {covered} starts.')
    print('Every control diverges at layer two, and every host supplies the shared three-wire witness.')


if __name__ == '__main__':
    main()
