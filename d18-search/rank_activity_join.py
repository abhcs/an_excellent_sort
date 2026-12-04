"""Require rank witnesses for the third layer to share their first two matchings."""

from functools import cache
from itertools import combinations

from rank_activity import bit_positions, final_matchings, final_support


def agree(left, right):
    """Check selected and forbidden edge masks in the first two layers."""
    return not (left[0] & right[1] or left[1] & right[0]
                or left[2] & right[3] or left[3] & right[2])


def merge(left, right):
    return tuple(a | b for a, b in zip(left, right, strict=True))


@cache
def activity_guards(width):
    """Encode a comparator or idle choice as selected and forbidden edges."""
    pair_bits = {edge: 1 << i for i, edge in enumerate(combinations(range(width), 2))}
    incident = [0] * width
    for (a, b), bit in pair_bits.items():
        incident[a] |= bit
        incident[b] |= bit
    guards = [{None: (0, mask)} for mask in incident]
    for (a, b), bit in pair_bits.items():
        guard = bit, (incident[a] | incident[b]) & ~bit
        guards[a][b] = guards[b][a] = guard
    return guards


def guarded_matching(options, budget, quota_bits, first_feasible=None):
    """Cover every wire with a disjoint activity and consistent earlier choices."""
    @cache
    def port_guards():
        by_ports = {}
        for choices in options:
            for used, guard, _ in choices:
                by_ports[used] = merge(by_ports.get(used, (0, 0, 0, 0)), guard)
        return by_ports

    @cache
    def frontier(free):
        relevant = (0, 0, 0, 0)
        for used, guard in port_guards().items():
            if used & free == used:
                relevant = merge(relevant, guard)
        return relevant

    def descend(free, earlier, slack):
        if first_feasible is None and any(earlier):
            select_first, forbid_first, select_second, forbid_second = frontier(free)
            earlier = (earlier[0] & forbid_first, earlier[1] & select_first,
                       earlier[2] & forbid_second, earlier[3] & select_second)
        return extend(free, earlier, slack)

    @cache
    def extend(free, earlier, slack):
        if first_feasible is not None and not first_feasible(*earlier[:2]):
            return False
        if not free:
            return True
        smallest = None
        for wire in bit_positions(free):
            choices = []
            for used, guard, cost in options[wire]:
                if used & free != used or not agree(guard, earlier):
                    continue
                remaining = slack - cost
                if remaining & quota_bits == quota_bits:
                    choices.append((used, guard, remaining))
            if not choices:
                return False
            if smallest is None or len(choices) < len(smallest):
                smallest = choices
                if len(smallest) == 1:
                    break
        return any(descend(free ^ used, merge(guard, earlier), remaining)
                   for used, guard, remaining in smallest)

    return extend((1 << len(options)) - 1, (0, 0, 0, 0), budget)


def block_rank_budget(width, ending, depth):
    """Pack a source quota per final-layer block, with a bit to detect overspending."""
    capacity = 1 << (depth - 1)
    # The high bit in each field pays for a local underflow without borrowing
    # from the next field. A cleared high bit signals an overspent quota.
    stride = width.bit_length() + 1
    quota_bit = 1 << (stride - 1)
    blocks = []
    budget = quota_bits = 0
    for rank in range(width):
        if rank and ending >> (rank - 1) & 1:
            continue
        last = rank + (ending >> rank & 1)
        limit = (last - rank + 1) * capacity
        if limit >= width:
            continue
        offset = len(blocks) * stride
        quota_bits |= quota_bit << offset
        budget |= (quota_bit | limit) << offset
        blocks.append((rank, last, 1 << offset))

    @cache
    def charge(lo, hi):
        return sum(unit for start, end, unit in blocks if start <= hi and lo <= end)

    return budget, quota_bits, charge


def joint_activity_finals(width, finals, events, constructions, remaining, interval, pair_support, *, maximal,
                          first_feasible=None):
    """Check whether the surviving rank activities realize three simultaneous matchings."""
    guards = activity_guards(width)
    witnesses = {}
    for event, mask, first_a, first_b in constructions:
        mask &= events.get(event, 0) & finals
        if not mask:
            continue
        a, b, _, _ = event
        first = guards[a][first_a]
        if b is not None:
            first = merge(first, guards[b][first_b])
        if first_feasible is not None and not first_feasible(*first):
            continue
        guard = (*first, *guards[a][b])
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
        budget, quota_bits, charge = block_rank_budget(width, final_matchings(width)[i], remaining)
        domains = [[(mate, column, guard) for mate, column, guard, mask in choices if mask & final]
                   for choices in available]
        options = [set() for _ in range(width)]
        for wire, choices in enumerate(domains):
            for _, column, guard in choices:
                span = interval(column)
                if final_support(width, remaining, *span) & final:
                    options[wire].add((1 << wire, guard, charge(*span)))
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
                        cost = charge(*interval(left & right)) + charge(*interval(left | right))
                        activity = used, merge(guard, other_guard), cost
                        options[a].add(activity)
                        options[b].add(activity)
        if guarded_matching(options, budget, quota_bits, first_feasible):
            retained |= final
    return retained
