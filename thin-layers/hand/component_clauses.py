"""Crossing clauses from the nine-real component theorem at cut D-4."""

from functools import lru_cache

from late_layer_rules import pairs
from prefix_compression import restrictions


MAX_CLAUSES = 64


def advance(state, layer):
    """Move signed types and maintain component masks in physical wire labels."""
    negative, positive, components = state
    components = list(components)
    for left, right in layer:
        low, high = 1 << left, 1 << right
        if (negative & high and not negative & low) or (positive & low and not positive & high):
            both = low | high
            if negative & both:
                negative ^= both
            if positive & both:
                positive ^= both
            for index, block in enumerate(components):
                if bool(block & low) != bool(block & high):
                    components[index] ^= both
        elif not (negative | positive) & (low | high):
            a = next(i for i, block in enumerate(components) if block & low)
            b = next(i for i, block in enumerate(components) if block & high)
            if a != b:
                components[a] |= components[b]
                components.pop(b)
    return negative, positive, tuple(sorted(components))


@lru_cache(maxsize=128)
def signed_states(width, prefix):
    result = set()
    for signs in restrictions(width, 9):
        negative = sum(1 << i for i, sign in enumerate(signs) if sign < 0)
        positive = sum(1 << i for i, sign in enumerate(signs) if sign > 0)
        components = tuple(1 << i for i, sign in enumerate(signs) if not sign)
        state = negative, positive, components
        for layer in prefix:
            state = advance(state, layer)
            if len(state[2]) < 3:
                break
        if len(state[2]) >= 3:
            result.add(state)
    return tuple(sorted(result))


@lru_cache(maxsize=30000)
def crossing_clauses(width, components):
    """Enumerate ordered-by-first-use groupings into three nonempty blocks."""
    result = []
    components = sorted(components, key=lambda block: (-block.bit_count(), block))

    def partition(index, first, second, third):
        if index == len(components):
            if second and third:
                real = first | second | third
                result.append(tuple((a, b) for a, b in pairs(width)
                                    if real & (1 << a) and real & (1 << b)
                                    and not any(block & (1 << a) and block & (1 << b)
                                                for block in (first, second, third))))
            return
        block = components[index]
        partition(index + 1, first | block, second, third)
        partition(index + 1, first, second | block, third)
        if second:
            partition(index + 1, first, second, third | block)

    partition(1, components[0], 0, 0)
    return tuple(result)


def fourth_clauses(width, prefix, fourth, limit=MAX_CLAUSES):
    """Each returned clause needs a hit in layer five of a depth-nine sorter."""
    prefix = tuple(tuple(map(tuple, layer)) for layer in prefix)
    groups = {advance(state, fourth)[2] for state in signed_states(width, prefix)}
    rules = {clause for group in groups if len(group) >= 3
             for clause in crossing_clauses(width, group)}
    return sorted(rules, key=lambda clause: (len(clause), clause))[:limit]
