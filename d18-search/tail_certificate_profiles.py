"""Propagate bounds on Boolean certificate sizes before a fixed sorter tail."""

from functools import lru_cache
from itertools import combinations, product

from rank_activity import MatchingDomainSupport, rank_columns


def certificate_depth(ones, zeros):
    """Lower-bound the depth needed for both minimum certificate sizes."""
    return (ones - 1).bit_length() + (zeros - 1).bit_length()


def certificate_profile(width, image):
    """Read the exact one- and zero-certificate sizes of a full prefix image."""
    columns, interval, _ = rank_columns(width, image)
    return tuple((width - hi, lo + 1) for lo, hi in map(interval, columns))


def rank_demands(allowed):
    """Use the consecutive band of accepted ranks containing each wire."""
    width = len(allowed)
    demands = []
    for wire, ranks in enumerate(allowed):
        if not ranks >> wire & 1:
            raise ValueError('The tail must accept the sorted chain')
        lo = hi = wire
        while lo and ranks >> (lo - 1) & 1:
            lo -= 1
        while hi + 1 < width and ranks >> (hi + 1) & 1:
            hi += 1
        demands.append((width - hi, lo + 1))
    return tuple(demands)


class CertificateProfileJoin:
    """Check whether all open matchings can support the tail's rank bands."""

    def __init__(self, width):
        self.width = width
        self.edges = tuple(combinations(range(width), 2))

    @lru_cache(maxsize=65_536)
    def compare(self, left, right):
        a, b = left
        c, d = right
        return (min(self.width, a + c), min(b, d)), (min(a, c), min(self.width, b + d))

    def two_layer_profile(self, layers):
        """Compute exact sizes when the second layer joins disjoint first-layer supports."""
        if len(layers) != 2:
            raise ValueError('Expected exactly two preparation matchings')
        if any(not 0 <= a < b < self.width for layer in layers for a, b in layer):
            raise ValueError('Invalid comparator in the two-layer preparation')
        if any(len({wire for edge in layer for wire in edge}) != 2 * len(layer) for layer in layers):
            raise ValueError('The preparation layers must be matchings')
        values = [(1, 1)] * self.width
        first = set(map(tuple, layers[0]))
        for a, b in first:
            values[a], values[b] = self.compare(values[a], values[b])
        for a, b in layers[1]:
            if (a, b) not in first:
                values[a], values[b] = self.compare(values[a], values[b])
        return tuple(values)

    @lru_cache(maxsize=128)
    def initial_domains(self, profile, depth):
        domains = [tuple(frozenset((entry,)) for entry in profile)]
        for _ in range(depth):
            before = domains[-1]
            after = [set(choices) for choices in before]
            for a, b in self.edges:
                for left, right in product(before[a], before[b]):
                    low, high = self.compare(left, right)
                    after[a].add(low)
                    after[b].add(high)
            domains.append(tuple(map(frozenset, after)))
        return tuple(domains)

    def layer_support(self, before, after):
        """Keep profiles with a local transition supported by a whole matching."""
        idle = tuple(left & right for left, right in zip(before, after, strict=True))
        graph = [{wire} if choices else set() for wire, choices in enumerate(idle)]
        active = {}
        for a, b in self.edges:
            supports = (set(), set(), set(), set())
            from_a, from_b, to_a, to_b = supports
            for left, right in product(before[a], before[b]):
                low, high = self.compare(left, right)
                if low in after[a] and high in after[b]:
                    from_a.add(left)
                    from_b.add(right)
                    to_a.add(low)
                    to_b.add(high)
            if from_a:
                active[a, b] = supports
                graph[a].add(b)
                graph[b].add(a)

        mates = MatchingDomainSupport(graph).project()
        if mates is None:
            return None
        past = [set() for _ in before]
        future = [set() for _ in after]
        for a, choices in enumerate(mates):
            for b in choices:
                if a == b:
                    past[a].update(idle[a])
                    future[a].update(idle[a])
                elif a < b:
                    from_a, from_b, to_a, to_b = active[a, b]
                    past[a].update(from_a)
                    past[b].update(from_b)
                    future[a].update(to_a)
                    future[b].update(to_b)
        return tuple(past), tuple(future)

    @lru_cache(maxsize=4096)
    def survives(self, profile, demands, depth):
        if len(profile) != self.width or len(demands) != self.width or depth < 1:
            raise ValueError('The profiles and positive depth must match the open network')
        domains = list(self.initial_domains(profile, depth))
        domains[-1] = tuple({(a, b) for a, b in options if a >= need_a and b >= need_b}
                            for options, (need_a, need_b) in zip(domains[-1], demands, strict=True))
        if not all(domains[-1]):
            return False
        changed = True
        while changed:
            changed = False
            for layer in range(depth - 1, -1, -1):
                before, after = domains[layer:layer + 2]
                supported = self.layer_support(before, after)
                if supported is None:
                    return False
                if supported != (before, after):
                    changed = True
                    domains[layer], domains[layer + 1] = supported
        return True
