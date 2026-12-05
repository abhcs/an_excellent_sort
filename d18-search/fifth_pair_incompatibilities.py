"""Check and transport incompatible pairs of catalogue views by their shared wires."""

from collections import defaultdict

from fifth_slice_families import checked_layers
from fourth_catalogue_join import FourthProjection, supported_patterns
from narrow_fourth_catalogue import WIDTH as NARROW
from signed_fourth_cover import BITS, WIDTH, edge_bits, edges_in
from sparse_third_projections import read_records


def label(raw):
    width, reference = raw
    if width == 9 and type(reference) is int and reference >= 0:
        return width, reference
    if width == NARROW:
        return width, checked_layers(NARROW, reference, 2)
    raise ValueError('Invalid reference in a fifth-pair rule')


def overlap(left, right):
    positions = {wire: i for i, wire in enumerate(right)}
    return tuple((i, positions[wire]) for i, wire in enumerate(left) if wire in positions)


def reversed_overlap(common):
    return tuple(sorted((j, i) for i, j in common))


class FifthPairIncompatibilities:
    def __init__(self, path, nine, conditional):
        self.rules = defaultdict(lambda: defaultdict(set))
        for raw_left, raw_right, raw_shared in read_records(path):
            left, right = label(raw_left), label(raw_right)
            shared = tuple(map(tuple, raw_shared))
            if (left > right or tuple(sorted(shared)) != shared
                    or len({a for a, _ in shared}) != len(shared)
                    or len({b for _, b in shared}) != len(shared)
                    or any(not (0 <= a < left[0] and 0 <= b < right[0]) for a, b in shared)
                    or left[0] + right[0] - len(shared) > WIDTH):
                raise ValueError('Invalid shared-wire coordinates in a fifth-pair rule')

            first = tuple(range(left[0]))
            fixed = {b: a for a, b in shared}
            unused = iter(range(len(first), WIDTH))
            second = tuple(fixed[j] if j in fixed else next(unused) for j in range(right[0]))
            left_rows = self.placed(left, first, nine, conditional)
            right_rows = self.placed(right, second, nine, conditional)
            if supported_patterns(left_rows, right_rows).patterns:
                raise ValueError('A fifth-pair rule still admits a common matching')
            self.rules[left][right].add(shared)
            if left == right:
                self.rules[left][right].add(reversed_overlap(shared))

    @staticmethod
    def placed(reference, order, nine, conditional):
        width, ref = reference
        if width == 9:
            scope, rows = nine[ref]
        else:
            conditional.replay(ref)
            scope = sum(bit for _, _, bit in conditional.edges[ref])
            rows = conditional.rows[ref]
        if not rows:
            raise ValueError('A fifth-pair rule needs two nonempty catalogues')
        lift = tuple(BITS[tuple(sorted((order[a], order[b])))] for a, b in edge_bits(width))
        return FourthProjection(sum(lift[i] for i in edges_in(scope)),
                                frozenset(sum(lift[i] for i in edges_in(row)) for row in rows))

    def rejects(self, nine, conditional):
        groups = defaultdict(set)
        for ref, order in nine:
            groups[9, ref].add(order)
        for ref, order in conditional:
            groups[NARROW, ref].add(order)
        return any(left_order != right_order or left != right
                   for left in self.rules.keys() & groups.keys()
                   for right in self.rules[left].keys() & groups.keys()
                   for left_order in groups[left]
                   for right_order in groups[right]
                   if overlap(left_order, right_order) in self.rules[left][right])
