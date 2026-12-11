"""Propagate the exact rank sets of a fixed tail across two unknown matchings."""

from itertools import combinations_with_replacement, product

from paired_rank_paths import pack_rows
from rank_activity import MatchingDomainSupport, bit_positions, rank_columns


def ranks_on_chains(width, chains, columns, weights):
    """Read a wire's ranks from consecutive rows on accepted full chains."""
    ranks = []
    for wire, ones in enumerate(columns):
        pairs = (chains & ~ones) & (chains >> (1 << wire))
        ranks.append(sum(1 << (width - weight - 1)
                         for weight, rows in enumerate(weights[:-1]) if pairs & rows))
    return tuple(ranks)


def weight_masks(width):
    rows = [[] for _ in range(width + 1)]
    for word in range(1 << width):
        rows[word.bit_count()].append(word)
    return tuple(pack_rows(width, group) for group in rows)


class TwoMatchingRanks:
    """Common rank requirements from complete comparator images."""

    def __init__(self, width, hosts):
        self.width = width
        self.activities = tuple(combinations_with_replacement(range(width), 2))
        self.index = {edge: index for index, edge in enumerate(self.activities)}
        self.incident = tuple(sum(1 << i for i, edge in enumerate(self.activities) if wire in edge)
                              for wire in range(width))
        self.facts, self.active_first = self._build_facts(hosts)

    def _build_facts(self, hosts):
        expressions = []
        index = {}

        def operation(minimum, left, right):
            if left == right:
                return left
            term = minimum, min(left, right), max(left, right)
            if term not in index:
                index[term] = self.width + len(expressions)
                expressions.append(term)
            return index[term]

        first = tuple(tuple(operation(wire < mate, wire, mate) for mate in range(self.width))
                      for wire in range(self.width))
        groups = []
        for a, b in self.activities:
            choices = []
            if a == b:
                for mate, value in enumerate(first[a]):
                    act = 1 << self.index[min(a, mate), max(a, mate)]
                    choices.append((value, value, act))
            else:
                for (mate_a, left), (mate_b, right) in product(enumerate(first[a]), enumerate(first[b])):
                    edge_a, edge_b = (min(a, mate_a), max(a, mate_a)), (min(b, mate_b), max(b, mate_b))
                    # A repeated edge can be dropped, and an edge with two idle ports can move earlier.
                    if edge_a == edge_b or (mate_a == a and mate_b == b) or set(edge_a) & set(edge_b):
                        continue
                    used = (1 << self.index[edge_a]) | (1 << self.index[edge_b])
                    choices.append((operation(True, left, right), operation(False, left, right), used))
            groups.append(choices)

        count = self.width + len(expressions)
        lower, upper = [0] * count, [self.width - 1] * count
        active = sum(1 << self.index[wire, wire] for wire in range(self.width))
        for host in hosts:
            columns, interval, _ = rank_columns(self.width, host)
            for i, (a, b) in enumerate(self.activities):
                if columns[a] & ~columns[b]:
                    active |= 1 << i
            values = list(columns)
            for minimum, a, b in expressions:
                values.append(values[a] & values[b] if minimum else values[a] | values[b])
            for i, values_for_wire in enumerate(values):
                lo, hi = interval(values_for_wire)
                lower[i], upper[i] = max(lower[i], lo), min(upper[i], hi)
            interval.cache_clear()

        ranks = tuple((1 << (hi + 1)) - (1 << lo) if lo <= hi else 0
                      for lo, hi in zip(lower, upper, strict=True))
        facts = tuple(tuple((ranks[left], ranks[right], used) for left, right, used in choices)
                      for choices in groups)
        return facts, active

    def _matching_support(self, active):
        if not active:
            return 0
        mates = [[] for _ in self.incident]
        for i in bit_positions(active):
            a, b = self.activities[i]
            mates[a].append(b)
            if a != b:
                mates[b].append(a)
        supported = MatchingDomainSupport(mates).project()
        if supported is None:
            return 0
        return sum(1 << self.index[a, b] for a, options in enumerate(supported) for b in options if a <= b)

    def survives(self, allowed):
        """Return whether local propagation leaves both matching domains nonempty."""
        if len(allowed) != self.width:
            raise ValueError('Expected one accepted rank set per wire')
        choices = tuple(tuple(used for left, right, used in facts
                              if not (left & ~allowed[a] or right & ~allowed[b]))
                        for (a, b), facts in zip(self.activities, self.facts, strict=True))
        first = self.active_first
        second = (1 << len(self.activities)) - 1
        while first and second:
            before = [0] * self.width
            after = 0
            for i in bit_positions(second):
                a, b = self.activities[i]
                supported = 0
                for used in choices[i]:
                    if used & first == used:
                        supported |= used
                if supported:
                    after |= 1 << i
                    before[a] |= supported & self.incident[a]
                    before[b] |= supported & self.incident[b]
            early = first
            for incidents, supported in zip(self.incident, before, strict=True):
                early &= ~(incidents & ~supported)
            revised = self._matching_support(early), self._matching_support(after)
            if revised == (first, second):
                return True
            first, second = revised
        return False
