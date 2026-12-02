"""Check whether one matching can meet row-count bounds at several ranks."""

from collections import defaultdict
from functools import cache

from rank_activity import bit_positions, covers_required_wires, nonredundant_columns, rank_columns


def equality_constraints(width, edges):
    """Compile row equality as restrictions on a common comparator matching."""
    incident = [[] for _ in range(width)]
    for index, (a, b) in enumerate(edges):
        incident[a].append((b, 1 << index))
        incident[b].append((a, 1 << index))
    full = (1 << len(edges)) - 1

    @cache
    def required(added, removed):
        changed = added | removed
        forbidden = 0
        for wire in bit_positions(changed):
            opposite = removed if added >> wire & 1 else added
            for mate, edge in incident[wire]:
                if not opposite >> mate & 1:
                    forbidden |= edge
        return full ^ forbidden, changed

    return required


def compression_possible(width, buckets, edges, *, mandatory=0, node_limit=None):
    """Find whether one matching meets all (rows, output count) bounds.

    Edges are allowed normalized pairs and mandatory is a mask of wires
    that must be matched. Return (None, nodes) if the search is capped.
    """
    overfull = [(tuple(sorted(set(rows))), cap) for rows, cap in buckets]
    overfull = sorted(((rows, cap) for rows, cap in overfull if len(rows) > cap),
                      key=lambda item: (item[1] - len(item[0]), item[0]))
    edges = tuple(edges)
    full = (1 << len(edges)) - 1
    equality = equality_constraints(width, edges)

    @cache
    def matchable(allowed, needed):
        neighbors = [0] * width
        for index in bit_positions(allowed):
            a, b = edges[index]
            neighbors[a] |= 1 << b
            neighbors[b] |= 1 << a
        return covers_required_wires(neighbors, needed)

    tables = []
    for rows, cap in overfull:
        restrictions = [tuple(equality(y & ~x, x & ~y) for y in rows) for x in rows]
        failures = [sum(not matchable(allowed, mandatory | needed) for allowed, needed in row)
                    for row in restrictions]
        order = sorted(range(len(rows)), key=lambda i: -failures[i])
        tables.append((restrictions, order, cap))

    class SearchLimit(Exception):
        pass

    nodes = 0

    @cache
    def extend(bucket, position, representatives, allowed, needed):
        nonlocal nodes
        nodes += 1
        if node_limit is not None and nodes > node_limit:
            raise SearchLimit
        if bucket == len(tables):
            return True
        restrictions, order, cap = tables[bucket]
        if position == len(order):
            return extend(bucket + 1, 0, (), allowed, needed)
        row = order[position]
        for representative in representatives:
            permit, changed = restrictions[representative][row]
            narrowed = allowed & permit
            cover = needed | changed
            if matchable(narrowed, cover) and extend(bucket, position + 1, representatives, narrowed, cover):
                return True
        return (len(representatives) < cap
                and extend(bucket, position + 1, (*representatives, row), allowed, needed))

    try:
        result = matchable(full, mandatory) and extend(0, 0, (), full, mandatory)
    except SearchLimit:
        return None, nodes
    return result, nodes


def three_layer_compression(width, image, *, node_limit=None):
    """Apply the last-two rank capacity before the third-to-last matching."""
    image = frozenset(image)
    buckets = defaultdict(set)
    for word in image:
        buckets[word.bit_count()].add(word)
    packed = rank_columns(width, image)
    edges = [(a, b) for a, b in nonredundant_columns(packed[0]) if b - a <= 7]
    return compression_possible(width, ((rows, 5) for rows in buckets.values()), edges,
                                node_limit=node_limit)
