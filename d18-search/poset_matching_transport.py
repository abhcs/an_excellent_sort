"""Exact preservation of a Boolean order image by one matching."""

from itertools import combinations

from rank_activity import bit_positions


def upward_closures(width, order):
    """Represent each principal up-set of an increasingly labelled poset."""
    upward = [1 << wire for wire in range(width)]
    following = [[] for _ in range(width)]
    for a, b in order:
        if not 0 <= a < b < width:
            raise ValueError('Order edges must point to larger labels')
        following[a].append(b)
    for a in reversed(range(width)):
        for b in following[a]:
            upward[a] |= upward[b]
    return tuple(upward)


def matching_terms(width, matching):
    """Return the input sets that minimally make each output one."""
    terms = [(1 << wire,) for wire in range(width)]
    occupied = 0
    for a, b in matching:
        if not 0 <= a < b < width:
            raise ValueError('Expected a standard matching')
        ends = (1 << a) | (1 << b)
        if occupied & ends:
            raise ValueError('Expected disjoint comparisons')
        occupied |= ends
        terms[a] = (ends,)
        terms[b] = (1 << a, 1 << b)
    return terms


def order_violation(width, order, matching):
    """Find an input up-set whose output violates an order edge, if any."""
    order = tuple(order)
    upward = upward_closures(width, order)
    terms = matching_terms(width, matching)
    closed = {}
    for supports in terms:
        for support in supports:
            if support not in closed:
                row = 0
                for wire in bit_positions(support):
                    row |= upward[wire]
                closed[support] = row
    for a, b in order:
        for support in terms[a]:
            row = closed[support]
            if not any(row & witness == witness for witness in terms[b]):
                return (a, b), row
    return None


def stable_comparisons(width, order):
    """Find effective single comparisons that preserve the whole order image."""
    upward = upward_closures(width, order)
    down = tuple(sum(1 << a for a in range(width) if upward[a] >> b & 1) for b in range(width))
    return tuple((a, b) for a, b in combinations(range(width), 2)
                 if not upward[a] >> b & 1
                 and (down[a] ^ (1 << a)) & ~down[b] == 0
                 and (upward[b] ^ (1 << b)) & ~upward[a] == 0)
