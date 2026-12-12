"""Search one disjunction of full projected merger images with shared row constraints."""

from argparse import ArgumentParser
from collections import defaultdict
from dataclasses import asdict
from functools import reduce
from itertools import combinations
import json
from operator import and_, or_
from pathlib import Path
from random import Random
from time import monotonic

from common_endpoint_merger import MAJORITY_ROWS, SYMMETRIC_ROWS, WIDTH, full_words
from common_merger_first_ranks import activity_intervals, common_activity_intervals
from common_merger_host_cover import SORTERS, align, census, select
from ending_state_conflicts import conflicts
from guarded_first_routes import failed_guarded_route, guarded_chain_hosts, require_first_cut_route, row_memberships
from host_row_bundles import bundle_profiles, covering_bundles, require_bundle_profile
from merger_neighbor_rows import neighbor_cover, require_neighbors
from netsat import Model, Solver, neg, sorted_mask, window
from ordered_rank_paths import common_ordered_requirements, failed_ordered_requirements, require_ordered_paths
from paired_rank_paths import adjacent_pair_reach, common_pair_requirements
from poset_rank_hall import (
    RankChains, deficient_cut, input_reaches, rank_chain_membership, require_rank_cut, support_cuts,
)
from preparation_image_cover import fastcore
from prefix_compression import variable_tables
from rank_activity import bit_positions
from rank_band_flow import failed_band, first_blocked_prefix, rank_bands, region_cut, separating_cut
from signed_ten_wire_budget import passes as passes_preparation, require_at_least, require_view
from two_layer_envelope import allows, window_states


def required_output_ranks(width, rows):
    """Find output dependencies witnessed by two rows differing on one wire."""
    required = [0] * width
    full = (1 << width) - 1
    for row in rows:
        rank = width - 1 - row.bit_count()
        for wire in bit_positions(full ^ row):
            if row | (1 << wire) in rows:
                required[wire] |= 1 << rank
    return tuple(required)


class HostModel(Model):
    """Standard comparator matchings, with optional activation of input rows."""

    def __init__(self, width, depth, rows, solver, *, endgame=False, shared_ending=False,
                 interval_cuts=False, clause_sink=None):
        if endgame and depth < 4:
            raise ValueError('The endgame model requires an unrestricted first layer')
        if (shared_ending or interval_cuts) and not endgame:
            raise ValueError('Ending states and interval cuts require the normalized last two layers')
        self.n, self.r = width, depth
        self.endgame = endgame
        self.nv = self.ncl = self.ninputs = 0
        self.S = Solver(name=solver) if clause_sink is None else clause_sink
        self.down, self.up = {}, {}
        self.condition = None
        self.first_switches = {}
        self.input_flags = {}
        self.prefix_rows = {}
        edges = tuple(combinations(range(width), 2))
        active = fastcore.nonredundant(width, rows)
        last_span = {depth - 3: 7, depth - 2: 3, depth - 1: 1} if endgame else {}
        if interval_cuts and depth > 4:
            last_span[depth - 4] = 15
        self.g = []
        for t in range(depth):
            span = last_span.get(t, width - 1)
            self.g.append({(a, b): self.new_var() for a, b in (active if t == 0 else edges)
                           if b - a <= span})
        self.first_incoming = [[] for _ in range(width)]
        self.first_outgoing = [[] for _ in range(width)]
        for (a, b), gate in self.g[0].items():
            self.first_outgoing[a].append((b, gate))
            self.first_incoming[b].append((a, gate))
        self.interval_reaches = {}
        if endgame:
            self.phi = True
            self._phi34()
            self.last_two_reaches = self._last_two_reaches()
            for (a, b), gate in self.g[-3].items():
                for rank in range(a + 1, b):
                    self.add([-gate, self.last_two_reaches[a, rank], self.last_two_reaches[b, rank]])
            if interval_cuts:
                self._add_interval_cuts()
        for layer in self.g:
            for wire in range(width):
                incident = tuple(v for edge, v in layer.items() if wire in edge)
                for a, b in combinations(incident, 2):
                    self.add([-a, -b])
        for t in range(depth - 1):
            for (a, b), v in self.g[t + 1].items():
                if (earlier := self.g[t].get((a, b))) is not None:
                    self.add([-earlier, -v])
                self.add([-v, self.used(t, a), self.used(t, b)])
        # Shared gate definitions must hold even when a row is inactive.
        for t in range(depth):
            for a, b in edges:
                self.Down(t, a, b)
                self.Up(t, a, b)
        self.ending_states = self._ending_states() if shared_ending else None
        if self.ending_states is not None:
            flags = {pattern: flag for group in self.ending_states.values()
                     for pattern, flag in group.items() if not isinstance(flag, bool)}
            pairs, triples = conflicts(width, flags)
            for group in (*pairs, *triples):
                self.add([-flags[state] for state in group])
            self.ending_conflicts = len(pairs), len(triples)

    def add(self, clause):
        super().add(clause if self.condition is None else [-self.condition, *clause])

    def _last_two_reaches(self):
        """Exact output reachability before the penultimate layer."""
        penultimate, last = self.g[-2:]
        reach = {}
        for wire in range(self.n):
            for rank in range(self.n):
                if rank == wire:
                    reach[wire, rank] = True
                    continue
                if abs(rank - wire) > 3:
                    reach[wire, rank] = False
                    continue
                direct = tuple(sorted((wire, rank)))
                options = [layer[direct] for layer in (penultimate, last) if direct in layer]
                for mate in (rank - 1, rank + 1):
                    first = tuple(sorted((wire, mate)))
                    second = tuple(sorted((mate, rank)))
                    if first not in penultimate or second not in last:
                        continue
                    a, b = penultimate[first], last[second]
                    path = self.new_var()
                    self.add([-path, a])
                    self.add([-path, b])
                    self.add([-a, -b, path])
                    options.append(path)
                if len(options) < 2:
                    reach[wire, rank] = next(iter(options), False)
                    continue
                result = reach[wire, rank] = self.new_var()
                self.add([-result, *options])
                for path in options:
                    self.add([-path, result])
        return reach

    def _pen_units(self, current, a, b, zeros):
        """A misplaced bit must reach the sorted boundary in two layers."""
        for wire in range(a, b + 1):
            if wire < zeros:
                self.add([neg(current[wire]), self.last_two_reaches[wire, zeros]])
            else:
                self.add([current[wire], self.last_two_reaches[wire, zeros - 1]])

    def _add_interval_cuts(self):
        """Keep exact structural reaches at every cut after the first matching."""
        later = self.last_two_reaches
        for t in range(self.r - 3, 0, -1):
            earlier = {}
            for wire in range(self.n):
                for rank in range(self.n):
                    following = later[wire, rank]
                    if following is True:
                        earlier[wire, rank] = True
                        continue
                    flag = earlier[wire, rank] = self.new_var()
                    self.add([neg(following), flag])
                    self.add([-flag, self.used(t, wire), following])
            for (a, b), gate in self.g[t].items():
                for wire, mate in ((a, b), (b, a)):
                    for rank in range(self.n):
                        own, other = later[wire, rank], later[mate, rank]
                        flag = earlier[wire, rank]
                        self.add([-gate, neg(other), flag])
                        self.add([-gate, neg(flag), own, other])
            for (wire, rank), flag in earlier.items():
                if wire != rank:
                    inward = rank + (1 if rank < wire else -1)
                    self.add([neg(flag), earlier[wire, inward]])
            self.interval_reaches[t] = earlier
            later = earlier

    def require_rank_paths(self, requirements, selectors, pair_requirements=(), first_intervals=None):
        """Share path support for required input-to-output dependencies."""
        if not self.endgame:
            raise ValueError('Rank paths use the normalized final two layers')
        reachable = self.last_two_reaches
        for t in range(self.r - 3, -1, -1):
            if t in self.interval_reaches:
                reachable = self.interval_reaches[t]
                continue
            if t == 0:
                if first_intervals is not None:
                    self._require_first_activity_ranks(first_intervals, reachable)
                for a, b, rank in pair_requirements:
                    if (gate := self.g[0].get((a, b))) is not None:
                        for wire in (a, b):
                            self.add([-gate, reachable[wire, rank], reachable[wire, rank + 1]])
            earlier = {(wire, rank): True if wire == rank else self.new_var()
                       for wire, rank in reachable}
            for wire, rank in earlier:
                if wire != rank:
                    self.add([neg(earlier[wire, rank]), self.used(t, wire), reachable[wire, rank]])
            for (a, b), gate in self.g[t].items():
                for rank in range(self.n):
                    next_a, next_b = reachable[a, rank], reachable[b, rank]
                    self.add([neg(earlier[a, rank]), -gate, next_a, next_b])
                    self.add([neg(earlier[b, rank]), -gate, next_a, next_b])
            reachable = earlier

        common = tuple(reduce(and_, wires) for wires in zip(*requirements, strict=True))
        for wire, ranks in enumerate(common):
            for rank in bit_positions(ranks):
                self.add([reachable[wire, rank]])
        for required, selector in zip(requirements, selectors, strict=True):
            for wire, (ranks, shared) in enumerate(zip(required, common, strict=True)):
                for rank in bit_positions(ranks & ~shared):
                    self.add([-selector, reachable[wire, rank]])
        return common

    def _require_first_activity_ranks(self, bounds, reachable):
        for wire in range(self.n):
            choices = {(wire, wire): self.used(0, wire)}
            for edge, gate in self.g[0].items():
                if wire in edge:
                    mate = edge[1] if edge[0] == wire else edge[0]
                    choices[wire, mate] = -gate
            lo = max(bounds[activity][0] for activity in choices)
            hi = min(bounds[activity][1] for activity in choices)
            for rank in range(lo, hi + 1):
                self.add([reachable[wire, rank]])
            for activity, inactive in choices.items():
                lower, upper = bounds[activity]
                for rank in range(lower, upper + 1):
                    if rank < lo or rank > hi:
                        self.add([inactive, reachable[wire, rank]])

    def require_host_first_intervals(self, hosts, selectors):
        """Keep the first-activity rank endpoints of the chosen complete image."""
        reachable = self.interval_reaches[1]
        activations = {(wire, wire): self.used(0, wire) for wire in range(self.n)}
        for (a, b), gate in self.g[0].items():
            activations[a, b] = activations[b, a] = -gate
        endpoints = defaultdict(list)
        for rows, selector in zip(hosts, selectors, strict=True):
            bounds = activity_intervals(self.n, rows)
            for activity, inactive in activations.items():
                for rank in set(bounds[activity]):
                    flag = reachable[activity[0], rank]
                    if flag is not True:
                        endpoints[inactive, flag].append(selector)
        for (inactive, flag), required in endpoints.items():
            if len(required) == len(selectors):
                self.add([inactive, flag])
            else:
                for selector in required:
                    self.add([-selector, inactive, flag])

    def require_rank_pair(self, a, b, rank):
        """Route two distinct marks through the same chosen matchings."""
        starts = (a, b)
        first_goes_left = self.new_var()
        endpoints = ((first_goes_left, -first_goes_left), (-first_goes_left, first_goes_left))
        marks = [[wire == start for wire in range(self.n)] for start in starts]
        for t, matching in enumerate(self.g):
            remaining = self.r - t - 1
            if remaining == 0:
                following = [[False] * self.n for _ in starts]
                for track, ends in zip(following, endpoints, strict=True):
                    track[rank:rank + 2] = ends
            else:
                reach = (1 << remaining) - 1
                following = [[self.new_var() if rank - reach <= wire <= rank + 1 + reach else False
                              for wire in range(self.n)] for _ in starts]
                for left, right in zip(*following, strict=True):
                    self.add([neg(left), neg(right)])
            # Forward implications suffice: each starting mark must have a
            # continuation at every cut and the two tracks cannot share a wire.
            for track, next_track in zip(marks, following, strict=True):
                for wire in range(self.n):
                    self.add([neg(track[wire]), self.used(t, wire), next_track[wire]])
                for (i, j), gate in matching.items():
                    self.add([neg(track[i]), -gate, next_track[i], next_track[j]])
                    self.add([neg(track[j]), -gate, next_track[i], next_track[j]])
            marks = following

    def _ending_states(self):
        """Share the exact acceptance test for each local two-layer input."""
        states = {}
        penultimate = self.r - 2
        for zeros in range(1, self.n):
            group = states[zeros] = {}
            expected = sorted_mask(self.n, self.n - zeros)
            crossing = self.L(zeros - 1)
            exemptions = tuple(crossing if wire in (zeros - 1, zeros) else False
                               for wire in range(self.n))
            for word in window_states(self.n, zeros):
                if word == expected:
                    group[word] = True
                    continue
                if not allows(self.n, word):
                    group[word] = False
                    continue
                accepts = group[word] = self.new_var()
                wrong = word ^ expected
                for wire in bit_positions(wrong):
                    self.add([-accepts, exemptions[wire], self.used(penultimate, wire)])
                for (a, b), gate in self.g[penultimate].items():
                    lo, hi = bool(word >> a & 1), bool(word >> b & 1)
                    if (lo and hi) != (a >= zeros):
                        self.add([-accepts, exemptions[a], -gate])
                    if (lo or hi) != (b >= zeros):
                        self.add([-accepts, exemptions[b], -gate])
        return states

    def _evolve(self, before, after, t, low, high):
        for wire in before:
            self.add([neg(before[wire]), after[wire], self.Down(t, wire, high)])
            self.add([before[wire], neg(after[wire]), self.Up(t, low, wire)])
        for (x, y), gate in self.g[t].items():
            if low <= x < y <= high:
                left, right = before[x], before[y]
                self.add([-gate, neg(left), after[y]])
                self.add([-gate, left, right, neg(after[y])])
                self.add([-gate, neg(left), neg(right), after[x]])
                self.add([-gate, right, neg(after[x])])

    def _first_row_output(self, row, wire):
        """Reuse the exact first-layer output for rows with the same possible swaps."""
        bit = bool(row >> wire & 1)
        incident = self.first_outgoing[wire] if bit else self.first_incoming[wire]
        switches = tuple(gate for mate, gate in incident if (row >> mate & 1) != bit)
        if not switches:
            return bit
        if len(switches) == 1:
            changed = switches[0]
        else:
            changed = self.first_switches.get(switches)
            if changed is None:
                changed = self.first_switches[switches] = self.new_var()
                # The switch is defined even when this particular row is inactive.
                super().add([-changed, *switches])
                for gate in switches:
                    super().add([-gate, changed])
        return neg(changed) if bit else changed

    def prefix_row(self, row, depth):
        """Bits after the first depth matchings, independent of future sorting."""
        low, high = window(row, self.n)
        if not depth or low >= high:
            return tuple(bool(row >> wire & 1) for wire in range(self.n))
        if row not in self.prefix_rows:
            self.prefix_rows[row] = [
                {wire: self._first_row_output(row, wire) for wire in range(low, high + 1)}]
        states = self.prefix_rows[row]
        while len(states) < depth:
            previous = states[-1]
            following = {wire: self.new_var() for wire in previous}
            self._evolve(previous, following, len(states), low, high)
            states.append(following)
        return tuple(states[depth - 1].get(wire, bool(row >> wire & 1)) for wire in range(self.n))

    def _add_shared_ending_input(self, row, low, high):
        zeros = self.n - row.bit_count()
        before = {wire: self._first_row_output(row, wire) for wire in range(low, high + 1)}
        if self.r - 1 <= 3:
            reach = (1 << (self.r - 1)) - 1
            for wire, output in before.items():
                if not zeros - reach <= wire < zeros + reach:
                    self.add([output if wire >= zeros else neg(output)])
                    before[wire] = wire >= zeros
        for t in range(1, self.r - 2):
            remaining = self.r - t - 1
            reach = (1 << remaining) - 1 if remaining <= 3 else self.n
            after = {wire: self.new_var() if zeros - reach <= wire < zeros + reach else wire >= zeros
                     for wire in before}
            self._evolve(before, after, t, low, high)
            before = after
        window_bits = {wire: before.get(wire, wire >= zeros)
                       for wire in range(max(0, zeros - 3), min(self.n, zeros + 3))}
        for pattern, accepts in self.ending_states[zeros].items():
            self.add([accepts, *(neg(bit) if pattern >> wire & 1 else bit
                                 for wire, bit in window_bits.items())])

    def add_input(self, row, condition=None):
        a, b = window(row, self.n)
        if a >= b:
            return
        self.condition = condition
        try:
            if self.ending_states is not None:
                self._add_shared_ending_input(row, a, b)
                self.ninputs += 1
                return
            if self.endgame:
                super().add_input(row)
                return
            before = {wire: bool(row >> wire & 1) for wire in range(a, b + 1)}
            output = sorted_mask(self.n, row.bit_count())
            for t in range(self.r):
                after = {wire: bool(output >> wire & 1) if t == self.r - 1 else self.new_var()
                         for wire in before}
                self._evolve(before, after, t, a, b)
                before = after
        finally:
            self.condition = None
        self.ninputs += 1

    def input_flag(self, row):
        """A shared flag that implies sorting this row."""
        flag = self.input_flags.get(row)
        if flag is None:
            flag = self.input_flags[row] = self.new_var()
            self.add_input(row, flag)
        return flag

    def require_tail_pattern(self, depth, patterns):
        """Require the tail to sort a row in a certified union of cut patterns."""
        cut = {wire: self.new_var() for wire in range(self.n)}
        output = cut
        for layer in range(depth, self.r):
            following = {wire: self.new_var() for wire in output}
            self._evolve(output, following, layer, 0, self.n - 1)
            output = following
        for wire in range(self.n - 1):
            self.add([-output[wire], output[wire + 1]])
        selectors = []
        for weight, mask, pattern in sorted({(row.bit_count(), mask, pattern) for row, mask, pattern in patterns}):
            selector = self.new_var()
            selectors.append(selector)
            zeros = self.n - weight
            if zeros:
                self.add([-selector, -output[zeros - 1]])
            if weight:
                self.add([-selector, output[zeros]])
            for wire in bit_positions(mask):
                self.add([-selector, cut[wire] if pattern >> wire & 1 else -cut[wire]])
        self.add(selectors)

    def normalize_first(self, rows, selector):
        """Choose a maximal nonredundant first matching for this host."""
        active = set(fastcore.nonredundant(self.n, rows))
        for (a, b), lit in self.g[0].items():
            if (a, b) not in active:
                self.add([-selector, -lit])
                continue
            endpoints = (1 << a) | (1 << b)
            if all(row & endpoints != 1 << a or row ^ endpoints in rows for row in rows):
                self.add([-selector, self.used(0, a), self.used(0, b)])


def column_data(words, memberships):
    columns = [0] * WIDTH
    output = [0] * WIDTH
    for i, word in enumerate(words):
        bit = 1 << i
        for wire in bit_positions(word):
            columns[wire] |= bit
        for wire in range(WIDTH - word.bit_count(), WIDTH):
            output[wire] |= bit
    return columns, output, tuple(memberships[word] for word in words)


def failing_rows(network, columns, output):
    values = columns.copy()
    for layer in network:
        for a, b in layer:
            values[a], values[b] = values[a] & values[b], values[a] | values[b]
    failed = 0
    for actual, expected in zip(values, output, strict=True):
        failed |= actual ^ expected
    return failed


def row_cover(indices, membership, all_hosts, spans):
    """Choose counterexample rows that jointly reach as many hosts as possible."""
    remaining = all_hosts
    while remaining:
        viable = [i for i in indices if membership[i] & remaining]
        if not viable:
            break
        chosen = max(viable, key=lambda i: ((membership[i] & remaining).bit_count(), -spans[i], -i))
        yield chosen
        remaining &= ~membership[chosen]


def complete_host_clauses(model, hosts, saved):
    """Learn a common row disjunction when a merger fails every complete host."""
    membership_by_word = defaultdict(int)
    for i, rows in enumerate(hosts):
        for word in rows:
            membership_by_word[word] |= 1 << i
    words = tuple(sorted(membership_by_word))
    columns, outputs, membership = column_data(words, membership_by_word)
    spans = tuple(b - a for a, b in (window(word, WIDTH) for word in words))
    all_hosts = (1 << len(hosts)) - 1
    outside_common = sum(1 << i for i, mask in enumerate(membership) if mask != all_hosts)
    learned = set()

    def add(selected):
        if reduce(or_, (membership[i] for i in selected), 0) != all_hosts:
            raise ValueError('The failed rows do not cover every complete host')
        if selected not in learned:
            model.add([model.input_flag(words[i]) for i in selected])
            learned.add(selected)
            print(f'Added a {len(selected)}-row disjunction shared by all {len(hosts)} complete images.',
                  flush=True)

    indices = {word: i for i, word in enumerate(words)}
    host_bits = tuple(sum(1 << indices[word] for word in rows) for rows in hosts)
    for clause in saved:
        add(tuple(sorted({indices[word] for word in clause})))

    def refine(network):
        wrong = failing_rows(network, columns, outputs)
        counts = tuple((wrong & mask).bit_count() for mask in host_bits)
        closest = min(counts)
        if not closest:
            rows = hosts[counts.index(0)]
            for layer in network:
                rows = fastcore.apply_layer(WIDTH, rows, layer)
            if rows != frozenset(sorted_mask(WIDTH, k) for k in range(WIDTH + 1)):
                raise ValueError('The complete host sorter failed direct verification')
            return 0, False
        candidates = tuple(bit_positions(wrong & outside_common))
        if reduce(or_, (membership[i] for i in candidates), 0) != all_hosts:
            return closest, False
        add(tuple(sorted(row_cover(candidates, membership, all_hosts, spans))))
        return closest, True

    return refine, learned, words


def projected_bundle_rows(model, groups, profiles, saved):
    """Encode a bundle row when it witnesses failure of a projected profile."""
    flags = require_bundle_profile(model, len(groups), profiles)
    row_groups = {row: j for j, rows in enumerate(groups.values()) for row in rows}
    words = tuple(sorted(row_groups))
    coverage = tuple(sum(1 << i for i, profile in enumerate(profiles) if profile >> j & 1)
                     for j in range(len(groups)))
    memberships = {row: coverage[j] for row, j in row_groups.items()}
    columns, output, membership = column_data(words, memberships)
    spans = tuple(b - a for a, b in (window(row, WIDTH) for row in words))
    all_profiles = (1 << len(profiles)) - 1
    encoded = set()

    def enforce(i):
        model.add([-flags[row_groups[words[i]]], model.input_flag(words[i])])
        encoded.add(i)

    indices = {word: i for i, word in enumerate(words)}
    for row in sorted(set(saved)):
        enforce(indices[row])

    def refine(network):
        wrong = tuple(bit_positions(failing_rows(network, columns, output)))
        if reduce(or_, (membership[i] for i in wrong), 0) != all_profiles:
            return True
        covered = reduce(or_, (membership[i] for i in wrong if i in encoded), 0)
        for i in row_cover(tuple(i for i in wrong if i not in encoded), membership, all_profiles ^ covered, spans):
            enforce(i)
        return False

    return refine, encoded, words


def search(bank, seeds, *, seconds, solver, endgame=False, rank_paths=False,
           paired_rank_paths=False, first_rank_paths=False, shared_ending=False, tail_patterns=(),
           ordered_rank_paths=False, route_hosts=(), interval_cuts=False, host_clauses=None,
           bundle_probes=None, first_cut_routes=None, host_first_intervals=False, initial_rows=(),
           preparation_views=(), checked_tight_lift=False, rank_hall=False, rank_flow=False,
           prefix_flow=False, prefix_cuts=(), exact_neighbors=False):
    """Extra tail certificates must apply to every host in the supplied bank."""
    sets = tuple(frozenset(host['rows']) if 'rows' in host else full_words(host['ordinary'])
                 for host in bank)
    if route_hosts and (len(sets) != 1 or any(not sets[0] <= host for host in route_hosts)):
        raise ValueError('Every route host must contain the single shared row family')
    learn_host_clauses = host_clauses is not None
    bundle_cover = bundle_probes is not None
    if (learn_host_clauses or bundle_cover) and not route_hosts:
        raise ValueError('Host clauses and bundle profiles require the complete projected images')
    if host_first_intervals and (route_hosts or not interval_cuts):
        raise ValueError('Host-specific first intervals require the complete image choice and interval cuts')
    if rank_hall and not interval_cuts:
        raise ValueError('Rank capacity at a cut requires exact output reaches')
    if (prefix_flow or prefix_cuts) and not endgame:
        raise ValueError('Prefix flow requires an adjacent last matching')
    if exact_neighbors and (prefix_flow or route_hosts):
        raise ValueError('The exact neighbor cover requires the complete host choice without cut refinement')
    route_sets = route_hosts or sets
    sorted_chain = frozenset(sorted_mask(WIDTH, k) for k in range(WIDTH + 1))
    if endgame and any(not sorted_chain <= rows for rows in sets):
        raise ValueError('Transporting the endgame requires the full sorted input chain')
    memberships = defaultdict(int)
    for i, rows in enumerate(sets):
        for row in rows:
            memberships[row] |= 1 << i
    words = tuple(sorted(memberships))
    indices = {word: i for i, word in enumerate(words)}
    spans = tuple(b - a for a, b in (window(word, WIDTH) for word in words))
    columns, output, membership = column_data(words, memberships)
    all_hosts = (1 << len(sets)) - 1
    host_bits = tuple(sum(1 << indices[row] for row in rows) for rows in sets)
    shared = tuple(i for i, bits in enumerate(membership) if bits == all_hosts and spans[i] > 0)
    first_domain = set().union(*route_hosts) if route_hosts else words
    model = HostModel(WIDTH, 8, first_domain, solver, endgame=endgame, shared_ending=shared_ending,
                      interval_cuts=interval_cuts)
    if bundle_cover:
        _, groups, _ = covering_bundles(route_hosts)
        _, minimal = bundle_profiles(groups, len(route_hosts))
        refine_bundles, bundle_encoded, bundle_words = projected_bundle_rows(model, groups, minimal, bundle_probes)
        for seed in seeds:
            refine_bundles(seed)
        print(f'{len(minimal)} minimal profiles on {len(groups)} row bundles '
              f'containing {sum(map(len, groups.values()))} rows.', flush=True)
    if shared_ending:
        pairs, triples = model.ending_conflicts
        print(f'{pairs} incompatible ending-state pairs and {triples} irreducible triples.', flush=True)
    selectors = tuple(model.new_var() for _ in sets)
    model.add(selectors)
    checked_views = [set(views) for views in preparation_views]
    nine_views = [tuple(views[0].nine_wire_views()) for views in preparation_views]
    if preparation_views:
        for checked, subviews, selector in zip(checked_views, nine_views, selectors, strict=True):
            checked.update(subview for subview in subviews if not subview.pair)
            for restriction in sorted(checked, key=lambda v: (v.kinds, v.pair)):
                require_view(model, selector, restriction, checked_lift=checked_tight_lift)
        print(f'{sum(map(len, checked_views))} signed preparation bounds at initialization.', flush=True)
    if host_first_intervals:
        for a, b in combinations(selectors, 2):
            model.add([-a, -b])
        model.require_host_first_intervals(sets, selectors)
    if not route_hosts:
        for rows, selector in zip(sets, selectors, strict=True):
            model.normalize_first(rows, selector)
    for record in tail_patterns:
        model.require_tail_pattern(record['depth'], record['patterns'])
    pair_requirements = common_pair_requirements(WIDTH, route_sets) if paired_rank_paths else ()
    ordered_requirements = common_ordered_requirements(WIDTH, route_sets) if ordered_rank_paths else {}
    if rank_paths or paired_rank_paths or first_rank_paths:
        requirements = tuple(required_output_ranks(WIDTH, rows) for rows in route_sets)
        if route_hosts:
            requirements = (tuple(reduce(and_, ranks) for ranks in zip(*requirements, strict=True)),)
        intervals = common_activity_intervals(WIDTH, route_sets) if first_rank_paths else None
        common = model.require_rank_paths(requirements, selectors, pair_requirements, intervals)
        print(f'{sum(ranks.bit_count() for ranks in common)} shared required wire-to-rank paths.',
              flush=True)
    checked_pairs = set()
    checked_orders = set()
    checked_first = set()
    if first_cut_routes is not None:
        route_membership = row_memberships(route_sets)
        all_route_hosts = (1 << len(route_sets)) - 1
        for request in first_cut_routes:
            if guarded_chain_hosts(WIDTH, route_membership, request) != all_route_hosts:
                raise ValueError('A first-cut rank requirement lacks a witness in a complete image')
            checked_first.add(request)
            require_first_cut_route(model, request)
    if pair_requirements:
        print(f'{len(pair_requirements)} two-route requirements shared by all hosts.', flush=True)
    if ordered_requirements:
        count = sum(ranks.bit_count() for ranks in ordered_requirements.values())
        print(f'{count} ordered three-route requirements shared by all hosts.', flush=True)
    failures_by_seed = tuple(failing_rows(seed, columns, output) for seed in seeds)
    best_seed = min(range(len(seeds)),
                    key=lambda j: min((failures_by_seed[j] & host).bit_count() for host in host_bits))
    preferred = tuple(set(map(tuple, layer)) for layer in seeds[best_seed])
    phases = [v if edge in layer else -v
              for layer, gates in zip(preferred, model.g, strict=True) for edge, v in gates.items()]
    model.S.set_phases(phases)
    best_full = None
    if learn_host_clauses:
        refine_hosts, learned, complete_words = complete_host_clauses(model, route_hosts, host_clauses)
        initial_failures = tuple(refine_hosts(seed)[0] for seed in seeds)
        best_full = min(initial_failures)
        if not best_full:
            return dict(outcome='verified full host merger', layers=seeds[initial_failures.index(0)])

    seen = set()
    encoded = 0
    membership_guards = {}

    def row_guard(mask):
        guard = membership_guards.get(mask)
        if guard is None:
            guard = membership_guards[mask] = model.new_var()
            for host in bit_positions(mask):
                model.add([-selectors[host], guard])
        return guard

    rank_chains = tuple(RankChains(WIDTH, rows) for rows in sets) if rank_hall or rank_flow else ()
    forward_reaches = input_reaches(model) if rank_hall else {}
    checked_rank_cuts = set()

    def refine_rank_cuts(network, hosts):
        incoming = support_cuts(WIDTH, network)
        outgoing = support_cuts(WIDTH, reversed(network))[::-1]
        requests = defaultdict(int)
        for host in hosts:
            request = deficient_cut(WIDTH, incoming, outgoing, rank_chains[host])
            if request is not None:
                requests[request] |= 1 << host
        for request in sorted(requests):
            if request in checked_rank_cuts:
                raise ValueError('The merger violates an encoded rank capacity cut')
            mask = rank_chain_membership(request.order, memberships, WIDTH)
            if mask & requests[request] != requests[request]:
                raise ValueError('A rank cut lacks a threshold-chain witness')
            guard = True if mask == all_hosts else row_guard(mask)
            require_rank_cut(model, forward_reaches, request, guard)
        checked_rank_cuts.update(requests)

    if rank_hall:
        refine_rank_cuts(seeds[best_seed], range(len(sets)))
        print(f'{len(checked_rank_cuts)} rank capacity cuts from the initial merger.', flush=True)

    bands = tuple(rank_bands(WIDTH, rows) for rows in sets) if rank_flow else ()
    common_bands = {key: reduce(and_, (host.get(key, 0) for host in bands))
                    for key in bands[0]} if bands else {}
    band_columns = variable_tables(WIDTH) if rank_flow or prefix_flow else ()
    checked_flow_cuts = {}

    def refine_flow_cuts(network, hosts, *, upward=False):
        cache = {}
        failed = failed_band(network, common_bands, band_columns, cache, upward=upward)
        if failed is None:
            for host in sorted(hosts):
                failed = failed_band(network, bands[host], band_columns, cache, upward=upward)
                if failed is not None:
                    break
        if failed is None:
            return
        origins, ranks = failed
        cut = separating_cut(WIDTH, network, model.g, origins, ranks, upward=upward)
        low = (ranks & -ranks).bit_length() - 1
        band = low, ranks.bit_length()
        if upward:
            needs = tuple(cut.upward_comparisons_needed(WIDTH, rows) for rows in sets)
        else:
            needs = tuple(max(cut.comparisons_needed(WIDTH, chains),
                              origins.bit_count() - cut.wire_capacity if host.get(band, 0) >> origins & 1 else 0)
                          for host, chains in zip(bands, rank_chains, strict=True))
        previous = checked_flow_cuts.get(cut)
        if previous is not None:
            needs = tuple(map(max, zip(needs, previous, strict=True)))
            if needs == previous:
                raise ValueError('The merger violates an encoded rank flow cut')
        flags = [model.g[t][a, b] for t, a, b in cut.moves]
        for need in sorted(set(needs) - {0}):
            mask = sum(1 << i for i, quota in enumerate(needs) if quota >= need)
            guard = True if mask == all_hosts else row_guard(mask)
            require_at_least(model, flags, need, (guard,))
        checked_flow_cuts[cut] = needs

    if rank_flow:
        refine_flow_cuts(seeds[best_seed], range(len(sets)))
        refine_flow_cuts(seeds[best_seed], range(len(sets)), upward=True)
        print(f'{len(checked_flow_cuts)} rank flow cuts from the initial merger.', flush=True)

    def enforce(i):
        nonlocal encoded
        if i in seen:
            return
        seen.add(i)
        encoded |= 1 << i
        flag = model.input_flag(words[i])
        if membership[i] == all_hosts:
            model.add([flag])
        else:
            model.add([-row_guard(membership[i]), flag])

    checked_prefix_cuts = set()

    def add_prefix_cut(row, depth, cut, *, seed=False):
        record = row, depth, cut
        if record in checked_prefix_cuts:
            if not seed:
                raise ValueError('The merger violates an encoded prefix flow cut')
            return
        state = model.prefix_row(row, depth)
        flags = [model.g[depth + t][a, b] for t, a, b in cut.moves]
        flags.extend(neg(state[v]) for v in bit_positions(cut.inputs))
        outputs = sorted_mask(WIDTH, row.bit_count())
        need = cut.inputs.bit_count() - (cut.outputs & outputs).bit_count() - cut.wire_capacity
        holders = memberships[row]
        guard = True if holders == all_hosts else row_guard(holders)
        require_at_least(model, flags, need, (guard,))
        checked_prefix_cuts.add(record)

    def enforce_prefix(i, network, cache, *, seed=False):
        row = words[i]
        failed = first_blocked_prefix(network, row, band_columns, cache)
        if failed is None:
            raise ValueError('The rank-flow check missed a failing row')
        depth, inputs, outputs = failed
        cut = separating_cut(WIDTH, network[depth:], model.g[depth:], inputs, outputs, upward=True)
        add_prefix_cut(row, depth, cut, seed=seed)

    for row, depth, region in prefix_cuts:
        if row not in memberships or not 0 <= depth <= model.r - 2:
            raise ValueError('The saved prefix flow demand is outside the host or the layer range')
        cut = region_cut(WIDTH, model.g[depth:], region, upward=True)
        add_prefix_cut(row, depth, cut, seed=True)

    if exact_neighbors:
        cover = tuple(neighbor_cover(WIDTH, sets))
        for row, covered in cover:
            require_neighbors(model, row, covered, selectors)
        print(f'{len(cover)} center traces cover {len(words):,} distinct rows. '
              f'{model.nv:,} variables and {model.ncl:,} clauses.', flush=True)
        started = monotonic()
        result = dict(outcome='limit',
                      enforced_rank_cuts=[asdict(request) for request in sorted(checked_rank_cuts)],
                      enforced_flow_cuts=[(asdict(cut), needs) for cut, needs in checked_flow_cuts.items()],
                      enforced_prefix_cuts=[(row, depth, asdict(cut))
                                            for row, depth, cut in sorted(checked_prefix_cuts)])
        while monotonic() - started < seconds:
            model.S.conf_budget(12_000)
            verdict = model.S.solve_limited()
            if verdict is None:
                continue
            if not verdict:
                result['outcome'] = 'solver UNSAT, certificate unverified'
                break
            literals = model.S.get_model()
            network = model.network(literals)
            failures = failing_rows(network, columns, output)
            chosen = next(i for i, selector in enumerate(selectors) if selector in literals)
            if failures & host_bits[chosen]:
                raise ValueError('The exact neighbor model accepted a failing merger')
            result.update(outcome='sorter verified on the complete product', network=network,
                          host=chosen, closest_failures=0)
            break
        return result

    if not prefix_flow:
        rng = Random(18117)
        for i in sorted(rng.sample(shared, min(220, len(shared)))):
            enforce(i)
    for row in initial_rows:
        enforce(indices[row])
    for seed, failed in zip(seeds, failures_by_seed, strict=True):
        cache = {}
        for i in row_cover(tuple(bit_positions(failed)), membership, all_hosts, spans):
            if prefix_flow:
                enforce_prefix(i, seed, cache, seed=True)
            else:
                enforce(i)

    def refinement_count():
        if prefix_flow:
            return f'{len(checked_prefix_cuts)} prefix flow cuts'
        return f'{len(seen)} rows'

    print(f'{model.nv} variables and {model.ncl} clauses for {refinement_count()}.', flush=True)
    if bundle_cover:
        print(f'{len(bundle_encoded)} row probes initially constrain the bundle profiles.', flush=True)
    started = monotonic()
    best = min((failures_by_seed[best_seed] & host).bit_count() for host in host_bits)
    attempts = 0
    while monotonic() - started < seconds:
        attempts += 1
        model.S.conf_budget(12_000)
        result = model.S.solve_limited()
        elapsed = round(monotonic() - started, 1)
        if result is None:
            print(f'Conflict limit at round {attempts}, {refinement_count()}, {elapsed}s', flush=True)
            continue
        if not result:
            return dict(outcome='solver UNSAT, certificate unverified', attempts=attempts,
                        encoded=[words[i] for i in sorted(seen)],
                        enforced_pair_requirements=sorted(checked_pairs),
                        enforced_ordered_requirements=sorted(checked_orders),
                        enforced_rank_cuts=[asdict(request) for request in sorted(checked_rank_cuts)],
                        enforced_flow_cuts=[(asdict(cut), needs) for cut, needs in checked_flow_cuts.items()],
                        enforced_prefix_cuts=[(row, depth, asdict(cut))
                                              for row, depth, cut in sorted(checked_prefix_cuts)],
                        first_cut_routes=[asdict(request) for request in sorted(checked_first)],
                        bundle_rows=[bundle_words[i] for i in sorted(bundle_encoded)] if bundle_cover else [],
                        host_clauses=[tuple(complete_words[i] for i in clause) for clause in sorted(learned)]
                        if learn_host_clauses else [])
        literals = model.S.get_model()
        network = model.network(literals)
        if learn_host_clauses:
            before = len(learned)
            complete_failures, clause_available = refine_hosts(network)
            if not complete_failures:
                return dict(outcome='verified full host merger', layers=network)
            best_full = min(best_full, complete_failures)
            if clause_available and before == len(learned):
                raise ValueError('The merger violates a previously encoded host clause')
        bundle_pass = True
        if bundle_cover:
            before = len(bundle_encoded)
            bundle_pass = refine_bundles(network)
            if not bundle_pass and before == len(bundle_encoded):
                raise ValueError('The merger violates already encoded bundle rows in every profile')
        if pair_requirements:
            reach = adjacent_pair_reach(WIDTH, network)
            violations = [(a, b, rank) for a, b, rank in pair_requirements
                          if not reach[a, b] >> rank & 1]
            if any(route in checked_pairs for route in violations):
                raise ValueError('Direct replay disagrees with a required disjoint rank path')
            if violations:
                model.require_rank_pair(*violations[0])
                checked_pairs.add(violations[0])
        if ordered_requirements:
            failed = failed_ordered_requirements(network, ordered_requirements)
            if any(request in checked_orders for request in failed):
                raise ValueError('Direct replay disagrees with a required ordered rank route')
            if failed:
                require_ordered_paths(model, *failed[0])
                checked_orders.add(failed[0])
        first_failure = None
        if first_cut_routes is not None:
            first_failure = failed_guarded_route(WIDTH, route_membership, all_route_hosts, network, checked_first)
            if first_failure is not None:
                require_first_cut_route(model, first_failure)
                checked_first.add(first_failure)
        bad = failing_rows(network, columns, output)
        counts = [(bad & host).bit_count() for host in host_bits]
        best = min(best, min(counts))
        if min(counts) == 0:
            host = counts.index(0)
            image = sets[host]
            for layer in network:
                image = fastcore.apply_layer(WIDTH, image, layer)
            if image != sorted_chain:
                raise ValueError('The host sorter failed direct verification')
            if route_hosts:
                if (not bundle_pass or first_failure is not None or (pair_requirements and violations)
                        or (ordered_requirements and failed)):
                    continue
                if learn_host_clauses:
                    continue
                return dict(outcome='verified common-row merger passing the shared route tests', layers=network)
            return dict(outcome='verified host sorter', host=bank[host], layers=network)

        positive = {v for v in literals if v > 0}
        selected = {h for h, v in enumerate(selectors) if v in positive}
        if not selected or any(bad & host_bits[h] & encoded for h in selected):
            raise ValueError('Native replay disagrees with a selected host')
        if rank_hall:
            refine_rank_cuts(network, selected)
        if rank_flow:
            refine_flow_cuts(network, selected)
            refine_flow_cuts(network, selected, upward=True)
        if preparation_views:
            for h in sorted(selected):
                if any(not passes_preparation(network, view, checked_lift=checked_tight_lift)
                       for view in checked_views[h]):
                    raise ValueError('Signed projection replay disagrees with the preparation model')
                failing = next((view for view in nine_views[h]
                                if view not in checked_views[h] and not passes_preparation(network, view)), None)
                if failing is not None:
                    require_view(model, selectors[h], failing)
                    checked_views[h].add(failing)
                    print(f'Added a nine-wire preparation bound for view {h + 1}.', flush=True)
        available = tuple(bit_positions(bad & ~encoded))
        chosen = tuple(row_cover(available, membership, all_hosts, spans))
        if not any(membership[i] & (1 << host) for i in chosen for host in selected):
            raise ValueError('No refinement reaches a selected host')
        selected_mask = sum(1 << h for h in selected)
        extras = sorted((i for i in available if i not in chosen and membership[i] & selected_mask),
                        key=lambda i: (-membership[i].bit_count(), spans[i], i))
        if prefix_flow:
            cache = {}
            for i in (*chosen, *extras[:8]):
                enforce_prefix(i, network, cache)
        else:
            for i in (*chosen, *extras[:18]):
                enforce(i)
        margin = (f'{min(counts)} common-row failures and {complete_failures} failures on the closest complete image'
                  if learn_host_clauses else f'{min(counts)} failures on the closest target')
        print(f'Round {attempts}, {refinement_count()}, {margin}, {elapsed}s', flush=True)
    return dict(outcome='limit', attempts=attempts, rows=len(seen), closest_failures=best,
                closest_complete_failures=best_full,
                enforced_pair_requirements=sorted(checked_pairs),
                enforced_ordered_requirements=sorted(checked_orders),
                enforced_rank_cuts=[asdict(request) for request in sorted(checked_rank_cuts)],
                enforced_flow_cuts=[(asdict(cut), needs) for cut, needs in checked_flow_cuts.items()],
                enforced_prefix_cuts=[(row, depth, asdict(cut))
                                      for row, depth, cut in sorted(checked_prefix_cuts)],
                first_cut_routes=[asdict(request) for request in sorted(checked_first)],
                bundle_rows=[bundle_words[i] for i in sorted(bundle_encoded)] if bundle_cover else [],
                host_clauses=[tuple(complete_words[i] for i in clause) for clause in sorted(learned)]
                if learn_host_clauses else [])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--core', choices=('945', '1122'), default='945')
    parser.add_argument('--seconds', type=float, default=120)
    parser.add_argument('--solver', default='cadical195')
    parser.add_argument('--endgame', action='store_true',
                        help='retain the projected full sorter’s output-rank intervals')
    parser.add_argument('--rank-paths', action='store_true',
                        help='impose the wire-to-rank dependencies of each complete host')
    parser.add_argument('--paired-rank-paths', action='store_true',
                        help='require single paths and refine on shared disjoint paths')
    parser.add_argument('--first-rank-paths', action='store_true',
                        help='constrain the ranks reachable after each first activity')
    parser.add_argument('--ordered-rank-paths', action='store_true',
                        help='refine on ordered paths witnessed by four-row threshold chains')
    parser.add_argument('--interval-cuts', action='store_true',
                        help='keep structural rank reaches as intervals at every later cut')
    parser.add_argument('--shared-ending', action='store_true',
                        help='share the last-two-layer acceptance test by Boolean state')
    parser.add_argument('--tail-patterns', action='store_true',
                        help='apply the certified tail conditions for the 945 host cover')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.seconds <= 0:
        parser.error('The search budget must be positive')
    if (args.rank_paths or args.paired_rank_paths or args.first_rank_paths) and not args.endgame:
        parser.error('Rank-path constraints require --endgame')
    if (args.shared_ending or args.interval_cuts) and not args.endgame:
        parser.error('--shared-ending and --interval-cuts require --endgame')
    if args.tail_patterns and args.core != '945':
        parser.error('--tail-patterns uses the certified 945 host cover')
    data = census()
    extra = SYMMETRIC_ROWS if args.core == '945' else MAJORITY_ROWS
    covered, rows, _ = select(data, align(data, extra))
    print(f'Searching {len(rows)} complete hosts covering {covered} starts.', flush=True)
    seeds = tuple(json.loads(SORTERS.read_text()).values())
    tail_patterns = ()
    if args.tail_patterns:
        certificates = Path(__file__).with_name('results') / 'common-merger-tail-certs.json'
        tail_patterns = json.loads(certificates.read_text())
    result = search(rows, seeds, seconds=args.seconds, solver=args.solver,
                    endgame=args.endgame, rank_paths=args.rank_paths,
                    paired_rank_paths=args.paired_rank_paths, first_rank_paths=args.first_rank_paths,
                    shared_ending=args.shared_ending, tail_patterns=tail_patterns,
                    ordered_rank_paths=args.ordered_rank_paths, interval_cuts=args.interval_cuts)
    print(result['outcome'], flush=True)
    if args.output:
        args.output.write_text(json.dumps(result, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    main()
