"""Bound how many equal-weight exchanges can be sorted by a remaining suffix."""

from collections import Counter
from dataclasses import dataclass
from itertools import product

from netsat import apply_layers, is_sorted
from rank_activity import bit_positions, covers_required_wires


@dataclass(frozen=True)
class ContactOverload:
    stage: int | None
    needed: int
    available: int


def neighborhoods(width, rows, center):
    """List the opposite-bit positions that can be exchanged within the image."""
    neighbors = [0] * width
    for one in bit_positions(center):
        for zero in bit_positions(((1 << width) - 1) ^ center):
            if center ^ (1 << zero) ^ (1 << one) in rows:
                neighbors[zero] |= 1 << one
                neighbors[one] |= 1 << zero
    return neighbors


def contact_overload(degrees, opposite_count, depth):
    """Bound the opposite origins needed by disjoint comparisons in a stage."""
    capacity = (1 << depth) - 1
    largest = max(degrees, default=0)
    if largest > capacity:
        return ContactOverload(None, largest, capacity)
    for stage in range(depth):
        limit = 1 << stage
        other_stages = capacity - limit
        if largest <= other_stages:
            continue
        units = Counter()
        for degree in degrees:
            if degree > other_stages:
                max_merging_layers = (capacity - degree).bit_length()
                units[degree - other_stages] += 1 << max(0, stage - max_merging_layers)
        required = active = 0
        previous = max(units)
        for size in sorted(units, reverse=True):
            required += (previous - size) * ((active + limit - 1) // limit)
            active += units[size]
            previous = size
        required += previous * ((active + limit - 1) // limit)
        if required > opposite_count:
            return ContactOverload(stage, required, opposite_count)
    return None


def exchange_constraints(width, rows, depth):
    """Return an overload and the cumulative mate requirements at the cut."""
    mates = {}
    if width <= 1 << max(0, depth - 1):
        return None, mates
    capacity = (1 << depth) - 1
    for center in sorted(rows):
        contacts = neighborhoods(width, rows, center)
        degrees = [value.bit_count() for value in contacts]
        ones = center.bit_count()
        for color, opposite in ((0, ones), (1, width - ones)):
            group = [d for v, d in enumerate(degrees) if center >> v & 1 == color]
            if overload := contact_overload(group, opposite, depth):
                return (center, color, overload), mates
        if depth:
            for wire, count in enumerate(degrees):
                if count == capacity:
                    mates[wire] = mates.get(wire, (1 << width) - 1) & contacts[wire]
    return None, mates


def matching_can_meet(width, mates):
    """Check whether one matching covers all saturated origins."""
    full = (1 << width) - 1
    neighbors = [mates.get(v, full) & ~(1 << v) for v in range(width)]
    for wire, choices in enumerate(neighbors):
        for partner in bit_positions(choices):
            if not neighbors[partner] & (1 << wire):
                neighbors[wire] ^= 1 << partner
    return covers_required_wires(neighbors, sum(1 << v for v in mates))


def virtual_contacts(width, layers, center):
    """Track the paths of the individual bit flips along the reference run."""
    values = [center >> v & 1 for v in range(width)]
    origins = [1 << v for v in range(width)]
    met = [0] * width
    for layer in layers:
        for a, b in layer:
            left, right = values[a], values[b]
            first, second = origins[a], origins[b]
            if left != right:
                for u in bit_positions(first):
                    met[u] |= second
                for v in bit_positions(second):
                    met[v] |= first
            values[a], values[b] = left & right, left | right
            origins[a] = (first if right else 0) | (second if left else 0)
            origins[b] = (first if not right else 0) | (second if not left else 0)
    return met


def check_virtual_contacts():
    from late_layer_rules import matchings

    comparisons = 0
    for width in range(2, 5):
        for layers in product(tuple(matchings(list(range(width)))), repeat=3):
            for center in range(1 << width):
                contacts = virtual_contacts(width, layers, center)
                base = apply_layers(layers, center)
                for one in bit_positions(center):
                    for zero in bit_positions(((1 << width) - 1) ^ center):
                        exchanged = center ^ (1 << one) ^ (1 << zero)
                        if bool(contacts[zero] >> one & 1) != (apply_layers(layers, exchanged) == base):
                            raise ValueError('The exchange route and the direct Boolean comparison disagree')
                        comparisons += 1
    return comparisons


def check_sorting_controls():
    from diamond_classes import fastcore
    from isolated_pair_descent import CONTROL_NETWORKS, HERE
    from sparse_third_projections import read_records

    files = [*(HERE.parent / source for source in CONTROL_NETWORKS),
             HERE / 'results' / 'dobbelaere18-78-11.json']
    checked = 0
    for path in files:
        control = read_records(path)
        layers = control['layers']
        width = control['n']
        for remaining in range(1, 5):
            image = fastcore.outputs(width, layers[:-remaining])
            failure, requirements = exchange_constraints(width, image, remaining)
            next_mates = {v: other for a, b in layers[-remaining] for v, other in ((a, b), (b, a))}
            if failure or any(wire not in next_mates or not choices >> next_mates[wire] & 1
                              for wire, choices in requirements.items()):
                raise ValueError(f'The exchange rule rejected a verified sorting control: {path}')
            checked += 1
    return checked


def check_capacity():
    width = 17
    center = (1 << width) - 4
    rows = {center, *(center ^ (1 << a) ^ (1 << b) for a in (0, 1) for b in range(2, width))}
    failure, _ = exchange_constraints(width, rows, 4)
    if failure != (center, 0, ContactOverload(3, 16, 15)):
        raise ValueError('Both saturated origins must compete for the last layer')
    leaders = list(range(2, width))
    layers = []
    while len(leaders) > 1:
        layers.append(tuple(zip(leaders[::2], leaders[1::2])))
        leaders = leaders[::2]
    layers[0] += ((0, 1),)
    layers.append(((1, 2),))
    if len(layers) != 5 or any(not is_sorted(apply_layers(layers, row), width) for row in rows):
        raise ValueError('The five-layer contact control does not sort')

    centers = tuple(sum(1 << wire for wire in group) for group in ((1, 2, 3), (4, 5, 6)))
    rows = {row ^ flip for row in centers for flip in (0, *(1 | 1 << v for v in bit_positions(row)))}
    failure, mates = exchange_constraints(7, rows, 2)
    if failure or mates[0] or matching_can_meet(7, mates):
        raise ValueError('The two centers should give disjoint mate demands')


if __name__ == '__main__':
    comparisons = check_virtual_contacts()
    check_capacity()
    checked = check_sorting_controls()
    print(f'{comparisons:,} direct exchange comparisons and {checked} cuts on known sorters.')
    print('The sharp width-17 bound and the incompatible mate demands also verify.')
