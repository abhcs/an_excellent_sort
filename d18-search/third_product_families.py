"""Reuse a hard signed product across third matchings with the same projection."""

from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple

from augmentation_cover import adjacency, third_symmetries
from d17_cut_four import checked_fifth_pattern
from fifth_preimage_guards import incident_mask
from fifth_slice_families import checked_layers
from near_perfect_structural_census import structural_jobs
from r0381_obligation_cover import prefix_image
from r0381_sparse_thirds import COVER, WIDTH, edges_in, fastcore
from signed_fourth_cover import BITS
from sparse_third_descent import compile_counter, count_unions, request
from sparse_third_projections import EDGES, read_records, symmetric_patterns, write_records
from third_matching_products import checked_product_fiber


class ProductRule(NamedTuple):
    scope: int
    required: int


def checked_rules(parent, proofs):
    """Verify the source support, the projected product and its depth bound."""
    rules = set()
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
        rules.add(ProductRule(*projection))
    return tuple(sorted(rules))


def family_graphs(allowed, rules, idle=0):
    """Encode the excluded projections as exact subgraphs of the mate graph."""
    legal = sum(BITS[edge] for edge in allowed)
    masks = {required | legal & ~(scope | incident_mask(required))
             for scope, required in rules if not required & ~legal}
    graphs = set()
    for mask in masks:
        edges = [EDGES[index] for index in edges_in(mask)]
        if idle:
            edges.append(tuple(edges_in(idle)))
        graphs.add(tuple(adjacency(edges)))
    return sorted(graphs)


def census(case, archive, directory, size):
    prefix = checked_layers(WIDTH, case['layers'], 2)
    parent = prefix_image(prefix)
    active = set(fastcore.nonredundant(WIDTH, parent))
    group = third_symmetries(parent)
    rules = tuple(symmetric_patterns(checked_rules(parent, archive['proofs']), active, group))
    counter = compile_counter(directory)
    if size == WIDTH // 2:
        answer, = count_unions(counter, [request(0, family_graphs(active, rules), group, ())])
        count = answer[3]
        if count != archive['perfect_classes']:
            raise ValueError('The verified perfect-third family count changed')
        return dict(case=case['case_id'], size=size, classes=count)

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
    return dict(case=case['case_id'], size=size, before=totals['before'], excluded=totals['excluded'],
                remaining=totals['before'] - totals['excluded'])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('--case', help='check just this start from the archive')
    parser.add_argument('--size', type=int, choices=(8, 9), default=9)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    cases = {row['case_id']: row for row in map(json.loads, COVER.read_bytes().splitlines())}
    records = [row for row in read_records(args.archive) if args.case in (None, row['case'])]
    if not records:
        parser.error('The archive contains no requested start')
    if args.output and args.output.resolve() == args.archive.resolve():
        parser.error('The input and output paths must differ')
    results = []
    with TemporaryDirectory(prefix='d18-third-product-families-') as directory:
        for row in records:
            result = census(cases[row['case']], row, Path(directory), args.size)
            results.append(result)
            print(json.dumps(result), flush=True)
    if args.output:
        write_records(args.output, results)


if __name__ == '__main__':
    main()
