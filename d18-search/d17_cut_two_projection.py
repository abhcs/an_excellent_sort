"""Reuse narrow cut-two fibers after effective third comparisons."""

from functools import lru_cache
from itertools import combinations

from d17_cut_two_transport import CutTwoTransport
from signed_fourth_cover import BITS, edges_in, packed_signed_fibers


@lru_cache(maxsize=1)
def inversion_masks(width):
    ones = [sum(1 << state for state in range(1 << width) if state >> wire & 1)
            for wire in range(width)]
    return {(a, b): (ones[a] & ~ones[b], ones[b] & ~ones[a])
            for a, b in combinations(range(width), 2)}


@lru_cache(maxsize=32_768)
def projected_fiber(fiber, matching, width):
    """Apply ascending comparisons to a bitset indexed by binary states."""
    masks = inversion_masks(width)
    for a, b in matching:
        moved = fiber & masks[a, b][0]
        distance = (1 << b) - (1 << a)
        fiber = (fiber ^ moved) | (moved << distance)
    return fiber


def project_third(third, local_wires, fixed, fiber, inversions):
    """Split a matching on a signed fiber into narrow comparisons and fixed routing."""
    effective = []
    route = {}
    high = fixed
    for a, b in third:
        left, right = local_wires.get(a), local_wires.get(b)
        if left is None:
            swap = (fixed >> a & 1) and (right is not None or not (fixed >> b & 1))
        elif right is None:
            swap = not (fixed >> b & 1)
        else:
            inverted, ordered = inversions[left, right]
            swap = bool(fiber & inverted)
            if swap and fiber & ordered:
                effective.append((left, right))
                continue
        if swap:
            route[a], route[b] = b, a
            if (fixed >> a & 1) != (fixed >> b & 1):
                high ^= (1 << a) | (1 << b)
    return tuple(effective), route, high


class CutTwoProjection:
    def __init__(self, bank, counter, image, directory):
        fibers = tuple(packed_signed_fibers(counter, image, bank.width, bank.option))
        self.transport = CutTwoTransport(bank, counter, image, directory, fibers=fibers)
        self.bank = bank
        self.inversions = inversion_masks(bank.width)
        wire_orders = {}
        self.fibers = []
        for real, fixed, fiber in fibers:
            if real not in wire_orders:
                wires = tuple(edges_in(real))
                wire_orders[real] = wires, {wire: index for index, wire in enumerate(wires)}
            wires, local_wires = wire_orders[real]
            self.fibers.append((wires, local_wires, fixed, fiber))

    def fourth_scopes(self, third, counter, image, legal):
        known = self.transport.fourth_scopes(third, counter, image, legal)
        available = sum(BITS[edge] for edge in legal)
        placements = {}
        for wires, local_wires, fixed, fiber in self.fibers:
            effective, route, high = project_third(third, local_wires, fixed, fiber, self.inversions)
            if not effective:
                continue
            child = projected_fiber(fiber, effective, self.bank.width)
            if child.bit_count() < self.bank.library.minimum:
                continue
            match = self.bank.match_fiber(child)
            if match is None:
                continue
            routed = tuple(route.get(wire, wire) for wire in wires)
            ref, _, permutation = match
            order = tuple(routed[wire] for wire in permutation)
            scope = self.bank.mapped_scope(ref, order) & available
            placements.setdefault(scope, (match, routed, high))

        extra = []
        for scope in sorted(placements, key=lambda value: (value.bit_count(), value)):
            if any(prior & scope == prior for prior in known) or any(
                    prior & scope == prior for prior in extra):
                continue
            self.bank.checked_map(*placements[scope], image)
            extra.append(scope)
        print(f'{len(extra):,} additional D(17) scopes from effective third projections.', flush=True)
        return sorted([*known, *extra], key=lambda scope: (scope.bit_count(), scope))
