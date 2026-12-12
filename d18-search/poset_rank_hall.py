"""Simultaneous rank capacity across a cut of a merger."""

from dataclasses import dataclass
from itertools import combinations

from netsat import neg
from rank_activity import bit_positions
from signed_ten_wire_budget import and_flag, or_flag, require_at_least


@dataclass(frozen=True, order=True)
class RankCut:
    cut: int
    wires: tuple[int, ...]
    order: tuple[int, ...]


def support_cuts(width, layers):
    """Structural input supports, including the zero-layer cut."""
    current = tuple(1 << wire for wire in range(width))
    cuts = [current]
    for layer in layers:
        following = list(current)
        for a, b in layer:
            following[a] = following[b] = current[a] | current[b]
        current = tuple(following)
        cuts.append(current)
    return cuts


class RankChains:
    """Enumerate admissible rank assignments implicitly by their threshold rows."""

    def __init__(self, width, rows):
        full = (1 << width) - 1
        ordered = sorted(rows, key=lambda row: (row.bit_count(), row))
        if not ordered or ordered[0] != 0 or ordered[-1] != full:
            raise ValueError('Rank chains require both constant rows')
        index = {row: i for i, row in enumerate(ordered)}
        self.edges = tuple(
            tuple((index[row | (1 << wire)], wire)
                  for wire in bit_positions(full ^ row) if row | (1 << wire) in index)
            for row in ordered)
        self.next_rank = tuple(1 << (width - 1 - row.bit_count()) for row in ordered[:-1]) + (0,)

    def deficient_order(self, allowed, need):
        """Find an order in which fewer than need origins can serve the cut."""
        cost = [need] * len(self.edges)
        previous = [None] * len(self.edges)
        cost[0] = 0
        for i, (edges, rank) in enumerate(zip(self.edges, self.next_rank, strict=True)):
            if cost[i] == need:
                continue
            for j, origin in edges:
                candidate = cost[i] + bool(allowed[origin] & rank)
                if candidate < cost[j]:
                    cost[j] = candidate
                    previous[j] = i, origin
        state = len(cost) - 1
        if cost[state] == need:
            return None
        order = []
        while state:
            state, origin = previous[state]
            order.append(origin)
        return tuple(order)


def rank_chain_membership(order, membership, width):
    """Return the hosts containing every threshold row of this rank order."""
    if sorted(order) != list(range(width)):
        raise ValueError('A rank order must be a wire permutation')
    row = 0
    hosts = membership.get(row, 0)
    for origin in reversed(order):
        row |= 1 << origin
        hosts &= membership.get(row, 0)
    return hosts


def deficient_cut(width, forward, backward, chains, max_wires=2):
    """Find a cut and a set of wires with too few distinct origins."""
    for cut in range(2, len(forward) - 2):
        for size in range(1, max_wires + 1):
            for wires in combinations(range(width), size):
                if any(forward[cut][v].bit_count() + backward[cut][v].bit_count() >= width + size
                       for v in wires):
                    continue
                allowed = [0] * width
                for wire in wires:
                    for origin in bit_positions(forward[cut][wire]):
                        allowed[origin] |= backward[cut][wire]
                order = chains.deficient_order(allowed, size)
                if order is not None:
                    return RankCut(cut, wires, order)
    return None


def input_reaches(model):
    """Encode exact structural input reaches up to two layers from the end."""
    current = {(wire, origin): wire == origin
               for wire in range(model.n) for origin in range(model.n)}
    cuts = {}
    for t in range(model.r - 2):
        following = {(wire, origin): True if wire == origin else model.new_var()
                     for wire, origin in current}
        for (wire, origin), output in following.items():
            source = current[wire, origin]
            model.add([neg(source), output])
            model.add([neg(output), source, model.used(t, wire)])
        for (a, b), gate in model.g[t].items():
            for origin in range(model.n):
                left, right = current[a, origin], current[b, origin]
                low, high = following[a, origin], following[b, origin]
                model.add([-gate, neg(left), high])
                model.add([-gate, neg(right), low])
                model.add([-gate, neg(low), left, right])
                model.add([-gate, neg(high), left, right])
        current = cuts[t + 1] = following
    return cuts


def require_rank_cut(model, forward, request, guard):
    """Require enough distinct origins for this set of cut wires."""
    cut, wires, order = request.cut, request.wires, request.order
    backward = model.last_two_reaches if cut == model.r - 2 else model.interval_reaches[cut]
    possible = []
    at_cut = forward[cut]
    for rank, origin in enumerate(order):
        paths = [and_flag(model, (at_cut[wire, origin], backward[wire, rank])) for wire in wires]
        possible.append(paths[0] if len(paths) == 1 else or_flag(model, paths))
    require_at_least(model, possible, len(wires), (guard,))
