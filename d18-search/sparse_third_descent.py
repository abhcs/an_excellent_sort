"""Count perfect thirds that carry sparse preparations to the fourth layer."""

from argparse import ArgumentParser
from itertools import combinations, product
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from typing import NamedTuple

from augmentation_cover import adjacency, third_symmetries
from dense_third_switches import COVER, FULL, WIDTH, fastcore
from perfect_third_transfers import closed_transfers
from prefix_compression import restriction_state, two_layer_schedules
from rank_activity import covers_required_wires, required_matchings
from sparse_merger_scopes import D17_CAPS


class BudgetedGraph(NamedTuple):
    adjacency: tuple
    charged: tuple
    capacity: int


def sparse_placements(prefix):
    """Enumerate the distinct cut-one sentinel states that can meet both caps."""
    first, second = prefix
    second_pair = {wire: i for i, edge in enumerate(second) for wire in edge}
    for real_count in D17_CAPS:
        count = WIDTH - real_count
        for pairs in combinations(first, count):
            for sentinels in product(*pairs):
                if len({second_pair[wire] for wire in sentinels}) != count:
                    continue
                signs = [0] * WIDTH
                for (_, high), wire in zip(pairs, sentinels, strict=True):
                    signs[wire] = 1 if wire == high else -1
                yield tuple(signs), D17_CAPS[real_count]


def ordered_graphs(prefix, active):
    """Return a signed proof for each graph whose perfect thirds need no new slot."""
    graphs = {}
    seen = set()
    placements = 0
    for signs, cap in sparse_placements(prefix):
        gates, tracks, functions = restriction_state(prefix, signs)
        if len(gates) != 2 * cap or not any(two_layer_schedules(gates, cap)):
            raise ValueError('The first two restricted matchings do not fit the two sparse slots')
        placements += 1
        real = {wire: functions[track] for wire, track in enumerate(tracks) if track in functions}
        ordered = []
        occupied = set()
        for a, b in active:
            if a not in real or b not in real:
                ordered.append((a, b))
            elif not (real[a] & ~real[b] and real[b] & ~real[a]):
                ordered.append((a, b))
                occupied.update((a, b))
        # A perfect matching on the wide wires has at least cap real pairs.
        if len(occupied) < 2 * cap:
            continue
        graph = tuple(adjacency(ordered))
        if graph in seen:
            continue
        seen.add(graph)
        if covers_required_wires(graph, FULL):
            graphs[graph] = signs

    # Independently trace one complete third from each graph.
    for graph, signs in graphs.items():
        edges = tuple((a, b) for a, b in active if graph[a] >> b & 1)
        third = next(required_matchings(WIDTH, edges, set(range(WIDTH))), None)
        if third is None:
            raise ValueError('An ordered graph has no perfect matching')
        gates, _, _ = restriction_state((*prefix, third), signs)
        if not any(two_layer_schedules(gates, D17_CAPS[signs.count(0)])):
            raise ValueError('A sparse third witness fails the independent scheduling test')
    return placements, graphs


def earlier_patterns(prefix, name, image, active):
    pairs = {edges for edges, _ in closed_transfers(prefix, name, image, active)}
    cycles = {edges for edges, _ in closed_transfers(prefix, name, image, active, width=6)}
    if not (pairs or cycles):
        cycles = {edges for edges, _ in closed_transfers(prefix, name, image, active, width=8)}
    return pairs | cycles


def request(index, graphs, group, earlier):
    contents = [f'{index} {len(graphs)} {len(group)} {len(earlier)}']
    for graph in graphs:
        if isinstance(graph, BudgetedGraph):
            contents.append(' '.join(map(str, (*graph.adjacency, graph.capacity, *graph.charged))))
        else:
            contents.append(' '.join(map(str, graph)))
    contents.extend(' '.join(map(str, order)) for order, _ in sorted(group))
    contents.extend(f'{len(pattern)} ' + ' '.join(str(wire) for edge in pattern for wire in edge)
                    for pattern in sorted(earlier))
    return '\n'.join(contents) + '\n'


def compile_counter(directory):
    source = Path(__file__).with_name('sparse_third_union.cpp')
    counter = Path(directory) / 'sparse_third_union'
    subprocess.run(['c++', '-std=c++17', '-O3', str(source), '-o', str(counter)], check=True)
    return counter


def count_unions(counter, requests, *, budgeted=False):
    command = [str(counter), '--capacities'] if budgeted else [str(counter)]
    run = subprocess.run(command, input=''.join(requests), capture_output=True, text=True, check=True)
    answers = [tuple(map(int, line.split())) for line in run.stdout.splitlines()]
    if len(answers) != len(requests):
        raise ValueError('The matching-union counter returned an incomplete census')
    for i, (index, seeds, labelled, orbits, remaining, remaining_orbits) in enumerate(answers):
        if (index != i or not 0 <= seeds <= labelled or not 0 <= orbits <= labelled
                or bool(seeds) != bool(orbits)
                or not 0 <= remaining_orbits <= orbits or not 0 <= remaining <= labelled):
            raise ValueError('The matching-union count is inconsistent')
    return answers


def cycle_sparse_overlaps(counter, cases):
    """Count new transfer classes that also meet a previous cycle or sparse rule."""
    requests = []
    names = []
    for name, prefix, active, group, _, baseline, combined, cycles in cases:
        if baseline == combined:
            continue
        _, sparse = ordered_graphs(prefix, sorted(active))
        graphs = set(sparse)
        for cycle in cycles:
            used = {wire for edge in cycle for wire in edge}
            forced = set(cycle) | {edge for edge in active if used.isdisjoint(edge)}
            graphs.add(tuple(adjacency(forced)))
        if graphs:
            for bans in (baseline, combined):
                requests.append(request(len(requests), sorted(graphs), group, bans))
            names.append(name)
    answers = count_unions(counter, requests)
    overlaps = {}
    for i, name in enumerate(names):
        before, after = answers[2 * i:2 * i + 2]
        if before[1:4] != after[1:4] or any(a < b for a, b in zip(before[4:], after[4:], strict=True)):
            raise ValueError('The two counts of the prior graph union disagree')
        overlaps[name] = before[4] - after[4], before[5] - after[5]
    return overlaps


def audit(counter, cases):
    rows = []
    requests = []
    for row in cases:
        prefix = tuple(tuple(map(tuple, layer)) for layer in row['layers'])
        name = row['case_id']
        image = fastcore.outputs(WIDTH, prefix)
        active = set(fastcore.nonredundant(WIDTH, image))
        placements, graphs = ordered_graphs(prefix, sorted(active))
        if not graphs:
            rows.append((name, placements, 0, None))
            continue
        group = third_symmetries(image)
        prior = earlier_patterns(prefix, name, image, active)
        index = len(requests)
        requests.append(request(index, graphs, group, prior))
        rows.append((name, placements, len(graphs), index))
    answers = count_unions(counter, requests)
    for name, placements, graphs, i in rows:
        if i is None:
            yield name, placements, graphs, 0, 0, 0, 0, 0
            continue
        _, seeds, labelled, orbits, further_labelled, further_orbits = answers[i]
        if not seeds:
            raise ValueError('A certified sparse graph has no perfect matching')
        yield name, placements, graphs, seeds, labelled, orbits, further_labelled, further_orbits


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--case', action='append')
    args = parser.parse_args()
    cases = [row for row in map(json.loads, COVER.read_bytes().splitlines())
             if len(row['layers'][1]) == WIDTH // 2]
    if args.case:
        wanted = set(args.case)
        cases = [row for row in cases if row['case_id'] in wanted]
        if len(cases) != len(wanted):
            parser.error('Every requested case must have a perfect second layer')
    with TemporaryDirectory(prefix='d18-sparse-third-') as temporary:
        results = list(audit(compile_counter(temporary), cases))
    if args.case:
        for result in results:
            print(*result)
    placements, graphs, seeds, labelled, orbits, further_labelled, further_orbits = (
        sum(column) for column in zip(*(row[1:] for row in results), strict=True)
    )
    reached = sum(result[5] > 0 for result in results)
    further = sum(result[7] > 0 for result in results)
    print(f'{placements:,} placements and {graphs:,} distinct nonempty graphs across {len(results):,} starts.')
    print(f'{seeds:,} labelled witness placements and {labelled:,} covered thirds after symmetry. '
          f'{orbits:,} classes with witnesses across {reached:,} starts.')
    print(f'After earlier transfers. {further_labelled:,} labelled thirds and '
          f'{further_orbits:,} classes across {further:,} starts.')


if __name__ == '__main__':
    main()
