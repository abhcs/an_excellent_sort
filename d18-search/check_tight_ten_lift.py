"""Replay the disjoint ten-wire preparation and its eleven-wire fork extension."""

from argparse import ArgumentParser
from collections import defaultdict
from hashlib import sha256
from itertools import combinations, permutations, product
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from check_common_merger_three import Clauses, check_lrat_cnf
from common_merger_host_search import HostModel, required_output_ranks
from component_clauses import fourth_clauses
from diamond_block_replay import compile_token, run_prefix
from diamond_classes import mapped_image
from late_layer_rules import matchings
from prefix_compression import restrictions, structural_trace
from preparation_image_cover import fastcore, image_signature
from rank_activity import bit_positions
from signed_ten_wire_budget import require_at_least
from ten_wire_equality import equivalence_budget


FOUR_PAIRS = ((0, 1), (2, 3), (4, 5), (6, 7))
DIAMONDS = (
    ((0, 2), (1, 3), (4, 6), (5, 7), (8, 9)),
    ((0, 4), (1, 5), (2, 6), (3, 7), (8, 9)),
    ((0, 6), (1, 7), (2, 4), (3, 5), (8, 9)),
)
DATA = Path(__file__).with_name('results')
MANIFEST = DATA / 'ten-wire-tight-lift.json'


def image_representatives(width, prefixes):
    """Group preparations by checked signed equivalence of their whole images."""
    buckets = defaultdict(list)
    by_image = {}
    representatives = []
    for prefix in prefixes:
        image = fastcore.outputs(width, prefix)
        if image in by_image:
            by_image[image][2].append(prefix)
            continue
        bucket = buckets[image_signature(width, image)]
        for previous, representative, members in bucket:
            transfer = fastcore.equivalent(previous, image, width, budget=equivalence_budget(width))
            if transfer is not None:
                if mapped_image(previous, *transfer) != image:
                    raise ValueError('A signed equivalence failed image replay')
                by_image[image] = (previous, representative, members)
                members.append(prefix)
                break
        else:
            record = (image, prefix, [prefix])
            bucket.append(record)
            by_image[image] = record
            representatives.append(record)
    return representatives


def check_four_pair_matching(token):
    prefixes = [(FOUR_PAIRS, layer) for layer in matchings(tuple(range(10)))
                if len(layer) == 5 and not set(layer).intersection(FOUR_PAIRS)]
    classes = image_representatives(10, prefixes)
    allowed = set()
    for _, (first, second), group in classes:
        result = run_prefix(token, (first, second), channels=10, depth=7, block_mode=5,
                            idle=True, projected=True,
                            component_clauses=fourth_clauses(10, (first,), second))
        if result[6] == 'FOUND':
            allowed.update(layer for _, layer in group)
        elif result[6] != 'none':
            raise ValueError('An exact ten-input replay did not finish')
    if len(prefixes) != 604 or len(classes) != 19 or allowed != set(DIAMONDS):
        raise ValueError('The four-pair continuation classification changed')


def fork_preparations(redundant):
    """Eleven real tracks with four disjoint ordinary pairs and four pivot contacts."""
    pairs = ((3, 4), (5, 6), (7, 8))
    for choice in range(8):
        first = tuple(edge for i, edge in enumerate(pairs) if choice >> i & 1)
        second = tuple(edge for edge in pairs if edge not in first)
        free_first = set(range(1, 11)) - {v for edge in first for v in edge}
        free_second = set(range(1, 11)) - {v for edge in second for v in edge}
        for a, b in permutations(range(3, 11), 2):
            initial = ((0, a), (1, 2)), ((0, b),)
            if redundant:
                for mate in (None, *sorted(free_second - {1, 2})):
                    contact = () if mate is None else ((0, mate),)
                    yield (*initial, ((0, 1), *first), ((1, 2), *second, *contact))
            else:
                for c, d in product(sorted(free_first), sorted(free_second)):
                    yield (*initial, ((0, c), *first), ((0, d), *second))


def lifted_images(redundant=False):
    one = restrictions(11, 10)
    two = restrictions(11, 9)
    next_matchings = tuple(tuple((a + 1, b + 1) for a, b in layer) for layer in DIAMONDS)
    # The stored refutation uses the same order as perfect-matching enumeration.
    next_matchings = tuple(sorted(next_matchings))

    def survivors():
        for prefix in fork_preparations(redundant):
            for signs in one:
                gates, _ = structural_trace(prefix, signs)
                if len(gates) < 4 or (len(gates) == 4 and len({v for e in gates for v in e}) < 8):
                    break
            else:
                if all(len(structural_trace(prefix, signs)[0]) >= 3 for signs in two):
                    yield from ((*prefix, layer) for layer in next_matchings)

    classes = image_representatives(11, survivors())
    expected = (21, 8_064) if redundant else (51, 61_536)
    if (len(classes), sum(len(group) for _, _, group in classes)) != expected:
        raise ValueError('The eleven-input lift cover changed')
    return tuple(frozenset(sorted(image)) for image, _, _ in classes)


def lift_formula(images, size_floor):
    membership = defaultdict(int)
    for i, image in enumerate(images):
        for word in image:
            membership[word] |= 1 << i
    sink = Clauses()
    model = HostModel(11, 5, sorted(membership), None, endgame=True, interval_cuts=True, clause_sink=sink)
    selectors = tuple(model.new_var() for _ in images)
    model.add(selectors)
    for a, b in combinations(selectors, 2):
        model.add([-a, -b])
    model.require_host_first_intervals(images, selectors)
    model.require_rank_paths(tuple(required_output_ranks(11, image) for image in images), selectors)
    covers = defaultdict(list)
    for word, possible in membership.items():
        covers[possible].append(word)
    for mask, words in covers.items():
        guard = model.new_var()
        for host in bit_positions(mask):
            model.add([-selectors[host], guard])
        for word in words:
            model.add([-guard, model.input_flag(word)])
    require_at_least(model, [gate for layer in model.g for gate in layer.values()], size_floor, ())
    return (f'p cnf {model.nv} {len(sink.rows)}\n' +
            ''.join(' '.join(map(str, clause)) + ' 0\n' for clause in sink.rows)).encode()


def check_tight_lift(checker):
    with TemporaryDirectory(prefix='ten-wire-tight-lift-') as work:
        check_four_pair_matching(compile_token(Path(work)))
    print('The four-pair equality case requires two diamonds and the singleton pair.')
    manifest = json.loads(MANIFEST.read_text())
    for tag, redundant, stem, size_floor in (
        ('disjoint', False, 'ten-wire-tight-lift', 22),
        ('redundant', True, 'ten-wire-redundant-lift', 21),
    ):
        record = manifest[tag]
        images = {sha256(b''.join(word.to_bytes(2, 'little') for word in sorted(image))).hexdigest(): image
                  for image in lifted_images(redundant)}
        if set(images) != set(record['images']) or len(images) != len(record['images']):
            raise ValueError('The regenerated eleven-input images differ from the signed cover')
        ordered = tuple(images[key] for key in record['images'])
        check_lrat_cnf(checker, DATA / f'{stem}.lrat.zst',
                       lift_formula(ordered, size_floor), record['cnf_sha256'])
        print(f'Verified the five-layer refutation of all {len(images)} {tag} lift images.')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--checker', required=True, type=Path)
    args = parser.parse_args()
    check_tight_lift(args.checker)


if __name__ == '__main__':
    main()
