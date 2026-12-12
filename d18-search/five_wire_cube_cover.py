"""Cover the shared merger images by five-wire restrictions and reuse their depth bounds."""

from collections import defaultdict
from functools import cache
from heapq import heapify, heappop, heappush
from itertools import combinations

from paired_rank_paths import pack_rows
from prefix_compression import structural_trace, variable_tables
from rank_activity import bit_positions


WIDTH = 17
REALS = 5
FULL_COLUMN = (1 << (1 << REALS)) - 1


def cube_rows(free, fixed):
    """List the cube in local Boolean input order."""
    rows = [fixed]
    for wire in bit_positions(free):
        rows += [row | (1 << wire) for row in rows]
    return tuple(rows)


def poset_faces(rows, relations, dimension, *, antichains_only=False):
    """List the free masks and valid bases for signed faces of a full poset image."""
    available = pack_rows(WIDTH, rows)
    columns = variable_tables(WIDTH)
    order = tuple((1 << a) | (1 << b) for a, b in relations)
    for wires in combinations(range(WIDTH), dimension):
        free = sum(1 << wire for wire in wires)
        comparisons = sum(free & pair == pair for pair in order)
        if antichains_only and comparisons:
            continue
        bases = available & (available >> free)
        for wire in wires:
            bases &= ~columns[wire]
        if bases:
            yield free, bases, comparisons


def five_wire_cubes(rows, relations):
    """List all five-wire cubes of an image given by the complete poset."""
    for free, bases, _ in poset_faces(rows, relations, REALS, antichains_only=True):
        for fixed in bit_positions(bases):
            yield free, fixed


def static_preparation_gaps(rows, relations):
    """Compare the poset preparation cost with the known eight-layer bound."""
    if any(a >= b for a, b in relations):
        raise ValueError('The preparation requires a rank-ordered poset')
    result = []
    for width in range(13, WIDTH + 1):
        fewest = min(cost for _, _, cost in poset_faces(rows, relations, width))
        # C_7(width) >= 2 * width - 18. An eighth suffix layer adds at most width // 2 gates.
        lower = 2 * width - 18 - width // 2
        result.append(fewest - lower)
    return tuple(result)


def cube_cover(hosts, relations):
    """Use one shared family of cubes to cover every row of every product."""
    membership = defaultdict(int)
    for host, (rows, order) in enumerate(zip(hosts, relations, strict=True)):
        for cube in five_wire_cubes(rows, order):
            membership[cube] |= 1 << host
    needed = defaultdict(int)
    for host, rows in enumerate(hosts):
        for row in rows:
            needed[row] |= 1 << host
    corners = {cube: cube_rows(*cube) for cube in membership}

    def score(cube):
        mask = membership[cube]
        return -sum((needed[row] & mask).bit_count() for row in corners[cube]), cube

    pending = [score(cube) for cube in corners]
    heapify(pending)
    cover = []
    while pending:
        entry = heappop(pending)
        cube = entry[1]
        revised = score(cube)
        if revised != entry:
            heappush(pending, revised)
            continue
        if not entry[0]:
            break
        mask = membership[cube]
        for row in corners[cube]:
            needed[row] &= ~mask
        cover.append((*cube, mask))
    if any(needed.values()):
        raise ValueError('The five-wire cubes leave rows uncovered')
    return tuple(cover)


def check_cube(free, fixed, rows):
    if (free.bit_count() != REALS or free & fixed or (free | fixed).bit_length() > WIDTH
            or not set(cube_rows(free, fixed)) <= rows):
        raise ValueError('The full five-wire cube is missing from the image')


def signed_kinds(free, fixed):
    return tuple(0 if free >> wire & 1 else 1 if fixed >> wire & 1 else -1 for wire in range(WIDTH))


def projected_columns(layers, free, fixed):
    variables = iter(variable_tables(REALS))
    columns = [next(variables) if kind == 0 else FULL_COLUMN if kind > 0 else 0
               for kind in signed_kinds(free, fixed)]
    for matching in layers:
        for a, b in matching:
            columns[a], columns[b] = columns[a] & columns[b], columns[a] | columns[b]
    return tuple(sorted(column for column in columns if column not in (0, FULL_COLUMN)))


def _successors(state, matchings):
    for matching in matchings:
        if any(not (state[a] & ~state[b] and state[b] & ~state[a]) for a, b in matching):
            continue
        new_state = list(state)
        for a, b in matching:
            new_state[a], new_state[b] = state[a] & state[b], state[a] | state[b]
        yield tuple(sorted(new_state))


@cache
def five_wire_costs():
    """Exact depths and comparison counts, allowing a fixed relabeling at the output."""
    edges = tuple(combinations(range(REALS), 2))
    single = tuple((edge,) for edge in edges)
    pairs = tuple((left, right) for left, right in combinations(edges, 2) if len(set(left + right)) == 4)
    initial = tuple(sorted(variable_tables(REALS)))
    states = [initial]
    seen = {initial}
    for state in states:
        for following in _successors(state, single):
            if following not in seen:
                seen.add(following)
                states.append(following)

    costs = {}
    # Meets and joins of incomparable columns strictly increase this potential.
    states.sort(key=lambda s: sum(column.bit_count() ** 2 for column in s), reverse=True)
    for state in states:
        depth = min((costs[s][0] + 1 for s in _successors(state, single + pairs)), default=0)
        size = min((costs[s][1] + 1 for s in _successors(state, single)), default=0)
        costs[state] = depth, size
    return costs


def blocked_signature(state, remaining):
    """Keep only Boolean tests needed to distinguish the state from all viable states."""
    costs = five_wire_costs()
    if costs[state][0] <= remaining:
        raise ValueError('The five-wire state admits the remaining depth')
    viable = tuple(other for other, (depth, _) in costs.items() if depth <= remaining)
    tests = FULL_COLUMN
    for test in range(1 << REALS):
        trial = tests ^ (1 << test)
        signature = tuple(sorted(column & trial for column in state))
        if not any(tuple(sorted(column & trial for column in other)) == signature for other in viable):
            tests = trial
    return tests, tuple(sorted(column & tests for column in state))


def baseline_depth_cuts(rows, layers):
    """Check two shared five-wire witnesses with two layers left."""
    depth = 6
    for free, fixed in ((2574, 94256), (37388, 90160)):
        check_cube(free, fixed, rows)
        state = projected_columns(layers[:depth], free, fixed)
        tests, signature = blocked_signature(state, len(layers) - depth)
        yield free, fixed, depth, tests, signature


def baseline_size_cuts(rows, relations, layers):
    size = five_wire_costs()[tuple(sorted(variable_tables(REALS)))][1]
    for free, fixed in five_wire_cubes(rows, relations):
        gates, _ = structural_trace(layers, signed_kinds(free, fixed))
        if len(gates) < size:
            check_cube(free, fixed, rows)
            yield free, fixed


def main():
    from six_wire_path_core import check_poset, replay
    from two_layer_context import cubes

    result = replay()
    hosts = tuple(host['rows'] for host in result['bank'])
    orders = tuple(check_poset(WIDTH, rows) for rows in hosts)
    cover = cube_cover(hosts, orders)
    for free, fixed, mask in cover:
        for host in bit_positions(mask):
            check_cube(free, fixed, hosts[host])
    print(f'{len(cover)} five-wire cubes cover the three products shared by {len(result["starts"])} starts.')
    costs = five_wire_costs()
    depth, size = costs[tuple(sorted(variable_tables(REALS)))]
    print(f'{len(costs):,} five-wire states give D(5) = {depth}, S(5) = {size}.')

    common = result['common']
    size_cuts = tuple(baseline_size_cuts(common, check_poset(WIDTH, common), result['baseline_merger']))
    if len(size_cuts) != 20:
        raise ValueError('The common size obstructions have changed')
    print(f'The baseline falls below the comparison minimum in {len(size_cuts)} common cubes.')

    for free, fixed, cut, tests, _ in baseline_depth_cuts(common, result['baseline_merger']):
        state = projected_columns(result['baseline_merger'][:cut], free, fixed)
        image = {sum(((column >> row) & 1) << i for i, column in enumerate(state))
                 for row in range(1 << REALS)}
        if free == 37388 and (len(image) != 10 or next(cubes(REALS, image, dimension=3), None) is not None):
            raise ValueError('The second depth witness must have ten rows and no three-wire cube')
        print(f'At cut {cut}, {tests.bit_count()} rows certify a need for '
              f'{costs[state][0]} remaining layers.')

    for rows, order in zip(hosts, orders, strict=True):
        gaps = static_preparation_gaps(rows, order)
        print(f'{len(rows):,}-row product, signed preparation gaps at widths 13–17: {gaps}.')


if __name__ == '__main__':
    main()
