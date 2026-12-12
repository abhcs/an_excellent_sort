"""Share Boolean propagation for Hamming neighbors in a merger certificate."""

from collections import defaultdict
from heapq import heapify, heappop, heappush

from netsat import neg, sorted_mask
from rank_activity import bit_positions


def neighbor_cover(width, hosts):
    """Cover every unsorted row of every host by a row or one of its Hamming neighbors."""
    members = defaultdict(int)
    for i, rows in enumerate(hosts):
        for row in rows:
            members[row] |= 1 << i
    neighborhoods = {
        row: tuple(other for other in (row, *(row ^ (1 << wire) for wire in range(width)))
                   if members.get(other, 0) & mask)
        for row, mask in members.items()
    }
    uncovered = dict(members)
    for weight in range(width + 1):
        if (row := sorted_mask(width, weight)) in uncovered:
            uncovered[row] = 0

    def key(row):
        gain = sum((uncovered[other] & members[row]).bit_count() for other in neighborhoods[row])
        return -gain, -members[row].bit_count(), row

    pending = [key(row) for row in members]
    heapify(pending)
    while pending:
        entry = heappop(pending)
        row = entry[-1]
        current = key(row)
        if entry != current:
            heappush(pending, current)
            continue
        if not entry[0]:
            break
        covered = tuple((other, mask) for other in neighborhoods[row]
                        if (mask := uncovered[other] & members[row]))
        for other, mask in covered:
            uncovered[other] ^= mask
        yield row, covered
    if any(uncovered.values()):
        raise ValueError('The neighbor cover leaves an unsorted row uncovered')


def neighbor_destinations(width, layers, row):
    """Trace where flipping each input bit changes the final Boolean row."""
    bits = [row >> wire & 1 for wire in range(width)]
    origins = [1 << wire for wire in range(width)]
    for layer in layers:
        for a, b in layer:
            left, right = bits[a], bits[b]
            first, second = origins[a], origins[b]
            origins[a] = (first if right else 0) | (second if left else 0)
            origins[b] = (first if not right else 0) | (second if not left else 0)
            bits[a], bits[b] = left & right, left | right
    destinations = [None] * width
    for output, inputs in enumerate(origins):
        for wire in bit_positions(inputs):
            destinations[wire] = output
    return tuple(destinations)


def require_neighbors(model, row, covered, selectors):
    """Require a center and its selected neighbors to sort under each host guard."""
    width, depth = model.n, model.r
    guards = 0
    requested = defaultdict(int)
    for other, mask in covered:
        guards |= mask
        if other != row:
            difference = other ^ row
            if difference.bit_count() != 1:
                raise ValueError('A covered neighbor must differ on one wire')
            requested[difference.bit_length() - 1] |= mask
    sorted_row = sorted_mask(width, row.bit_count())
    for wire, value in enumerate(model.prefix_row(row, depth)):
        expected = value if sorted_row >> wire & 1 else neg(value)
        for host in bit_positions(guards):
            model.add([-selectors[host], expected])
    if not requested:
        return

    boundary = width - row.bit_count()
    targets = tuple(rank for rank in (boundary - 1, boundary) if 0 <= rank < width)
    eligible = tuple(wire in targets for wire in range(width))
    for t in reversed(range(depth)):
        possible = {wire for wire, flag in enumerate(eligible) if flag is not False}
        for a, b in model.g[t]:
            if eligible[a] is not False or eligible[b] is not False:
                possible.update((a, b))
        if t == 0:
            possible.intersection_update(requested)
        earlier = tuple(model.new_var() if wire in possible else False for wire in range(width))
        base = model.prefix_row(row, t)
        for wire, flag in enumerate(earlier):
            if flag is not False:
                model.add([-flag, model.used(t, wire), eligible[wire]])
        for (a, b), gate in model.g[t].items():
            for wire, partner in ((a, b), (b, a)):
                flag = earlier[wire]
                if flag is not False:
                    model.add([-flag, -gate, neg(base[partner]), eligible[a]])
                    model.add([-flag, -gate, base[partner], eligible[b]])
        eligible = earlier
    for wire, mask in requested.items():
        for host in bit_positions(mask):
            model.add([-selectors[host], eligible[wire]])
