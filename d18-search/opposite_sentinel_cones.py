"""Couple the rank paths after deleting opposite members of an input pair."""

from collections import Counter
import json
from itertools import combinations
from pathlib import Path

from isolated_pair_descent import CONTROL_NETWORKS, COVER, census, isolated_pairs, project
from netsat import verify_all
from prefix_compression import structural_trace
from two_layer_cover import network


def cone_history(width, layers, sources, sentinels=()):
    """Track structural descendants with deterministic signed sentinel routing."""
    kinds = [0] * width
    for wire, sign in sentinels:
        kinds[wire] = sign
    live = [wire in sources for wire in range(width)]
    history = []
    for layer in (*layers, ()):
        history.append((frozenset(wire for wire in range(width) if live[wire]),
                        frozenset(wire for wire in range(width) if kinds[wire])))
        for a, b in layer:
            if kinds[a] == kinds[b] == 0:
                live[a] = live[b] = live[a] or live[b]
            elif kinds[a] > kinds[b]:
                kinds[a], kinds[b] = kinds[b], kinds[a]
                live[a], live[b] = live[b], live[a]
    return tuple(history)


def opposite_histories(width, layers, low, high, outer=()):
    """Delete equal-sized groups in opposite directions, inside the outer sentinels."""
    wires = (*low, *high, *(wire for wire, _ in outer))
    if (not low or len(low) != len(high) or len(set(wires)) != len(wires)
            or any(not 0 <= wire < width for wire in wires)
            or any(abs(sign) <= len(low) for _, sign in outer)):
        raise ValueError('Expected disjoint equal-sized groups and strictly outer sentinels')
    low_sentinels = tuple((wire, i - len(low)) for i, wire in enumerate(low))
    high_sentinels = tuple((wire, i + 1) for i, wire in enumerate(high))
    return (cone_history(width, layers, high, (*outer, *low_sentinels)),
            cone_history(width, layers, low, (*outer, *high_sentinels)))


def minimum_footprint(reals, remaining):
    """Minimum size of a singleton cone before the remaining layers."""
    if remaining < 0:
        raise ValueError('The prefix exceeds the target depth')
    return (reals + (1 << remaining) - 1) >> remaining


def footprint_targets(width, reals, remaining):
    """Lower bounds for each footprint and for their sum."""
    each = minimum_footprint(reals, remaining)
    joint = minimum_footprint(width, remaining - 1) if remaining else 0
    return each, max(2 * each, joint)


def growth_edges(width, footprint, sentinels):
    """Comparisons that add one real wire to the current footprint."""
    return frozenset((a, b) for a, b in combinations(range(width), 2)
                     if a not in sentinels and b not in sentinels and (a in footprint) != (b in footprint))


def growth_demands(width, prefix, low_inputs, high_inputs, total_depth, outer=()):
    """Return edge sets and the three growth quotas on the next matching."""
    base = width - len(outer)
    remaining = total_depth - len(prefix) - 1
    minimum, combined = footprint_targets(base, base - len(low_inputs), remaining)
    low, high = opposite_histories(width, prefix, low_inputs, high_inputs, outer)
    low_count, high_count = len(low[-1][0]), len(high[-1][0])
    return (growth_edges(width, *low[-1]), growth_edges(width, *high[-1]),
            minimum - low_count, minimum - high_count, combined - low_count - high_count)


def first_shortfall(width, layers, low_inputs, high_inputs, total_depth, outer=()):
    """Check all cuts without choosing the remaining comparisons."""
    base = width - len(outer)
    histories = opposite_histories(width, layers, low_inputs, high_inputs, outer)
    for cut, ((low, _), (high, _)) in enumerate(zip(*histories, strict=True)):
        remaining = total_depth - cut
        minimum, combined = footprint_targets(base, base - len(low_inputs), remaining)
        if min(len(low), len(high)) < minimum or len(low) + len(high) < combined:
            return cut, (len(low), len(high))
    return None


def final_idle_budget(width, prefix, low_inputs, high_inputs, total_depth, outer=()):
    """Bound idle final ranks outside the lowest and highest deleted groups."""
    remaining = total_depth - len(prefix)
    if remaining < 1:
        raise ValueError('The final matching must be outside the given prefix')
    histories = opposite_histories(width, prefix, low_inputs, high_inputs, outer)
    count = sum(len(history[-1][0]) for history in histories)
    return (count << (remaining - 1)) - (width - len(outer))


def five_wire_extension(prefix, pair):
    """Connect the pair early while keeping its descendants on five wires."""
    a, b = pair
    c, bridge = next((u, v) for u, v in prefix[0] if (u, v) != pair)
    d, e = [v for v in range(17) if v not in (a, b, c, bridge)][:2]
    exterior = [v for v in range(17) if v not in (a, b, c, d, e)]
    p, q = max(a, c), min(b, d)
    even = tuple(zip(exterior[::2], exterior[1::2], strict=True))
    odd = tuple(zip(exterior[1:-1:2], exterior[2::2], strict=True))
    return (*prefix, (tuple(sorted((a, c))), *even), (tuple(sorted((b, d))), *odd),
            (tuple(sorted((p, q))),), (tuple(sorted((p, e))),), (), ())


def check_control(width, layers, groups):
    if not verify_all(width, layers):
        raise ValueError('A control does not sort')
    busy = {wire for edge in layers[-1] for wire in edge}
    for low, high in groups:
        if first_shortfall(width, layers, low, high, len(layers)) is not None:
            raise ValueError('A known sorter violates the opposite-deletion cone requirements')
        interior_idle = len(set(range(len(low), width - len(high))) - busy)
        for cut in range(len(layers)):
            budget = final_idle_budget(width, layers[:cut], low, high, len(layers))
            if budget < interior_idle:
                raise ValueError('A known sorter exceeds the final idle budget')


def check():
    directory = Path(__file__).resolve().parents[1]
    for path in CONTROL_NETWORKS:
        layers = json.loads((directory / path).read_text())['layers']
        check_control(17, layers, (((a,), (b,)) for a, b in layers[0]))

    data = census()
    if len(data['shapes']) != 231 or len(data['witnesses']) != 298:
        raise ValueError('The isolated-pair descent changed')
    for shape in data['shapes']:
        prefix = network(shape)
        pair = isolated_pairs(prefix)[0]
        layers = five_wire_extension(prefix, pair)
        a, b = pair
        if first_shortfall(17, layers, (a,), (b,), 10) != (8, (4, 4)):
            raise ValueError('The five-wire extension did not isolate the simultaneous shortfall')

    starts = {row['case_id']: row['layers'] for row in map(json.loads, COVER.read_bytes().splitlines())}
    tested = 0
    for case, restrictions in data['witnesses'].items():
        prefix = starts[case]
        for deleted, sign, _ in restrictions:
            kept = [v for v in range(18) if v != deleted]
            ordinary = project(prefix, deleted)
            pair = isolated_pairs(ordinary)[0]
            wide_pair = tuple(kept[v] for v in pair)
            signs = tuple(sign if wire == deleted else 0 for wire in range(18))
            _, tracks = structural_trace(prefix, signs)
            positions = [tracks.index(wire) for wire in kept]
            lifted = list(prefix)
            for layer in five_wire_extension(ordinary, pair)[2:]:
                physical = []
                for a, b in layer:
                    physical.append(tuple(sorted((positions[a], positions[b]))))
                    if positions[a] > positions[b]:
                        positions[a], positions[b] = positions[b], positions[a]
                lifted.append(tuple(physical))
            outer = ((deleted, 2 * sign),)
            a, b = wide_pair
            if first_shortfall(18, lifted, (a,), (b,), 10, outer) != (8, (4, 4)):
                raise ValueError('The five-wire obstruction did not survive the wide restriction')
            if growth_demands(18, lifted[:-1], (a,), (b,), 10, outer)[2:] != (0, 0, 1):
                raise ValueError('The joint obstruction did not give the expected eighth-layer requirement')
            tested += 1
    print(f'Both depth-ten controls pass. The joint obstruction replays on '
          f'{len(data["shapes"])} projected start shapes and {tested} signed descents.')

    for name in ('dobbelaere18-78-11.json', 'e18_4_d11.json'):
        layers = json.loads((directory / 'd18-search' / 'results' / name).read_text())['layers']
        check_control(18, layers, combinations(layers[0], 2))

    counts = Counter()
    for prefix in starts.values():
        narrow = {cone_history(18, prefix, (*low, *high))[-1][0]
                  for low, high in combinations(prefix[0], 2)}
        relevant = {footprint for footprint in narrow if len(footprint) <= 6}
        if not relevant:
            raise ValueError('A start has no four-input scope at cut eight')
        counts.update(map(len, relevant))
    print(f'All {len(starts)} starts need further comparisons leaving a cut-two footprint by cut eight.'
          f' Distinct footprints per start, summed by size: {dict(sorted(counts.items()))}.')


if __name__ == '__main__':
    check()
