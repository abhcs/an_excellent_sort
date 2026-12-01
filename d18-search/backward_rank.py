"""Rank-cone bounds on the first and last layers of a completion."""

from functools import cache

from rank_activity import final_matchings, rank_columns


@cache
def final_indices(width):
    return {layer: i for i, layer in enumerate(final_matchings(width))}


def sources_by_rank(width, image):
    columns, interval, _ = rank_columns(width, image)
    spans = [interval(column) for column in columns]
    return tuple(sum(1 << wire for wire, (low, high) in enumerate(spans) if low <= rank <= high)
                 for rank in range(width))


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
