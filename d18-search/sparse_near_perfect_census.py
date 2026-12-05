"""Count checked third-layer exclusions on each orbit of two idle wires."""

from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from augmentation_cover import adjacency, third_symmetries
from dense_third_census import idle_orbit_jobs
from r0381_obligation_cover import COVER, WIDTH, fastcore, layers_key, prefix_image
from r0381_third_cover import fixed_matchings
from signed_fourth_cover import BITS, INCIDENT, edges_in
from sparse_third_descent import BudgetedGraph, compile_counter, count_unions, request
from sparse_third_projections import EDGES, checked_families, merge_families, symmetric_slot_patterns, write_records


def counted_graphs(legal_mask, dummy, profiles):
    """Force the two idle wires to pair on an uncharged bookkeeping edge."""
    @lru_cache(maxsize=4096)
    def mask_adjacency(mask):
        return tuple(adjacency(EDGES[i] for i in edges_in(mask)))

    @lru_cache(maxsize=128)
    def occupied_edges(required):
        occupied = 0
        for i in edges_in(required):
            a, b = EDGES[i]
            occupied |= INCIDENT[a] | INCIDENT[b]
        return occupied

    conditions = set()
    for required, forbidden, chargeable, capacity in profiles:
        if required & ~legal_mask:
            continue
        extra = legal_mask & ~occupied_edges(required) & ~forbidden
        charged = extra & chargeable
        conditions.add((required | extra | dummy, charged, capacity if charged else 0))
    baseline = BudgetedGraph(mask_adjacency(legal_mask | dummy), (0,) * WIDTH, 0)
    certificates = {BudgetedGraph(mask_adjacency(graph), mask_adjacency(charged), cap)
                    for graph, charged, cap in conditions}
    return baseline, sorted(certificates)


def idle_census(prefix, image, group, profiles, counter):
    identity = tuple(range(WIDTH))
    for idle, multiplicity, graph, stabilizer in idle_orbit_jobs(image, prefix, WIDTH // 2 - 1, group=group):
        pair = tuple(edges_in(idle))
        real_edges = {edge for edge in EDGES if not any(idle >> v & 1 for v in edge)
                      and graph[edge[0]] >> edge[1] & 1}
        legal = sum(BITS[edge] for edge in real_edges)
        baseline, certificates = counted_graphs(legal, BITS[pair], profiles)
        orders = {(order, False) for order in stabilizer}
        total, ruled_out = count_unions(counter, (request(0, (baseline,), orders, ()),
                                                 request(1, certificates, orders, ())), budgeted=True)
        fixed = {order: fixed_matchings(real_edges, order, idle_sets=(idle,))[WIDTH // 2 - 1]
                 for order in stabilizer}
        if (total[2] != fixed[identity] or total[3] * len(stabilizer) != sum(fixed.values())
                or not ruled_out[2] <= total[2] or not ruled_out[3] <= total[3]):
            raise ValueError('The dummy-edge census disagrees with the idle-set matching count')
        yield dict(idle=pair, orbit=multiplicity, legal_labels=total[2] * multiplicity, legal_orbits=total[3],
                   excluded_labels=ruled_out[2] * multiplicity, excluded_orbits=ruled_out[3])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--families', type=Path, action='append', required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    bank = merge_families(args.families, keep_slot_profiles=True)
    prefix = next(layers_key(row['layers']) for row in map(json.loads, COVER.read_bytes().splitlines())
                  if row['case_id'] == bank['start'])
    image = prefix_image(prefix)
    group = third_symmetries(image)
    active = set(fastcore.nonredundant(WIDTH, image))
    profiles = symmetric_slot_patterns(checked_families(bank['rules'], image), active, group)
    rows = []
    with TemporaryDirectory(prefix='d18-near-perfect-slots-') as temporary:
        for row in idle_census(prefix, image, group, profiles, compile_counter(temporary)):
            rows.append(row)
            print(json.dumps(row), flush=True)
    if args.output is not None:
        write_records(args.output, dict(start=bank['start'], idle_orbits=rows))


if __name__ == '__main__':
    main()
