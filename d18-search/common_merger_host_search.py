"""Search one disjunction of full projected merger images with shared row constraints."""

from argparse import ArgumentParser
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path
from random import Random
from time import monotonic

from common_endpoint_merger import MAJORITY_ROWS, SYMMETRIC_ROWS, WIDTH, full_words
from common_merger_host_cover import SORTERS, align, census, select
from netsat import Model, Solver, neg, sorted_mask, window
from preparation_image_cover import fastcore
from rank_activity import bit_positions


class HostModel(Model):
    """Standard comparator matchings, with optional activation of input rows."""

    def __init__(self, width, depth, rows, solver, *, endgame=False):
        if endgame and depth < 4:
            raise ValueError('The endgame model requires an unrestricted first layer')
        self.n, self.r = width, depth
        self.endgame = endgame
        self.nv = self.ncl = self.ninputs = 0
        self.S = Solver(name=solver)
        self.down, self.up = {}, {}
        self.condition = None
        edges = tuple(combinations(range(width), 2))
        active = fastcore.nonredundant(width, rows)
        last_span = {depth - 3: 7, depth - 2: 3, depth - 1: 1} if endgame else {}
        self.g = []
        for t in range(depth):
            span = last_span.get(t, width - 1)
            self.g.append({(a, b): self.new_var() for a, b in (active if t == 0 else edges)
                           if b - a <= span})
        if endgame:
            self.phi = True
            self._phi34()
            self.last_two_reaches = self._last_two_reaches()
            for (a, b), gate in self.g[-3].items():
                for rank in range(a + 1, b):
                    self.add([-gate, self.last_two_reaches[a, rank], self.last_two_reaches[b, rank]])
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

    def add_input(self, row, condition=None):
        a, b = window(row, self.n)
        if a >= b:
            return
        self.condition = condition
        try:
            if self.endgame:
                super().add_input(row)
                return
            before = {wire: bool(row >> wire & 1) for wire in range(a, b + 1)}
            output = sorted_mask(self.n, row.bit_count())
            for t, matching in enumerate(self.g):
                after = {wire: bool(output >> wire & 1) if t == self.r - 1 else self.new_var()
                         for wire in before}
                for wire in before:
                    self.add([neg(before[wire]), after[wire], self.Down(t, wire, b)])
                    self.add([before[wire], neg(after[wire]), self.Up(t, a, wire)])
                for (x, y), gate in matching.items():
                    if a <= x < y <= b:
                        low, high = before[x], before[y]
                        self.add([-gate, neg(low), after[y]])
                        self.add([-gate, low, high, neg(after[y])])
                        self.add([-gate, neg(low), neg(high), after[x]])
                        self.add([-gate, high, neg(after[x])])
                before = after
        finally:
            self.condition = None
        self.ninputs += 1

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


def search(bank, seeds, *, seconds, solver, endgame=False):
    sets = tuple(full_words(host['ordinary']) for host in bank)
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
    model = HostModel(WIDTH, 8, words, solver, endgame=endgame)
    selectors = tuple(model.new_var() for _ in sets)
    model.add(selectors)
    for rows, selector in zip(sets, selectors, strict=True):
        model.normalize_first(rows, selector)
    failures_by_seed = tuple(failing_rows(seed, columns, output) for seed in seeds)
    best_seed = min(range(len(seeds)),
                    key=lambda j: min((failures_by_seed[j] & host).bit_count() for host in host_bits))
    preferred = tuple(set(map(tuple, layer)) for layer in seeds[best_seed])
    phases = [v if edge in layer else -v
              for layer, gates in zip(preferred, model.g, strict=True) for edge, v in gates.items()]
    model.S.set_phases(phases)

    seen = set()
    encoded = 0

    def enforce(i):
        nonlocal encoded
        if i in seen:
            return
        seen.add(i)
        encoded |= 1 << i
        condition = None
        if membership[i] != all_hosts:
            condition = model.new_var()
            for host in bit_positions(membership[i]):
                model.add([-selectors[host], condition])
        model.add_input(words[i], condition)

    rng = Random(18117)
    for i in sorted(rng.sample(shared, min(220, len(shared)))):
        enforce(i)
    for failed in failures_by_seed:
        for i in row_cover(tuple(bit_positions(failed)), membership, all_hosts, spans):
            enforce(i)

    print(f'{model.nv} variables and {model.ncl} clauses for {len(seen)} initial rows.', flush=True)
    started = monotonic()
    best = min((failures_by_seed[best_seed] & host).bit_count() for host in host_bits)
    attempts = 0
    while monotonic() - started < seconds:
        attempts += 1
        model.S.conf_budget(12_000)
        result = model.S.solve_limited()
        elapsed = round(monotonic() - started, 1)
        if result is None:
            print(f'Conflict limit at round {attempts}, {len(seen)} rows, {elapsed}s', flush=True)
            continue
        if not result:
            return dict(outcome='solver UNSAT, certificate unverified', attempts=attempts,
                        encoded=[words[i] for i in sorted(seen)])
        literals = model.S.get_model()
        network = model.network(literals)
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
            return dict(outcome='verified host sorter', host=bank[host], layers=network)

        positive = {v for v in literals if v > 0}
        selected = {h for h, v in enumerate(selectors) if v in positive}
        if not selected or any(bad & host_bits[h] & encoded for h in selected):
            raise ValueError('Native replay disagrees with a selected host')
        available = tuple(bit_positions(bad & ~encoded))
        chosen = tuple(row_cover(available, membership, all_hosts, spans))
        if not any(membership[i] & (1 << host) for i in chosen for host in selected):
            raise ValueError('No refinement reaches a selected host')
        for i in chosen:
            enforce(i)
        selected_mask = sum(1 << h for h in selected)
        extras = sorted((i for i in available if i not in seen and membership[i] & selected_mask),
                        key=lambda i: (-membership[i].bit_count(), spans[i], i))
        for i in extras[:18]:
            enforce(i)
        print(f'Round {attempts}, {len(seen)} rows, {min(counts)} failures on the closest host, '
              f'{elapsed}s', flush=True)
    return dict(outcome='limit', attempts=attempts, rows=len(seen), closest_failures=best)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--core', choices=('945', '1122'), default='945')
    parser.add_argument('--seconds', type=float, default=120)
    parser.add_argument('--solver', default='cadical195')
    parser.add_argument('--endgame', action='store_true',
                        help='retain the projected full sorter’s output-rank intervals')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.seconds <= 0:
        parser.error('The search budget must be positive')
    data = census()
    extra = SYMMETRIC_ROWS if args.core == '945' else MAJORITY_ROWS
    covered, rows, _ = select(data, align(data, extra))
    print(f'Searching {len(rows)} complete hosts covering {covered} starts.', flush=True)
    seeds = tuple(json.loads(SORTERS.read_text()).values())
    result = search(rows, seeds, seconds=args.seconds, solver=args.solver, endgame=args.endgame)
    print(result['outcome'], flush=True)
    if args.output:
        args.output.write_text(json.dumps(result, separators=(',', ':')) + '\n')


if __name__ == '__main__':
    main()
