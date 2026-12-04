"""Project the partner domains of unchanged run entries through a matching."""

from dataclasses import dataclass
from functools import cache

from effective_rank_prefix import _two_run_columns, effective_trace, two_run_placements
from merger_interval_descent import run_image
from merger_rank_capacity import crossing_domains_feasible
from rank_activity import covers_required_wires


@dataclass(frozen=True)
class RankProbe:
    wire: int
    more_ones: int
    fewer_ones: int
    minimum_mates: int
    maximum_mates: int

    def route(self, a, b):
        """Return the unchanged run entry's destination, or None if changed."""
        if self.wire not in (a, b):
            return None
        if a == b:
            return a
        mate = b if self.wire == a else a
        if self.minimum_mates >> mate & 1:
            return a
        if self.maximum_mates >> mate & 1:
            return b
        return None


@cache
def _reference_probes(a, b, capacity):
    rows = {word: index for index, word in enumerate(sorted(run_image((a, b))))}

    def row(zeros_a, zeros_b):
        word = ((1 << a) - (1 << zeros_a)) | (((1 << b) - (1 << zeros_b)) << a)
        return rows[word]

    probes = []
    if a >= capacity:
        lo, hi = a - capacity, capacity if a < 2 * capacity else a - capacity
        probes.extend((a + k, row(lo, k), row(hi, k)) for k in range(b))
    if b >= capacity:
        lo, hi = b - capacity, capacity if b < 2 * capacity else b - capacity
        probes.extend((i, row(i, lo), row(i, hi)) for i in range(a))
    return tuple(probes)


def _placement_probes(a, b, capacity, trace):
    changed = {label for _, x, y in trace.active for label in (x, y)}
    positions = {label: wire for wire, label in enumerate(trace.tracks)}
    columns = tuple(trace.columns[label] for label in trace.tracks)

    def word(index):
        return sum(1 << wire for wire, column in enumerate(columns) if column >> index & 1)

    for label, more, fewer in _reference_probes(a, b, capacity):
        if label in changed:
            continue
        wire = positions[label]
        current = columns[wire]
        minimum_mates = sum(1 << mate for mate, column in enumerate(columns)
                            if mate != wire and not current & ~column)
        maximum_mates = sum(1 << mate for mate, column in enumerate(columns)
                            if mate != wire and not column & ~current)
        yield RankProbe(wire, word(more), word(fewer), minimum_mates, maximum_mates)


def rank_probes(width, preparation, continuation, remaining):
    """Prepare two rows per unchanged entry that needs a next-layer comparison."""
    if remaining < 2:
        return ()
    capacity = 1 << (remaining - 1)
    probes = set()
    for a, b, placement in two_run_placements(width, preparation, remaining):
        trace = effective_trace(_two_run_columns(a, b), continuation, placement)
        probes.update(_placement_probes(a, b, capacity, trace))
    return tuple(sorted(probes, key=lambda p: (p.wire, p.more_ones, p.fewer_ones,
                                              p.minimum_mates, p.maximum_mates)))


def _activity_key(wire, mate):
    return (wire, wire) if mate is None else tuple(sorted((wire, mate)))


def _output(word, wire, mate):
    value, other = (word >> wire) & 1, (word >> mate) & 1
    return value & other if wire <= mate else value | other


class RankProjection:
    """Compile the effects of local activities for reuse across first matchings."""

    def __init__(self, width, probes, edges, required=()):
        self.width = width
        self.available = {tuple(sorted(edge)) for edge in edges}
        self.available.update((wire, wire) for wire in range(width) if wire not in required)
        self.tags = [{} for _ in range(width)]
        self.obligations = {}
        for a, b in self.available:
            destinations = (a,) if a == b else (a, b)
            need = {}
            tagged = dict.fromkeys(destinations, 0)
            for index, probe in enumerate(probes):
                bit = 1 << index
                destination = probe.route(a, b)
                if destination is not None:
                    need[destination] = need.get(destination, 0) | bit
                for wire in destinations:
                    mate = a if wire == b else b
                    if _output(probe.more_ones, wire, mate) != _output(probe.fewer_ones, wire, mate):
                        tagged[wire] |= bit
            for wire, tags in tagged.items():
                self.tags[wire][(a, b)] = tags
            self.obligations[a, b] = need

    def first_activity_domains(self):
        """Prune first activities that cannot furnish a common next partner."""
        live = set(self.available)
        while True:
            choices = [tuple((activity, tags) for activity, tags in row.items() if activity in live)
                       for row in self.tags]
            removed = set()
            for activity in live:
                if any(not self._possible_partner(wire, probes, activity, choices)
                       for wire, probes in self.obligations[activity].items()):
                    removed.add(activity)
            if not removed:
                break
            live.difference_update(removed)
        edges = tuple(sorted((a, b) for a, b in live if a != b))
        required = frozenset(wire for wire in range(self.width) if (wire, wire) not in live)
        return edges, required

    def _possible_partner(self, wire, probes, activity, choices):
        for other, row in enumerate(choices):
            if other == wire:
                continue
            for candidate, tags in row:
                if tags & probes != probes:
                    continue
                if candidate == activity or not any(endpoint in activity for endpoint in candidate):
                    return True
        return False

    def next_domains(self, matching):
        """Intersect all required next-layer partners for one first matching."""
        mates = {wire: mate for a, b in matching for wire, mate in ((a, b), (b, a))}
        acts = [_activity_key(wire, mates.get(wire)) for wire in range(self.width)]
        active_tags = [self.tags[wire][activity] for wire, activity in enumerate(acts)]
        required = {}
        for activity in set(acts):
            for wire, probes in self.obligations[activity].items():
                required[wire] = sum(1 << other for other, tags in enumerate(active_tags)
                                     if other != wire and tags & probes == probes)
        return required


def first_activity_feasible(width, edges, required):
    neighbors = [0] * width
    for a, b in edges:
        neighbors[a] |= 1 << b
        neighbors[b] |= 1 << a
    return covers_required_wires(neighbors, sum(1 << wire for wire in required))


@cache
def disjoint_rank_obstruction(a, b, remaining, matching):
    """Apply the shared partner test to two disjoint effective comparisons."""
    trace = effective_trace(_two_run_columns(a, b), (), range(a + b))
    probes = tuple(_placement_probes(a, b, 1 << (remaining - 1), trace))
    projection = RankProjection(a + b, probes, matching)
    return not crossing_domains_feasible(a + b, projection.next_domains(matching))
