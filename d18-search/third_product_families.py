"""Reuse a hard signed product across third matchings with the same projection."""

from argparse import ArgumentParser
from collections import Counter
from functools import reduce
import json
from operator import and_, or_
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple

from augmentation_cover import adjacency, third_symmetries
from d17_cut_four import checked_fifth_pattern, unordered_pairs
from dense_third_census import idle_orbit_jobs, six_frontier
from fifth_preimage_guards import incident_mask
from fifth_slice_families import checked_layers
from fourth_preimage_families import require_placement
from near_perfect_structural_census import structural_jobs
from r0381_obligation_cover import prefix_image
from r0381_sparse_thirds import COVER, WIDTH, edges_in, fastcore
from r0381_third_cover import fixed_matchings
from seven_layer_preparation import minimum_seven_layer_comparisons
from signed_fourth_cover import BITS
from sparse_third_descent import compile_counter, count_unions, request
from sparse_third_projections import EDGES, covered_masks, read_records, symmetric_patterns, write_records
from third_matching_products import checked_product_fiber


class ProductRule(NamedTuple):
    scope: int
    required: int


def eleven_wire_supports():
    """The two preparations of eleven wires by two effective comparisons."""
    width = 11
    networks = (
        (((0, 1), (2, 3)),),
        (((0, 1),), ((0, 2),)),
    )
    supports = []
    for layers in networks:
        if sum(map(len, layers)) >= minimum_seven_layer_comparisons(width):
            raise ValueError('The eleven-wire preparation lacks a depth exclusion')
        image = fastcore.outputs(width, layers)
        scope = sum(BITS[edge] for edge in unordered_pairs(width, image))
        supports.append((tuple(range(width)), image, ProductRule(scope, 0)))
    return supports


def checked_supports(parent, proofs):
    """Verify the source support, the projected product and its depth bound."""
    for raw, complete, upper, packed in proofs:
        third, = checked_layers(WIDTH, (raw,), 1)
        _, target = checked_product_fiber(parent, third, complete, upper)
        packed = int(packed, 16)
        if packed <= 0 or packed.bit_length() > 1 << WIDTH:
            raise ValueError('Invalid matching-product preimage')
        support = frozenset(edges_in(packed))
        if not support <= parent:
            raise ValueError('The preimage is absent from the cut-two image')
        projection = checked_fifth_pattern(support, third, target)
        if projection is None:
            raise ValueError('The preimage does not produce its hard product')
        yield support, ProductRule(*projection)


def checked_rules(parent, proofs):
    return tuple(sorted({rule for _, rule in checked_supports(parent, proofs)}))


def portable_supports(source_records, cases):
    """Check each source once, dropping its fixed wires for signed placement."""
    sources = {'eleven-wire': eleven_wire_supports()}
    for record in source_records:
        name = record['case']
        prefix = checked_layers(WIDTH, cases[name]['layers'], 2)
        if name in sources:
            raise ValueError('Repeated source start in the product family archive')
        supports = []
        for support, rule in checked_supports(prefix_image(prefix), record['proofs']):
            real = reduce(or_, support) ^ reduce(and_, support)
            wires = tuple(edges_in(real))
            columns = {wire: 1 << i for i, wire in enumerate(wires)}
            image = frozenset(sum(columns[wire] for wire in edges_in(word & real)) for word in support)
            supports.append((wires, image, rule))
        sources[name] = supports
    return sources


def checked_transfers(parent, placements, sources):
    """Transport an exclusion after checking its support on the destination image."""
    rules = set()
    for name, index, *placement in placements:
        if name not in sources or type(index) is not int or not 0 <= index < len(sources[name]):
            raise ValueError('Unknown source of a transferred product family')
        wires, image, rule = sources[name][index]
        order = require_placement(image, placement, WIDTH, len(wires), parent)
        route = dict(zip(wires, order, strict=True))
        lift = {i: BITS[tuple(sorted((route[EDGES[i][0]], route[EDGES[i][1]])))] for i in edges_in(rule.scope)}
        rules.add(ProductRule(sum(lift.values()), sum(lift[i] for i in edges_in(rule.required))))
    return tuple(sorted(rules))


def pad_idle(edges, idle):
    wires = tuple(edges_in(idle))
    dummy = tuple(zip(wires[::2], wires[1::2], strict=True))
    return tuple(adjacency((*edges, *dummy)))


def fix_idle(orders, idle):
    """Keep the stabilizer action on compared wires and fix every idle wire."""
    return {(tuple(wire if idle >> wire & 1 else target for wire, target in enumerate(order)), False)
            for order in orders}


def family_graphs(allowed, rules, idle=0):
    """Encode the excluded projections as exact subgraphs of the mate graph."""
    legal = sum(BITS[edge] for edge in allowed)
    masks = {required | legal & ~(scope | incident_mask(required))
             for scope, required in rules if not required & ~legal}
    graphs = set()
    for mask in masks:
        edges = [EDGES[index] for index in edges_in(mask)]
        graphs.add(pad_idle(edges, idle))
    return sorted(graphs)


def smaller_census(prefix, rules, group, counter, size):
    parent = prefix_image(prefix)
    requests = []
    baseline = 0
    for idle, _, graph, orders in idle_orbit_jobs(parent, prefix, size, group=group):
        allowed = {edge for edge in EDGES if graph[edge[0]] >> edge[1] & 1}
        stabilizer = fix_idle(orders, idle)
        fixed = sum(fixed_matchings(allowed, order, idle_sets=(idle,))[size] for order, _ in stabilizer)
        classes, remainder = divmod(fixed, len(stabilizer))
        if remainder:
            raise ValueError('The partial matching orbit count is not integral')
        baseline += classes
        if graphs := family_graphs(allowed, rules, idle):
            requests.append(request(len(requests), graphs, stabilizer, ()))
    removed = sum(answer[3] for answer in count_unions(counter, requests)) if requests else 0
    if removed > baseline:
        raise ValueError('The product families exceed the partial matching frontier')
    return baseline, removed


def normalized_six_census(case, rules):
    """Screen the full size-six inventory after both augmentation tests."""
    prefix = checked_layers(WIDTH, case['layers'], 2)
    parent = prefix_image(prefix)
    active = set(fastcore.nonredundant(WIDTH, parent))
    patterns = tuple(symmetric_patterns(rules, active, third_symmetries(parent)))
    name, _, _, _, thirds = six_frontier(case)
    excluded = {i for i, _, _ in covered_masks(thirds, patterns)}
    remaining = [third for i, third in enumerate(thirds) if i not in excluded]
    return dict(case=name, size=6, before=len(thirds), excluded=len(excluded), remaining=len(remaining),
                open_thirds=remaining)


def census(prefix, archive, rules, directory, counter, size):
    parent = prefix_image(prefix)
    active = set(fastcore.nonredundant(WIDTH, parent))
    group = third_symmetries(parent)
    if size == WIDTH // 2:
        answer, = count_unions(counter, [request(0, family_graphs(active, rules), group, ())])
        count = answer[3]
        if count != archive['perfect_classes']:
            raise ValueError('The verified perfect-third family count changed')
        return dict(case=archive['case'], size=size, classes=count)

    rules = tuple(symmetric_patterns(rules, active, group))
    if size < WIDTH // 2 - 1:
        baseline, removed = smaller_census(prefix, rules, group, counter, size)
        return dict(case=archive['case'], size=size, before=baseline, excluded=removed, remaining=baseline - removed)

    totals = Counter()
    for idle, allowed, padded, stabilizer, switches, augmentations in structural_jobs(prefix, directory):
        prior = switches | augmentations
        baseline, families = count_unions(counter, (
            request(0, (padded,), stabilizer, prior),
            request(1, family_graphs(allowed, rules, idle), stabilizer, prior),
        ))
        if not 0 <= families[5] <= baseline[5]:
            raise ValueError('The product families exceed the structural frontier')
        totals['before'] += baseline[5]
        totals['excluded'] += families[5]
    return dict(case=archive['case'], size=size, before=totals['before'], excluded=totals['excluded'],
                remaining=totals['before'] - totals['excluded'])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--case', help='check just this start from the archive')
    parser.add_argument('--transfers', type=Path, help='check transported copies of the source supports')
    parser.add_argument('--size', type=int, choices=(6, 7, 8, 9), default=9)
    parser.add_argument('--normalized-six', action='store_true',
                        help='regenerate the size-six inventory after both augmentation tests')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.normalized_six and args.size != 6:
        parser.error('--normalized-six requires --size 6')
    cases = {row['case_id']: row for row in map(json.loads, COVER.read_bytes().splitlines())}
    source_records = read_records(args.archive)
    placements = read_records(args.transfers) if args.transfers else source_records
    records = [row for row in placements if args.case in (None, row['case'])]
    if not records:
        parser.error('The archive contains no requested start')
    if len({row['case'] for row in records}) != len(records):
        parser.error('The destination archive repeats a two-layer start')
    if args.output and args.output.resolve() in {path.resolve() for path in (args.archive, args.transfers) if path}:
        parser.error('The input and output paths must differ')
    sources = portable_supports(source_records, cases) if args.transfers else None
    local = {row['case']: row['proofs'] for row in source_records}
    results = []
    with TemporaryDirectory(prefix='d18-third-product-families-') as directory:
        directory = Path(directory)
        counter = compile_counter(directory)
        for row in records:
            case = cases[row['case']]
            prefix = checked_layers(WIDTH, case['layers'], 2)
            parent = prefix_image(prefix)
            rules = (checked_transfers(parent, row['placements'], sources) if args.transfers
                     else checked_rules(parent, row['proofs']))
            if args.transfers and args.size < WIDTH // 2:
                rules = (*rules, *checked_rules(parent, local.get(row['case'], ())))
            if args.normalized_six:
                result = normalized_six_census(case, rules)
            else:
                result = census(prefix, row, rules, directory, counter, args.size)
            results.append(result)
            print(json.dumps({key: value for key, value in result.items() if key != 'open_thirds'}), flush=True)
    if args.output:
        write_records(args.output, results)


if __name__ == '__main__':
    main()
