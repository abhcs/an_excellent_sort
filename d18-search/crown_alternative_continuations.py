"""Verify alternative continuations of the complete D(18) two-layer cover."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import combinations
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from d17_fourth_compatibility import extensions, join, lift
from diamond_block_replay import compile_token
from four_layer_preparation import minimum_four_layer_comparisons
from green_crown_dense_fifth import FifthCatalogues, cut_four_views, cut_three_projections
from green_crown_descent import BLOCKS, CROWNS, PAIR, PORTS, SIGNS, crown_layers
from green_crown_placements import cut_two_supports
from half_blind_sixth_scopes import scoped_matching, sixth_scopes
from nine_wire_prefix_cover import COVER, WIDTH, budget_prefixes, normalized_placements
from prefix_compression import restriction_state
from preparation_comparisons import effective_edges, minimum_five_layer_comparisons
from preparation_image_cover import fastcore
from signed_fourth_cover import BITS, edges_in
from ten_wire_equality import compact_image, verify_ten_equality


RECEIPTS = Path(__file__).with_name('results') / 'crown-alternative-continuations.json.gz'
FOUR_PINS = tuple(pins for pins in combinations(sorted(PORTS), 4)
                  if all(edge not in CROWNS for edge in combinations(pins, 2)))
REFERENCE = tuple(tuple(edge for block in BLOCKS for edge in crown_layers(block)[i])
                  + ((PAIR,) if i == 0 else ()) for i in range(2))
JOINT_CASES = {'n18-r0000': 460, 'n18-r0003': 444, 'n18-r0020': 4, 'n18-r0348': 28}
EDGES = tuple(BITS)


def nonredundant_layers(start, layers):
    image = fastcore.outputs(WIDTH, start)
    for layer, minimum in zip(layers, (9, 9, 0), strict=True):
        used = {v for edge in layer for v in edge}
        if (len(layer) < minimum or len(used) != 2 * len(layer)
                or not set(layer) <= set(fastcore.nonredundant(WIDTH, image))):
            raise ValueError('The recorded continuation is not a legal matching sequence')
        image = fastcore.apply_layer(WIDTH, image, layer)


def accepts_fifth(views, fifth, catalogues):
    for reference, extra, order in views:
        active, rows, transport = catalogues.for_prefix(reference, extra)
        scope, patterns = lift(active, rows, tuple(order[v] for v in transport), ambient=WIDTH)
        if all(mask != fifth & scope for mask, _ in patterns):
            return False
    return True


def normalized_cut_four(prefix, legal):
    """Cache the signed columns and comparison counts before choosing the fifth."""
    full = (1 << (1 << 9)) - 1
    bound = minimum_five_layer_comparisons(9)
    states = []
    requirements = {}
    for signs in normalized_placements(prefix[0], WIDTH):
        gates, tracks, values = restriction_state(prefix, signs)
        columns = tuple(values.get(v, full if signs[v] > 0 else 0) for v in tracks)
        states.append((len(gates), columns))
        need = bound - len(gates)
        if need > 0:
            scope = sum(BITS[edge] for edge in effective_edges(columns)) & legal
            requirements[scope] = max(requirements.get(scope, 0), need)
    return states, requirements


def sixth_exists(states, fifth):
    """Join the required sixth comparisons after the recorded fifth."""
    requirements = {}
    bound = minimum_four_layer_comparisons(9)
    layer = tuple(EDGES[i] for i in edges_in(fifth))
    for count, columns in states:
        after = list(columns)
        for a, b in layer:
            x, y = after[a], after[b]
            count += bool(x & ~y) and bool(y & ~x)
            after[a], after[b] = x & y, x | y
        need = bound - count
        if need > 0:
            scope = sum(BITS[edge] for edge in effective_edges(after))
            requirements[scope] = max(requirements.get(scope, 0), need)
    return scoped_matching((1 << len(EDGES)) - 1, requirements.items()) is not None


def verify_joint_prefixes(catalogues):
    """Close complete fifth families on the indicated four-layer prefixes."""
    starts = {case: start for case, start, _, _ in budget_prefixes()}
    proof = read_receipts()
    counts = {}
    for case, (third, fourth, _, _), _ in proof['witnesses']:
        if case not in JOINT_CASES:
            continue
        start = starts[case]
        third, fourth = tuple(map(tuple, third)), tuple(map(tuple, fourth))
        nonredundant_layers(start, (third, fourth, ()))
        prefix = (*start, third, fourth)
        image = fastcore.outputs(WIDTH, prefix)
        legal = sum(BITS[edge] for edge in fastcore.nonredundant(WIDTH, image))
        projections = cut_three_projections(start, third, maximum=2)
        views = cut_four_views(projections, fourth, maximum=2)
        lifted = []
        for reference, extra, order in views:
            active, rows, transport = catalogues.for_prefix(reference, extra)
            lifted.append(lift(active, rows, tuple(order[v] for v in transport), ambient=WIDTH))
        lifted.sort(key=lambda view: len(view[1]))
        scope, partial = join(lifted, legal)
        states, requirements = normalized_cut_four(prefix, legal)
        count = 0
        for fifth in extensions(scope, partial, legal, ambient=WIDTH):
            if any((fifth & edges).bit_count() < need for edges, need in requirements.items()):
                continue
            count += 1
            if sixth_exists(states, fifth):
                raise ValueError(f'{case} has a common fifth and sixth')
        counts[case] = count
    if counts != JOINT_CASES:
        raise ValueError('The complete fifth families changed')
    return counts


def ten_wire_failure(start, continuation, bank):
    """Check the count and equality tests on independent four-port deletions."""
    bound = minimum_five_layer_comparisons(10)
    equality_failure = False
    for labels, signs in cut_two_supports(start):
        locations = {v: i for i, v in enumerate(labels)}
        preparation = tuple(tuple((locations[a], locations[b]) for a, b in layer) for layer in REFERENCE)
        prefix = (*preparation, *continuation)
        for pins in FOUR_PINS:
            fixed = signs | {v: SIGNS[v] for v in pins}
            kinds = tuple(fixed.get(v, 0) for v in labels)
            gates, _, _ = restriction_state(prefix, kinds)
            if len(gates) < bound:
                return 'ten-wire count'
            if len(gates) == bound and not equality_failure:
                equality_failure = not bank.contains(compact_image(gates, kinds))
    return 'ten-wire equality alone' if equality_failure else None


def read_receipts():
    proof = json.loads(gzip.decompress(RECEIPTS.read_bytes()))
    if sha256(COVER.read_bytes()).hexdigest() != proof['cover_sha256']:
        raise ValueError('The alternative witnesses belong to a different cover')
    return proof


def verify(catalogues, *, ten_bank=None, check_sixth=False):
    proof = read_receipts()
    starts = {case: start for case, start, _, _ in budget_prefixes()}
    checked = set()
    totals = Counter()
    for case, (third, fourth, fifth, expected), previous_counts in proof['witnesses']:
        if case in checked:
            raise ValueError('The alternative census repeats a start')
        checked.add(case)
        start = starts[case]
        continuation = tuple(tuple(map(tuple, layer)) for layer in (third, fourth, fifth))
        third, fourth, fifth = continuation
        nonredundant_layers(start, continuation)
        projections = cut_three_projections(start, third, maximum=2)
        views = cut_four_views(projections, fourth, maximum=2)
        if len(views) != expected or not accepts_fifth(views, sum(BITS[edge] for edge in fifth), catalogues):
            raise ValueError(f'{case} fails the recorded crown catalogue constraints')
        totals['starts with a common crown fifth'] += 1
        prefix = (*start, *continuation)
        meets_counts = all(len(restriction_state(prefix, signs)[0]) >= 7
                           for signs in normalized_placements(start[0], WIDTH))
        if meets_counts != previous_counts:
            raise ValueError(f'{case} changed its normalized nine-wire count results')
        if meets_counts:
            totals['also meeting all normalized nine-wire fifth counts'] += 1
            if check_sixth:
                legal, _, requirements = sixth_scopes(start, prefix, full_nine=True)
                if scoped_matching(legal, requirements) is not None:
                    totals['also allowing a scoped sixth'] += 1
        if ten_bank is not None and (failure := ten_wire_failure(start, continuation, ten_bank)):
            totals[failure] += 1
            if meets_counts:
                totals[failure + ' among the normalized-count witnesses'] += 1
    return totals


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--ten', action='store_true', help='also test the ten-wire equality exclusions')
    parser.add_argument('--sixth', action='store_true', help='also check the existing normalized sixth quotas')
    parser.add_argument('--joint', action='store_true', help='replay the complete fifth families with sixth quotas')
    parser.add_argument('--replay-cache', type=Path, help='reuse completed narrow suffix replays')
    args = parser.parse_args()
    with TemporaryDirectory(prefix='crown-alternatives-') as directory:
        token = compile_token(Path(directory), replay_cache=args.replay_cache)
        catalogues = FifthCatalogues(token)
        if args.joint:
            print(verify_joint_prefixes(catalogues))
        else:
            ten_bank = verify_ten_equality(token)[0] if args.ten else None
            print(dict(verify(catalogues, ten_bank=ten_bank, check_sixth=args.sixth)))


if __name__ == '__main__':
    main()
