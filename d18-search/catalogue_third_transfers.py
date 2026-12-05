"""Check portable cut-two placements of the overlap-catalogue preimages."""

from argparse import ArgumentParser
from functools import cache
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from augmentation_cover import adjacency, independent_sets, third_symmetries
from catalogue_third_families import (
    archived_families, checked_families, checked_source, local_rule, portable_supports,
)
from cut_three_sparse_images import compile_visitor
from dense_third_census import idle_orbit_jobs
from diamond_slice_discover import compile_search, opened_search
from r0381_obligation_cover import COVER, WIDTH, fastcore, layers_key, prefix_image
from r0381_third_cover import FULL, augmentable_pairs
from signed_fourth_cover import BITS, edges_in
from sparse_third_descent import compile_counter, count_unions, request
from sparse_third_projections import EDGES, read_records, symmetric_patterns, write_records
from third_product_families import (
    checked_rules, checked_transfers, family_graphs, fix_idle, portable_supports as product_supports,
)
from third_product_placements import additional_placement_banks, transferred_placements
from wide_fourth_catalogue import save_results


RESULTS = Path(__file__).with_name('results')
PRODUCTS = RESULTS / 'third-product-families.json.gz'
PRODUCT_TRANSFERS = RESULTS / 'third-product-transfers.json.gz'


def checked_destination(parent, placements, sources):
    legal = sum(BITS[edge] for edge in fastcore.nonredundant(WIDTH, parent))
    witnesses = {}
    for placement in placements:
        rule, = checked_transfers(parent, (('catalogue', *placement),), sources)
        if rule.required & ~legal:
            continue
        witnesses.setdefault(local_rule(rule, legal), placement)
    return witnesses


def has_matching(graph, size):
    """Decide a matching-size bound before constructing the idle-set subproblems."""
    @cache
    def complete(free, needed):
        if not needed:
            return True
        available = [(graph[wire] & free, wire) for wire in edges_in(free) if graph[wire] & free]
        if len(available) < 2 * needed:
            return False
        mates, wire = min(available, key=lambda row: row[0].bit_count())
        rest = free ^ (1 << wire)
        return (any(complete(rest ^ (1 << mate), needed - 1) for mate in edges_in(mates))
                or complete(rest, needed))

    return complete((1 << WIDTH) - 1, size)


def possible_idle_sets(parent, active, size, graphs):
    """Every nonidle wire must have a nonidle mate in one common family graph."""
    idle_width = WIDTH - 2 * size
    safe = adjacency(augmentable_pairs(parent, active))
    idle_sets = tuple(independent_sets(FULL, safe, idle_width))
    columns = tuple(sum(1 << i for i, idle in enumerate(idle_sets) if idle >> wire & 1)
                    for wire in range(WIDTH))
    remaining = (1 << len(idle_sets)) - 1
    for graph in graphs:
        viable = remaining
        for wire, mates in sorted(enumerate(graph), key=lambda row: row[1].bit_count()):
            if mates.bit_count() > idle_width:
                break
            no_mate = viable & ~columns[wire]
            for mate in edges_in(mates):
                no_mate &= columns[mate]
            viable ^= no_mate
            if not viable:
                break
        remaining ^= viable
        if not remaining:
            break
    return {idle_sets[i] for i in edges_in(((1 << len(idle_sets)) - 1) ^ remaining)}


def count_transfers(prefix, previous, new, counter, size):
    """Count the old and enlarged unions over the same normalized idle sets."""
    parent = prefix_image(prefix)
    active = set(fastcore.nonredundant(WIDTH, parent))
    group = third_symmetries(parent)
    if size == WIDTH // 2:
        before, combined = count_unions(counter, (
            request(0, family_graphs(active, previous), group, ()),
            request(1, family_graphs(active, (*previous, *new)), group, ()),
        ))
        if before[3] > combined[3]:
            raise ValueError('Adding portable preimages reduced the excluded union')
        return before[3], combined[3]
    def usable(rules):
        return tuple(rule for rule in rules if rule.required.bit_count() <= size
                     and any(has_matching(graph, size) for graph in family_graphs(active, (rule,))))

    previous = usable(previous)
    new = usable(new)
    old = tuple(symmetric_patterns(previous, active, group))
    joined = tuple(symmetric_patterns((*previous, *new), active, group)) if new else old
    if not joined:
        return 0, 0
    requests = []
    variants = []
    families = (old, joined) if new else (old,)
    idle_subset = possible_idle_sets(parent, active, size, family_graphs(active, joined))
    if not idle_subset:
        return 0, 0
    for idle, _, graph, orders in idle_orbit_jobs(parent, prefix, size, group=group, idle_subset=idle_subset):
        allowed = {edge for edge in EDGES if graph[edge[0]] >> edge[1] & 1}
        stabilizer = fix_idle(orders, idle)
        for variant, rules in enumerate(families):
            graphs = family_graphs(allowed, rules, idle)
            if graphs:
                requests.append(request(len(requests), graphs, stabilizer, ()))
                variants.append(variant)
    totals = [0, 0]
    for variant, answer in zip(variants, count_unions(counter, requests), strict=True):
        totals[variant] += answer[3]
    if not new:
        return totals[0], totals[0]
    if totals[0] > totals[1]:
        raise ValueError('Adding portable preimages reduced the excluded union')
    return tuple(totals)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('catalogue', type=Path)
    parser.add_argument('families', type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--discover', type=Path)
    mode.add_argument('--placements', type=Path)
    parser.add_argument('--case', action='append')
    parser.add_argument('--size', action='append', type=int, choices=(6, 7, 9))
    parser.add_argument('--output', type=Path)
    parser.add_argument('--replay-cache', type=Path)
    args = parser.parse_args()
    if args.output and not args.size:
        parser.error('A census output needs at least one --size')
    reads = {path.resolve() for path in (args.catalogue, args.families, args.placements) if path}
    writes = [path.resolve() for path in (args.discover, args.output) if path]
    if reads.intersection(writes) or len(set(writes)) != len(writes):
        parser.error('The input and output paths must be distinct')
    cases = {row['case_id']: row for row in map(json.loads, COVER.read_bytes().splitlines())}
    if args.case and (not set(args.case) <= cases.keys() or len(set(args.case)) != len(args.case)):
        parser.error('Unknown or repeated two-layer start')
    digest = sha256(args.families.read_bytes()).hexdigest()
    origin = read_records(args.families)['case']
    families = archived_families(args.families, origin, sha256(args.catalogue.read_bytes()).hexdigest())
    names = args.case or [name for name in cases if name != origin]
    if args.discover:
        indices = tuple(range(len(families)))
        references = None
        records = {}
    else:
        archive = read_records(args.placements)
        if archive['families_sha256'] != digest:
            raise ValueError('The portable placements use a different preimage archive')
        records = archive['placements']
        if not set(records) <= cases.keys():
            raise ValueError('Unknown destination in the placement archive')
        names = [name for name in names if name in records]
        if not names:
            parser.error('The archive contains no requested destination')
        indices = sorted({record[0] for name in names for record in records[name]})
        if any(type(index) is not int or not 0 <= index < len(families) for index in indices):
            raise ValueError('A destination references an unknown preimage')
        references = {families[i]['reference'] for i in indices}
    output = []
    with TemporaryDirectory(prefix='d18-catalogue-third-transfers-') as temporary:
        directory = Path(temporary)
        source_case, proofs, layers = checked_source(args.catalogue, args.replay_cache, directory,
                                                     references=references)
        if source_case != origin:
            raise ValueError('The families and source proofs use different starts')
        parent = prefix_image(layers[0][:2])
        supports = [None] * len(families)
        checked = checked_families(parent, proofs, layers, [families[i] for i in indices])
        for i, support in zip(indices, portable_supports(checked), strict=True):
            supports[i] = support
        sources = {'catalogue': supports}
        if args.discover:
            visitor = compile_visitor(directory)
            banks = additional_placement_banks(sources, opened_search(compile_search(directory)))
        if args.size:
            counter = compile_counter(directory)
            old = read_records(PRODUCTS)
            old_sources = product_supports(old, cases)
            old_local = {row['case']: row['proofs'] for row in old}
            old_transfers = {row['case']: row['placements'] for row in read_records(PRODUCT_TRANSFERS)}
        checked_starts = checked_placements = 0
        for name in names:
            prefix = layers_key(cases[name]['layers'])
            parent = prefix_image(prefix)
            if args.discover:
                placements = [placement[1:] for placement in transferred_placements(visitor, parent, banks)]
            else:
                placements = records[name]
            new = checked_destination(parent, placements, sources)
            if args.discover and new:
                records[name] = tuple(new.values())
            elif not args.discover and len(placements) != len(new):
                raise ValueError('A destination archive contains redundant or inactive rules')
            if not new:
                continue
            checked_starts += 1
            checked_placements += len(new)
            if args.size:
                previous = (*checked_rules(parent, old_local.get(name, ())),
                            *checked_transfers(parent, old_transfers.get(name, ()), old_sources))
            for size in args.size or ():
                prior, total = count_transfers(prefix, previous, tuple(new), counter, size)
                row = dict(case=name, size=size, placements=len(new), prior_exclusions=prior,
                           excluded=total - prior, total_exclusions=total)
                output.append(row)
                print(row, flush=True)
            if args.output:
                save_results(args.output, output)
        print(f'{checked_starts:,} starts with {checked_placements:,} checked placements.', flush=True)
    if args.discover:
        write_records(args.discover, dict(families_sha256=digest, placements=records))


if __name__ == '__main__':
    main()
