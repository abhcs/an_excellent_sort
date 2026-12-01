"""Construct dense third-layer frontiers without listing labelled matchings."""

from argparse import ArgumentParser
import json
from pathlib import Path

from augmentation_cover import maximal_thirds
from dense_third_census import idle_orbit_jobs
from joint_third_augmentation import joint_third_augmentation
from r0381_obligation_cover import layers_key
from r0381_sparse_thirds import COVER, WIDTH, edge_bits, fastcore
from r0381_third_cover import IDENTITY, fixed_matchings


def dense_third_frontiers(prefix, sizes):
    image = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    bits = edge_bits(WIDTH)
    joint = joint_third_augmentation(image)
    for size in sizes:
        labelled = orbits = maximal = 0
        retained = []
        for idle, multiplicity, graph, stabilizer in idle_orbit_jobs(image, prefix, size):
            allowed = {edge for edge in active if graph[edge[0]] >> edge[1] & 1}
            counts = {order: fixed_matchings(allowed, order, idle_sets=(idle,))[size]
                      for order in stabilizer}
            expected, remainder = divmod(sum(counts.values()), len(counts))
            if remainder:
                raise ValueError('The idle-set orbit count is not integral')
            # Requiring size edges within the size cap gives perfect matchings
            # on the complement of idle. Only canonical partial layers extend.
            representatives = fastcore.canonical_layers(
                WIDTH, allowed, size, [(order, False) for order in stabilizer],
                requirements=((allowed, size),),
            )
            if len(representatives) != expected or len(set(representatives)) != expected:
                raise ValueError('The canonical enumerator disagrees with the fixed-matching count')
            labelled += multiplicity * counts[IDENTITY]
            orbits += expected
            masks = [sum(bits[edge] for edge in third) for third in representatives]
            for third in maximal_thirds(image, active, masks):
                maximal += 1
                if joint(third) is None:
                    retained.append(third)
        yield size, labelled, orbits, maximal, retained


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--case', required=True)
    parser.add_argument('--size', action='append', type=int, choices=(7, 8, 9))
    parser.add_argument('--output', type=Path, help='save the retained thirds and census as JSON')
    args = parser.parse_args()
    case = next((row for row in map(json.loads, COVER.read_bytes().splitlines())
                 if row['case_id'] == args.case), None)
    if case is None:
        parser.error(f'Unknown case {args.case}')
    sizes = sorted(set(args.size or (7, 8, 9)))
    results = {}
    for size, labelled, orbits, maximal, retained in dense_third_frontiers(layers_key(case['layers']), sizes):
        print(f'{args.case}. Size {size}. {labelled:,} labelled thirds give {orbits:,} orbits. '
              f'{maximal:,} survive actual-image augmentation and {len(retained):,} remain after '
              'paired augmentation.', flush=True)
        results[size] = dict(labelled=labelled, orbits=orbits, maximal=maximal, thirds=retained)
    if args.output:
        args.output.write_text(json.dumps(dict(start=args.case, sizes=results)) + '\n')


if __name__ == '__main__':
    main()
