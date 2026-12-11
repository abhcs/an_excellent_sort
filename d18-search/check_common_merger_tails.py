"""Verify obstructions to arbitrary early matchings before a prescribed merger tail."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from check_common_merger_three import Clauses, check_lrat_cnf
from common_endpoint_merger import SYMMETRIC_ROWS, WIDTH, full_words
from common_merger_first_ranks import rank_masks
from common_merger_host_cover import SORTERS, align, census, select
from common_merger_host_search import HostModel
from isolated_pair_descent import COVER
from late_pair_acceptance import maximal_chain_rows
from netsat import neg, verify_all, window
from nine_wire_prefix_cover import WIDTH as FULL_WIDTH
from paired_rank_paths import pack_rows
from prefix_compression import variable_tables
from rank_activity import bit_positions
from tail_certificate_profiles import CertificateProfileJoin, certificate_depth, certificate_profile, rank_demands
from two_layer_profiles import accepted_inputs
from two_matching_tail_ranks import TwoMatchingRanks, ranks_on_chains, weight_masks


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
    weights = weight_masks(width)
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


def packed_acceptance(width, tail):
    """Compute the full Boolean acceptance set by exact reverse replay."""
    if any(not 0 <= a < b < width for layer in tail for a, b in layer):
        raise ValueError('The tail contains an invalid comparator')
    if any(len({wire for edge in layer for wire in edge}) != 2 * len(layer) for layer in tail):
        raise ValueError('A layer of the tail is not a matching')
    return pack_rows(width, accepted_inputs(width, tail))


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


def check_variants(width, tails, supports, images):
    rank_requirements = TwoMatchingRanks(width, images)
    columns, weights = variable_tables(width), weight_masks(width)
    for name, tail in tails:
        candidates = (tail, *nearby_tails(width, tail))
        raw_bans = chain_bans = rank_exclusions = 0
        for candidate in candidates:
            accepted = packed_acceptance(width, candidate)
            if any(not accepted & support for support in supports):
                raw_bans += 1
                continue
            chains = maximal_chain_rows(accepted, columns)
            if any(not chains & support for support in supports):
                chain_bans += 1
                continue
            if not rank_requirements.survives(ranks_on_chains(width, chains, columns, weights)):
                rank_exclusions += 1
        total = raw_bans + chain_bans + rank_exclusions
        print(f'{name}: {total} of {len(candidates)} tails excluded, including the control.'
              f' Raw bans {raw_bans}, added by full chains {chain_bans}, added by rank matching {rank_exclusions}.')


def check_profile_variants(width, nets, images):
    profiles = tuple(sorted({certificate_profile(width, image) for image in images}))
    columns, weights = variable_tables(width), weight_masks(width)
    join = CertificateProfileJoin(width)
    for name, network in nets.items():
        for depth in (3, 4):
            tail = tuple(tuple(map(tuple, layer)) for layer in network[depth:])
            candidates = (tail, *nearby_tails(width, tail))
            rounded, propagated = 0, 0
            for candidate in candidates:
                accepted = packed_acceptance(width, candidate)
                chains = maximal_chain_rows(accepted, columns)
                demands = rank_demands(ranks_on_chains(width, chains, columns, weights))
                if any(certificate_depth(ones, zeros) > depth + 2 for ones, zeros in demands):
                    rounded += 1
                elif not any(join.survives(profile, demands, depth) for profile in profiles):
                    propagated += 1
            total = rounded + propagated
            print(f'{name}: {total} of {len(candidates)} tails excluded with {depth} open matchings.'
                  f' Certificate depth bound {rounded}, added by profile matching {propagated},'
                  f' with {len(profiles)} distinct host profiles.', flush=True)


def check_full_cover():
    source = COVER.read_bytes()
    summary = json.loads(COVER.with_suffix('.summary.json').read_text())
    cases = tuple(map(json.loads, source.splitlines()))
    if len(cases) != 411 or sha256(source).hexdigest() != summary['sha256']:
        raise ValueError('The complete eighteen-wire cover changed')

    width = FULL_WIDTH
    join = CertificateProfileJoin(width)
    profiles = Counter(join.two_layer_profile(case['layers']) for case in cases)
    for filename in ('dobbelaere18-78-11.json', 'e18_4_d11.json'):
        network = json.loads((DATA / filename).read_text())['layers']
        if len(network) != 11 or not verify_all(width, network):
            raise ValueError('A saved eleven-layer sorter failed replay')
        tail = tuple(tuple(map(tuple, layer)) for layer in network[-5:])
        demands = rank_demands(rank_masks(width, tail))
        excluded = {profile: count for profile, count in profiles.items() if not join.survives(profile, demands, 3)}
        print(f'{filename}: the rank bands of its last five layers exclude {sum(excluded.values())} of {len(cases)}'
              ' starts with layers three through five open.', flush=True)
        if filename == 'dobbelaere18-78-11.json':
            outer = width // 2
            partial = tuple((a if a >= outer else 1, b if b >= outer else 1)
                            if max(a, b) >= outer else (a, b) for a, b in demands)
            retained = sum(count for profile, count in excluded.items()
                           if not join.survives(profile, partial, 3))
            print(f'{retained} exclusions still hold with one endpoint removed from each outer band.',
                  flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--checker', type=Path, help='path to the independent lrat-check executable')
    parser.add_argument('--variants', action='store_true', help='also check nearby changes to the fixed tails')
    parser.add_argument('--profile-variants', action='store_true',
                        help='also propagate certificate profiles through three or four open matchings')
    parser.add_argument('--full-cover', action='store_true',
                        help='test the known eighteen-wire tails on the original 411 starts')
    args = parser.parse_args()
    if args.checker is None and (args.variants or not (args.full_cover or args.profile_variants)):
        parser.error('The LRAT replay requires --checker')
    if args.full_cover:
        check_full_cover()
        if args.checker is None and not args.profile_variants:
            return

    data = census()
    covered, hosts, _ = select(data, align(data, SYMMETRIC_ROWS))
    images = tuple(full_words(host['ordinary']) for host in hosts)
    membership = host_membership(images)
    nets = json.loads(SORTERS.read_text())
    tails, supports = [], []
    records = json.loads((DATA / 'common-merger-tail-certs.json').read_text()) if args.checker else ()
    for record in records:
        name, depth, patterns = record['control'], record['depth'], record['patterns']
        tail = tuple(tuple(map(tuple, layer)) for layer in nets[name][depth:])
        forbidden = forbidden_words(WIDTH, patterns)
        if packed_acceptance(WIDTH, tail) & forbidden:
            raise ValueError('The tail accepts a supposedly forbidden pattern')
        sink = Clauses()
        model, _ = encode_patterns(WIDTH, depth, len(hosts), membership, patterns, sink)
        cnf = (f'p cnf {model.nv} {model.ncl}\n' +
               ''.join(' '.join(map(str, clause)) + ' 0\n' for clause in sink.rows)).encode()
        check_lrat_cnf(args.checker.resolve(), DATA / record['proof'], cnf, record['cnf_sha256'])
        print(f'{name} has no choice of its first {depth} merger matchings on any of'
              f' {len(hosts)} images covering {covered} starts. Verified {len(patterns)} pattern bans.')
        tails.append((name, tail))
        supports.append(forbidden)
    if args.variants:
        check_variants(WIDTH, tails, supports, images)
    if args.profile_variants:
        check_profile_variants(WIDTH, nets, images)


if __name__ == '__main__':
    main()
