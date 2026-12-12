"""Verify a single eight-layer merger obligation shared by 206 D(18) starts."""

from argparse import ArgumentParser
from collections import defaultdict
from functools import reduce
from itertools import combinations
import json
from operator import or_
from pathlib import Path

from common_endpoint_merger import (
    ENDPOINTS, EXTRA, HIGH, LOW, MAJORITY_ROWS, ORDINARY, SYMMETRIC_ROWS, WIDTH,
    full_words, ordinary_words,
)
from common_merger_first_ranks import common_activity_intervals, rank_masks
from common_merger_host_cover import SORTERS, align, census, replay_sorters
from diamond_classes import mapped_image
from guarded_first_routes import FirstCutRoute, guarded_chain_hosts, row_memberships
from host_row_bundles import bundle_profiles, covering_bundles
from late_pair_acceptance import PAIR, RUN
from netsat import apply_layers, sorted_mask
from ordered_rank_paths import common_ordered_requirements, failed_ordered_requirements, ordered_paths
from paired_rank_paths import adjacent_pair_reach, common_pair_requirements
from preparation_image_cover import fastcore
from two_layer_cover import network


WITNESS = Path(__file__).with_name('results') / 'common-merger-majority-1449.json'
MERGER = WITNESS.with_name('common-merger-majority-1449-sorter.json')
ROUTED = WITNESS.with_name('common-merger-majority-1449-routed.json')
SHARED = WITNESS.with_name('common-merger-majority-1449-shared.json')
CLAUSES = WITNESS.with_name('common-merger-majority-1449-host-clauses.json')
BUNDLE_PROBES = WITNESS.with_name('common-merger-majority-1449-bundle-probes.json')
FIRST_CUT_ROUTES = WITNESS.with_name('common-merger-majority-1449-first-cut-routes.json')
HOST_PAIR = (124032, 124160)
HOST_FOUR = (80584, 79436, 13456, 14996)


def first_cut_routes(*, controls=False):
    return tuple(FirstCutRoute(tuple(row['order']), row['rank'], tuple(map(tuple, row['edges'])), tuple(row['idle']))
                 for row in json.loads(FIRST_CUT_ROUTES.read_text()) if not controls or row['separates_control'])


def complete_image_bank(hosts):
    pair = sum(1 << wire for wire in PAIR)
    bank = []
    for i, host in enumerate(hosts):
        ordinary = sorted(sum(1 << j for j, wire in enumerate(RUN) if row >> wire & 1)
                          for row in host if not row & pair)
        if full_words(ordinary) != host:
            raise ValueError('A complete image does not factor as the ordinary rows and sorted pair')
        bank.append(dict(ordinary=ordinary, projected_index=i))
    return tuple(bank)


def check_fixed_alignment(data, accepted):
    """Every common core reaching a majority in either fixed alignment sorts."""
    reach = defaultdict(int)
    for i, projections in enumerate(data['witnesses'].values()):
        for _, _, shape in projections:
            reach[shape] |= 1 << i
    for size, required, row_count in ((945, SYMMETRIC_ROWS, 334), (1122, MAJORITY_ROWS, 374)):
        hosts = align(data, required)
        membership = defaultdict(int)
        for shape, (rows, _, _) in hosts.items():
            for word in rows:
                membership[word] |= reach[shape]
        majority = {word for word, cases in membership.items() if cases.bit_count() >= 206}
        if len(majority) != row_count or any(not (accepted >> word & 1) for word in majority):
            raise ValueError('The fixed-alignment limit for majority cores changed')
        print(f'The 1122-row control sorts all {3 * row_count} majority-frequency rows '
              f'in the fixed {size}-row alignment.')


def check_merger(rows, path):
    layers = json.loads(path.read_text())['layers']
    if len(layers) != 8 or any(
        len({v for edge in layer for v in edge}) != 2 * len(layer)
        or any(not 0 <= a < b < WIDTH for a, b in layer) for layer in layers
    ):
        raise ValueError('The common-row merger must have eight valid matchings')
    if any(apply_layers(layers, word) != sorted_mask(WIDTH, word.bit_count()) for word in rows):
        raise ValueError('The common-row merger does not sort all 1449 rows')
    return layers


def has_interval_reaches(layers):
    for t in range(len(layers)):
        for ranks in rank_masks(WIDTH, layers[t:]):
            span = ranks.bit_length() - (ranks & -ranks).bit_length() + 1
            if ranks.bit_count() != span:
                return False
    return True


def check_complete_routes(layers, required, pairs, bounds):
    if failed_ordered_requirements(layers, required):
        raise ValueError('The routed merger fails a shared ordered triple')
    reach = adjacent_pair_reach(WIDTH, layers)
    if any(not (reach[a, b] >> rank & 1) for a, b, rank in pairs):
        raise ValueError('The routed merger fails a shared two-route requirement')
    mates = {a: b for x, y in layers[0] for a, b in ((x, y), (y, x))}
    for wire, ranks in enumerate(rank_masks(WIDTH, layers[1:])):
        lo, hi = bounds[wire, mates.get(wire, wire)]
        required_ranks = (1 << (hi + 1)) - (1 << lo)
        if required_ranks & ~ranks:
            raise ValueError('The routed merger fails a shared first-activity interval')


def check_complete_images(hosts, rows, merger):
    controls = json.loads(SORTERS.read_text())
    smaller = controls['1122']
    former = adjacent_pair_reach(WIDTH, smaller)
    if any(not (former[a, b] >> rank & 1) for a, b, rank in common_pair_requirements(WIDTH, (rows,))):
        raise ValueError('The 1122-row merger does not pass the older pair test on the common rows')
    required = common_ordered_requirements(WIDTH, hosts)
    size = sum(ranks.bit_count() for ranks in required.values())
    if size != 24_311 or not (required[(3, 7, 14)] >> 7 & 1):
        raise ValueError('The shared ordered rank requirements changed')
    core = common_ordered_requirements(WIDTH, (rows,))
    if sum(ranks.bit_count() for ranks in core.values()) != 18_958:
        raise ValueError('The common row family has different ordered rank requirements')
    failed = failed_ordered_requirements(smaller, core)
    if ((3, 7, 14), 7) not in failed:
        raise ValueError('The shared three-route witness ceased to separate the tests')
    print(f'{size:,} ordered three-route demands hold on all complete images, '
          f'including {sum(ranks.bit_count() for ranks in core.values()):,} from the common rows.')
    print('The 1122-row merger passes the common rows’ pair checks and fails their ordered triple check.')
    if failed_ordered_requirements(merger, core):
        raise ValueError('The common-row merger fails its own ordered route requirements')
    missed = len(failed_ordered_requirements(merger, required))
    if not missed:
        raise ValueError('The complete images no longer strengthen the shared row family')
    print(f'The 1449-row merger fails {missed} ordered three-route demands from the complete images.')
    pairs = common_pair_requirements(WIDTH, hosts)
    bounds = common_activity_intervals(WIDTH, hosts)
    routed = check_merger(rows, ROUTED)
    check_complete_routes(routed, required, pairs, bounds)
    if has_interval_reaches(routed) or not has_interval_reaches(routed[-3:]):
        raise ValueError('The routed merger no longer separates the tail interval scopes')

    combined = check_merger(rows, SHARED)
    check_complete_routes(combined, required, pairs, bounds)
    if not has_interval_reaches(combined):
        raise ValueError('The combined merger must meet every rank-interval condition')
    if (any(not host.intersection(HOST_PAIR) for host in hosts)
            or tuple(sum(word in host for host in hosts) for word in HOST_PAIR) != (96, 91)):
        raise ValueError('The two-row disjunction does not cover the complete images')
    if any(apply_layers(combined, word) == sorted_mask(WIDTH, word.bit_count()) for word in HOST_PAIR):
        raise ValueError('The two-row disjunction no longer separates the combined merger')
    print('Another merger passes the shared routes and every interval cut. '
          f'It fails both rows of the {HOST_PAIR[0]}/{HOST_PAIR[1]} disjunction shared by all complete images.')
    memberships = row_memberships(hosts)
    all_hosts = (1 << len(hosts)) - 1
    starts = ordered_paths(combined[1:])
    first = tuple(map(tuple, combined[0]))
    requirements = first_cut_routes()
    if (len(requirements) != len(set(requirements))
            or any(guarded_chain_hosts(WIDTH, memberships, request) != all_hosts for request in requirements)):
        raise ValueError('A saved first-cut rank requirement is duplicated or lacks a host witness')
    control_requirements = first_cut_routes(controls=True)
    if len(control_requirements) != 2:
        raise ValueError('The shared merger should have two saved first-cut controls')
    for request in control_requirements:
        target = tuple(range(request.rank, request.rank + 3))
        if not request.applies(first) or request.order in starts(target):
            raise ValueError('A saved short first-cut route no longer separates the shared merger')
    print(f'All {len(requirements)} saved first-cut rank requirements cover all 99 images. '
          'The combined merger fails the two control requirements.')

    common, groups, covers = covering_bundles(hosts)
    if common != rows:
        raise ValueError('The intersection of the complete images changed')
    expanded = sum(len(groups[a]) * len(groups[b]) for a, b in covers)
    if (len(covers), len(groups), sum(map(len, groups.values())), expanded) != (334, 173, 2205, 117720):
        raise ValueError('The complete-image bundle count changed')
    print(f'The {expanded:,} covering row pairs factor into {len(covers)} disjunctions of row bundles.')
    profiles, minimal = bundle_profiles(groups, len(hosts))
    if (len(set(profiles)), len(minimal)) != (93, 78):
        raise ValueError('The minimum projected bundle cover changed')
    membership = {row: mask for mask, words in groups.items() for row in words}
    failed = tuple(membership[row] for row in HOST_FOUR)
    all_hosts = (1 << len(hosts)) - 1
    if reduce(or_, failed, 0) != all_hosts or any(reduce(or_, three, 0) == all_hosts
                                                 for three in combinations(failed, 3)):
        raise ValueError('The four-bundle obstruction no longer separates the logical tests')
    print('The 99 projected profiles reduce to 78 by inclusion. '
          'Four failed bundles can meet every host while each triple leaves a host.')
    clauses = json.loads(CLAUSES.read_text())
    if (not clauses or len({tuple(clause) for clause in clauses}) != len(clauses)
            or any(not host.intersection(clause) for host in hosts for clause in clauses)):
        raise ValueError('A saved row disjunction misses a complete image')
    print(f'All {len(clauses)} saved row disjunctions cover every complete image.')
    probes = json.loads(BUNDLE_PROBES.read_text())
    if len(probes) != len(set(probes)) or any(row not in membership for row in probes):
        raise ValueError('A saved probe is outside the covering bundles')
    print(f'All {len(probes)} saved probes belong to the projected bundles.')


def replay(*, fixed_alignments=False, ordered_routes=False, verify_routes=True):
    proof = json.loads(WITNESS.read_text())
    data = census()
    if proof['cover_sha256'] != data['cover_sha256']:
        raise ValueError('The certificate describes a different cover')

    ordinary = frozenset(proof['ordinary'])
    original = ordinary_words(HIGH, LOW, ENDPOINTS, EXTRA) | set(MAJORITY_ROWS)
    if len(ordinary) != 483 or not original < ordinary:
        raise ValueError('The strengthened row family changed')
    sorted_chain = {(1 << WIDTH) - (1 << i) for i in range(WIDTH + 1)}
    rows = full_words(ordinary)
    if not sorted_chain <= rows:
        raise ValueError('The standardization requires the whole sorted chain')

    checked = set()
    hosts = []
    for entry in proof['placements']:
        shape, order, dual = entry['shape'], entry['order'], entry['dual']
        if (not 0 <= shape < len(data['shapes']) or shape in checked
                or sorted(order) != list(range(ORDINARY)) or type(dual) is not bool):
            raise ValueError('Invalid relabelling of a projected two-layer image')
        ordinary_shape = list(data['shapes'][shape])
        ordinary_shape.remove(('S', '12'))
        image = fastcore.outputs(ORDINARY, network(tuple(ordinary_shape)))
        if not mapped_image(ordinary, order, dual) <= image:
            raise ValueError(f'The placement in shape {shape} omits a required row')
        if ordered_routes:
            inverse = tuple(sorted(range(ORDINARY), key=order.__getitem__))
            hosts.append(full_words(mapped_image(image, inverse, dual)))
        checked.add(shape)
    covered = {case for case, projections in data['witnesses'].items()
               if any(shape in checked for _, _, shape in projections)}
    if len(covered) != 206 or covered != set(proof['cases']):
        raise ValueError('The placements do not cover the saved majority of the 411 starts')

    controls = replay_sorters()
    missed = tuple(sum(not (accepted >> word & 1) for word in ordinary) for accepted in controls.values())
    if missed != (15, 14):
        raise ValueError('The two saved mergers no longer separate the row families')
    print(f'Verified 1449 rows in signed projections of {len(covered)} starts via {len(checked)} shapes.')
    print('The 945- and 1122-row mergers fail on 15 and 14 ordinary words, respectively.')
    merger = check_merger(rows, MERGER)
    if not has_interval_reaches(merger):
        raise ValueError('The common-row merger has a gap in its structural rank reach')
    print('An eight-layer merger sorts all 1449 rows and has interval reaches at every cut.')
    if fixed_alignments:
        check_fixed_alignment(data, controls['1122'])
    result = dict(ordinary=sorted(ordinary), cases=sorted(covered))
    if ordered_routes:
        if verify_routes:
            check_complete_images(hosts, rows, merger)
        result['route_hosts'] = tuple(hosts)
    return result


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--fixed-alignments', action='store_true', help='also check the previous alignments')
    parser.add_argument('--ordered-rank-paths', action='store_true',
                        help='verify and use requirements on ordered triples of rank paths')
    parser.add_argument('--interval-cuts', action='store_true',
                        help='keep structural rank reaches as intervals at every later cut in the search')
    parser.add_argument('--host-clauses', action='store_true',
                        help='learn shared disjunctions from rows that fail on every complete image')
    parser.add_argument('--bundle-cover', action='store_true',
                        help='require a consistent complete-image choice on every covering row bundle')
    parser.add_argument('--guarded-first-routes', action='store_true',
                        help='learn rank requirements that depend on up to three first-layer activities')
    parser.add_argument('--complete-images', action='store_true',
                        help='require a single compatible choice of a complete projected image')
    parser.add_argument('--search-seconds', type=float, help='test the single shared merger with a time limit')
    args = parser.parse_args()
    if args.search_seconds is not None and args.search_seconds <= 0:
        parser.error('--search-seconds must be positive')
    ordered_routes = (args.ordered_rank_paths or args.host_clauses or args.bundle_cover
                      or args.guarded_first_routes or args.complete_images)
    core = replay(fixed_alignments=args.fixed_alignments, ordered_routes=ordered_routes,
                  verify_routes=args.search_seconds is None)
    route_hosts = core.pop('route_hosts', ())
    if args.search_seconds is not None:
        from common_merger_host_search import search

        controls = (*json.loads(SORTERS.read_text()).values(), json.loads(MERGER.read_text())['layers'])
        if route_hosts:
            controls = (json.loads(SHARED.read_text())['layers'], json.loads(ROUTED.read_text())['layers'], *controls)
        bank = complete_image_bank(route_hosts) if args.complete_images else (core,)
        saved_rows = json.loads(CLAUSES.read_text()) if args.host_clauses or args.complete_images else None
        bundle_probes = json.loads(BUNDLE_PROBES.read_text()) if args.bundle_cover or args.complete_images else None
        initial_rows = (tuple(sorted(set(bundle_probes).union(*saved_rows))) if args.complete_images else ())
        print(search(bank, controls, seconds=args.search_seconds, solver='cadical195', endgame=True,
                     rank_paths=True, paired_rank_paths=True, first_rank_paths=not args.complete_images,
                     shared_ending=True, ordered_rank_paths=ordered_routes,
                     route_hosts=() if args.complete_images else route_hosts,
                     interval_cuts=args.interval_cuts or args.complete_images,
                     host_first_intervals=args.complete_images,
                     host_clauses=None if args.complete_images else saved_rows,
                     bundle_probes=None if args.complete_images else bundle_probes,
                     first_cut_routes=first_cut_routes() if args.guarded_first_routes else None,
                     initial_rows=initial_rows))


if __name__ == '__main__':
    main()
