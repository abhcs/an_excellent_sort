"""Verify obstructions to arbitrary early matchings before a prescribed merger tail."""

from argparse import ArgumentParser
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path

from check_common_merger_three import Clauses, check_lrat_cnf
from common_endpoint_merger import SYMMETRIC_ROWS, WIDTH, full_words
from common_merger_host_cover import SORTERS, align, census, select
from common_merger_host_search import HostModel
from netsat import neg, window
from paired_rank_paths import pack_rows
from prefix_compression import variable_tables
from rank_activity import bit_positions
from two_layer_profiles import accepted_inputs


DATA = Path(__file__).with_name('results')


class EarlyMatchingModel(HostModel):
    """Open matchings with Boolean values at the cut before the fixed tail."""

    def __init__(self, width, depth, clauses):
        self.n, self.r = width, depth
        self.nv = self.ncl = 0
        self.S = clauses
        self.down, self.up = {}, {}
        self.condition = None
        edges = tuple(combinations(range(width), 2))
        self.g = [{edge: self.new_var() for edge in edges} for _ in range(depth)]
        for gates in self.g:
            for wire in range(width):
                incident = tuple(lit for edge, lit in gates.items() if wire in edge)
                for a, b in combinations(incident, 2):
                    self.add([-a, -b])
        # Repeating a comparison in successive matchings lets us drop the earlier copy.
        for old, new in zip(self.g, self.g[1:]):
            for edge, lit in new.items():
                self.add([-old[edge], -lit])
        self.cut = {}

    def outputs(self, row):
        if row not in self.cut:
            low, high = window(row, self.n)
            before = {wire: bool(row >> wire & 1) for wire in range(low, high + 1)}
            for layer in range(self.r):
                after = {wire: self.new_var() for wire in before}
                self._evolve(before, after, layer, low, high)
                before = after
            self.cut[row] = tuple(before.get(wire, bool(row >> wire & 1)) for wire in range(self.n))
        return self.cut[row]

    def forbid(self, row, mask, pattern, selector):
        cut = self.outputs(row)
        self.add([neg(selector), *(neg(cut[w]) if pattern >> w & 1 else cut[w] for w in bit_positions(mask))])


def host_membership(images):
    membership = defaultdict(int)
    for index, image in enumerate(images):
        for row in image:
            membership[row] |= 1 << index
    return membership


def forbidden_words(width, records):
    """Pack the union of all weight-specific forbidden patterns."""
    words_by_weight = [[] for _ in range(width + 1)]
    for word in range(1 << width):
        words_by_weight[word.bit_count()].append(word)
    weights = tuple(pack_rows(width, rows) for rows in words_by_weight)
    columns = variable_tables(width)
    forbidden = 0
    for row, mask, pattern in records:
        if not 0 <= row < 1 << width or not 0 < mask < 1 << width or pattern & ~mask:
            raise ValueError('Malformed weight-specific pattern ban')
        group = weights[row.bit_count()]
        for wire in bit_positions(mask):
            group &= columns[wire] if pattern >> wire & 1 else ~columns[wire]
        forbidden |= group
    return forbidden


def avoids_patterns(width, tail, forbidden):
    """Test the union of the pattern bans by exact reverse replay."""
    if any(not 0 <= a < b < width for layer in tail for a, b in layer):
        raise ValueError('The tail contains an invalid comparator')
    if any(len({wire for edge in layer for wire in edge}) != 2 * len(layer) for layer in tail):
        raise ValueError('A layer of the tail is not a matching')
    return not pack_rows(width, accepted_inputs(width, tail)) & forbidden


def encode_patterns(width, depth, host_count, membership, patterns, clauses):
    model = EarlyMatchingModel(width, depth, clauses)
    selectors = tuple(model.new_var() for _ in range(host_count))
    model.add(selectors)
    all_hosts = (1 << host_count) - 1
    flags = {all_hosts: True}
    pattern_clauses = []
    for row, mask, pattern in patterns:
        hosts = membership.get(row, 0)
        if not hosts:
            raise ValueError('A proof input belongs to none of the projected hosts')
        if hosts not in flags:
            flags[hosts] = model.new_var()
            for host in bit_positions(hosts):
                model.add([-selectors[host], flags[hosts]])
        model.forbid(row, mask, pattern, flags[hosts])
        pattern_clauses.append(model.ncl)
    return model, pattern_clauses


def nearby_tails(width, tail):
    """Vary one nonterminal matching by deleting an edge or re-pairing its endpoints."""
    def normalized(edges):
        return tuple(sorted(tuple(sorted(edge)) for edge in edges))

    for index, layer in enumerate(tail[:-1]):
        idle = set(range(width)) - {wire for edge in layer for wire in edge}
        edits = set()
        for edge in layer:
            kept = set(layer) - {edge}
            edits.add(normalized(kept))
            for added in combinations(idle.union(edge), 2):
                edits.add(normalized((*kept, added)))
        for first, second in combinations(layer, 2):
            kept = set(layer) - {first, second}
            a, b = first
            c, d = second
            edits.add(normalized((*kept, (a, c), (b, d))))
            edits.add(normalized((*kept, (a, d), (b, c))))
        for edit in sorted(edits - {layer}):
            yield (*tail[:index], edit, *tail[index + 1:])


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--checker', type=Path, required=True, help='path to the independent lrat-check executable')
    parser.add_argument('--variants', action='store_true', help='also check nearby changes to the fixed tails')
    args = parser.parse_args()
    data = census()
    covered, hosts, _ = select(data, align(data, SYMMETRIC_ROWS))
    membership = host_membership(full_words(host['ordinary']) for host in hosts)
    nets = json.loads(SORTERS.read_text())
    for record in json.loads((DATA / 'common-merger-tail-certs.json').read_text()):
        name, depth, patterns = record['control'], record['depth'], record['patterns']
        tail = tuple(tuple(map(tuple, layer)) for layer in nets[name][depth:])
        forbidden = forbidden_words(WIDTH, patterns)
        if not avoids_patterns(WIDTH, tail, forbidden):
            raise ValueError('The tail accepts a supposedly forbidden pattern')
        sink = Clauses()
        model, _ = encode_patterns(WIDTH, depth, len(hosts), membership, patterns, sink)
        cnf = (f'p cnf {model.nv} {model.ncl}\n' +
               ''.join(' '.join(map(str, clause)) + ' 0\n' for clause in sink.rows)).encode()
        check_lrat_cnf(args.checker.resolve(), DATA / record['proof'], cnf, record['cnf_sha256'])
        print(f'{name} has no choice of its first {depth} merger matchings on any of'
              f' {len(hosts)} images covering {covered} starts. Verified {len(patterns)} pattern bans.')
        if args.variants:
            variants = tuple(nearby_tails(WIDTH, tail))
            excluded = sum(avoids_patterns(WIDTH, variant, forbidden) for variant in variants)
            print(f'The same {name} proof excludes every early prefix for {excluded} of'
                  f' {len(variants)} changed tails.')


if __name__ == '__main__':
    main()
