"""Count near-perfect third matchings and annotate their sparse image witnesses."""

from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
import subprocess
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


def remaining_masks(counter, baseline, certificates, orders, legal, dummy):
    """Enumerate one real matching per surviving orbit without building its image."""
    run = subprocess.run([str(counter), '--remaining'],
                         input=request(0, (baseline, *certificates), orders, ()),
                         text=True, capture_output=True, check=True)
    lines = run.stdout.splitlines()
    marker, index, count, labelled = lines.pop().split()
    if marker != 'c' or index != '0' or int(count) != len(lines) or int(labelled) < len(lines):
        raise ValueError('The remaining-matching counter returned an inconsistent census')
    masks = []
    for line in lines:
        kind, *words = line.split()
        words = tuple(map(int, words))
        if kind != 'm' or len(words) != 3 or any(not 0 <= word < 1 << 64 for word in words):
            raise ValueError('The remaining-matching counter returned an invalid mask')
        mask = sum(word << (64 * i) for i, word in enumerate(words))
        if not mask & dummy or mask & ~(legal | dummy) or mask.bit_count() != WIDTH // 2:
            raise ValueError('A remaining matching is outside the idle-set graph')
        masks.append(mask ^ dummy)
    if len(set(masks)) != len(masks):
        raise ValueError('The remaining-matching counter repeated a representative')
    return masks, int(labelled)


def idle_census(prefix, image, group, profiles, counter, *, frontier_dir=None, start=None, idle_pair=None):
    identity = tuple(range(WIDTH))
    for idle, multiplicity, graph, stabilizer in idle_orbit_jobs(image, prefix, WIDTH // 2 - 1, group=group):
        pair = tuple(edges_in(idle))
        if idle_pair is not None and pair != idle_pair:
            continue
        real_edges = {edge for edge in EDGES if not any(idle >> v & 1 for v in edge)
                      and graph[edge[0]] >> edge[1] & 1}
        legal = sum(BITS[edge] for edge in real_edges)
        baseline, certificates = counted_graphs(legal, BITS[pair], profiles)
        orders = {(order, False) for order in stabilizer}
        fixed = {order: fixed_matchings(real_edges, order, idle_sets=(idle,))[WIDTH // 2 - 1]
                 for order in stabilizer}
        labelled, classes = fixed[identity], sum(fixed.values()) // len(stabilizer)
        witness_labels = witness_orbits = 0
        if certificates:
            total, ruled_out = count_unions(counter, (request(0, (baseline,), orders, ()),
                                                     request(1, certificates, orders, ())), budgeted=True)
            if (total[2], total[3]) != (labelled, classes):
                raise ValueError('The dummy-edge baseline disagrees with the idle-set count')
            witness_labels, witness_orbits = ruled_out[2:4]
        if (classes * len(stabilizer) != sum(fixed.values()) or not 0 <= witness_labels <= labelled
                or not 0 <= witness_orbits <= classes):
            raise ValueError('The dummy-edge census disagrees with the idle-set matching count')
        row = dict(idle=pair, orbit=multiplicity, legal_labels=labelled * multiplicity, legal_orbits=classes,
                   witness_labels=witness_labels * multiplicity, witness_orbits=witness_orbits,
                   remaining_orbits=classes)
        if frontier_dir is not None:
            masks, left_labels = remaining_masks(counter, baseline, (), orders, legal, BITS[pair])
            if (left_labels, len(masks)) != (labelled, classes):
                raise ValueError('The complete matching export disagrees with the idle-set count')
            path = frontier_dir / f'idle-{pair[0]:02}-{pair[1]:02}.json.gz'
            write_records(path, dict(start=start, census=row, masks=masks, frontier_version=2))
        yield row


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--case', help='two-layer start to census without any witness archive')
    parser.add_argument('--families', type=Path, action='append', help='optional archives of sparse witnesses')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--idle', type=int, nargs=2, help='census only this representative idle pair')
    parser.add_argument('--frontier-dir', type=Path, help='save the complete normalized matching census by idle pair')
    args = parser.parse_args()
    if not args.families and not args.case:
        parser.error('Supply --case or --families')
    bank = merge_families(args.families, keep_slot_profiles=True) if args.families else dict(start=args.case, rules=[])
    if args.case is not None and args.case != bank['start']:
        parser.error('The case and witness archives must use the same start')
    prefix = next((layers_key(row['layers']) for row in map(json.loads, COVER.read_bytes().splitlines())
                   if row['case_id'] == bank['start']), None)
    if prefix is None:
        parser.error('Unknown two-layer start')
    image = prefix_image(prefix)
    group = third_symmetries(image)
    active = set(fastcore.nonredundant(WIDTH, image))
    profiles = symmetric_slot_patterns(checked_families(bank['rules'], image), active, group)
    rows = []
    idle_pair = tuple(sorted(args.idle)) if args.idle is not None else None
    if args.frontier_dir is not None:
        args.frontier_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='d18-near-perfect-slots-') as temporary:
        for row in idle_census(prefix, image, group, profiles, compile_counter(temporary),
                               frontier_dir=args.frontier_dir, start=bank['start'], idle_pair=idle_pair):
            rows.append(row)
            print(json.dumps(row), flush=True)
    if idle_pair is not None and not rows:
        parser.error('The requested idle pair does not represent an admissible orbit')
    if args.output is not None:
        write_records(args.output, dict(start=bank['start'], idle_orbits=rows))


if __name__ == '__main__':
    main()
