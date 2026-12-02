"""Check whether one matching can meet row-count bounds at several ranks."""

from collections import defaultdict
from functools import cache

from rank_activity import bit_positions, covers_required_wires, final_matchings, nonredundant_columns, rank_columns


BOUNDARY, NEED_TWO, AFTER_TWO, END_COMPONENT, CYCLE_MIDDLE, CYCLE_END = range(6)
# Each transition gives a capacity, whether the final layer pairs across
# this cut, and the next state. A component always ends at a capacity-one cut.
CAPACITY_TRANSITIONS = (
    ((1, False, BOUNDARY), (2, False, AFTER_TWO), (2, True, END_COMPONENT),
     (3, True, NEED_TWO), (4, True, CYCLE_MIDDLE)),
    ((2, False, AFTER_TWO),),
    ((1, False, BOUNDARY), (3, True, END_COMPONENT), (5, True, NEED_TWO)),
    ((1, False, BOUNDARY),),
    ((4, False, CYCLE_END),),
    ((4, True, END_COMPONENT),),
)


@cache
def paired_cuts(width):
    endings = final_matchings(width)
    return tuple(sum(1 << i for i, ending in enumerate(endings) if ending >> (cut - 1) & 1)
                 for cut in range(1, width + 1))


def capacity_profile_support(counts, cuts=0, *, finals=None):
    """Find a last-two capacity profile above counts with the given boundaries.

    When finals is supplied, return its supported subset as a bit mask.
    Otherwise return 1 for feasibility without enumerating any matchings.
    """
    if counts[0] > 1:
        return 0
    pairs = (0,) * (len(counts) - 1) if finals is None else paired_cuts(len(counts) - 1)
    states = [0] * len(CAPACITY_TRANSITIONS)
    states[BOUNDARY] = 1 if finals is None else finals
    for cut, (minimum, pair) in enumerate(zip(counts[1:], pairs, strict=True), 1):
        following = [0] * len(states)
        required_boundary = cuts >> cut & 1
        for ways, transitions in zip(states, CAPACITY_TRANSITIONS, strict=True):
            if not ways:
                continue
            for capacity, paired, target in transitions:
                if capacity >= minimum and (not required_boundary or capacity == 1):
                    allowed = ways if finals is None else ways & (pair if paired else ~pair)
                    following[target] |= allowed
        if not any(following):
            return 0
        states = following
    return states[BOUNDARY]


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


def matching_with_variations(neighbors, required, edges, allowed, variations):
    """Cover required wires while witnessing a nonconstant output at each rank."""
    width = len(neighbors)
    activities = []
    for edge in bit_positions(allowed):
        a, b = edges[edge]
        activities.append(((1 << a) | (1 << b), sum(1 << i for i, (pairs, _) in enumerate(variations)
                                                   if pairs >> edge & 1)))
    for wire in range(width):
        if not required >> wire & 1:
            activities.append((1 << wire, sum(1 << i for i, (_, idle) in enumerate(variations)
                                              if idle >> wire & 1)))
    options = tuple(tuple((used, hits) for used, hits in activities if hits >> i & 1)
                    for i in range(len(variations)))

    @cache
    def extend(free, pending):
        if not pending:
            return covers_required_wires([mates & free for mates in neighbors], required & free)
        smallest = min((tuple((used, hits) for used, hits in options[i] if used & free == used)
                        for i in bit_positions(pending)), key=len)
        return any(extend(free ^ used, pending & ~hits) for used, hits in smallest)

    return extend((1 << width) - 1, (1 << len(variations)) - 1)


def compression_possible(width, buckets, edges, *, mandatory=0, node_limit=None):
    """Find whether one matching meets all (rows, output count) bounds.

    Edges are allowed normalized pairs and mandatory is a mask of wires
    that must be matched. Return (None, nodes) if the search is capped.
    """
    levels = ((i, tuple(sorted(set(rows))), cap) for i, (rows, cap) in enumerate(buckets))
    overfull = [(i, rows, cap) for i, rows, cap in levels if len(rows) > cap]
    support, nodes = _compression_search(width, overfull, edges, mandatory, node_limit)
    return (None if support is None else bool(support)), nodes


def _compression_search(width, levels, edges, mandatory, node_limit, *, counts=(), cuts=0, finals=None):
    levels = sorted(levels, key=lambda item: (item[2] - len(item[1]), item[1]))
    edges = tuple(edges)
    full = (1 << len(edges)) - 1
    equality = equality_constraints(width, edges)
    variations = {}

    @cache
    def matchable(allowed, needed, varying=0):
        neighbors = [0] * width
        for index in bit_positions(allowed):
            a, b = edges[index]
            neighbors[a] |= 1 << b
            neighbors[b] |= 1 << a
        if varying:
            return matching_with_variations(neighbors, needed, edges, allowed,
                                            tuple(variations[i] for i in bit_positions(varying)))
        return covers_required_wires(neighbors, needed)

    tables = []
    for level, rows, cap in levels:
        restrictions = [tuple(equality(y & ~x, x & ~y) for y in rows) for x in rows]
        failures = [sum(not matchable(allowed, mandatory | needed) for allowed, needed in row)
                    for row in restrictions]
        order = sorted(range(len(rows)), key=lambda i: -failures[i])
        tables.append((level, restrictions, order, cap))
        if counts:
            forbidden = changed = 0
            for allow, wires in restrictions[0]:
                forbidden |= full ^ allow
                changed |= wires
            variations[level] = forbidden, changed

    @cache
    def profile_mask(lower, boundaries):
        return capacity_profile_support(lower, boundaries, finals=finals)

    class SearchLimit(Exception):
        pass

    nodes = 0

    @cache
    def extend(bucket, position, representatives, allowed, needed, lower, boundaries, varying, targets):
        nonlocal nodes
        nodes += 1
        if node_limit is not None and nodes > node_limit:
            raise SearchLimit
        if bucket == len(tables):
            return targets
        level, restrictions, order, cap = tables[bucket]
        if position == len(order):
            if lower:
                if len(representatives) == 1:
                    boundaries |= 1 << level
                    targets &= profile_mask(lower, boundaries)
                else:
                    varying |= 1 << level
                    if not matchable(allowed, needed, varying):
                        return 0
            return targets and extend(bucket + 1, 0, (), allowed, needed, lower, boundaries, varying, targets)
        row = order[position]
        supported = 0
        for representative in representatives:
            permit, changed = restrictions[representative][row]
            narrowed = allowed & permit
            cover = needed | changed
            if matchable(narrowed, cover, varying):
                supported |= extend(bucket, position + 1, representatives, narrowed, cover,
                                    lower, boundaries, varying, targets & ~supported)
                if supported == targets:
                    return supported
        count = len(representatives) + 1
        if count > cap:
            return supported
        pending = targets & ~supported
        if lower and count > 1:
            lower = (*lower[:level], count, *lower[level + 1:])
            pending &= profile_mask(lower, boundaries)
        if pending:
            supported |= extend(bucket, position + 1, (*representatives, row), allowed, needed,
                                lower, boundaries, varying, pending)
        return supported

    try:
        targets = profile_mask(counts, cuts) if counts else 1
        result = (extend(0, 0, (), full, mandatory, counts, cuts, 0, targets)
                  if targets and matchable(full, mandatory) else 0)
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


def three_layer_profile_support(width, image, *, finals=None, node_limit=None):
    """Test rank compression on the full image of a standard comparator prefix.

    Return the supported final mask, or 1 for feasibility if none was supplied.
    A node limit can return None for an inconclusive search.
    """
    image = frozenset(image)
    buckets = [[] for _ in range(width + 1)]
    for word in sorted(image):
        buckets[width - word.bit_count()].append(word)
    cuts = sum(1 << z for z, rows in enumerate(buckets) if len(rows) == 1)
    levels = [(z, tuple(rows), 5) for z, rows in enumerate(buckets) if len(rows) > 1]
    columns = rank_columns(width, image)[0]
    edges = [(a, b) for a, b in nonredundant_columns(columns) if b - a <= 7]
    return _compression_search(width, levels, edges, 0, node_limit, counts=(1,) * (width + 1),
                               cuts=cuts, finals=finals)
