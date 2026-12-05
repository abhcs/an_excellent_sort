"""Combine necessary projected matchings using their common comparisons."""

from collections import defaultdict
from functools import lru_cache
from typing import NamedTuple

from signed_fourth_cover import BITS, edges_in
from sparse_fourth_image_counts import template_scope


EDGE_ENDPOINTS = tuple((1 << a) | (1 << b) for a, b in BITS)


class FourthProjection(NamedTuple):
    scope: int
    patterns: frozenset[int]


def place_catalogue(second, order, matchings):
    """Translate a local catalogue to physical comparisons in a checked placement."""
    bits = {edge: BITS[tuple(sorted((order[edge[0]], order[edge[1]])))]
            for edge in template_scope(len(order), second)}
    return FourthProjection(sum(bits.values()),
                            frozenset(sum(bits[edge] for edge in layer) for layer in matchings))


@lru_cache(maxsize=32_768)
def occupied_wires(pattern):
    used = 0
    for edge in edges_in(pattern):
        used |= EDGE_ENDPOINTS[edge]
    return used


def supported_patterns(left, right):
    """Keep left patterns that can be combined with at least one right pattern."""
    left_scope, left_patterns = left
    right_scope, right_patterns = right
    shared = left_scope & right_scope
    supports = defaultdict(set)
    for pattern in right_patterns:
        supports[pattern & shared].add(occupied_wires(pattern))

    @lru_cache(maxsize=None)
    def compatible(common, forbidden_wires):
        return any(not (used & forbidden_wires) for used in supports.get(common, ()))

    def has_support(pattern):
        common = pattern & shared
        used = occupied_wires(pattern)
        return compatible(common, used & ~occupied_wires(common))

    return FourthProjection(left_scope, frozenset(pattern for pattern in left_patterns if has_support(pattern)))


def prune_catalogues(factors):
    """Remove pairwise-incompatible projections to a fixed point."""
    factors = list(factors)
    pending = {(i, j) for i in range(len(factors)) for j in range(len(factors)) if i != j}
    while pending:
        i, j = pending.pop()
        filtered = supported_patterns(factors[i], factors[j])
        if len(filtered.patterns) == len(factors[i].patterns):
            continue
        factors[i] = filtered
        if not filtered.patterns:
            break
        pending.update((k, i) for k in range(len(factors)) if k != i)
    return tuple(factors)


def accepts_fourth(fourth, factors):
    return all(fourth & scope in patterns for scope, patterns in factors)
