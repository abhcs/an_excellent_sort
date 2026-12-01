"""Require rank witnesses for the third layer to share their first two matchings."""

from functools import cache
from itertools import combinations

from rank_activity import bit_positions, final_support


def agree(left, right):
    """Check selected and forbidden edge masks in the first two layers."""
    return not (left[0] & right[1] or left[1] & right[0]
                or left[2] & right[3] or left[3] & right[2])


def merge(left, right):
    return tuple(a | b for a, b in zip(left, right, strict=True))


def guarded_matching(options):
    """Cover every wire with a disjoint activity and consistent earlier choices."""
    @cache
    def extend(free, earlier):
        if not free:
            return True
        smallest = None
        for wire in bit_positions(free):
            choices = [(used, guard) for used, guard in options[wire]
                       if used & free == used and agree(guard, earlier)]
            if not choices:
                return False
            if smallest is None or len(choices) < len(smallest):
                smallest = choices
                if len(smallest) == 1:
                    break
        return any(extend(free ^ used, merge(guard, earlier)) for used, guard in smallest)

    return extend((1 << len(options)) - 1, (0, 0, 0, 0))


def joint_activity_finals(width, finals, events, constructions, remaining, interval, pair_support, *, maximal):
    """Check whether the surviving rank activities realize three simultaneous matchings."""
    pair_bits = {edge: 1 << i for i, edge in enumerate(combinations(range(width), 2))}
    incident = [0] * width
    for (a, b), bit in pair_bits.items():
        incident[a] |= bit
        incident[b] |= bit

    def constraints(wire, mate):
        if mate is None:
            return 0, incident[wire]
        pair = pair_bits[min(wire, mate), max(wire, mate)]
        return pair, (incident[wire] | incident[mate]) & ~pair

    witnesses = {}
    for event, mask, first_a, first_b in constructions:
        mask &= events.get(event, 0) & finals
        if not mask:
            continue
        a, b, _, _ = event
        first = constraints(a, first_a)
        if b is not None:
            first = merge(first, constraints(b, first_b))
        guard = (*first, *constraints(a, b))
        key = event, guard
        witnesses[key] = witnesses.get(key, 0) | mask

    available = [[] for _ in range(width)]
    for ((a, b, lo, hi), guard), mask in witnesses.items():
        available[a].append((b, lo, guard, mask))
        if b is not None:
            available[b].append((a, hi, guard, mask))

    retained = 0
    for i in bit_positions(finals):
        final = 1 << i
        domains = [[(mate, column, guard) for mate, column, guard, mask in choices if mask & final]
                   for choices in available]
        options = [set() for _ in range(width)]
        for wire, choices in enumerate(domains):
            for _, column, guard in choices:
                if final_support(width, remaining, *interval(column)) & final:
                    options[wire].add((1 << wire, guard))
        for a, b in combinations(range(width), 2):
            used = (1 << a) | (1 << b)
            for mate, left, guard in domains[a]:
                if mate == b:
                    continue
                for partner, right, other_guard in domains[b]:
                    if maximal and mate is None and partner is None:
                        continue
                    if (left & ~right and agree(guard, other_guard)
                            and pair_support(left, right, remaining) & final):
                        activity = used, merge(guard, other_guard)
                        options[a].add(activity)
                        options[b].add(activity)
        if guarded_matching(options):
            retained |= final
    return retained
