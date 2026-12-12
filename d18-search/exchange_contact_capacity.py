"""Bound how many equal-weight exchanges can be sorted by a remaining suffix."""

from collections import Counter
from dataclasses import dataclass
from itertools import combinations, product

from netsat import apply_layers, is_sorted
from rank_activity import bit_positions, covers_required_wires


@dataclass(frozen=True)
class ContactOverload:
    stage: int | None
    needed: int
    available: int


@dataclass(frozen=True)
class ContactGroupConflict:
    origins: int
    partners: int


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


def last_group_conflict(neighbors, opposite_count, depth):
    """Find origins that must share a last-layer contact but cannot fit together."""
    if depth <= 0:
        return None
    limit = 1 << (depth - 1)
    groups = [(1 << wire, partners) for wire, partners in neighbors if partners.bit_count() >= limit]
    while True:
        demands = []
        for origins, partners in groups:
            size, degree = origins.bit_count(), partners.bit_count()
            if size + degree > 2 * limit:
                return ContactGroupConflict(origins, partners)
            demands.append((degree, degree + size - limit))
        for i, j in combinations(range(len(groups)), 2):
            left, left_demand = demands[i]
            right, right_demand = demands[j]
            if (left > opposite_count - max(0, 2 * right_demand - limit)
                    or right > opposite_count - max(0, 2 * left_demand - limit)):
                u, p = groups[i]
                v, q = groups.pop(j)
                groups[i] = u | v, p | q
                break
        else:
            return None


def forced_group_conflict(width, rows, depth):
    """Test last-layer meeting groups over all reference rows."""
    if depth <= 0 or width <= 1 << (depth - 1):
        return None
    for center in sorted(rows):
        contacts = neighborhoods(width, rows, center)
        ones = center.bit_count()
        for color, opposite in ((0, ones), (1, width - ones)):
            neighbors = [(v, mask) for v, mask in enumerate(contacts) if center >> v & 1 == color]
            if conflict := last_group_conflict(neighbors, opposite, depth):
                return center, color, conflict
    return None


def adjacent_last_contacts(width, rows, depth):
    """Find compulsory adjacent output edges and the groups they must serve."""
    required = set()
    if depth <= 0 or width <= 1 << (depth - 1):
        return None, required
    limit = 1 << (depth - 1)
    for center in sorted(rows):
        zero_count = width - center.bit_count()
        contacts = neighborhoods(width, rows, center)
        for color in (0, 1):
            origins = partners = 0
            for wire, neighbors in enumerate(contacts):
                if center >> wire & 1 == color and neighbors.bit_count() >= limit:
                    origins |= 1 << wire
                    partners |= neighbors
            if origins:
                required.add((zero_count - 1, zero_count))
                if origins.bit_count() + partners.bit_count() > 2 * limit:
                    return (center, color, ContactGroupConflict(origins, partners)), required
    return None, required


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
            packet_failure, output_edges = adjacent_last_contacts(width, image, remaining)
            if (failure or forced_group_conflict(width, image, remaining)
                    or packet_failure or not output_edges <= set(map(tuple, layers[-1]))
                    or any(wire not in next_mates or not choices >> next_mates[wire] & 1
                           for wire, choices in requirements.items())):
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


def check_forced_groups():
    """Three origins must merge, despite every pair fitting into a packet."""
    width = 17
    center = (1 << width) - 8
    rows = {center, *(center ^ (1 << a) ^ (1 << b)
                      for a in (0, 1, 2) for b in range(3, width) if b != a + 3)}
    failure, mates = exchange_constraints(width, rows, 4)
    if failure or not matching_can_meet(width, mates):
        raise ValueError('The earlier stage and mate bounds should pass')
    if forced_group_conflict(width, rows, 4) != (center, 0, ContactGroupConflict(7, center)):
        raise ValueError('The full group should have too many required partners')
    leaders = list(range(3, width))
    layers = []
    while len(leaders) > 1:
        layers.append(tuple(zip(leaders[::2], leaders[1::2])))
        leaders = leaders[::2]
    layers[0] += ((0, 1),)
    layers[1] += ((1, 2),)
    layers.append(((2, 3),))
    if len(layers) != 5 or any(not is_sorted(apply_layers(layers, row), width) for row in rows):
        raise ValueError('The forced-group control should sort in five layers')


def check_adjacent_last():
    """Two nearby weights force adjacent comparators sharing a wire."""
    width = 17
    rows = set()
    for weight in (8, 9):
        center = ((1 << weight) - 1) << 1
        rows.add(center)
        rows.update(center ^ 1 ^ (1 << wire) for wire in bit_positions(center))
    failure, requirements = exchange_constraints(width, rows, 4)
    if failure or not matching_can_meet(width, requirements) or forced_group_conflict(width, rows, 4):
        raise ValueError('The earlier contact bounds should pass')
    failure, edges = adjacent_last_contacts(width, rows, 4)
    if failure or edges != {(7, 8), (8, 9)}:
        raise ValueError('Both incompatible adjacent comparisons should be required')


if __name__ == '__main__':
    comparisons = check_virtual_contacts()
    check_capacity()
    check_forced_groups()
    check_adjacent_last()
    checked = check_sorting_controls()
    print(f'{comparisons:,} direct exchange comparisons and {checked} cuts on known sorters.')
    print('The width-17 bounds and the incompatible first and last matching demands also verify.')
