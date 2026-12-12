"""Transport ordered rank requirements through part of the first matching."""

from collections import defaultdict
from dataclasses import dataclass

from netsat import apply_layers, neg
from ordered_rank_paths import ordered_paths, require_ordered_paths
from rank_activity import bit_positions


@dataclass(frozen=True, order=True)
class FirstCutRoute:
    order: tuple[int, int, int]
    rank: int
    edges: tuple[tuple[int, int], ...]
    idle: tuple[int, ...] = ()

    def applies(self, layer):
        busy = {wire for edge in layer for wire in edge}
        return all(edge in layer for edge in self.edges) and busy.isdisjoint(self.idle)


def row_memberships(hosts):
    membership = defaultdict(int)
    for i, rows in enumerate(hosts):
        for row in rows:
            membership[row] |= 1 << i
    return membership


def image_membership(membership, layer):
    result = defaultdict(int)
    for row, hosts in membership.items():
        result[apply_layers((layer,), row)] |= hosts
    return result


def chain_memberships(width, membership):
    """Count the hosts witnessing each four-row chain, by order and starting rank."""
    full = (1 << width) - 1
    neighbors = {}
    for row, hosts in membership.items():
        choices = []
        for wire in bit_positions(full ^ row):
            above = row | (1 << wire)
            common = hosts & membership.get(above, 0)
            if common:
                choices.append((above, wire, common))
        neighbors[row] = choices

    chains = defaultdict(int)
    for row, changes in neighbors.items():
        rank = width - 3 - row.bit_count()
        if rank < 0:
            continue
        for second, high, first in changes:
            for third, mid, second_hosts in neighbors[second]:
                common = first & second_hosts
                if not common:
                    continue
                for _, low, third_hosts in neighbors[third]:
                    witnessed = common & third_hosts
                    if witnessed:
                        chains[((low, mid, high), rank)] |= witnessed
    return chains


def guarded_chain_hosts(width, membership, request):
    """Find witnesses using only the comparisons incident to the marks."""
    marks = set(request.order)
    busy = {wire for edge in request.edges for wire in edge}
    if (len(marks) != 3 or any(not 0 <= wire < width for wire in marks)
            or not 0 <= request.rank <= width - 3 or len(busy) != 2 * len(request.edges)
            or any(not 0 <= a < b < width or marks.isdisjoint((a, b)) for a, b in request.edges)
            or request.idle != tuple(sorted(marks - busy))):
        raise ValueError('A first-cut route has an invalid guard')
    projected = image_membership(membership, request.edges)
    low, mid, high = (1 << wire for wire in request.order)
    free = low | mid | high
    wanted_weight = width - 3 - request.rank
    witnessed = 0
    for row, hosts in projected.items():
        if row & free or row.bit_count() != wanted_weight:
            continue
        witnessed |= (hosts & projected.get(row | high, 0)
                      & projected.get(row | high | mid, 0) & projected.get(row | free, 0))
    return witnessed


def failed_guarded_route(width, membership, all_hosts, network, learned):
    """Find a shared failure whose guard fixes at most three activities."""
    layer = tuple(sorted(map(tuple, network[0])))
    starts = ordered_paths(network[1:])
    scope = tuple(starts(tuple(range(rank, rank + 3))) for rank in range(width - 2))
    for request in learned:
        if request.applies(layer) and request.order not in scope[request.rank]:
            raise ValueError('The network violates an encoded first-cut rank requirement')

    after = image_membership(membership, layer)
    mates = {wire: mate for a, b in layer for wire, mate in ((a, b), (b, a))}
    requests = []
    for (order, rank), hosts in chain_memberships(width, after).items():
        if hosts == all_hosts and order not in scope[rank]:
            edges = tuple(sorted({tuple(sorted((wire, mates[wire]))) for wire in order if wire in mates}))
            idle = tuple(sorted(wire for wire in order if wire not in mates))
            requests.append(FirstCutRoute(order, rank, edges, idle))
    requests.sort(key=lambda item: (len(item.edges) + len(item.idle), item))
    return next((request for request in requests
                 if guarded_chain_hosts(width, membership, request) == all_hosts), None)


def require_first_cut_route(model, request):
    """Impose the ordered paths whenever the specified first activities occur."""
    active = tuple(model.g[0].get(edge, False) for edge in request.edges)
    if any(flag is False for flag in active):
        return
    idle = tuple(neg(model.used(0, wire)) for wire in request.idle)
    require_ordered_paths(model, request.order, request.rank, start=1, guard=(*active, *idle))
