"""Disjoint paths forced by two-bit differences in a comparator image."""

from itertools import combinations

from prefix_compression import variable_tables


def pack_rows(width, rows):
    bits = bytearray(((1 << width) + 7) // 8)
    for row in rows:
        bits[row // 8] |= 1 << (row % 8)
    return int.from_bytes(bits, 'little')


def common_pair_requirements(width, hosts):
    """Return input pairs and adjacent output ranks required by every host."""
    words_by_weight = [[] for _ in range(width + 1)]
    for word in range(1 << width):
        words_by_weight[word.bit_count()].append(word)
    # Index by the first of the two adjacent output ranks.
    by_rank = tuple(pack_rows(width, words_by_weight[k]) for k in range(width - 2, -1, -1))
    columns = variable_tables(width)
    images = tuple(pack_rows(width, rows) for rows in hosts)
    required = []
    for a, b in combinations(range(width), 2):
        delta = (1 << a) | (1 << b)
        no_bits = ~(columns[a] | columns[b])
        lower_rows = tuple(image & (image >> delta) & no_bits for image in images)
        for rank, weight in enumerate(by_rank):
            if all(rows & weight for rows in lower_rows):
                required.append((a, b, rank))
    return tuple(required)


def adjacent_pair_reach(width, network):
    """Propagate the possible adjacent output pairs backward through a suffix."""
    return _adjacent_pair_routes(width, network, require_meeting=False)


def adjacent_pair_meetings(width, network):
    """Keep adjacent output pairs that can share a comparator on their routes."""
    return _adjacent_pair_routes(width, network, require_meeting=True)


def _adjacent_pair_routes(width, network, *, require_meeting):
    pairs = tuple(combinations(range(width), 2))
    reach = {(a, b): 1 << a if b == a + 1 else 0 for a, b in pairs}
    meetings = dict.fromkeys(pairs, 0)
    for layer in reversed(network):
        mates = list(range(width))
        for a, b in layer:
            mates[a], mates[b] = b, a
        previous, shared = {}, {}
        for a, b in pairs:
            x, y = mates[a], mates[b]
            ranks = reach[a, b]
            if x == b:
                shared[a, b] = ranks
            else:
                alternatives = (tuple(sorted((x, b))), tuple(sorted((a, y))), tuple(sorted((x, y))))
                for positions in alternatives:
                    ranks |= reach[positions]
                if require_meeting:
                    both = meetings[a, b]
                    for positions in alternatives:
                        both |= meetings[positions]
                    shared[a, b] = both
            previous[a, b] = ranks
        reach, meetings = previous, shared
    return meetings if require_meeting else reach
