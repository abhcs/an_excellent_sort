"""Check the rank bounds for an isolated pair's first two merging layers."""

from itertools import combinations


def interleavings(size, p, q, deleted):
    """Ranks on the four outputs of the first two crossing comparisons."""
    if deleted == 0:
        pair = combinations(range(size + 2), 2)
    elif deleted < 0:
        pair = ((-1, y) for y in range(size + 1))
    else:
        pair = ((x, size + 1) for x in range(size + 1))
    for x, y in pair:
        ranks = [r for r in range(size + (2 if deleted == 0 else 1)) if r not in (x, y)]
        yield [*sorted((x, ranks[p])), *sorted((y, ranks[q]))]


def matchings(wires):
    if not wires:
        yield ()
        return
    a, *rest = wires
    yield from matchings(rest)
    for b in rest:
        for tail in matchings([v for v in rest if v != b]):
            yield ((a, b), *tail)


def can_meet_rank_capacity(size, p, q, internal, outside, capacity):
    """Read only outputs whose rank is independent of any external comparison."""
    for deleted in (-1, 0, 1):
        seen = tuple(set() for _ in range(4))
        real_width = size + (2 if deleted == 0 else 1)
        for row in interleavings(size, p, q, deleted):
            for a, b in internal:
                row[a], row[b] = sorted((row[a], row[b]))
            for wire, rank in enumerate(row):
                if wire not in outside and 0 <= rank < real_width:
                    seen[wire].add(rank)
        if any(len(ranks) > capacity for ranks in seen):
            return False
    return True


def audit(capacity):
    size = 2 * capacity - 1
    checked = feasible = 0
    # In the checked cases the second crossing has no outside contact.
    # The first crossing may have outside contacts on none, one, or both ports.
    for count in range(3):
        for outside in combinations(range(2), count):
            for internal in matchings([wire for wire in range(4) if wire not in outside]):
                for p in range(size):
                    for q in range(size):
                        if p == q:
                            continue
                        checked += 1
                        if can_meet_rank_capacity(size, p, q, internal, outside, capacity):
                            feasible += 1
                            if not capacity - 2 <= q <= capacity:
                                raise ValueError('The second crossing evades the near-median bound')
    if not feasible:
        raise ValueError('The check has no rank-feasible control')
    return checked, feasible


if __name__ == '__main__':
    for capacity in (4, 8):
        checked, feasible = audit(capacity)
        print(f'Capacity {capacity}. All {checked:,} patterns checked, with {feasible:,} rank-feasible cases.')
