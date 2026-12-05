"""Find signed two-comparison images that a third must change."""

from argparse import ArgumentParser
from collections import defaultdict
from functools import lru_cache
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from augmentation_cover import third_symmetries
from cut_three_sparse_images import compile_visitor
from d17_cut_four import SignedImageBank
from diamond_slice_discover import compile_search, opened_search
from fifth_preimage_guards import incident_mask
from r0381_obligation_cover import layers_key, prefix_image
from r0381_sparse_thirds import COVER, WIDTH, edges_in, fastcore
from signed_fourth_cover import BITS, directed_inversions, first_native_signed_fiber
from sparse_third_descent import compile_counter, count_unions, request
from sparse_third_projections import read_records, write_records
from third_product_families import ProductRule, checked_transfers, family_graphs, portable_supports


NARROW = 11
FULL = (1 << (1 << NARROW)) - 1
CORNERS = 1 | (1 << ((1 << NARROW) - 1))
INVERSIONS = directed_inversions(NARROW)
# Reversing the two comparisons together exchanges a common minimum and maximum.
PARTNERS = {edge: tuple(other for other in INVERSIONS if other != edge
                        and (set(edge).isdisjoint(other) or edge[0] == other[0] or edge[1] == other[1]))
            for edge in INVERSIONS}


def covers_word(missing, edges):
    bit = missing & -missing
    return (edge for edge in edges if INVERSIONS[edge] & bit)


@lru_cache(maxsize=8192)
def two_comparison_orders(fiber):
    """Find every two-comparison image in the fiber by covering its missing rows."""
    if fiber & CORNERS != CORNERS:
        return ()
    missing = FULL ^ fiber
    forced = tuple(edge for edge, inversion in INVERSIONS.items() if not fiber & inversion)
    if len(forced) > 2:
        return ()
    if len(forced) == 2:
        a, b = forced
        return (forced,) if b in PARTNERS[a] and not missing & ~(INVERSIONS[a] | INVERSIONS[b]) else ()
    first = forced or (covers_word(missing, INVERSIONS) if missing else INVERSIONS)
    results = set()
    for a in first:
        rest = missing & ~INVERSIONS[a]
        second = covers_word(rest, PARTNERS[a]) if rest else PARTNERS[a]
        results.update(tuple(sorted((a, b))) for b in second if not rest & ~INVERSIONS[b])
    return tuple(sorted(results))


def placement_order(pairs, wires):
    (a, b), (c, d) = pairs
    if a == c:
        index, dual, front = 1, False, (a, b, d)
    elif b == d:
        index, dual, front = 1, True, (b, a, c)
    else:
        index, dual, front = 0, False, (a, b, c, d)
    order = (*front, *(wire for wire in range(NARROW) if wire not in front))
    return index, dual, tuple(wires[wire] for wire in order)


def direct_placements(visitor, image):
    placements = []

    def check(real, fixed, fiber):
        wires = tuple(edges_in(real))
        for pairs in two_comparison_orders(fiber):
            index, dual, order = placement_order(pairs, wires)
            placements.append(('eleven-wire', index, fixed, dual, order))
        return None

    first_native_signed_fiber(visitor, image, NARROW, 3 ** 2 * 2 ** 7, check)
    return placements


def additional_placement_banks(sources, search):
    by_width = defaultdict(dict)
    for name, supports in sources.items():
        for index, (wires, image, rule) in enumerate(supports):
            if 9 <= len(wires) <= 14 and (len(wires) != NARROW or rule.required):
                by_width[len(wires)][name, index] = image
    return tuple(SignedImageBank(search, images, width, None, min(map(len, images.values())), budget=500)
                 for width, images in sorted(by_width.items()))


def transferred_placements(visitor, image, banks):
    placements = []
    for bank in banks:
        def check(real, fixed, fiber):
            match = bank.match_signed_fiber(image, real, fixed, fiber)
            if match is not None:
                ((name, index), fixed, dual, order), _ = match
                placements.append((name, index, fixed, dual, order))
            return None

        first_native_signed_fiber(visitor, image, bank.width, bank.library.minimum, check)
    return placements


def discover(case, sources, visitor, banks, counter):
    prefix = layers_key(case['layers'])
    image = prefix_image(prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    legal = sum(BITS[edge] for edge in active)
    placement_for = {}
    placements = direct_placements(visitor, image) + transferred_placements(visitor, image, banks)
    for placement in placements:
        (rule,) = checked_transfers(image, (placement,), sources)
        if rule.required & ~legal:
            continue
        escape = rule.scope & legal & ~incident_mask(rule.required)
        placement_for.setdefault(ProductRule(rule.required | escape, rule.required), placement)
    if not placement_for:
        return None
    answer, = count_unions(counter, [request(0, family_graphs(active, placement_for), third_symmetries(image), ())])
    return dict(case=case['case_id'], perfect_classes=answer[3], placements=list(placement_for.values()))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('sources', type=Path, help='checked source product families')
    parser.add_argument('--case', action='append', help='scan this start instead of all other starts')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.resolve() == args.sources.resolve():
        parser.error('The source and destination archives need separate paths')
    cases = {row['case_id']: row for row in map(json.loads, COVER.read_bytes().splitlines())}
    sources = portable_supports(read_records(args.sources), cases)
    names = args.case or [name for name in cases if name not in sources]
    if len(set(names)) != len(names) or not set(names) <= cases.keys():
        parser.error('Unknown or repeated two-layer start')
    results = []
    with TemporaryDirectory(prefix='d18-third-product-placements-') as directory:
        directory = Path(directory)
        visitor = compile_visitor(directory)
        banks = additional_placement_banks(sources, opened_search(compile_search(directory)))
        counter = compile_counter(directory)
        for name in names:
            if row := discover(cases[name], sources, visitor, banks, counter):
                results.append(row)
    write_records(args.output, results)
    print(f'{len(names)} starts scanned. {len(results)} have {sum(len(row["placements"]) for row in results):,} placements.')
    print(f'{sum(row["perfect_classes"] > 0 for row in results)} starts with perfect exclusions, '
          f'{sum(row["perfect_classes"] for row in results):,} classes in total.')


if __name__ == '__main__':
    main()
