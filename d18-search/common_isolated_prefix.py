"""Replay a common partial seventeen-wire prefix for a majority of D(18) starts."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations, product
import json

from diamond_classes import fastcore, mapped_image
from isolated_pair_descent import COVER, CONTROL_NETWORKS, HERE, census, check_projection, isolated_pairs, project
from isolated_pair_lift import ordinary_order
from signed_landing_subsumption import (
    GUARD, column_image, contains_counts, count_profile, find_embedding, has_matching, pack,
)
from sparse_third_projections import read_records
from two_layer_cover import network, reflection, signature, type_step
from two_layer_profiles import accepted_inputs


WIDTH = 17
ISOLATED = (15, 16)
FIRST = ((0, 1), (3, 4), (5, 6), (7, 8), (9, 10), (11, 12), (13, 14))
REQUIRED = frozenset({(0, 2), (8, 9), (12, 14), ISOLATED})
FORBIDDEN = (7, 10)
ADDITIONAL_ABSENCES = frozenset({
    (1, 3), (1, 4), (1, 13), (4, 13), (5, 13), (6, 7), (6, 10), (6, 11), (10, 11),
})
OTHER_FREE_PAIRS = ((3, 4), (5, 6))


def placements(first, second, isolated):
    """Map a singleton contact and two disjoint pair contacts to the template."""
    singleton, = set(range(WIDTH)) - {wire for edge in first for wire in edge}
    contact = next((edge for edge in second if singleton in edge), None)
    if contact is None:
        return
    mate = {v: other for a, b in first for v, other in ((a, b), (b, a))}
    pivot = next(v for v in contact if v != singleton)
    dual = pivot > mate[pivot]
    high = {b for a, b in first} if not dual else {a for a, b in first}
    available = set(range(WIDTH)) - {singleton, pivot, mate[pivot], *isolated}
    eligible = tuple(edge for edge in second if set(edge) <= available)
    for edge in eligible:
        if len(high.intersection(edge)) != 1:
            continue
        mixed_high, = high.intersection(edge)
        mixed_low, = set(edge) - high
        blocked = {mixed_high, mixed_low, mate[mixed_high], mate[mixed_low]}
        for a, b in eligible:
            if a not in high or b not in high or blocked.intersection((a, b)):
                continue
            pair_low, pair_high = isolated if not dual else isolated[::-1]
            labels = {
                singleton: 2, pivot: 0, mate[pivot]: 1,
                mixed_high: 8, mate[mixed_high]: 7, mixed_low: 9, mate[mixed_low]: 10,
                a: 12, mate[a]: 11, b: 14, mate[b]: 13,
                pair_low: ISOLATED[0], pair_high: ISOLATED[1],
            }
            other = [pair for pair in first if set(pair).isdisjoint(labels)]
            for pair, (low, high_port) in zip(other, OTHER_FREE_PAIRS, strict=True):
                x, y = pair if not dual else pair[::-1]
                labels[x], labels[y] = low, high_port
            if set(labels.values()) != set(range(WIDTH)):
                raise ValueError('The partial prefix did not give a wire permutation')
            yield labels


def mapped_matching(layer, labels):
    return frozenset(tuple(sorted((labels[a], labels[b]))) for a, b in layer)


def equivalent_matchings(layer):
    """Exchange the two unmarked first pairs or the two pairs linked by 12–14."""
    unmarked = {3: 5, 4: 6, 5: 3, 6: 4}
    linked = {11: 13, 12: 14, 13: 11, 14: 12}
    for first_swap, second_swap in product(({}, unmarked), ({}, linked)):
        moves = first_swap | second_swap
        yield frozenset(tuple(sorted((moves.get(a, a), moves.get(b, b)))) for a, b in layer)


def coverage():
    raw = COVER.read_bytes()
    manifest = json.loads(COVER.with_suffix('.summary.json').read_text())
    starts = tuple(map(json.loads, raw.splitlines()))
    if len(starts) != 411 or sha256(raw).hexdigest() != manifest['sha256']:
        raise ValueError('The normalized eighteen-wire cover changed')

    results = Counter()
    strong = set()
    narrowed = set()
    for start in starts:
        prefix = tuple(tuple(map(tuple, layer)) for layer in start['layers'])
        if len(prefix[1]) != 8:
            continue
        results['tested'] += 1
        found = False
        for deleted in range(WIDTH + 1):
            first, second = project(prefix, deleted)
            if len(second) != 7:
                continue
            for pair in isolated_pairs((first, second)):
                for labels in placements(first, second, pair):
                    check_projection(prefix, deleted, (first, second))
                    if mapped_matching(first, labels) != set(FIRST) | {ISOLATED}:
                        raise ValueError('The projected first layer differs from the template')
                    moved = mapped_matching(second, labels) | {ISOLATED}
                    if not REQUIRED <= moved or len(moved) != 8 or set(FIRST) & moved:
                        raise ValueError('The projected second layer differs from the template')
                    found = True
                    if FORBIDDEN not in moved:
                        strong.add(start['case_id'])
                        for alternative in equivalent_matchings(moved):
                            if not REQUIRED <= alternative or FORBIDDEN in alternative:
                                raise ValueError('A relabelling changed the original template')
                            if ADDITIONAL_ABSENCES.isdisjoint(alternative):
                                narrowed.add(start['case_id'])
                                break
        if found:
            results['required edges'] += 1
    results['required edges and forbidden edge'] = len(strong)
    expected = {'tested': 267, 'required edges': 232, 'required edges and forbidden edge': 206}
    if results != expected:
        raise ValueError(f'The common partial prefix census changed: {dict(results)}')
    if narrowed != strong:
        raise ValueError('The additional absences lost an original covered start')
    print('Of 411 starts, 232 force the common partial prefix and the same 206 avoid all ten forbidden edges.')
    return narrowed


def four_edge_ceiling():
    """Bound transfer coverage when four ordinary layer-two edges are prescribed."""
    report = census()
    shapes = report['shapes']
    starts = [set() for _ in shapes]
    for case, projections in report['witnesses'].items():
        for _, _, index in projections:
            starts[index].add(case)

    covers = defaultdict(set)
    for shape, cases in zip(shapes, starts, strict=True):
        first, second = network(shape)
        for pair in isolated_pairs((first, second)):
            labels = {v: i for i, v in enumerate(v for v in range(WIDTH) if v not in pair)}
            ordinary_first = tuple((labels[a], labels[b]) for a, b in first if a in labels)
            for edges in combinations(second, 4):
                ordinary_second = tuple((labels[a], labels[b]) for a, b in edges)
                partial = signature(WIDTH - 2, ordinary_first, ordinary_second)
                covers[min(partial, reflection(partial))].update(cases)
    ceiling = max(map(len, covers.values()))
    if (len(covers), ceiling) != (156, 157):
        raise ValueError('The four-edge transfer ceiling changed')
    print('Prescribing four layer-two edges outside the deferred pair reaches at most 157 starts.')


def signed_projection(layers, deleted, sign):
    state = tuple(sign if wire == deleted else 0 for wire in range(WIDTH + 1))
    gates = iter(ordinary_order(layers, state))
    projected = []
    for layer in layers:
        size = sum(state[a] == state[b] == 0 for a, b in layer)
        projected.append(tuple(next(gates) for _ in range(size)))
        state = type_step(state, layer)
    if next(gates, None) is not None:
        raise ValueError('The signed restriction lost track of a comparison')
    return projected


def positive_networks():
    for source in CONTROL_NETWORKS:
        yield read_records(HERE.parent / source)['layers']
    for source in ('dobbelaere18-78-11.json', 'e18_4_d11.json'):
        layers = read_records(HERE / 'results' / source)['layers']
        for deleted in range(WIDTH + 1):
            for sign in (-1, 1):
                yield signed_projection(layers, deleted, sign)


def tail_controls():
    """Try the seven-pair image against the known tails in all wire orders."""
    rows = sorted(fastcore.outputs(WIDTH, (FIRST,)))
    if len(rows) != 3**7 * 2**3:
        raise ValueError('The first-layer image has the wrong size')
    source = column_image(rows, WIDTH)
    left_weight, left_columns = count_profile(source)
    weight_guard = pack((GUARD,) * (WIDTH + 1))
    column_guard = pack((GUARD,) * (2 * (WIDTH + 1)))
    checked = set()
    for layers in positive_networks():
        prefix, tail = layers[:-9], layers[-9:]
        accepted = frozenset(accepted_inputs(WIDTH, tail))
        if not fastcore.outputs(WIDTH, prefix) <= accepted:
            raise ValueError('The control tail rejects its own prefix')
        if accepted in checked:
            continue
        checked.add(accepted)
        table = column_image(sorted(accepted), WIDTH)
        for dual, target in ((False, table), (True, table.dual())):
            weight, columns = count_profile(target)
            if not contains_counts(left_weight, weight, weight_guard):
                continue
            domains = tuple(tuple(i for i, candidate in enumerate(columns)
                                  if contains_counts(value, candidate, column_guard))
                            for value in left_columns)
            if not has_matching(domains):
                continue
            embedding = find_embedding(source, target, domains)
            if embedding is not None:
                if not mapped_image(rows, embedding, dual) <= accepted:
                    raise ValueError('The candidate embedding failed a direct check')
                raise ValueError(f'A known tail sorts the seven-pair image: {embedding}, dual={dual}')
    if len(checked) != 56:
        raise ValueError('The known tail bank changed')
    print('None of 56 distinct nine-layer acceptance images contains the seven-pair image.')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--controls', action='store_true')
    args = parser.parse_args()
    coverage()
    four_edge_ceiling()
    if args.controls:
        tail_controls()


if __name__ == '__main__':
    main()
