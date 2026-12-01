"""Reuse smaller merger bounds on every contiguous truncation of the runs."""

from argparse import ArgumentParser
from functools import cache
from itertools import combinations, product

from backward_rank import activity_support, final_quotas, sources_by_rank
from fastcore import apply_layer
from rank_activity import bit_positions, rank_activity_filter, rank_columns, shared_final_activity


def threshold_three_runs(depth):
    """A width at which three nonempty runs need more than depth layers."""
    return {2: 3, 3: 5, 4: 9, 5: 17}.get(depth, (1 << depth) - 1)


def run_masks(sizes):
    start = 0
    for size in sizes:
        yield ((1 << size) - 1) << start
        start += size


@cache
def windows(sizes, total, nonempty):
    """Keep a contiguous real interval per run and fix the other positions."""
    starts = (0, sizes[0], sizes[0] + sizes[1])
    choices = []
    for start, size, block in zip(starts, sizes, run_masks(sizes), strict=True):
        choices.append(tuple((length, ((1 << length) - 1) << (start + left),
                              block & ~((1 << (start + left + length)) - 1))
                             for length in range(size + 1)
                             for left in range(size - length + 1)))
    return tuple((tuple(real for _, real, _ in row), sum(high for _, _, high in row))
                 for row in product(*choices)
                 if sum(length for length, _, _ in row) == total
                 and sum(bool(real) for _, real, _ in row) >= nonempty)


def merged_groups(groups, high, layer):
    """Propagate real groups through one layer of a signed restriction."""
    groups = list(groups)
    owner = {wire: index for index, group in enumerate(groups) for wire in bit_positions(group)}
    parents = list(range(len(groups)))

    def root(index):
        while parents[index] != index:
            index = parents[index]
        return index

    for a, b in layer:
        left, right = owner.get(a), owner.get(b)
        if left is not None and right is not None:
            parents[root(right)] = root(left)
        elif left is not None and not (high >> b & 1):
            groups[left] ^= (1 << a) | (1 << b)
        elif right is not None and high >> a & 1:
            groups[right] ^= (1 << a) | (1 << b)
    merged = [0] * len(groups)
    for index, group in enumerate(groups):
        merged[root(index)] |= group
    return tuple(group for group in merged if group)


def minimal_scopes(scopes):
    minimal = []
    for scope in sorted(set(scopes), key=int.bit_count):
        if not any(old & scope == old for old in minimal):
            minimal.append(scope)
    return minimal


class MatchingGraph:
    """A graph whose matchings must use an edge from each required scope."""

    def __init__(self, width, edges):
        self.edges = tuple(edges)
        self.bits = {edge: 1 << i for i, edge in enumerate(self.edges)}
        self.incident = [sum(bit for edge, bit in self.bits.items() if v in edge) for v in range(width)]
        self.conflicts = [self.incident[a] | self.incident[b] for a, b in self.edges]

    def cuts(self, groups, connected):
        cross = [sum(self.bits.get(tuple(sorted((u, v))), 0)
                     for u in bit_positions(a) for v in bit_positions(b))
                 for a, b in combinations(groups, 2)]
        if connected and len(cross) == 3:
            # With three groups, connection means that none is isolated.
            return [a | b for a, b in combinations(cross, 2)]
        if len(cross) == 3 or (connected and len(cross) == 1):
            return [sum(cross)]
        return []

    def covering(self, scopes, *, extend):
        scopes = minimal_scopes(scopes)
        covered = [0] * len(self.edges)
        for i, scope in enumerate(scopes):
            for j in bit_positions(scope):
                covered[j] |= 1 << i
        seen = set()

        def visit(needed, available, chosen):
            if not needed:
                yield chosen, available
                return
            key = needed, available, chosen if extend else 0
            if key in seen:
                return
            options = min((scopes[i] & available for i in bit_positions(needed)), key=int.bit_count)
            for i in bit_positions(options):
                yield from visit(needed & ~covered[i], available & ~self.conflicts[i], chosen | 1 << i)
            seen.add(key)

        yield from visit((1 << len(scopes)) - 1, (1 << len(self.edges)) - 1, 0)

    def layers(self, scopes):
        """Enumerate each covering matching, including its optional comparisons."""
        seen = set()
        emitted = set()

        def extra(chosen, available):
            key = chosen, available
            if key in seen:
                return
            seen.add(key)
            if chosen not in emitted:
                emitted.add(chosen)
                yield tuple(self.edges[i] for i in bit_positions(chosen))
            for i in bit_positions(available):
                later = available & ~self.conflicts[i] & ~((1 << i) - 1)
                yield from extra(chosen | 1 << i, later)

        for chosen, available in self.covering(scopes, extend=True):
            yield from extra(chosen, available)


def run_image(sizes):
    blocks = tuple(run_masks(sizes))
    columns = [tuple(block & ~((1 << bit) - 1) for bit in bit_positions(block))
               for block in blocks]
    return frozenset(sum(row) for row in product(*((0, *column) for column in columns)))


def rank_graph(width, image, after_layer, edges):
    columns, interval, _ = rank_columns(width, image)
    capacity = 1 << after_layer

    def possible(column):
        low, high = interval(column)
        return high - low < capacity

    choices = ((a, b) for a, b in edges
               if possible(columns[a] & columns[b]) and possible(columns[a] | columns[b]))
    graph = MatchingGraph(width, choices)
    return graph, [graph.incident[v] for v, column in enumerate(columns) if not possible(column)]


def second_graph(width, image, remaining, edges, *, joint_rank):
    graph, scopes = rank_graph(width, image, remaining - 2, edges)
    if 0 in scopes:
        return graph, scopes
    sources = sources_by_rank(width, image)
    if next(final_quotas(sources, remaining - 1), None) is None:
        return graph, [0]
    if not joint_rank:
        return graph, scopes
    active, need, _, isolated = rank_activity_filter(width, image, graph.edges, remaining=remaining - 3)
    if isolated is not None:
        return graph, [0]
    finals, choices = shared_final_activity(width, image, active, remaining=remaining - 3,
                                            required=need, matching_check=True)
    if not finals:
        return graph, [0]
    allowed, mates, idle = activity_support(
        width, ((i, quotas) for i, quotas in final_quotas(sources, remaining - 1) if finals >> i & 1), active)
    if not allowed:
        return graph, [0]
    graph = MatchingGraph(width, ((a, b) for a, b in active if choices[a].get(b, 0) & mates[a, b]))
    return graph, [graph.incident[v] for v, support in enumerate(choices) if not support.get(None, 0) & idle[v]]


def descent(sizes, remaining, *, second=False, joint_rank=False, first_limit=None):
    """Return an exclusion and the number of first matchings examined.

    An exclusion uses only previously proved smaller merger bounds and
    rank reachability. A false result can be due to a surviving relaxation
    or to the first-matching limit.
    """
    sizes = tuple(sorted(sizes))
    if len(sizes) != 3 or sizes[0] < 1 or remaining < 3 or (second and remaining < 4):
        raise ValueError('Expected three nonempty runs and enough layers for the descent')
    width = sum(sizes)
    image = run_image(sizes)
    edges = tuple(combinations(range(width), 2))
    owners = [i for i, size in enumerate(sizes) for _ in range(size)]
    cross = ((a, b) for a, b in edges if owners[a] != owners[b])
    first, required = rank_graph(width, image, remaining - 1, cross)
    restrictions = ((1 + (1 << (remaining - 1)), 2, True),
                    (threshold_three_runs(remaining - 1), 3, False))
    for total, count, connected in restrictions:
        for window in {row for row, _ in windows(sizes, total, count)}:
            required.extend(first.cuts(tuple(group for group in window if group), connected))
    if not second:
        return next(first.covering(required, extend=False), None) is None, 0

    restrictions = ((1 + (1 << (remaining - 2)), 2, True),
                    (threshold_three_runs(remaining - 2), 3, False))
    views = [(windows(sizes, total, count), connected) for total, count, connected in restrictions]
    examined = 0
    for layer in first.layers(required):
        if first_limit is not None and examined == first_limit:
            return False, examined
        examined += 1
        cut = apply_layer(width, image, layer)
        graph, scopes = second_graph(width, cut, remaining, edges, joint_rank=joint_rank)
        for rows, connected in views:
            if 0 in scopes:
                break
            for window, high in rows:
                scopes.extend(graph.cuts(merged_groups(window, high, layer), connected))
                if 0 in scopes:
                    break
        if 0 not in scopes and next(graph.covering(scopes, extend=False), None) is not None:
            return False, examined
    return True, examined


def verify_seventeen():
    """Replay every three-run shape for the five-layer bound at width seventeen."""
    for a in range(1, 17 // 3 + 1):
        for b in range(a, (17 - a) // 2 + 1):
            sizes = a, b, 17 - a - b
            excluded, _ = descent(sizes, 5)
            if excluded:
                print(sizes, 'one-layer scopes', flush=True)
                continue
            joint_rank = sizes in {(1, 1, 15), (1, 2, 14)}
            excluded, count = descent(sizes, 5, second=True, joint_rank=joint_rank)
            if not excluded:
                raise ValueError(f'A five-layer relaxation survived for {sizes}')
            print(sizes, count, 'first matchings excluded by two-layer scopes', flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--verify-seventeen', action='store_true')
    args = parser.parse_args()
    if not args.verify_seventeen:
        parser.error('Select --verify-seventeen to replay the seventeen-wire bound')
    verify_seventeen()


if __name__ == '__main__':
    main()
