"""Count the extra third families forced by the singleton projections."""

from argparse import ArgumentParser
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory

from augmentation_cover import third_symmetries
from catalogue_single_effects import SevenLayerScreen, archived_repairs, checked_repairs, require_same_repair
from catalogue_third_families import archived_families, checked_families, checked_source, portable_supports
from catalogue_third_transfers import PRODUCTS, PRODUCT_TRANSFERS, checked_destination, possible_idle_sets
from dense_third_census import idle_orbit_jobs
from fifth_slice_families import checked_layers
from r0381_obligation_cover import COVER, WIDTH, fastcore, layers_key, prefix_image
from signed_fourth_cover import BITS, edges_in
from sparse_near_perfect_census import counted_graphs
from sparse_third_descent import compile_counter, count_unions, request
from sparse_third_projections import EDGES, SecondSlots, covered_slot_rows, read_records, symmetric_slots
from third_product_families import checked_rules, checked_transfers, fix_idle, portable_supports as product_supports
from wide_fourth_catalogue import save_results


def singleton_profiles(parent, placements, sources, closed):
    """One budgeted scope covers zero and every checked singleton projection."""
    legal = sum(BITS[edge] for edge in fastcore.nonredundant(WIDTH, parent))
    profiles = set()
    for ref, fixed, dual, order in placements:
        if ref not in closed:
            continue
        rule, = checked_transfers(parent, (('catalogue', ref, fixed, dual, order),), sources)
        charged = sum(BITS[tuple(sorted((order[a], order[b])))] for a, b in closed[ref])
        if rule.required or charged & ~rule.scope:
            raise ValueError('A singleton proof uses an edge outside its zero-effect projection')
        if charged & legal:
            profiles.add(SecondSlots(0, (rule.scope ^ charged) & legal, charged & legal, 1))
    return profiles


def open_six(frontier, case, parent, profiles):
    row, = read_records(frontier)
    if (row['case'], row['size']) != (case, 6):
        raise ValueError('The size-six inventory uses another two-layer start')
    thirds = [checked_layers(WIDTH, (third,), 1)[0] for third in row['open_thirds']]
    if any(len(third) != 6 for third in thirds) or len(set(thirds)) != len(thirds) or len(thirds) != row['remaining']:
        raise ValueError('The size-six inventory is inconsistent')
    active = set(fastcore.nonredundant(WIDTH, parent))
    patterns = symmetric_slots(profiles, active, third_symmetries(parent))
    covered = set(covered_slot_rows(thirds, patterns))
    remaining = [third for i, third in enumerate(thirds) if i not in covered]
    return dict(case=case, size=6, before=len(thirds), excluded=len(covered), remaining=len(remaining),
                open_thirds=remaining)


def count_increase(prefix, earlier, new, counter, size):
    old = {SecondSlots(rule.required, rule.scope ^ rule.required, 0, 0) for rule in earlier}
    return count_profile_increase(prefix, old, new, counter, size)


def count_profile_increase(prefix, old, new, counter, size):
    """Compare both unions on the idle orbits that can meet an enlarged scope."""
    parent = prefix_image(prefix)
    active = set(fastcore.nonredundant(WIDTH, parent))
    group = third_symmetries(parent)
    legal = sum(BITS[edge] for edge in active)
    if size == WIDTH // 2:
        _, initial = counted_graphs(legal, 0, old)
        _, combined = counted_graphs(legal, 0, old | new)
        before, after = count_unions(counter, (request(0, initial, group, ()), request(1, combined, group, ())),
                                    budgeted=True)
        if before[3] > after[3]:
            raise ValueError('The enlarged matching union lost earlier exclusions')
        return before[3], after[3] - before[3]

    fresh = symmetric_slots(new, active, group)
    earlier = symmetric_slots(old, active, group)
    _, fresh_graphs = counted_graphs(legal, 0, fresh)
    idle_subset = possible_idle_sets(parent, active, size, [graph.adjacency for graph in fresh_graphs])
    if not idle_subset:
        return 0, 0
    queries = []
    for idle, _, graph, orders in idle_orbit_jobs(parent, prefix, size, group=group, idle_subset=idle_subset):
        allowed = sum(BITS[a, b] for a, b in EDGES if graph[a] >> b & 1)
        wires = tuple(edges_in(idle))
        dummy = sum(BITS[a, b] for a, b in zip(wires[::2], wires[1::2], strict=True))
        _, added = counted_graphs(allowed, dummy, fresh)
        if not added:
            continue
        _, initial = counted_graphs(allowed, dummy, earlier)
        stabilizer = fix_idle(orders, idle)
        queries.append(request(len(queries), initial, stabilizer, ()))
        queries.append(request(len(queries), sorted(set(initial) | set(added)), stabilizer, ()))
    counts = count_unions(counter, queries, budgeted=True) if queries else ()
    pairs = tuple(zip(counts[::2], counts[1::2], strict=True))
    if any(before[3] > after[3] for before, after in pairs):
        raise ValueError('The enlarged matching union lost earlier exclusions')
    return sum(before[3] for before, _ in pairs), sum(after[3] - before[3] for before, after in pairs)


def count_destination(problem):
    case, prefix, previous, profiles, counter, sizes = problem
    rows = []
    for size in sizes:
        before, added = count_increase(prefix, previous, profiles, counter, size)
        rows.append(dict(case=case, size=size, scopes=len(profiles), previous_on_counted_orbits=before, excluded=added))
    return rows


def save_counts(results, output, path):
    for rows in results:
        output.extend(rows)
        for row in rows:
            print(row, flush=True)
        save_results(path, output)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('catalogue', type=Path)
    parser.add_argument('families', type=Path)
    parser.add_argument('placements', type=Path)
    parser.add_argument('singletons', type=Path)
    parser.add_argument('--size', action='append', type=int, choices=(7, 8, 9))
    parser.add_argument('--case', action='append')
    parser.add_argument('--frontier', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--replay-cache', type=Path)
    parser.add_argument('--jobs', type=int, default=1)
    args = parser.parse_args()
    if not args.size and not args.frontier:
        parser.error('Choose a cross-start size or a source frontier')
    if args.jobs < 1:
        parser.error('The worker count must be positive')
    if (args.case and len(set(args.case)) != len(args.case)) or (args.size and len(set(args.size)) != len(args.size)):
        parser.error('Each destination and each size may be selected only once')
    if args.output.resolve() in {path.resolve() for path in (args.catalogue, args.families,
                                args.placements, args.singletons, args.frontier) if path}:
        parser.error('The input and output paths must be distinct')
    digest = sha256(args.families.read_bytes()).hexdigest()
    origin = read_records(args.families)['case']
    family_rows = archived_families(args.families, origin, sha256(args.catalogue.read_bytes()).hexdigest())
    requests, expected = archived_repairs(args.singletons, digest)
    if any(type(ref) is not int or not 0 <= ref < len(family_rows) for ref in requests):
        raise ValueError('A singleton proof refers to an unknown support')
    archive = read_records(args.placements)
    if archive['families_sha256'] != digest:
        raise ValueError('The placements refer to different preimage supports')
    rows = archive['placements']
    cases = {row['case_id']: row for row in map(json.loads, COVER.read_bytes().splitlines())}
    destinations = {case for case, placements in rows.items() if case != origin
                    and any(placement[0] in requests for placement in placements)}
    if not destinations <= cases.keys() or (args.case and not set(args.case) <= destinations):
        parser.error('Unknown destination with singleton placements')
    names = sorted(args.case or destinations)
    used = set(requests)
    if args.size:
        used.update(placement[0] for case in names for placement in rows[case])
    if any(type(ref) is not int or not 0 <= ref < len(family_rows) for ref in used):
        raise ValueError('A destination refers to an unknown support')
    output = []
    with TemporaryDirectory(prefix='d18-singleton-third-census-') as temporary:
        directory = Path(temporary)
        refs = {family_rows[ref]['reference'] for ref in used}
        source, proofs, layers = checked_source(args.catalogue, args.replay_cache, directory, references=refs)
        if source != origin:
            raise ValueError('The family archive uses a different source start')
        prefix = layers[0][:2]
        parent = prefix_image(prefix)
        checked = tuple(checked_families(parent, proofs, layers, family_rows))
        sources = {'catalogue': tuple(portable_supports(checked))}
        screen = SevenLayerScreen(directory, args.replay_cache)
        closed = defaultdict(set)
        tail_limit = max(row['eleven'] for row in expected.values())
        for row in checked_repairs(screen, sources['catalogue'], requests, tail_limit=tail_limit):
            require_same_repair(row, expected)
            closed[row['reference']].update(row['orbit'])
        print(f'{sum(map(len, closed.values())):,} checked singleton edges.', flush=True)
        if args.frontier:
            own = list(rows.get(origin, ()))
            for ref in closed:
                support, _ = checked[ref]
                fixed = min(support)
                for word in support:
                    fixed &= word
                own.append((ref, fixed, False, sources['catalogue'][ref][0]))
            profiles = singleton_profiles(parent, own, sources, closed)
            row = open_six(args.frontier, origin, parent, profiles)
            output.append(row)
            print({key: value for key, value in row.items() if key != 'open_thirds'}, flush=True)
            save_results(args.output, output)
        if not args.size:
            return
        counter = compile_counter(directory)
        old = read_records(PRODUCTS)
        older_sources = product_supports(old, cases)
        old_local = {row['case']: row['proofs'] for row in old}
        old_transfers = {row['case']: row['placements'] for row in read_records(PRODUCT_TRANSFERS)}
        def problems():
            for case in names:
                prefix = layers_key(cases[case]['layers'])
                parent = prefix_image(prefix)
                previews = rows[case]
                profiles = singleton_profiles(parent, previews, sources, closed)
                previous = (*checked_rules(parent, old_local.get(case, ())),
                            *checked_transfers(parent, old_transfers.get(case, ()), older_sources),
                            *checked_destination(parent, previews, sources))
                yield case, prefix, previous, profiles, counter, args.size

        if args.jobs == 1:
            save_counts(map(count_destination, problems()), output, args.output)
        else:
            with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context('spawn')) as executor:
                save_counts(executor.map(count_destination, problems()), output, args.output)


if __name__ == '__main__':
    main()
