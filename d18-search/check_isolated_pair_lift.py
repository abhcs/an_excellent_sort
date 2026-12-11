"""Cross-check paired restoration by direct schedules and known sorter controls."""

from collections import Counter
from itertools import product
from pathlib import Path

from isolated_pair_descent import CONTROL_NETWORKS
from isolated_pair_lift import lift_pair, ordinary_order
from netsat import verify_all
from sparse_third_projections import read_records


ROOT = Path(__file__).resolve().parent.parent


def directly_restores(width, gates, depth, first_contact):
    """Enumerate ordinary schedules and actual contacts on a small cube."""
    dependencies = tuple((i, j) for i, edge in enumerate(gates) for j in range(i + 1, len(gates))
                         if set(edge) & set(gates[j]))
    for times in product(range(depth), repeat=len(gates)):
        if any(times[i] >= times[j] for i, j in dependencies):
            continue
        ordinary = [[] for _ in range(depth)]
        ordinary[0].append((0, width + 1))
        for time, (a, b) in zip(times, gates, strict=True):
            ordinary[time].append((a + 1, b + 1))
        touch = []
        for layer in ordinary[first_contact - 1:]:
            idle = sorted(set(range(1, width + 1)) - {v for edge in layer for v in edge})
            options = []
            for a, b in product((None, *idle), repeat=2):
                if a is not None and a == b:
                    continue
                extra = []
                if a is not None:
                    extra.append((0, a))
                if b is not None:
                    extra.append((b, width + 1))
                options.append(extra)
            touch.append(options)
        for choices in product(*touch):
            candidate = ordinary[:first_contact - 1] + [layer + extra for layer, extra in
                                                       zip(ordinary[first_contact - 1:], choices, strict=True)]
            if verify_all(width + 2, candidate):
                return True
    return False


def check_small():
    tested = 0
    for width, length in ((1, 0), (2, 1), (3, 3)):
        edges = tuple((a, b) for a in range(width) for b in range(a + 1, width))
        for gates in product(edges, repeat=length):
            if not verify_all(width, tuple((gate,) for gate in gates)):
                continue
            for depth in range(2, 6):
                for delay in range(2, min(depth, 3) + 1):
                    result = lift_pair(width, gates, depth, first_contact=delay)
                    if (result['result'] == 'found') != directly_restores(width, gates, depth, delay):
                        raise ValueError('Direct schedule enumeration disagrees with the slot test')
                    tested += 1
    return tested


def check_d17_projections(source):
    network = read_records(ROOT / source)
    width, layers = network['n'], network['layers']
    if width != 17 or not verify_all(width, layers):
        raise ValueError('Invalid seventeen-wire control')
    first = layers[0]
    idle = set(range(width)) - {v for edge in first for v in edge}
    orders = set()
    for a, b in product(idle | {a for a, _ in first}, idle | {b for _, b in first}):
        if a != b:
            signs = tuple(-1 if v == a else 1 if v == b else 0 for v in range(width))
            orders.add(ordinary_order(layers, signs))
    counts = Counter(lift_pair(15, gates, 10)['result'] for gates in orders)
    if counts != {'excluded by individual sieve': 76}:
        raise ValueError('The seventeen-wire projection census changed')
    return sum(counts.values())


def check_green():
    layers = read_records(ROOT / 'thin-layers/hand/g16_d9_network.json')
    if not verify_all(16, layers):
        raise ValueError('The Green control does not sort')
    orders = set()
    for edge in layers[0]:
        for deleted, sign in zip(edge, (-1, 1), strict=True):
            placement = tuple(sign if v == deleted else 0 for v in range(16))
            orders.add(ordinary_order(layers, placement))
    results = tuple(lift_pair(15, gates, 10, state_limit=1000) for gates in orders)
    if len(results) != 16 or any(row['result'] != 'excluded by shared schedule' for row in results):
        raise ValueError('A Green restriction has a different restoration result')
    return len(results), max(row['visited'] for row in results)


def check_wide():
    network = read_records(ROOT / 'd18-search/results/e18_4_d11.json')
    width, layers = network['n'], network['layers']
    pair = (0, width - 1)
    if pair not in tuple(map(tuple, layers[0])) or any(not set(pair).isdisjoint(e) for e in layers[1]):
        raise ValueError('The positive control lacks its isolated pair')
    if not verify_all(width, layers):
        raise ValueError('The positive control does not sort')
    signs = (-1,) + (0,) * (width - 2) + (1,)
    core = ordinary_order(layers, signs)
    result = lift_pair(width - 2, core, len(layers), state_limit=1000)
    if result['result'] != 'found':
        raise ValueError('The positive control did not restore a sorter')
    # Rescheduling can reorder comparisons on disjoint wires.
    rebuilt = ordinary_order(result['layers'], signs)
    if any(tuple(e for e in rebuilt if v in e) != tuple(e for e in core if v in e) for v in range(width - 2)):
        raise ValueError('The positive control changed the gate order on a track')
    return result['visited']


if __name__ == '__main__':
    print(f'{check_small()} small schedules agree with direct enumeration.')
    for source in CONTROL_NETWORKS:
        print(f'{Path(source).name}: {check_d17_projections(source)} ordinary orders excluded.')
    count, peak = check_green()
    print(f'Green: {count} ordinary orders excluded, with at most {peak} states each.')
    print(f'Depth-eleven positive control restored in {check_wide()} states.')
