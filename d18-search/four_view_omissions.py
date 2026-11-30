#!/usr/bin/env python3
"""Verify compact signed-slice omission proofs."""

import argparse
from functools import reduce
import gzip
from hashlib import sha256
import json
from operator import and_, or_
from pathlib import Path
from tempfile import TemporaryDirectory

from r0381_block_merger import compile_token, replay_catalogues
from r0381_obligation_cover import map_image
from r0381_sparse_thirds import (
    CERTIFICATE, COVER, HERE, WIDTH, edge_bits, edges_in, fastcore, mapped_image, mate_constraints,
)
from r0381_third_cover import cube
from d17_fourth_compatibility import join, lift
from late_layer_rules import matchings
from signed_branch_replay import fixed_third_layers, read_fixed_third
from two_layer_cover import type_step
from two_real_graph import components


CASE = 'n18-r0047'
THIRD = ((0, 5), (1, 9), (2, 11), (4, 14), (15, 16))
FOURTH = ((0, 1), (2, 3), (4, 10), (5, 9), (6, 14), (7, 15), (8, 16), (11, 12))

# Cut-three real wires, positive wires, held pair orders, atlas reference,
# and the cut-four embedding in narrow wire order.
VIEWS = (
    ((1, 3, 6, 7, 8, 10, 11, 13, 14), (5, 9, 15, 16, 17), ((1, 11), (10, 13)),
     2, (1, 10, 6, 13, 3, 7, 12, 14, 8)),
    ((1, 2, 3, 6, 8, 9, 10, 14, 15), (5, 11, 13, 16, 17), ((1, 9), (14, 15)),
     4, (1, 5, 6, 8, 10, 15, 2, 14, 3)),
    ((1, 3, 6, 7, 8, 11, 13, 16, 17), (5, 9), ((1, 11), (16, 17)),
     3, (17, 16, 12, 1, 3, 14, 15, 8, 13)),
    ((1, 2, 3, 4, 6, 7, 8, 12, 15), (5, 9, 11, 13, 14, 16, 17), ((1, 3), (4, 6)),
     4, (6, 10, 3, 8, 11, 1, 15, 2, 7)),
)
MATES = {3: (13, 14), 7: (1, 6, 8, 10, 12), 15: (13, 14, 16, 17)}

CAPACITY_CASE = 'n18-r0198'
CAPACITY_THIRD = ((0, 10), (2, 12), (3, 8), (7, 13), (14, 16))
CAPACITY_FOURTH = ((0, 2), (1, 3), (4, 12), (5, 7), (6, 14), (8, 11), (9, 16), (10, 15), (13, 17))
CAPACITY_VIEWS = (
    ((1, 3, 4, 5, 6, 11, 15, 16, 17), (8, 13), ((3, 11), (15, 17)),
     3, (8, 3, 13, 15, 12, 7, 14, 1, 16)),
    ((1, 4, 5, 6, 11, 12, 15, 16, 17), (8, 13), ((12, 16), (15, 17)),
     3, (16, 12, 13, 15, 3, 7, 14, 4, 8)),
    ((1, 5, 6, 9, 11, 12, 13, 14, 15), (8, 16, 17), ((5, 13), (9, 11)),
     2, (7, 9, 6, 8, 3, 12, 13, 14, 15)),
)
CAPACITY_COMPONENTS = (
    ((1, 4, 13), (3, 7, 8, 12, 14, 16)),
    ((3, 7, 8, 12, 14, 16),),
)

TRIPLE_THIRD = ((0, 10), (2, 12), (3, 8), (7, 14), (13, 16))
TRIPLE_FOURTH = ((0, 9), (1, 3), (2, 13), (4, 7), (5, 10), (6, 12), (8, 11), (15, 16))
TRIPLE_VIEWS = (
    ((1, 3, 4, 5, 6, 7, 9, 15, 16), (8, 11, 14, 17), (),
     2, (1, 4, 15, 7, 10, 12, 3, 16, 9)),
    ((1, 4, 5, 7, 8, 9, 12, 15, 16), (11, 14, 17), ((1, 8),),
     2, (3, 4, 15, 7, 10, 9, 8, 16, 12)),
    ((1, 4, 5, 6, 7, 9, 12, 15, 16), (8, 11, 14, 17), (),
     2, (4, 6, 15, 12, 3, 10, 7, 16, 9)),
    ((1, 5, 6, 7, 8, 9, 12, 16, 17), (11, 14), ((1, 8), (16, 17)),
     2, (3, 16, 6, 17, 10, 7, 8, 12, 9)),
    ((1, 4, 5, 6, 7, 9, 11, 16, 17), (8, 14), ((9, 11), (16, 17)),
     2, (9, 16, 4, 17, 3, 10, 8, 7, 12)),
    ((1, 4, 5, 6, 9, 11, 12, 16, 17), (7, 8, 14), ((9, 11), (16, 17)),
     2, (9, 16, 6, 17, 3, 4, 8, 12, 10)),
)
TRIPLE_COMPONENTS = (
    ((1, 3, 4, 6, 7, 8, 9, 10, 12, 15, 16),),
    ((3, 4, 7, 9, 10, 12, 16),),
    ((3, 4, 7, 9, 10, 12, 16),),
)

PARTIAL_FOURTH = ((0, 10), (1, 8), (2, 13), (3, 14), (4, 7), (5, 12), (6, 11), (9, 16))
PARTIAL_COMPLETIONS = (PARTIAL_FOURTH, (*PARTIAL_FOURTH, (15, 17)))
PARTIAL_TRANSFERS = HERE / 'results' / 'r0381-partial-fourth-transfers.json'
PARTIAL_VIEWS = (
    ((4, 5, 7, 8, 10, 11, 13, 14, 16), (15, 17), ((7, 10), (13, 16)),
     ((10, 7, 16, 13, 12, 8, 11, 4, 14), (10, 7, 16, 13, 12, 8, 11, 4, 14))),
    ((4, 5, 7, 8, 10, 11, 14, 16, 17), (15,), ((7, 10), (14, 17)),
     ((10, 7, 17, 14, 12, 8, 11, 4, 16), (10, 7, 15, 14, 12, 8, 11, 4, 16))),
    ((0, 1, 2, 3, 7, 11, 14, 16, 17), (4, 5, 8, 10, 15), ((0, 1), (14, 17)),
     ((17, 14, 1, 0, 13, 4, 11, 3, 16), (15, 14, 1, 0, 13, 4, 11, 3, 16))),
)

EXCHANGED_TRACKS = (11, 14)
EXCHANGED_VIEWS = (
    ((4, 5, 6, 7, 8, 9, 11, 13, 16), (10, 15, 17), ((6, 8), (13, 16))),
    ((4, 5, 6, 7, 8, 9, 13, 14, 16), (10, 11, 15, 17), ((6, 8), (13, 16))),
)
EXCHANGED_FOURTHS = (
    (((0, 6), (1, 9), (2, 16), (3, 17), (5, 10), (7, 12), (8, 13)),
     40, (4, 5, 8, 16, 12, 6, 9, 13)),
    (((0, 6), (1, 9), (2, 13), (3, 17), (5, 10), (7, 12), (8, 16)),
     52, (6, 13, 8, 4, 5, 16, 12, 9)),
)
EXCHANGED_ROW_FOURTHS = (
    (((1, 14), (2, 6), (3, 12), (4, 9), (8, 17), (10, 11), (15, 16)),
     (6, 13, 4, 15, 5, 7, 8, 9), (10, 14)),
    (((0, 14), (1, 8), (2, 6), (3, 13), (5, 9), (10, 16), (11, 12), (15, 17)),
     (6, 13, 5, 10, 4, 7, 8, 9), (12, 14)),
    (((0, 8), (1, 14), (2, 6), (3, 13), (5, 9), (10, 16), (11, 12), (15, 17)),
     (6, 13, 5, 10, 4, 7, 8, 9), (12, 14)),
)


def signed_pair_fiber(real, positive, pairs):
    return {word for word in cube(real, sum(1 << v for v in positive))
            if all((word >> a & 1) <= (word >> b & 1) for a, b in pairs)}


def check_views(image, templates, fourth, records, references):
    projected = []
    for name, (real, positive, pairs, ref, dest) in enumerate(records, 1):
        fiber = signed_pair_fiber(real, positive, pairs)
        if not fiber <= image:
            raise ValueError(f'View {name} is absent from the cut-three image')
        signs = tuple(0 if v in real else 1 if v in positive else -1 for v in range(WIDTH))
        signs = type_step(signs, fourth)
        fixed = sum(1 << v for v, sign in enumerate(signs) if sign == 1)
        observed = set(fastcore.apply_layer(WIDTH, fiber, fourth))
        template = references.index(ref)
        narrow = fastcore.outputs(9, templates[template])
        if set(dest) != {v for v, sign in enumerate(signs) if sign == 0} or not any(
            observed == {fixed | word for word in mapped_image(narrow, dest, dual)}
            for dual in (False, True)
        ):
            raise ValueError(f'View {name} differs from its cut-four template')
        projected.append((template, dest))
    return projected


def verify_joint_omissions(views, atlas):
    if [(len(rows), min(mask.bit_count() for mask in rows)) for _, rows in atlas] != [
        (90, 4), (36, 4), (601, 3),
    ]:
        raise ValueError('The catalogue counts or comparison minima changed')

    constraints = mate_constraints(atlas)(views, include_bans=True)
    if constraints is None:
        raise ValueError('The four views have an isolated mandatory wire')
    _, banned = constraints
    mates = {v: tuple(w for w in range(WIDTH) if w != v
                      and not banned & edge_bits(WIDTH)[tuple(sorted((v, w)))]) for v in MATES}
    if mates != MATES:
        raise ValueError(f'The joint mate domains changed: {mates}')

    ref, dest = views[2]
    for mask in atlas[ref][1]:
        occupied = {dest[v] for edge, bit in edge_bits(9).items() if mask & bit for v in edge}
        if not {15, 16, 17} <= occupied:
            raise ValueError('View C no longer requires all three of its exclusive wires')
    ref, dest = views[3]
    if atlas[ref][0] & edge_bits(9)[tuple(sorted((dest.index(6), dest.index(10))))]:
        raise ValueError('The comparison 6–10 is effective in view D')
    print('Verified four signed cut-four images, their joint mate domains, '
          'the three compulsory wires in C, and the redundant pair in D.')


def verify_matching_capacity(views, atlas, expected_parts):
    constraints = mate_constraints(atlas)(views, include_bans=True)
    if constraints is None:
        raise ValueError('The capacity example closes by mates alone')
    _, banned = constraints
    counted = len(expected_parts)
    levels = [0] * counted
    required = 0
    for ref, dest in views[:counted]:
        _, choices = lift(*atlas[ref], dest, ambient=WIDTH)
        required += min(edges.bit_count() for edges, _ in choices)
        graph = reduce(or_, (edges for edges, _ in choices)) & ~banned
        for index in range(counted - 1, 0, -1):
            levels[index] |= levels[index - 1] & graph
        levels[0] |= graph

    ambient_edges = tuple(edge_bits(WIDTH))
    parts = []
    for graph in levels:
        graph_edges = (ambient_edges[i] for i in edges_in(graph))
        parts.append(tuple(tuple(part) for part in components(WIDTH, graph_edges) if len(part) > 1))
    bounds = [sum(len(part) // 2 for part in group) for group in parts]
    if tuple(parts) != expected_parts or required != 4 * counted or sum(bounds) >= required:
        raise ValueError(f'The capacity proof changed: {parts}, {required}')
    print(f'{len(views)} checked signed views give component capacities {bounds}. '
          f'The {counted} size-four requirements need a total of {required}.')


def verify_partial_fourth(proof, replay_cache):
    prefix, third = read_fixed_third(HERE / 'results' / 'r0381-11858-fixed-third.json')
    image = fastcore.outputs(WIDTH, [*prefix, third])
    references = (3,)
    with TemporaryDirectory(prefix='d18-partial-fourth-') as temporary:
        token = compile_token(Path(temporary), replay_cache=replay_cache)
        templates, atlas = replay_catalogues(token, proof['templates'], 2, 1, selection=references)
    if len(atlas[0][1]) != 36:
        raise ValueError('The partial-fourth catalogue changed')

    wire = 11
    incident = [(b if a == wire else a, bit) for (a, b), bit in edge_bits(WIDTH).items() if wire in (a, b)]
    domains = [set() for _ in PARTIAL_VIEWS]
    for choice, fourth in enumerate(PARTIAL_COMPLETIONS):
        records = [(real, positive, pairs, references[0], orders[choice])
                   for real, positive, pairs, orders in PARTIAL_VIEWS]
        views = check_views(image, templates, fourth, records, references)
        for domain, (ref, dest) in zip(domains, views, strict=True):
            _, rows = lift(*atlas[ref], dest, ambient=WIDTH)
            if not rows or any(not (used >> wire & 1) for _, used in rows):
                raise ValueError('A projected view lost its compulsory mate on wire 11')
            possible = reduce(or_, (mask for mask, _ in rows))
            domain.update(other for other, bit in incident if possible & bit)
    if set.intersection(*domains):
        raise ValueError('The partial fourth admits a common fifth mate on wire 11')
    mates = [sorted(domain) for domain in domains]
    print(f'Target 11858. Three signed views require a mate for wire 11. '
          f'Their domains {mates} have empty intersection in both fourths.')


def verify_partial_fourth_transfers():
    sources = [signed_pair_fiber(real, positive, pairs) for real, positive, pairs, _ in PARTIAL_VIEWS]
    children = [(fourth, [fastcore.apply_layer(WIDTH, source, fourth) for source in sources])
                for fourth in PARTIAL_COMPLETIONS]
    transfers = set()
    active_completions = 0
    for name, layers, order, dual in json.loads(PARTIAL_TRANSFERS.read_text()):
        prefix, third = fixed_third_layers(layers)
        order = tuple(order)
        key = (*prefix, third, order, dual)
        if (any(type(wire) is not int for wire in order) or sorted(order) != list(range(WIDTH))
                or type(dual) is not bool or key in transfers):
            raise ValueError(f'Invalid or repeated partial-fourth transfer for {name}')
        image = fastcore.outputs(WIDTH, [*prefix, third])
        active = set(fastcore.nonredundant(WIDTH, image))
        placed = [map_image(source, order, dual) for source in sources]
        if any(not source <= image for source in placed):
            raise ValueError(f'Missing cut-three support for {name}')
        for fourth, outputs in children:
            mapped_fourth = tuple(sorted(tuple(sorted((order[a], order[b]))) for a, b in fourth))
            active_completions += all(edge in active for edge in mapped_fourth)
            route = list(order)
            for a, b in fourth:
                if (order[a] > order[b]) != dual:
                    route[a], route[b] = route[b], route[a]
            for source, output in zip(placed, outputs, strict=True):
                if fastcore.apply_layer(WIDTH, source, mapped_fourth) != map_image(output, tuple(route), dual):
                    raise ValueError(f'A routed fourth changes a catalogue view for {name}')
        transfers.add(key)
    print(f'Checked the three-view obstruction on both fourths in each of {len(transfers)} signed transfers.')
    print(f'{active_completions} transferred fourths consist entirely of nonredundant comparisons.')


def verify_exchanged_tracks(proof, replay_cache):
    prefix, third = read_fixed_third(HERE / 'results' / 'r0381-11858-fixed-third.json')
    image = fastcore.outputs(WIDTH, [*prefix, third])
    references = tuple(ref for _, ref, _ in EXCHANGED_FOURTHS)
    with TemporaryDirectory(prefix='d18-exchanged-tracks-') as temporary:
        token = compile_token(Path(temporary), replay_cache=replay_cache)
        templates, atlas = replay_catalogues(token, proof['templates'], 2, 1, selection=references)

    exchange = set(EXCHANGED_TRACKS)
    common = set(EXCHANGED_VIEWS[0][0]) & set(EXCHANGED_VIEWS[1][0])
    real, positive, pairs = EXCHANGED_VIEWS[0]
    product = signed_pair_fiber((*real, EXCHANGED_TRACKS[1]), positive,
                                (*pairs, EXCHANGED_TRACKS[::-1]))
    if len(product) != 432 or product != set.union(*(signed_pair_fiber(*view) for view in EXCHANGED_VIEWS)):
        raise ValueError('The two signed views do not cover the sorted-pair product')
    total = 0
    for partial, ref, common_order in EXCHANGED_FOURTHS:
        free = set(range(WIDTH)) - {wire for edge in partial for wire in edge}
        if not exchange <= free:
            raise ValueError('A prescribed fourth comparison uses an exchanged track')
        completions = 0
        for rest in matchings(sorted(free)):
            if any(set(edge) & exchange and set(edge) & common for edge in rest):
                continue
            fourth = tuple(sorted((*partial, *rest)))
            tracks = EXCHANGED_TRACKS[::-1] if EXCHANGED_TRACKS in rest else EXCHANGED_TRACKS
            records = [(*view, ref, (*common_order, track))
                       for view, track in zip(EXCHANGED_VIEWS, tracks, strict=True)]
            views = check_views(image, templates, fourth, records, references)
            required, mates = [], []
            for (index, order), track in zip(views, tracks, strict=True):
                _, rows = lift(*atlas[index], order, ambient=WIDTH)
                if not rows:
                    raise ValueError('The exchanged-track catalogue is empty')
                required.append(reduce(and_, (occupied for _, occupied in rows)))
                possible = reduce(or_, (mask for mask, _ in rows))
                mates.append({b if a == track else a for (a, b), bit in edge_bits(WIDTH).items()
                              if track in (a, b) and possible & bit})
            for i, track in enumerate(tracks):
                if (not required[i] >> track & 1 or not mates[i] or not mates[i] <= set(common_order) or
                        any(not required[1 - i] >> mate & 1 for mate in mates[i])):
                    raise ValueError('An exchanged track can avoid the shared compulsory wires')
            completions += 1
        if completions != 6:
            raise ValueError('The seven-comparison family has a different number of completions')
        total += completions
    print(f'Two catalogue copies exclude all {total} checked completions of the two partial fourths.')


def exchanged_track_catalogue(scope, rows, track):
    """Join two nine-wire copies with one distinct track and eight shared wires."""
    first = tuple(range(9))
    second = (*first[:track], 9, *first[track + 1:])
    views = [lift(scope, rows, order, ambient=10) for order in (first, second)]
    joined_scope, joined_rows = join(views, sum(edge_bits(10).values()))
    return joined_scope, tuple(sorted(mask for mask, _ in joined_rows))


def fourth_active_track_masks(rows):
    """Ten-track usage masks under which some joined fifth row can occur."""
    edges = tuple(edge_bits(10))
    allowed = [False] * (1 << 10)
    for row in rows:
        covers = {0}
        for edge in edges_in(row):
            covers = {mask | 1 << wire for mask in covers for wire in edges[edge]}
        for mask in covers:
            allowed[mask] = True
    for wire in range(10):
        bit = 1 << wire
        for mask in range(bit, len(allowed)):
            if mask & bit and allowed[mask ^ bit]:
                allowed[mask] = True
    return allowed


def verify_exchanged_row_join(proof, replay_cache):
    prefix, third = read_fixed_third(HERE / 'results' / 'r0381-11858-fixed-third.json')
    image = fastcore.outputs(WIDTH, [*prefix, third])
    references = (2,)
    with TemporaryDirectory(prefix='d18-exchanged-rows-') as temporary:
        token = compile_token(Path(temporary), replay_cache=replay_cache)
        templates, atlas = replay_catalogues(token, proof['templates'], 2, 1, selection=references)

    scope, rows = atlas[0]
    if len(rows) != 90 or all(row & edge_bits(9)[4, 5] for row in rows):
        raise ValueError('The original catalogue row domains changed')
    joined_scope, joined_rows = exchanged_track_catalogue(scope, rows, track=8)
    forced = edge_bits(10)[4, 5]
    if len(joined_rows) != 18 or any(not row & forced for row in joined_rows):
        raise ValueError('The two exchanged-track copies have a different common requirement')
    track_masks = fourth_active_track_masks(joined_rows)
    local_edges = tuple(edge_bits(10))
    endpoints = [tuple((1 << a) | (1 << b) for a, b in (local_edges[i] for i in edges_in(row)))
                 for row in joined_rows]
    if any(accepted != any(all(usage & edge for edge in row) for row in endpoints)
           for usage, accepted in enumerate(track_masks)):
        raise ValueError('The fourth-track table disagrees with direct row filtering')

    for fourth, common_order, tracks in EXCHANGED_ROW_FOURTHS:
        records = [(*view, references[0], (*common_order, track))
                   for view, track in zip(EXCHANGED_VIEWS, tracks, strict=True)]
        check_views(image, templates, fourth, records, references)
        used = {wire for edge in fourth for wire in edge}
        if {common_order[4], common_order[5]} & used:
            raise ValueError('The forced fifth comparison can no longer shift into the fourth')
        order = (*common_order, *tracks)
        usage = sum(1 << slot for slot, wire in enumerate(order) if wire in used)
        _, lifted = lift(joined_scope, joined_rows, order, ambient=WIDTH)
        allowed = sum(bit for edge, bit in edge_bits(WIDTH).items() if set(edge) & used)
        if track_masks[usage] or any(mask & ~allowed == 0 for mask, _ in lifted):
            raise ValueError('An exchanged-track row survives the fourth-idle rule')
    print(f'The joined catalogue has 18 rows, all forcing the same edge. '
          f'That edge excludes {len(EXCHANGED_ROW_FOURTHS)} normalized fourths.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    proof_mode = parser.add_mutually_exclusive_group()
    proof_mode.add_argument('--two-view-capacity', action='store_true', help='verify the two-view proof for n18-r0198')
    proof_mode.add_argument('--three-view-capacity', action='store_true',
                            help='verify the three-view proof for n18-r0198')
    proof_mode.add_argument('--partial-fourth', action='store_true',
                            help='verify the common mate obstruction for two 11858 fourths')
    proof_mode.add_argument('--partial-fourth-transfers', action='store_true',
                            help='verify the common mate obstruction and its signed transfers')
    proof_mode.add_argument('--exchanged-tracks', action='store_true',
                            help='check two fourth families with exchanged compulsory tracks')
    proof_mode.add_argument('--exchanged-row-join', action='store_true',
                            help='check a comparison forced by joining two exchanged-track copies')
    parser.add_argument('--narrow-replay-cache', type=Path, metavar='DIR',
                        help='reuse completed narrow catalogue proofs from this directory')
    args = parser.parse_args()
    if args.exchanged_tracks or args.exchanged_row_join:
        with gzip.open(CERTIFICATE, 'rt') as stream:
            proof = json.load(stream)
        verify = verify_exchanged_tracks if args.exchanged_tracks else verify_exchanged_row_join
        verify(proof, args.narrow_replay_cache)
        return
    if args.partial_fourth or args.partial_fourth_transfers:
        with gzip.open(CERTIFICATE, 'rt') as stream:
            verify_partial_fourth(json.load(stream), args.narrow_replay_cache)
        if args.partial_fourth_transfers:
            verify_partial_fourth_transfers()
        return
    if args.three_view_capacity:
        case, third, fourth, records = CAPACITY_CASE, TRIPLE_THIRD, TRIPLE_FOURTH, TRIPLE_VIEWS
        expected_parts = TRIPLE_COMPONENTS
    elif args.two_view_capacity:
        case, third, fourth, records = CAPACITY_CASE, CAPACITY_THIRD, CAPACITY_FOURTH, CAPACITY_VIEWS
        expected_parts = CAPACITY_COMPONENTS
    else:
        case, third, fourth, records = CASE, THIRD, FOURTH, VIEWS
        expected_parts = ()
    references = tuple(sorted({ref for _, _, _, ref, _ in records}))
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    cover = COVER.read_bytes()
    if sha256(cover).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    prefix = next(row['layers'] for row in map(json.loads, cover.splitlines()) if row['case_id'] == case)
    image = fastcore.outputs(WIDTH, [*prefix, third])
    with TemporaryDirectory(prefix='d18-omissions-') as temporary:
        token = compile_token(Path(temporary), replay_cache=args.narrow_replay_cache)
        templates, atlas = replay_catalogues(token, proof['templates'], 2, 3, selection=references)
    views = check_views(image, templates, fourth, records, references)
    if expected_parts:
        verify_matching_capacity(views, atlas, expected_parts)
    else:
        verify_joint_omissions(views, atlas)


if __name__ == '__main__':
    main()
