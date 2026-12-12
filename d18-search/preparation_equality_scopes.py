"""Replay the shared signed matching obstruction in the C_8(17) equality case."""

from collections import defaultdict
from itertools import combinations, product

from eight_layer_preparation import TEMPLATES, matching_layers, projected_shapes, six_by_eight_shapes
from prefix_compression import restriction_state
from preparation_comparisons import effective_edges, minimal_scopes, minimum_comparisons, terminal_pairs
from r0381_obligation_cover import fastcore
from rank_activity import bit_positions


WIDTH = 16
FULL = (1 << WIDTH) - 1
EDGE_BITS = {edge: 1 << i for i, edge in enumerate(combinations(range(WIDTH), 2))}
SURVIVOR_TEMPLATES = (
    TEMPLATES[0],
    (('H', '00'), ('H', '00'), ('H', '012'), ('H', '012'), ('H', '012')),
    TEMPLATES[2],
)


def can_balance(gates, first_count, cap):
    first, second = gates[:first_count], gates[first_count:]
    first_ports = {v for edge in first for v in edge}
    second_ports = {v for edge in second for v in edge}
    forced_first = sum(not second_ports.isdisjoint(edge) for edge in first)
    forced_second = sum(not first_ports.isdisjoint(edge) for edge in second)
    return len(gates) <= 2 * cap and max(forced_first, forced_second) <= cap


def matching_scopes(prefix, legal):
    """Join D(17) sparse-start bounds and preparation counts on the same matching."""
    first, second = prefix
    minimum = 8 if can_balance(first + second, len(first), 7) else minimum_comparisons(WIDTH) - 14
    scopes = {sum(EDGE_BITS[edge] for edge in legal): minimum}
    for removed in range(1, 6):
        width = WIDTH - removed
        cap = width - 9
        for pairs in combinations(first, removed):
            for ports in product((0, 1), repeat=removed):
                signs = [0] * WIDTH
                for pair, role in zip(pairs, ports, strict=True):
                    signs[pair[role]] = 2 * role - 1
                gates, tracks, functions = restriction_state(prefix, tuple(signs))
                count = len(gates)
                need = minimum_comparisons(width) - count
                if can_balance(gates, len(first) - removed, cap):
                    need = max(need, cap + 1)
                tight = width >= 13 and count == 2 * width - 18
                if need <= 0 and not tight:
                    continue
                columns = tuple(functions.get(track) for track in tracks)
                effective = tuple(edge for edge in effective_edges(columns) if edge in legal)
                if need > 0:
                    scope = sum(EDGE_BITS[e] for e in effective)
                    scopes[scope] = max(scopes.get(scope, 0), need)
                if tight:
                    terminals, _ = terminal_pairs(gates, tracks)
                    for sites in terminals:
                        scope = sum(EDGE_BITS[e] for e in effective if any(sites >> v & 1 for v in e))
                        scopes[scope] = max(scopes.get(scope, 0), 1)
    return minimal_scopes(scopes.items())


def feasible_matching(legal, scopes):
    """Search the bounded matching graph directly, using no solver or suffix simulation."""
    minimum_size = max((need for _, need in scopes), default=0)
    neighbors = [[] for _ in range(WIDTH)]
    for a, b in sorted(legal):
        flag = EDGE_BITS[a, b]
        misses = sum(1 << i for i, (scope, _) in enumerate(scopes) if not scope & flag)
        neighbors[a].append((b, misses))
        neighbors[b].append((a, misses))

    def visit(free, left, allowances):
        if not left:
            return ()
        can_idle = free.bit_count() > 2 * left
        best = None
        for wire in bit_positions(free):
            options = tuple((v, misses) for v, misses in neighbors[wire]
                            if free >> v & 1 and not (misses & allowances[0]))
            if not options:
                return visit(free ^ (1 << wire), left, allowances) if can_idle else None
            if best is None or len(options) < len(best):
                pivot, best = wire, options
            if len(best) == 1:
                break
        free ^= 1 << pivot
        for mate, misses in best:
            # Move every affected scope down one allowance bucket.
            updated = tuple((bucket & ~misses) | (following & misses) for bucket, following in
                            zip(allowances, (*allowances[1:], 0), strict=True))
            rest = visit(free ^ (1 << mate), left - 1, updated)
            if rest is not None:
                return (tuple(sorted((pivot, mate))), *rest)
        return visit(free, left, allowances) if can_idle else None

    for size in range(WIDTH // 2, minimum_size - 1, -1):
        allowances = [0] * (size + 1)
        for i, (_, need) in enumerate(scopes):
            allowances[size - need] |= 1 << i
        result = visit(FULL, size, tuple(allowances))
        if result is not None:
            mask = sum(EDGE_BITS[e] for e in result)
            if any((mask & scope).bit_count() < need for scope, need in scopes):
                raise ValueError('The matching does not meet its scopes')
            return result
    return None


def replay():
    hosts = tuple(sorted(set(six_by_eight_shapes())))
    live = []
    for shape in hosts:
        prefix = matching_layers(shape)
        image = fastcore.outputs(WIDTH, prefix)
        legal = set(fastcore.nonredundant(WIDTH, image))
        scopes = matching_scopes(prefix, legal)
        if feasible_matching(legal, scopes) is not None:
            live.append(prefix)
    covers = defaultdict(int)
    for index, prefix in enumerate(live):
        for shape in set(projected_shapes(prefix)):
            covers[shape] |= 1 << index
    union = 0
    additions = []
    for shape in SURVIVOR_TEMPLATES:
        mask = covers[shape]
        additions.append((mask & ~union).bit_count())
        union |= mask
    best_pair = max((a | b).bit_count() for a, b in combinations(covers.values(), 2))
    result = len(hosts), len(live), union.bit_count(), tuple(additions), best_pair
    if result != (141, 86, 86, (69, 11, 6), 84):
        raise ValueError(f'The signed equality cover changed {result}')
    return result


if __name__ == '__main__':
    hosts, live, covered, additions, best_pair = replay()
    print(f'The shared signed scopes refute {hosts - live} of {hosts} sixteen-wire hosts.')
    print(f'Three projections cover the remaining {covered}, adding {additions}. The best pair covers {best_pair}.')
