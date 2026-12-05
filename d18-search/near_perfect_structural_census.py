"""Count sound local reductions on complete near-perfect third families."""

from argparse import ArgumentParser
from itertools import combinations
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from augmentation_cover import third_symmetries
from dense_third_census import idle_orbit_jobs
from dense_third_switches import checked_switches, compile_switch_counter, permute_edge
from joint_third_augmentation import fourth_augmentation_rules
from r0381_obligation_cover import COVER, IDENTITY, WIDTH, fastcore, layers_key, prefix_image
from r0381_third_cover import fixed_matchings
from signed_fourth_cover import edges_in
from sparse_third_descent import compile_counter, count_unions, request
from sparse_third_projections import EDGES, write_records
from two_layer_path_shift import local_six_wire_layer_replacement


def structural_jobs(prefix, directory):
    image = prefix_image(prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    group = third_symmetries(image)
    switches, _ = checked_switches(compile_switch_counter(directory), prefix, image, active, (),
                                  after_replacements=False)
    strict = {tuple(sorted(permute_edge(edge, perm) for edge in layer))
              for layer in switches for perm, _ in group}
    replace = local_six_wire_layer_replacement(prefix, image, active)
    for idle, _, graph, orders in idle_orbit_jobs(image, prefix, WIDTH // 2 - 1, group=group):
        pair = tuple(edges_in(idle))
        a, b = pair
        padded = list(graph)
        padded[a], padded[b] = 1 << b, 1 << a
        allowed = {edge for edge in EDGES if graph[edge[0]] >> edge[1] & 1}
        local_switches = {layer for layer in strict if allowed.issuperset(layer)}
        additions = {trigger for _, trigger in fourth_augmentation_rules(image, allowed, (), targets={pair})}
        for first, second in combinations(sorted(allowed), 2):
            if set(first).isdisjoint(second) and replace((first, second), pair):
                additions.add((first, second))
        stabilizer = {(p, False) for p in orders}
        yield idle, allowed, tuple(padded), stabilizer, local_switches, additions


def structural_census(prefix, directory):
    counter = compile_counter(directory)
    for idle, allowed, padded, stabilizer, local_switches, additions in structural_jobs(prefix, directory):
        requests = [request(i, (padded,), stabilizer, bans)
                    for i, bans in enumerate((local_switches, local_switches | additions))]
        switched, augmented = count_unions(counter, requests)
        fixed = {order: fixed_matchings(allowed, order, idle_sets=(idle,))[WIDTH // 2 - 1]
                 for order, _ in stabilizer}
        classes, remainder = divmod(sum(fixed.values()), len(stabilizer))
        if (remainder or (switched[2], switched[3]) != (fixed[IDENTITY], classes)
                or augmented[2:4] != switched[2:4] or not 0 <= augmented[5] <= switched[5] <= classes):
            raise ValueError('The structural count disagrees with the independent fixed-matching census')
        yield dict(idle=tuple(edges_in(idle)), legal_orbits=classes, strict_excluded=classes - switched[5],
                   additional_augmentations=switched[5] - augmented[5], remaining_orbits=augmented[5])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--case', required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    prefix = next((layers_key(row['layers']) for row in map(json.loads, COVER.read_bytes().splitlines())
                   if row['case_id'] == args.case), None)
    if prefix is None:
        parser.error('Unknown two-layer start')
    rows = []
    with TemporaryDirectory(prefix='d18-near-perfect-structural-') as directory:
        for row in structural_census(prefix, directory):
            rows.append(row)
            print(json.dumps(row), flush=True)
    if args.output:
        write_records(args.output, dict(start=args.case, idle_orbits=rows))


if __name__ == '__main__':
    main()
