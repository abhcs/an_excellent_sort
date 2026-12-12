"""Crossing bounds for rank transport through several merger layers."""

from collections import defaultdict, deque
from dataclasses import dataclass

from netsat import sorted_mask
from paired_rank_paths import pack_rows
from rank_activity import bit_positions


def rank_bands(width, rows):
    """Pack the origin sets of consecutive ranks seen between nested rows."""
    groups = defaultdict(set)
    for upper in rows:
        if not upper:
            continue
        low = width - upper.bit_count()
        lower = (upper - 1) & upper
        while True:
            if lower in rows:
                groups[low, width - lower.bit_count()].add(upper ^ lower)
            if not lower:
                break
            lower = (lower - 1) & upper
    bands = sorted(groups, key=lambda band: (band[1] - band[0], band[0]))
    return {band: pack_rows(width, groups[band]) for band in bands}


def routed_inputs(layers, output, columns, *, upward=False):
    """Allow a comparison to route either way, preserving disjoint tracks."""
    words = 1 << output
    for layer in reversed(layers):
        for a, b in layer:
            distance = (1 << b) - (1 << a)
            right = columns[b] & ~columns[a]
            predecessors = (words & right) >> distance
            if not upward:
                left = columns[a] & ~columns[b]
                predecessors |= (words & left) << distance
            words |= predecessors
    return words


def failed_band(layers, required, columns, cache, *, upward=False):
    """Find one required rank interval that lacks disjoint routes."""
    for (low, high), masks in required.items():
        if upward and high != len(columns):
            continue
        output = (1 << high) - (1 << low)
        if output not in cache:
            cache[output] = routed_inputs(layers, output, columns, upward=upward)
        missing = masks & ~cache[output]
        if missing:
            return (missing & -missing).bit_length() - 1, output
    return None


@dataclass(frozen=True, order=True)
class FlowCut:
    inputs: int
    outputs: int
    wire_capacity: int
    moves: tuple[tuple[int, int, int], ...]
    region: tuple[int, ...]
    upward: bool

    def comparisons_needed(self, width, chains):
        """Maximize the number of values that enter inside and leave outside."""
        full = (1 << width) - 1
        avoid = tuple(self.outputs if self.inputs >> origin & 1 else full for origin in range(width))
        order = chains.deficient_order(avoid, width + 1)
        if order is None:
            return 0
        crossings = sum(bool(self.inputs >> origin & 1 and not self.outputs >> rank & 1)
                        for rank, origin in enumerate(order))
        return max(0, crossings - self.wire_capacity)

    def upward_comparisons_needed(self, width, rows):
        mandatory = max((row & self.inputs).bit_count()
                        - (self.outputs & sorted_mask(width, row.bit_count())).bit_count()
                        for row in rows)
        return max(0, mandatory - self.wire_capacity)


def separating_cut(width, layers, allowed, inputs, outputs, *, upward=False):
    """Find a separating region, preferring fewer potential gate crossings."""
    depth = len(layers)
    source = 2 * width * (depth + 1)
    sink = source + 1
    residual = [{} for _ in range(sink + 1)]
    scale = 2 * sum(map(len, allowed)) + 1
    protected = (width + 1) * scale

    def entry(t, wire):
        return 2 * (t * width + wire)

    def edge(a, b, capacity):
        residual[a][b] = capacity
        residual[b][a] = 0

    for t in range(depth + 1):
        for wire in range(width):
            node = entry(t, wire)
            edge(node, node + 1, scale)
            if t < depth:
                edge(node + 1, entry(t + 1, wire), protected)
    selections = tuple(set(map(tuple, layer)) for layer in layers)
    for t, (chosen, legal) in enumerate(zip(selections, allowed, strict=True)):
        for a, b in sorted(set(legal) | chosen):
            capacity = protected if (a, b) in chosen else 1
            edge(entry(t, a) + 1, entry(t + 1, b), capacity)
            if not upward:
                edge(entry(t, b) + 1, entry(t + 1, a), capacity)
    for wire in bit_positions(inputs):
        edge(source, entry(0, wire), protected)
    for wire in bit_positions(outputs):
        edge(entry(depth, wire) + 1, sink, protected)

    while True:
        parent = {source: source}
        pending = deque((source,))
        while pending and sink not in parent:
            a = pending.popleft()
            for b, capacity in residual[a].items():
                if capacity and b not in parent:
                    parent[b] = a
                    pending.append(b)
        if sink not in parent:
            break
        b = sink
        amount = protected
        while b != source:
            a = parent[b]
            amount = min(amount, residual[a][b])
            b = a
        b = sink
        while b != source:
            a = parent[b]
            residual[a][b] -= amount
            residual[b][a] += amount
            b = a

    inside = parent.keys()
    input_side = sum(1 << wire for wire in range(width) if entry(0, wire) in inside)
    output_side = sum(1 << wire for wire in range(width) if entry(depth, wire) + 1 in inside)
    wire_capacity = sum(entry(t, wire) in inside and entry(t, wire) + 1 not in inside
                        for t in range(depth + 1) for wire in range(width))
    if (inputs & ~input_side or outputs & output_side or wire_capacity >= inputs.bit_count()
            or any(entry(t, wire) + 1 in inside and entry(t + 1, wire) not in inside
                   for t in range(depth) for wire in range(width))):
        raise ValueError('The movement cut does not separate its band')
    moves = tuple((t, a, b) for t, legal in enumerate(allowed) for a, b in legal
                  if ((entry(t, a) + 1 in inside and entry(t + 1, b) not in inside)
                      or (not upward and entry(t, b) + 1 in inside and entry(t + 1, a) not in inside)))
    if any((a, b) in selections[t] for t, a, b in moves):
        raise ValueError('A selected comparison crosses the separating region')
    return FlowCut(input_side, output_side, wire_capacity, moves, tuple(sorted(inside)), upward)
