"""Matching constraints from sparse preparation of sorted runs."""

from functools import cache
from itertools import combinations

from component_depth_bound import prefix_components, structural_trace
from d17_fifth_intersection import edge_bits
from merger_interval_descent import merged_groups
from rank_activity import bit_positions
from two_run_connectivity import component_masks


# T_3(width, cap) >= 10 in the D(17) descent.
D17_CAPS = {11: 2, 12: 3, 13: 4, 14: 5}
D17_SPARSE_LAYERS = 3
D17_SPARSE_LOWER_DEPTH = 10
D17_SPARSE_SUFFIX_LIMIT = D17_SPARSE_LOWER_DEPTH - 1 - D17_SPARSE_LAYERS


def require_sparse_suffix(remaining):
    if not 0 <= remaining <= D17_SPARSE_SUFFIX_LIMIT:
        raise ValueError(f'The D(17) sparse-start bound leaves at most {D17_SPARSE_SUFFIX_LIMIT} '
                         f'suffix layers, but this exclusion has {remaining}')


def preparation_fits(sizes, cap):
    """Test the three-layer preparation using standard sorters on up to four wires."""
    if any(size > 4 for size in sizes):
        return False
    fours, threes, twos = (sizes.count(size) for size in (4, 3, 2))
    return 2 * fours + threes <= cap and 5 * fours + 3 * threes + twos <= 3 * cap


@cache
def maximal_preparable_partitions(sizes, cap):
    """Return the coarsest partitions whose blocks still fit sparse preparation."""
    if not preparation_fits(sizes, cap):
        return ()
    weights = {1 << i: size for i, size in enumerate(sizes)}
    initial = tuple(weights)
    pending = [initial]
    seen = {initial}
    maximal = []
    for partition in pending:
        can_merge = False
        for a, b in combinations(partition, 2):
            merged = a | b
            weight = weights[a] + weights[b]
            if weight > 4:
                continue
            others = tuple(block for block in partition if block not in (a, b))
            if not preparation_fits((weight, *(weights[block] for block in others)), cap):
                continue
            can_merge = True
            child = tuple(sorted((*others, merged)))
            if child not in seen:
                weights[merged] = weight
                seen.add(child)
                pending.append(child)
        if not can_merge:
            maximal.append(partition)
    return tuple(maximal)


def preparable_blocks(groups, cap):
    """Map the shape's maximal preparable partitions to physical wires."""
    groups = tuple(sorted(groups, key=int.bit_count))
    partitions = maximal_preparable_partitions(tuple(group.bit_count() for group in groups), cap)
    for partition in partitions:
        yield tuple(sorted(sum(groups[index] for index in bit_positions(block)) for block in partition))


def crossing_mask(bits, blocks):
    return sum(bits[tuple(sorted((a, b)))] for left, right in combinations(blocks, 2)
               for a in bit_positions(left) for b in bit_positions(right))


def crossing_scopes(width, groups, legal, cap):
    """Return edge masks that the next matching must meet on this restriction."""
    bits = edge_bits(width)
    available = sum(bits[edge] for edge in legal)
    return {crossing_mask(bits, blocks) & available for blocks in preparable_blocks(groups, cap)}


def sparse_crossing_scopes(prefix, legal, placements):
    """Check signed placements for a cut with at most six layers after the next matching."""
    scopes = set()
    for signs in placements:
        cap = D17_CAPS.get(signs.count(0))
        if cap is None:
            continue
        groups = component_masks(prefix, signs)
        scopes.update(crossing_scopes(len(signs), groups, legal, cap))
    return scopes


def sparse_partition_bank(width, prefix, placements):
    """Prepare signed block partitions once, before choosing the next two matchings."""
    partitions = set()
    for signs in placements:
        cap = D17_CAPS.get(signs.count(0))
        if cap is None:
            continue
        groups = tuple(sum(1 << wire for wire in wires) for wires, _, _ in prefix_components(prefix, signs))
        blocks = tuple(preparable_blocks(groups, cap))
        if blocks:
            _, tracks = structural_trace(prefix, signs)
            high = sum(1 << v for v, track in enumerate(tracks) if signs[track] > 0)
            partitions.update((partition, high) for partition in blocks)
    bits = edge_bits(width)
    rows = tuple((blocks, high, crossing_mask(bits, blocks)) for blocks, high in sorted(partitions))
    columns = [bytearray((len(rows) + 7) // 8) for _ in bits]
    for index, (_, _, crossing) in enumerate(rows):
        byte, bit = divmod(index, 8)
        for edge in bit_positions(crossing):
            columns[edge][byte] |= 1 << bit
    return rows, tuple(int.from_bytes(column, 'little') for column in columns)


def transported_crossing_scopes(width, bank, layer, legal):
    """Carry unresolved partition requirements through the first of two matchings."""
    bits = edge_bits(width)
    available = sum(bits[edge] for edge in legal)
    rows, crossed_by_edge = bank
    pending = (1 << len(rows)) - 1
    for edge in layer:
        pending &= ~crossed_by_edge[bits[edge].bit_length() - 1]
    scopes = set()
    for index in bit_positions(pending):
        blocks, high, crossing = rows[index]
        routed = merged_groups(blocks, high, layer)
        scope = crossing if routed == blocks else crossing_mask(bits, routed)
        scopes.add(scope & available)
    return scopes
