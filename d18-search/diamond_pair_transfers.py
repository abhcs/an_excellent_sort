"""Replay local transfers on two diamond components and an isolated first pair."""

import argparse
from collections import Counter
from itertools import combinations, permutations, product
import json
from tempfile import TemporaryDirectory

from augmentation_cover import adjacency, third_symmetries
from block_merger_transfer import components
from dense_third_switches import checked_switches, compile_switch_counter
from perfect_third_transfers import closed_transfers, isolated_pair_transfers, open_transfers, symmetry_patterns
from r0381_obligation_cover import COVER, WIDTH, fastcore, layers_key, map_image
from sparse_third_descent import compile_counter, count_unions, request
from two_layer_path_shift import earlier_cover_targets, verified_third_transfer


LOCAL_FIRST = ((0, 1), (2, 3), (4, 5), (6, 7), (8, 9))
LOCAL_SECOND = ((0, 3), (1, 2), (4, 7), (5, 6))
REWRITES = (
    (
        ((1, 6), (2, 8), (4, 9)),
        ((0, 2), (1, 4), (3, 7), (5, 8), (6, 9)),
        ((0, 8), (2, 3), (5, 7)),
        (4, 5, 2, 9, 7, 1, 0, 8, 6, 3),
    ),
    (
        ((1, 5), (2, 8), (3, 6), (4, 9)),
        ((0, 2), (1, 4), (3, 6), (5, 8), (7, 9)),
        ((0, 9), (1, 3), (2, 7), (6, 8)),
        (4, 1, 2, 5, 7, 0, 3, 9, 6, 8),
    ),
)
DIAMOND = frozenset((0, 4, 8, 12, 13, 14, 15))


def occupied(layer):
    return {wire for edge in layer for wire in edge}


def verify_local_proofs():
    base = fastcore.outputs(10, (LOCAL_FIRST, LOCAL_SECOND))
    sizes = []
    for pattern, second, third, order in REWRITES:
        old = fastcore.apply_layer(10, base, pattern)
        new = fastcore.outputs(10, (LOCAL_FIRST, second, third))
        if (sorted(order) != list(range(10)) or len(second) != 5 or len(pattern) != len(third)
                or {order[wire] for wire in occupied(third)} != occupied(pattern)
                or not map_image(new, order, False) < old):
            raise ValueError('A two-diamond rewrite fails the narrow image check')
        sizes.append((len(old), len(new)))
    return sizes


def diamond_orders(image, blocks):
    """Find block orders with the two lower wires followed by the two upper wires."""
    diamonds = []
    for block in blocks:
        if len(block) != 4:
            continue
        mask = sum(1 << wire for wire in block)
        projection = {word & mask for word in image}
        if len(projection) != len(DIAMOND):
            continue
        for low in combinations(block, 2):
            order = (*low, *(wire for wire in block if wire not in low))
            if map_image(DIAMOND, order, False) == projection:
                diamonds.append(order)
                break
    return diamonds


def embed(layer, order):
    return tuple(sorted(tuple(sorted((order[a], order[b]))) for a, b in layer))


def output_positions(pattern, layout):
    positions = list(layout)
    for a, b in pattern:
        if positions[a] > positions[b]:
            positions[a], positions[b] = positions[b], positions[a]
    return positions


def transfers(prefix, name, image, active):
    """Check all placements of the two narrow certificates into one wide prefix."""
    blocks = components(prefix)
    diamonds = diamond_orders(image, blocks)
    pairs = set(blocks).intersection(prefix[0])
    if len(diamonds) < 2 or not pairs:
        return
    found = set()
    for first, second in combinations(diamonds, 2):
        for pair in sorted(pairs):
            wires = tuple(sorted((*first, *second, *pair)))
            outside = [{edge for edge in layer if set(edge).isdisjoint(wires)} for layer in prefix]
            new_first = tuple(sorted(outside[0] | set(embed(LOCAL_FIRST, wires))))
            at_one = fastcore.outputs(WIDTH, (new_first,))
            earlier_case, target = earlier_cover_targets(new_first, at_one, name)
            for pattern, revision, third, order in REWRITES:
                new_second = tuple(sorted(outside[1] | set(embed(revision, wires))))
                if earlier_case(new_second) is None or (earlier := target(new_second)) is None:
                    continue
                new_third = embed(third, wires)
                for left, right in ((first, second), (second, first)):
                    for swaps in product((False, True), repeat=4):
                        sides = (left[:2], left[2:], right[:2], right[2:])
                        layout = tuple(wire for side, swap in zip(sides, swaps, strict=True)
                                       for wire in (side[::-1] if swap else side)) + pair
                        chosen = embed(pattern, layout)
                        if chosen in found or not active.issuperset(chosen):
                            continue
                        positions = output_positions(pattern, layout)
                        port_map = tuple(wires.index(positions[wire]) for wire in order)
                        destination, _, _, placement = verified_third_transfer(
                            image, chosen, earlier, new_second, new_third, wires, port_map,
                        )
                        found.add(chosen)
                        yield chosen, (destination, (new_first, new_second, new_third), placement)


def audit(switch_counter, union_counter, rows):
    requests = []
    inputs = []
    for row in rows:
        name, prefix = row['case_id'], layers_key(row['layers'])
        sizes = Counter(map(len, components(prefix)))
        if sizes[2] == 0 or sizes[4] < 2:
            continue
        image = fastcore.outputs(WIDTH, prefix)
        active = set(fastcore.nonredundant(WIDTH, image))
        new = dict(transfers(prefix, name, image, active))
        if not new:
            continue
        group = third_symmetries(image)
        singles = dict(isolated_pair_transfers(prefix, name, image, active))
        allowed = active - {edge for (edge,) in symmetry_patterns(singles, group)}
        prior = dict(closed_transfers(prefix, name, image, active))
        prior.update(open_transfers(prefix, name, image, active))
        prior.update(isolated_pair_transfers(prefix, name, image, active, crossed=True))
        switches, _ = checked_switches(switch_counter, prefix, image, active, (), after_replacements=False)
        graphs = set()
        for pattern in new:
            if allowed.issuperset(pattern):
                used = occupied(pattern)
                forced = set(pattern) | {edge for edge in allowed if used.isdisjoint(edge)}
                graphs.add(tuple(adjacency(forced)))
        if graphs:
            requests.append(request(len(inputs), sorted(graphs), group, set(prior) | set(switches)))
            inputs.append((name, len(new), Counter(row[0] for row in new.values())))
    for (name, patterns, destinations), (_, _, _, _, labels, classes) in zip(
        inputs, count_unions(union_counter, requests), strict=True,
    ):
        yield dict(case=name, patterns=patterns, destinations=dict(destinations),
                   labelled_transfers=labels, class_transfers=classes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', action='append')
    args = parser.parse_args()
    rows = list(map(json.loads, COVER.read_bytes().splitlines()))
    if args.case:
        rows = [row for row in rows if row['case_id'] in args.case]
        if len(rows) != len(set(args.case)):
            parser.error('An unknown case was requested')
    print('Checked local image sizes', verify_local_proofs(), flush=True)
    with TemporaryDirectory(prefix='d18-diamond-pair-') as temporary:
        records = list(audit(compile_switch_counter(temporary), compile_counter(temporary), rows))
    for row in records:
        print(json.dumps(row))
    print(json.dumps({'starts': len(records),
                      **{field: sum(row[field] for row in records)
                         for field in ('patterns', 'labelled_transfers', 'class_transfers')}}))


if __name__ == '__main__':
    main()
