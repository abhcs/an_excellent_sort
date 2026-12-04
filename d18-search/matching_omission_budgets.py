"""Joint omission limits for a complete matching graph with several signed views."""

from functools import lru_cache


def odd_incidence_patterns(width, supports):
    """Record the parity of the number of wires with each membership pattern."""
    # An extra wire outside the supports permits a perfect matching.
    odd = {0} if width & 1 else set()
    for wire in range(width):
        pattern = sum(1 << i for i, support in enumerate(supports) if support >> wire & 1)
        odd.symmetric_difference_update((pattern,))
    return tuple(sorted(odd))


@lru_cache(maxsize=4_096)
def patterns_fit(odd, limits):
    """Pair odd incidence patterns without exceeding any boundary budget."""
    if not odd:
        return True
    if len(odd) > 2 * sum(limits):
        return False
    allowed = sum(1 << i for i, limit in enumerate(limits) if limit)
    for i, second in enumerate(odd[1:], start=1):
        crossings = odd[0] ^ second
        if crossings & ~allowed:
            continue
        residual = tuple(limit - (crossings >> i & 1) for i, limit in enumerate(limits))
        if patterns_fit(odd[1:i] + odd[i + 1:], residual):
            return True
    return False


def matchable(width, supports, limits):
    """Decide whether all supports can meet their omission limits at once.

    With restricted edges, feasibility in the complete graph is a relaxation.
    A real wire is omitted when it is idle or its mate is outside the support.
    """
    supports = tuple(supports)
    limits = tuple(limits)
    if width < 0 or len(supports) != len(limits) or any(s < 0 or s >> width for s in supports):
        raise ValueError('Expected one valid support per omission limit')
    if any(limit < 0 for limit in limits):
        return False
    effective = {}
    for support, limit in zip(supports, limits, strict=True):
        if limit < support.bit_count():
            old = effective.get(support, limit)
            effective[support] = min(old, limit)
    ordered = tuple(sorted(effective))
    return patterns_fit(odd_incidence_patterns(width, ordered), tuple(effective[s] for s in ordered))
