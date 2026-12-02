"""Rank-cone bounds on the first and last layers of a completion."""

from collections import Counter
from functools import cache, lru_cache
from itertools import combinations

from rank_activity import bit_positions, covers_required_wires, final_matchings, final_support, rank_columns


@cache
def final_indices(width):
    return {layer: i for i, layer in enumerate(final_matchings(width))}


def sources_by_rank(width, image):
    return column_sources_by_rank(rank_columns(width, image))


def column_sources_by_rank(packed):
    columns, interval, _ = packed
    spans = [interval(column) for column in columns]
    return tuple(sum(1 << wire for wire, (low, high) in enumerate(spans) if low <= rank <= high)
                 for rank in range(len(columns)))


def final_quotas(sources, depth):
    """Yield final-layer indices and first-layer edge quotas within source sets.

    Each quota is (wires, minimum, saturated). Saturation requires the
    entire set to consist of edges of the first matching.
    """
    if depth < 2:
        raise ValueError('Backward matching quotas require two remaining layers')
    width = len(sources)
    capacity = 1 << (depth - 2)
    singles = tuple((wires, capacity) for wires in sources)
    pairs = tuple((a | b, 2 * capacity) for a, b in zip(sources, sources[1:]))
    indices = final_indices(width)

    def extend(rank, last, quotas, saturated):
        if rank == width:
            yield indices[last], quotas
            return
        modes = [(*singles[rank], 1, 0)]
        if rank + 1 < width:
            modes.append((*pairs[rank], 2, 1 << rank))
        for wires, bound, step, edge in modes:
            minimum = wires.bit_count() - bound
            if minimum > bound:
                continue
            full = minimum == bound
            if full and any((wires & other).bit_count() % 2 for other in saturated):
                continue
            new_quotas = (*quotas, (wires, minimum, full)) if minimum > 0 else quotas
            new_saturated = (*saturated, wires) if full else saturated
            yield from extend(rank + step, last | edge, new_quotas, new_saturated)

    yield from extend(0, 0, (), ())


def activity_support(width, endings, edges):
    """Group every possible activity by the final layers that permit it."""
    edge_masks = {edge: 0 for edge in edges}
    idle_masks = [0] * width
    finals = unrestricted = 0
    for index, quotas in endings:
        bit = 1 << index
        finals |= bit
        saturated = [wires for wires, _, full in quotas if full]
        if not saturated:
            unrestricted |= bit
            continue
        profiles = [sum(1 << i for i, mask in enumerate(saturated) if mask >> wire & 1)
                    for wire in range(width)]
        for wire, profile in enumerate(profiles):
            if not profile:
                idle_masks[wire] |= bit
        for a, b in edge_masks:
            if profiles[a] == profiles[b]:
                edge_masks[a, b] |= bit
    return (finals, {edge: mask | unrestricted for edge, mask in edge_masks.items()},
            [mask | unrestricted for mask in idle_masks])


def quota_profiles(width, quotas):
    """Encode each wire by its source-set memberships and each quota by its slack."""
    limits = {}
    for wires, minimum, _ in quotas:
        slack = wires.bit_count() - 2 * minimum
        limits[wires] = min(limits.get(wires, slack), slack)
    profiles = [0] * width
    for i, wires in enumerate(limits):
        for wire in bit_positions(wires):
            profiles[wire] |= 1 << i
    return tuple(profiles), tuple(limits.values())


def odd_profiles(profiles, free):
    odd = set()
    for wire in bit_positions(free):
        odd.symmetric_difference_update((profiles[wire],))
    return tuple(sorted(odd - {0}))


def debit(budget, difference):
    return tuple(count - (difference >> i & 1) for i, count in enumerate(budget))


@lru_cache(maxsize=32_768)
def odd_profiles_fit(profiles, budget):
    """Test simultaneous quotas when all comparisons and idles are available."""
    if any(count < 0 for count in budget):
        return False
    if all(sum(profile >> i & 1 for profile in profiles) <= count for i, count in enumerate(budget)):
        return True
    saturated = sum(1 << i for i, count in enumerate(budget) if count == 0)
    counts = Counter(profile & saturated for profile in profiles)
    if any(profile and count % 2 for profile, count in counts.items()):
        return False
    profile = min(profiles, key=lambda p: (counts[p & saturated] + (not p & saturated), p))
    remaining = tuple(p for p in profiles if p != profile)
    partners = (0, *remaining)
    for mate in partners:
        difference = profile ^ mate
        if difference & saturated:
            continue
        if odd_profiles_fit(tuple(p for p in remaining if p != mate), debit(budget, difference)):
            return True
    return False


def quota_matching(neighbors, required, quotas):
    """Test one matching against the allowed edges, mandatory wires and rank quotas."""
    if not quotas:
        return covers_required_wires(neighbors, required)
    profiles, budget = quota_profiles(len(neighbors), quotas)
    if any(count < 0 for count in budget):
        return False

    @cache
    def search(free, slack):
        if not free:
            return True
        if not odd_profiles_fit(odd_profiles(profiles, free), slack):
            return False
        saturated = sum(1 << i for i, count in enumerate(slack) if count == 0)
        choices = []
        for wire in bit_positions(free):
            profile = profiles[wire]
            mates = tuple(v for v in bit_positions(neighbors[wire] & free)
                          if (profile ^ profiles[v]) & saturated == 0)
            idle = not (required >> wire & 1 or profile & saturated)
            choices.append((len(mates) + idle, wire, idle, mates))
        count, wire, idle, mates = min(choices)
        if not count:
            return False
        rest = free ^ (1 << wire)
        profile = profiles[wire]
        if idle and search(rest, debit(slack, profile)):
            return True
        return any(search(rest ^ (1 << mate), debit(slack, profile ^ profiles[mate])) for mate in mates)

    return search((1 << len(neighbors)) - 1, budget)


def joint_quota_finals(width, image, depth, *, candidates=None, activities=None):
    return joint_quota_columns(rank_columns(width, image), depth, candidates=candidates, activities=activities)


def joint_quota_columns(packed, depth, *, candidates=None, activities=None):
    """Return final-layer masks before and after joining edge support with quotas."""
    if depth < 2:
        raise ValueError('Backward matching quotas require two remaining layers')
    columns, interval, pair_support = packed
    width = len(columns)
    if activities is None:
        allowed_idle = [final_support(width, depth - 1, *interval(col)) for col in columns]
        allowed_edges = {(a, b): pair_support(columns[a], columns[b], depth - 1)
                         for a, b in combinations(range(width), 2) if columns[a] & ~columns[b]}
    else:
        allowed_idle = [row.get(None, 0) for row in activities]
        allowed_edges = {(a, b): mask for a, row in enumerate(activities)
                         for b, mask in row.items() if b is not None and a < b}
    before = after = 0
    for index, quotas in final_quotas(column_sources_by_rank(packed), depth):
        bit = 1 << index
        if candidates is not None and not candidates & bit:
            continue
        neighbors = [0] * width
        for (a, b), mask in allowed_edges.items():
            if mask & bit:
                neighbors[a] |= 1 << b
                neighbors[b] |= 1 << a
        required = sum(1 << wire for wire, mask in enumerate(allowed_idle) if not mask & bit)
        if covers_required_wires(neighbors, required):
            before |= bit
            if not quotas or quota_matching(neighbors, required, quotas):
                after |= bit
    return before, after
