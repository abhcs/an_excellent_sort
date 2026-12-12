"""Exhaustive small checks for transporting and encoding suffix rank intervals."""

from itertools import combinations, permutations, product
from random import Random

from check_late_pair_contacts import matchings
from common_merger_first_ranks import (
    accepted_rank_masks, activity_intervals, common_activity_intervals, first_matching_feasible,
)
from common_merger_host_search import HostModel, projected_bundle_rows, required_output_ranks
from ending_state_conflicts import conflicts, subset_fits
from guarded_first_routes import (chain_memberships, failed_guarded_route, image_membership,
                                  require_first_cut_route, row_memberships)
from host_row_bundles import bundle_profiles, covering_bundles, require_bundle_profile
from netsat import apply_layers, prefix_images, sorted_mask, verify_all, window
from ordered_rank_paths import common_ordered_requirements, ordered_paths, require_ordered_paths
from paired_rank_paths import adjacent_pair_reach, common_pair_requirements
from rank_activity import bit_positions
from relabel import relabel_vec, untangle
from two_layer_envelope import allows, window_states
from two_layer_profiles import accepted_inputs
from two_layer_topology import normal_last_two


NETWORKS = (
    ((), (), (), ()),
    (((0, 1), (2, 3)), ((1, 2),), ((0, 1), (2, 3)), ((1, 2),)),
)


def reachable_ranks(width, suffix):
    reachable = [{wire} for wire in range(width)]
    for layer in reversed(suffix):
        for a, b in layer:
            reachable[a] = reachable[b] = reachable[a] | reachable[b]
    return reachable


def has_intervals(width, suffix):
    return all(max(ranks) - min(ranks) + 1 == len(ranks)
               for ranks in reachable_ranks(width, suffix))


def irredundant(width, layers):
    image = set(range(1 << width))
    for layer in layers:
        kept = tuple((a, b) for a, b in layer if any(row >> a & 1 and not row >> b & 1 for row in image))
        image = {apply_layers((kept,), row) for row in image}
        yield kept


def check_transport():
    width = 4
    layers = tuple(matchings(range(width)))
    chain = {sorted_mask(width, k) for k in range(width + 1)}
    alignments = changed = 0
    for sorter in product(layers, repeat=4):
        if not verify_all(width, sorter):
            continue
        sorter = tuple(irredundant(width, sorter))
        for cut in (1, 2):
            image, suffix = prefix_images(width, sorter[:cut]), sorter[cut:]
            for order in permutations(range(width)):
                host = {relabel_vec(row, order, width) for row in image}
                if not chain <= host:
                    continue
                aligned, output = untangle(suffix, order)
                if (output != list(range(width))
                        or {apply_layers(aligned, row) for row in host} != chain
                        or not all(has_intervals(width, aligned[t:]) for t in range(len(aligned)))):
                    raise ValueError('The aligned suffix failed rank-interval transport')
                alignments += 1
                changed += aligned != list(map(sorted, suffix))
    if not changed:
        raise ValueError('No relabelling changed a suffix')
    print(f'{alignments:,} aligned suffixes checked, including {changed:,} changed suffixes.')


def check_rank_paths():
    width = 5
    words = range(1 << width)
    for network in NETWORKS:
        model = HostModel(width, 4, words, 'cadical195', endgame=True)
        pins = [literal if edge in layer else -literal
                for layer, gates in zip(network, model.g, strict=True) for edge, literal in gates.items()]
        dependencies = tuple(product(range(width), repeat=2))
        selectors = tuple(model.new_var() for _ in dependencies)
        requests = tuple(tuple(1 << rank if wire == v else 0 for v in range(width))
                         for wire, rank in dependencies)
        model.require_rank_paths(requests, selectors)
        if not model.S.solve(assumptions=pins):
            raise ValueError('A path test fixed a network outside the normal form')
        actual = reachable_ranks(width, network)
        for (wire, rank), selector in zip(dependencies, selectors, strict=True):
            if model.S.solve(assumptions=[*pins, selector]) != (rank in actual[wire]):
                raise ValueError('A required wire-to-rank path disagrees with direct propagation')
        model.S.delete()
    print(f'{len(NETWORKS) * width ** 2} individually pinned rank paths checked.')


def check_paired_paths():
    width = 5
    cases = 0
    for network in NETWORKS:
        replay = adjacent_pair_reach(width, network)
        for a, b in combinations(range(width), 2):
            positions = {frozenset((a, b))}
            for layer in network:
                for u, v in layer:
                    positions |= {occupied.symmetric_difference((u, v))
                                  for occupied in positions if (u in occupied) != (v in occupied)}
            for rank in range(width - 1):
                expected = frozenset((rank, rank + 1)) in positions
                if bool(replay[a, b] >> rank & 1) != expected:
                    raise ValueError('The two-route replay disagrees with enumerated swaps')
                model = HostModel(width, 4, range(1 << width), 'cadical195', endgame=True)
                pins = [literal if edge in layer else -literal
                        for layer, gates in zip(network, model.g, strict=True)
                        for edge, literal in gates.items()]
                model.require_rank_pair(a, b, rank)
                if model.S.solve(assumptions=pins) != expected:
                    raise ValueError('The two-route SAT constraints disagree with enumerated swaps')
                model.S.delete()
                cases += 1
    print(f'{cases} individually pinned disjoint rank paths checked.')


def direct_pair_requirements(width, hosts):
    required = []
    for a, b in combinations(range(width), 2):
        edge = (1 << a) | (1 << b)
        for rank in range(width - 1):
            if all(any(not row & edge and row | edge in host and row.bit_count() == width - rank - 2
                       for row in host) for host in hosts):
                required.append((a, b, rank))
    return tuple(required)


def check_first_intervals():
    width = 4
    layers = tuple(matchings(range(width)))
    real_inputs = tuple(permutations(range(width)))
    cases = 0
    for first, second in product(layers, repeat=2):
        image = prefix_images(width, (first, second))
        real = []
        for row in real_inputs:
            values = list(row)
            for a, b in (*first, *second):
                values[a], values[b] = sorted((values[a], values[b]))
            real.append(values)
        exact = accepted_rank_masks(width, (first, second))
        for wire in range(width):
            ranks = {row[wire] for row, output in zip(real_inputs, real, strict=True)
                     if output == list(range(width))}
            if exact[wire] != sum(1 << rank for rank in ranks):
                raise ValueError('The tail chain traversal disagrees with real-rank enumeration')
        bounds = activity_intervals(width, image)
        for (wire, mate), (lo, hi) in bounds.items():
            if wire == mate:
                ranks = {row[wire] for row in real}
            else:
                choose = min if wire < mate else max
                ranks = {choose(row[wire], row[mate]) for row in real}
            if ranks != set(range(lo, hi + 1)):
                raise ValueError('First-activity rank intervals disagree with real ranks')
            cases += 1
        for tail in layers:
            rank_sets = reachable_ranks(width, (tail,))
            possible = False
            for layer in layers:
                next_image = []
                for row in real:
                    values = row.copy()
                    for a, b in layer:
                        values[a], values[b] = sorted((values[a], values[b]))
                    next_image.append(values)
                fits = True
                for wire, ranks in enumerate(rank_sets):
                    if any(row[wire] not in ranks for row in next_image):
                        fits = False
                        break
                possible |= fits
            masks = tuple(sum(1 << rank for rank in ranks) for ranks in rank_sets)
            if first_matching_feasible(width, bounds, masks) != possible:
                raise ValueError('The first-activity matching check disagrees with enumeration')
    print(f'{cases} first-activity intervals checked against real-rank enumeration.')


def check_shared_ending():
    width = 6
    layers = tuple(matchings(range(width)))
    model = HostModel(width, 4, range(1 << width), 'cadical195', endgame=True, shared_ending=True)
    flags = {word: flag for group in model.ending_states.values() for word, flag in group.items()
             if not isinstance(flag, bool)}
    supports = {word: 0 for word in flags}
    checked = 0
    for i, tail in enumerate((first, last) for first in layers for last in layers
                             if normal_last_two(width, first, last)):
        accepted = accepted_inputs(width, tail)
        for word in accepted & flags.keys():
            supports[word] |= 1 << i
        pins = [literal if edge in layer else -literal
                for layer, gates in zip(tail, model.g[-2:], strict=True) for edge, literal in gates.items()]
        if not model.S.solve(assumptions=pins):
            continue
        for word, flag in flags.items():
            if model.S.solve(assumptions=[*pins, flag]) != (word in accepted):
                raise ValueError('A shared state flag disagrees with direct ending replay')
            checked += 1
    pairs, triples = conflicts(width, flags)
    expected_pairs = {(a, b) for a, b in combinations(sorted(flags), 2) if not supports[a] & supports[b]}
    expected_triples = set()
    for a, b, c in combinations(sorted(flags), 3):
        weights = (a.bit_count(), b.bit_count(), c.bit_count())
        if max(weights) - min(weights) <= 2 and not supports[a] & supports[b] & supports[c]:
            if all(pair not in expected_pairs for pair in ((a, b), (a, c), (b, c))):
                expected_triples.add((a, b, c))
    if set(pairs) != expected_pairs or set(triples) != expected_triples or not checked:
        raise ValueError('Local conflicts disagree with exhaustive normalized endings')
    model.S.delete()
    print(f'{checked} pinned ending-state flags and exact pair and triple conflicts checked.')


def check_adjacent_thresholds():
    expected = {('10010', '10110'), ('10010', '11010'), ('10100', '10110')}
    seen = set()
    pairs = triples = 0
    for width in range(2, 12):
        states = {word for zeros in range(width + 1) for word in window_states(width, zeros)
                  if allows(width, word)}
        full = (1 << width) - 1
        for low in sorted(states):
            for bit in bit_positions(full ^ low):
                high = low | (1 << bit)
                if high not in states:
                    continue
                pairs += 1
                if not subset_fits(width, (low, high)):
                    ranges = tuple(window(word, width) for word in (low, high))
                    start, stop = min(a for a, _ in ranges), max(b for _, b in ranges) + 1
                    pattern = tuple(''.join(str(word >> i & 1) for i in range(start, stop))
                                    for word in (low, high))
                    seen.add(pattern)
                    continue
                if width > 8:
                    continue
                for next_bit in bit_positions(full ^ high):
                    top = high | (1 << next_bit)
                    if (top in states and subset_fits(width, (low, top))
                            and subset_fits(width, (high, top))):
                        triples += 1
                        if not subset_fits(width, (low, high, top)):
                            raise ValueError('A nested triple has an irreducible ending conflict')
    if seen != expected or not triples:
        raise ValueError('The nested ending conflicts disagree with the three five-wire patterns')
    print(f'{pairs} adjacent threshold pairs and {triples} pairwise feasible nested triples checked.')


def check_encoding():
    rng = Random(113)
    cases = solutions = 0
    for width in (3, 4, 5):
        layers = tuple(matchings(range(width)))
        words = tuple(range(1 << width))
        wanted = tuple(sorted_mask(width, word.bit_count()) for word in words)
        chain = set(wanted)
        accepts = set()
        for suffix in product(layers, repeat=3):
            if not all(has_intervals(width, suffix[t:]) for t in range(3)):
                continue
            output = tuple(apply_layers(suffix, word) for word in words)
            for first in layers:
                accepts.add(frozenset(word for word in words
                                      if output[apply_layers((first,), word)] == wanted[word]))
        for _ in range(36):
            hosts = tuple(frozenset(chain | set(rng.sample(words, rng.randrange(len(words) + 1))))
                          for _ in range(rng.randrange(1, 5)))
            expected = any(host <= rows for rows in accepts for host in hosts)
            model = HostModel(width, 4, set().union(*hosts), 'cadical195', endgame=True, shared_ending=True)
            selectors = tuple(model.new_var() for _ in hosts)
            model.add(selectors)
            pair_requirements = common_pair_requirements(width, hosts)
            if pair_requirements != direct_pair_requirements(width, hosts):
                raise ValueError('Packed two-bit witnesses disagree with the row sets')
            model.require_rank_paths(tuple(required_output_ranks(width, host) for host in hosts), selectors,
                                     pair_requirements, common_activity_intervals(width, hosts))
            for a, b, rank in pair_requirements:
                model.require_rank_pair(a, b, rank)
            for host, selector in zip(hosts, selectors, strict=True):
                model.normalize_first(host, selector)
                for row in host:
                    model.add_input(row, selector)
            if model.S.solve() != expected:
                raise ValueError('The conditional endgame disagrees with enumeration')
            if expected:
                network = model.network(model.S.get_model())
                if (not all(has_intervals(width, network[t:]) for t in range(1, 4))
                        or not any(all(apply_layers(network, row) == wanted[row] for row in host) for host in hosts)):
                    raise ValueError('The conditional endgame witness failed replay')
                solutions += 1
            model.S.delete()
            cases += 1
    if not 0 < solutions < cases:
        raise ValueError('The disjunction checks need both positive and negative controls')
    print(f'{cases} host disjunctions agree with enumeration, including {solutions} positive controls.')


def check_ordered_paths():
    def chase(order, network):
        states = {order}
        for layer in network:
            for a, b in layer:
                after = set()
                for positions in states:
                    if a in positions and b in positions:
                        i, j = sorted((positions.index(a), positions.index(b)))
                        updated = list(positions)
                        updated[i], updated[j] = a, b
                        after.add(tuple(updated))
                    else:
                        after.add(positions)
                        if (a in positions) != (b in positions):
                            after.add(tuple(b if wire == a else a if wire == b else wire for wire in positions))
                states = after
        return states

    width = 5
    cases = 0
    for network in NETWORKS:
        starts = ordered_paths(network)
        for order in permutations(range(width), 3):
            ends = chase(order, network)
            for rank in range(width - 2):
                target = tuple(range(rank, rank + 3))
                expected = target in ends
                if (order in starts(target)) != expected:
                    raise ValueError('Forward and backward ordered-route replay disagree')
                model = HostModel(width, 4, range(1 << width), 'cadical195', endgame=True)
                pins = [literal if edge in layer else -literal
                        for layer, gates in zip(network, model.g, strict=True) for edge, literal in gates.items()]
                require_ordered_paths(model, order, rank)
                if model.S.solve(assumptions=pins) != expected:
                    raise ValueError('The ordered-route SAT encoding disagrees with forward replay')
                model.S.delete()
                cases += 1

    network = (((0, 3), (1, 2)), ((0, 1), (2, 3)), ((0, 2), (1, 3)))
    order, target = (1, 2, 0), (0, 1, 2)
    starts = ordered_paths(network)
    if (order in starts(target) or not any(choice in starts(target) for choice in permutations(order))
            or not all((order[i], order[j]) in starts((target[i], target[j]))
                       for i, j in combinations(range(3), 2))):
        raise ValueError('The width-four witness stopped separating ordered triples from pair tests')

    rng = Random(2307)
    words = tuple(range(1 << width))
    for _ in range(32):
        hosts = tuple(set(rng.sample(words, rng.randrange(8, len(words) + 1))) for _ in range(3))
        masks = common_ordered_requirements(width, hosts)
        expected = set()
        for order in permutations(range(width), 3):
            for rank in range(width - 2):
                offsets = (0, 1 << order[2], (1 << order[2]) | (1 << order[1]), sum(1 << v for v in order))
                if all(any(not (base & offsets[-1]) and base.bit_count() == width - 3 - rank
                           and all(base | offset in host for offset in offsets) for base in host) for host in hosts):
                    expected.add((order, rank))
        if {(order, rank) for order, ranks in masks.items() for rank in bit_positions(ranks)} != expected:
            raise ValueError('Packed ordered-chain requirements disagree with the input rows')
    print(f'{cases} pinned ordered triples and 32 packed host intersections checked.')


def check_interval_cuts():
    from json import loads

    from common_merger_majority import MERGER, ROUTED, WITNESS
    from common_endpoint_merger import WIDTH, full_words

    rows = full_words(loads(WITNESS.read_text())['ordinary'])
    histories = [loads(path.read_text())['layers'] for path in (MERGER, ROUTED)]
    for interval_cuts in (False, True):
        model = HostModel(WIDTH, 8, rows, 'cadical195', endgame=True, interval_cuts=interval_cuts)
        for i, layers in enumerate(histories):
            comparisons = tuple(set(map(tuple, layer)) for layer in layers)
            if any(not layer <= gates.keys() for layer, gates in zip(comparisons, model.g, strict=True)):
                raise ValueError('A pinned interval example contains an unavailable comparison')
            pins = [literal if edge in layer else -literal
                    for layer, gates in zip(comparisons, model.g, strict=True) for edge, literal in gates.items()]
            sorts_ranks = model.S.solve(assumptions=pins)
            if sorts_ranks != (i == 0 or not interval_cuts):
                raise ValueError('The encoded intervals disagree with the two merger replays')
            if sorts_ranks and interval_cuts:
                assignment = set(model.S.get_model())
                for cut, reach in model.interval_reaches.items():
                    expected = reachable_ranks(WIDTH, layers[cut:])
                    for (wire, rank), flag in reach.items():
                        value = flag if isinstance(flag, bool) else flag in assignment
                        if value != (rank in expected[wire]):
                            raise ValueError('An encoded interval cut has incorrect reach bits')
        model.S.delete()
    print('Pinned checks distinguish the two merger witnesses and verify every encoded interval cut.')


def check_bundle_profiles():
    from json import loads

    from common_merger_majority import SHARED, replay
    from common_endpoint_merger import WIDTH, full_words

    profiles, minimal = bundle_profiles((9, 11, 14, 4), 4)
    if profiles != (3, 6, 12, 7) or minimal != (3, 6, 12):
        raise ValueError('A dominated bundle profile was not removed')
    model = HostModel(4, 1, range(16), 'cadical195')
    flags = require_bundle_profile(model, 4, minimal)
    for available in range(16):
        assumptions = [-flag for i, flag in enumerate(flags) if not (available >> i & 1)]
        expected = any(profile & available == profile for profile in profiles)
        if model.S.solve(assumptions=assumptions) != expected:
            raise ValueError('A bundle selection disagrees with the original profiles')
    model.S.delete()

    record = replay(ordered_routes=True, verify_routes=False)
    hosts = record['route_hosts']
    _, groups, _ = covering_bundles(hosts)
    _, minimal = bundle_profiles(groups, len(hosts))
    rows = full_words(record['ordinary'])
    model = HostModel(WIDTH, 8, rows, 'cadical195', endgame=True, shared_ending=True, interval_cuts=True)
    layers = tuple(set(map(tuple, layer)) for layer in loads(SHARED.read_text())['layers'])
    pins = [literal if edge in layer else -literal
            for layer, gates in zip(layers, model.g, strict=True) for edge, literal in gates.items()]
    if not model.S.solve(assumptions=pins):
        raise ValueError('The combined merger must pass before adding bundle probes')
    refine, encoded, _ = projected_bundle_rows(model, groups, minimal, ())
    if refine(layers) or not encoded or model.S.solve(assumptions=pins):
        raise ValueError('Bundle probes did not exclude the combined merger')
    count = len(encoded)
    if refine(layers) or count != len(encoded):
        raise ValueError('Bundle refinement repeated an existing probe')
    model.S.delete()
    print('16 bundle selections agree with enumeration. '
          f'{count} lazy probes exclude the pinned merger from every projected profile.')


def check_host_first_intervals():
    width = 5
    words = tuple(range(1 << width))
    chain = {sorted_mask(width, k) for k in range(width + 1)}
    rng = Random(1760)
    hosts = (chain, set(words), *(chain | set(rng.sample(words, n)) for n in range(3, 27, 3)))
    for network in NETWORKS:
        model = HostModel(width, 4, words, 'cadical195', endgame=True, interval_cuts=True)
        selectors = tuple(model.new_var() for _ in hosts)
        model.require_host_first_intervals(hosts, selectors)
        pins = [literal if edge in layer else -literal
                for layer, gates in zip(network, model.g, strict=True) for edge, literal in gates.items()]
        mates = {a: b for x, y in network[0] for a, b in ((x, y), (y, x))}
        ranks = reachable_ranks(width, network[1:])
        for rows, selector in zip(hosts, selectors, strict=True):
            bounds = activity_intervals(width, rows)
            expected = True
            for wire in range(width):
                lo, hi = bounds[wire, mates.get(wire, wire)]
                expected &= set(range(lo, hi + 1)) <= ranks[wire]
            if model.S.solve(assumptions=[*pins, selector]) != expected:
                raise ValueError('Host-specific rank intervals disagree with direct replay')
        model.S.delete()
    print(f'{len(hosts) * len(NETWORKS)} pinned host-specific rank intervals checked.')


def check_guarded_first_routes():
    from json import loads

    from common_endpoint_merger import WIDTH, full_words
    from common_merger_majority import SHARED, first_cut_routes, replay

    record = replay(ordered_routes=True, verify_routes=False)
    hosts = record['route_hosts']
    membership = row_memberships(hosts)
    all_hosts = (1 << len(hosts)) - 1
    network = tuple(tuple(map(tuple, layer)) for layer in loads(SHARED.read_text())['layers'])
    request, _ = first_cut_routes(controls=True)
    for first in (network[0], request.edges):
        requirements = chain_memberships(WIDTH, image_membership(membership, first))
        if requirements[request.order, request.rank] != all_hosts:
            raise ValueError('Changing the unguarded first activities lost the shared rank witness')
    if failed_guarded_route(WIDTH, membership, all_hosts, network, ()) is None:
        raise ValueError('The guarded first-cut check did not recover any shared failure')

    rows = full_words(record['ordinary'])
    model = HostModel(WIDTH, 8, rows, 'cadical195', endgame=True, interval_cuts=True)

    def pins(layers):
        return [literal if edge in layer else -literal
                for layer, gates in zip(layers, model.g, strict=True) for edge, literal in gates.items()]

    without_guard = (tuple(edge for edge in network[0] if edge != request.edges[0]), *network[1:])
    if any(not model.S.solve(assumptions=pins(layers)) for layers in (network, without_guard)):
        raise ValueError('A pinned network fails before adding the guarded route')
    require_first_cut_route(model, request)
    if model.S.solve(assumptions=pins(network)) or not model.S.solve(assumptions=pins(without_guard)):
        raise ValueError('The guarded rank condition was applied under the wrong first activities')
    model.S.delete()
    print('A two-comparison guard excludes the pinned merger and permits the guard-disabled control.')


def check_signed_preparation_budgets():
    from json import loads

    from netsat import Solver
    from signed_ten_wire_budget import View, passes, require_view
    from six_layer_preparation import sparse_eleven_sorter
    from six_wire_path_core import FOUR_PAIR_SORTER, WITNESS

    class PinnedModel(HostModel):
        def __init__(self, width, layers):
            self.n, self.r = width, len(layers)
            self.nv = self.ncl = 0
            self.condition = None
            self.down, self.up = {}, {}
            self.S = Solver(name='cadical195')
            self.g = [{edge: self.new_var() for edge in layer} for layer in layers]
            for layer in self.g:
                for flag in layer.values():
                    self.add([flag])

    first, *suffix = loads(FOUR_PAIR_SORTER.read_text())['layers']
    kinds = (-1,) * 4 + (0,) * 10 + (1,) * 3

    def shift(layers, distance):
        return tuple(tuple((a + distance, b + distance) for a, b in layer) for layer in layers)

    base = shift((first[1:], (), *suffix), 4)
    view = View(kinds, (4, 5))
    moved_kinds = list(kinds)
    moved_kinds[3], moved_kinds[4] = moved_kinds[4], moved_kinds[3]
    moved_kinds[13], moved_kinds[14] = moved_kinds[14], moved_kinds[13]
    moved = ((*base[0], (3, 4)), ((13, 14),), *base[2:])
    moved_view = View(tuple(moved_kinds), (3, 5))
    more = ((*base[0], (12, 13)), *base[1:])
    assert passes(base, view) and passes(moved, moved_view)
    assert not passes(base, view, checked_lift=True)
    assert passes(more, view, checked_lift=True)

    tests = [(base, v, False) for v in (view, *view.nine_wire_views())]
    tests.extend(((base, view, True), (moved, moved_view, False), (moved, moved_view, True),
                  (more, view, True), (more, view, False)))
    # Deleting a mixed comparison changes which physical wires carry the reals.
    tests.extend(((base, moved_view, False), ((moved[0], (), *moved[2:]), moved_view, False)))
    for t, layer in enumerate(base):
        if layer:
            tests.append(((*base[:t], layer[:-1], *base[t+1:]), view, False))
    eleven = View((-1,) * 3 + (0,) * 11 + (1,) * 3, (3, 4), (5, 6, 7))
    wider = shift(sparse_eleven_sorter(), 3)
    assert passes(wider, eleven)
    pairs = tuple((a, a + 1) for a in range(0, 10, 2))
    short_at_third = shift((pairs[:3], pairs[:3], pairs[:2]) + (pairs,) * 5, 3)
    assert not passes(short_at_third, eleven)
    tests.extend(((wider, eleven, False), ((*wider[:-1], ()), eleven, False),
                  (short_at_third, eleven, False)))

    twelve_network = loads(WITNESS.with_name('twelve-wire-six-layer-preparation.json').read_text())
    prelude = shift(twelve_network['preparation'], 2)
    twelve = View((-1,) * 2 + (0,) * 12 + (1,) * 3, (), preparation=prelude[0])
    sorter = (*prelude, *shift(twelve_network['suffix'], 2))
    perfect = tuple((a, a + 1) for a in range(2, 14, 2))
    short_at_fifth = (perfect[:3],) * 5 + (perfect,) * 3
    assert passes(sorter, twelve) and not passes(short_at_fifth, twelve)
    forked = View(twelve.kinds, (), preparation=((2, 3), (2, 4), (2, 5), *perfect[3:]))
    short_at_second = (perfect[:2], perfect[:2], perfect[:5], perfect[:4], perfect[:4]) + (perfect,) * 3
    assert passes(short_at_second, twelve) and not passes(short_at_second, forked)
    tests.extend(((sorter, twelve, False), (short_at_fifth, twelve, False),
                  (short_at_second, twelve, False), (short_at_second, forked, False)))
    for layers, placement, lifted in tests:
        model = PinnedModel(len(placement.kinds), layers)
        selector = model.new_var()
        require_view(model, selector, placement, checked_lift=lifted)
        if (not model.S.solve(assumptions=[-selector])
                or model.S.solve(assumptions=[selector]) != passes(layers, placement, checked_lift=lifted)):
            raise ValueError('The signed preparation encoding disagrees with direct replay')
        model.S.delete()
    print(f'{len(tests)} pinned signed preparation budgets agree with direct replay.')


def check_rank_capacity_cuts():
    from poset_rank_hall import (
        RankChains, deficient_cut, input_reaches, rank_chain_membership, require_rank_cut, support_cuts,
    )
    from six_wire_path_core import replay

    width = 17
    data = replay()
    layers = data['baseline_merger']
    hosts = tuple(host['rows'] for host in data['bank'])
    incoming = support_cuts(width, layers)
    outgoing = support_cuts(width, reversed(layers))[::-1]
    if deficient_cut(width, incoming, outgoing, RankChains(width, data['baseline_rows'])) is not None:
        raise ValueError('The rank capacity check excluded a verified merger')

    model = HostModel(width, 8, set().union(*hosts), 'cadical195', endgame=True, interval_cuts=True)
    forward = input_reaches(model)
    pins = [flag if edge in set(map(tuple, layer)) else -flag
            for layer, gates in zip(layers, model.g, strict=True) for edge, flag in gates.items()]
    if not model.S.solve(assumptions=pins):
        raise ValueError('The pinned baseline is outside the reachability model')
    values = set(model.S.get_model())
    for cut, reaches in forward.items():
        for (wire, origin), flag in reaches.items():
            actual = flag if isinstance(flag, bool) else flag in values
            if actual != bool(incoming[cut][wire] >> origin & 1):
                raise ValueError('The encoded input reach does not match direct replay')

    membership = row_memberships(hosts)
    pair_conflict = False
    for host, rows in enumerate(hosts):
        request = deficient_cut(width, incoming, outgoing, RankChains(width, rows))
        if request is None or not (rank_chain_membership(request.order, membership, width) >> host & 1):
            raise ValueError('The baseline lost its rank capacity witness')
        sources = [{origin for rank, origin in enumerate(request.order)
                    if incoming[request.cut][wire] >> origin & 1 and outgoing[request.cut][wire] >> rank & 1}
                   for wire in request.wires]
        if len(set().union(*sources)) >= len(request.wires):
            raise ValueError('The recorded cut is not deficient')
        pair_conflict |= len(sources) == 2 and all(sources)
        guard = model.new_var()
        require_rank_cut(model, forward, request, guard)
        if model.S.solve(assumptions=[*pins, guard]) or not model.S.solve(assumptions=[*pins, -guard]):
            raise ValueError('The guarded rank capacity clause disagrees with the witness')
    if not pair_conflict:
        raise ValueError('The witness no longer distinguishes joint rank capacity')
    model.S.delete()
    print('Pinned rank capacity cuts exclude the baseline in all three strengthened products.')


def check_rank_flow_cuts():
    from json import loads
    from pathlib import Path

    from poset_rank_hall import RankChains, rank_chain_membership, support_cuts
    from prefix_compression import variable_tables
    from rank_band_flow import failed_band, rank_bands, routed_inputs, separating_cut
    from signed_ten_wire_budget import require_at_least
    from six_wire_path_core import replay

    small_layers = tuple(matchings(range(4)))
    small_columns = variable_tables(4)
    for network in product(small_layers, repeat=2):
        for output in range(16):
            for upward in (False, True):
                explicit = {output}
                for layer in reversed(network):
                    for a, b in layer:
                        explicit |= {word ^ (1 << a) ^ (1 << b) for word in explicit
                                     if (word >> a ^ word >> b) & 1 and (not upward or word >> b & 1)}
                if routed_inputs(network, output, small_columns, upward=upward) != sum(1 << word for word in explicit):
                    raise ValueError('Packed rank flow differs from explicit switch choices')
                if (upward and output == sorted_mask(4, output.bit_count())
                        and all(b == a + 1 for a, b in network[-1])
                        and explicit != {word for word in range(16) if apply_layers(network, word) == output}):
                    raise ValueError('Two-layer directed routing missed a forced comparison')

    small_edges = tuple(combinations(range(4), 2))
    empty_cut = separating_cut(4, ((), ()), (small_edges, small_edges), 3, 12)
    if empty_cut.wire_capacity or empty_cut.comparisons_needed(4, RankChains(4, range(16))) != 2:
        raise ValueError('Two displaced values no longer require two crossing comparisons')

    data = replay()
    layers = data['baseline_merger']
    hosts = tuple(host['rows'] for host in data['bank'])
    columns = variable_tables(17)
    cache = {}
    if failed_band(layers, rank_bands(17, data['baseline_rows']), columns, cache) is not None:
        raise ValueError('The verified control fails a rank band on its own image')
    demand = failed_band(layers, rank_bands(17, data['common']), columns, cache)
    if demand is None or demand[0].bit_count() != 6 or demand[1] != (1 << 17) - (1 << 11):
        raise ValueError('The shared six-rank transport obstruction changed')
    order = (7, 8, 0, 2, 6, 12, 4, 10, 13, 15, 1, 11, 3, 5, 9, 16, 14)
    if (not rank_chain_membership(order, dict.fromkeys(data['common'], 1), 17)
            or sum(1 << origin for origin in order[11:]) != demand[0]):
        raise ValueError('The separation order is outside the shared product')
    incoming = support_cuts(17, layers)
    outgoing = support_cuts(17, reversed(layers))[::-1]
    for before, after in zip(incoming, outgoing, strict=True):
        possible = [tuple(origin for rank, origin in enumerate(order)
                          if before[v] >> origin & 1 and after[v] >> rank & 1) for v in range(17)]
        matched = {}

        def augment(wire, seen):
            for origin in possible[wire]:
                if origin in seen:
                    continue
                seen.add(origin)
                if origin not in matched or augment(matched[origin], seen):
                    matched[origin] = wire
                    return True
            return False

        if not all(augment(wire, set()) for wire in range(17)):
            raise ValueError('The separation order no longer passes each individual cut')

    model = HostModel(17, 8, set().union(*hosts), 'cadical195', endgame=True, interval_cuts=True)
    cut = separating_cut(17, layers, model.g, *demand)
    needs = [cut.comparisons_needed(17, RankChains(17, rows)) for rows in hosts]
    if cut.wire_capacity != 5 or min(needs) != 1:
        raise ValueError('The rank flow cut no longer gives one common constraint')
    guard = model.new_var()
    require_at_least(model, [model.g[t][a, b] for t, a, b in cut.moves], 1, (guard,))
    performed = tuple(set(map(tuple, layer)) for layer in layers)
    pins = [flag if edge in layer else -flag
            for layer, gates in zip(performed, model.g, strict=True) for edge, flag in gates.items()]
    if model.S.solve(assumptions=[*pins, guard]) or not model.S.solve(assumptions=[*pins, -guard]):
        raise ValueError('The common rank flow constraint does not reject the pinned merger')
    path = Path(__file__).with_name('results') / 'rank-band-flow-control.json'
    control = loads(path.read_text())
    layers = control['layers']
    rows = hosts[control['host']]
    required = rank_bands(17, rows)
    if failed_band(layers, required, columns, {}) is not None:
        raise ValueError('The control no longer routes every consecutive band')
    failures = sum(apply_layers(layers, row) != sorted_mask(17, row.bit_count()) for row in rows)
    if failures != control['failed_rows']:
        raise ValueError('The undirected control has a different exact sorting outcome')
    demand = failed_band(layers, required, columns, {}, upward=True)
    if demand is None:
        raise ValueError('Directed rank flow no longer distinguishes the band control')
    cut = separating_cut(17, layers, model.g, *demand, upward=True)
    need = cut.upward_comparisons_needed(17, rows)
    if need < 1:
        raise ValueError('The directed cut does not require a crossing comparison')
    directed_guard = model.new_var()
    require_at_least(model, [model.g[t][a, b] for t, a, b in cut.moves], need, (directed_guard,))
    performed = tuple(set(map(tuple, layer)) for layer in layers)
    pins = [flag if edge in layer else -flag
            for layer, gates in zip(performed, model.g, strict=True) for edge, flag in gates.items()]
    if model.S.solve(assumptions=[*pins, directed_guard]) or not model.S.solve(assumptions=[*pins, -directed_guard]):
        raise ValueError('The directed cut disagrees with the pinned band control')
    model.S.delete()
    print('Rank flow rejects the baseline on a shared band and the directed test rejects the undirected control.')


def check_prefix_flow_cuts():
    from pathlib import Path

    from netsat import neg
    from prefix_compression import variable_tables
    from rank_band_flow import first_blocked_prefix, region_cut, separating_cut
    from signed_ten_wire_budget import require_at_least
    from six_wire_path_core import replay
    from sparse_third_projections import read_records

    data = replay()
    layers = data['baseline_merger']
    row = 94_776
    if row not in data['common']:
        raise ValueError('The prefix-flow witness is outside the shared image')
    demand = first_blocked_prefix(layers, row, variable_tables(17), {})
    if demand != (3, 113_296, 130_560):
        raise ValueError('The witness no longer needs three mandatory layers')
    depth, inputs, outputs = demand
    rows = set().union(*(host['rows'] for host in data['bank']))
    model = HostModel(17, 8, rows, 'cadical195', endgame=True, interval_cuts=True)
    cut = separating_cut(17, layers[depth:], model.g[depth:], inputs, outputs, upward=True)
    if region_cut(17, model.g[depth:], cut.region, upward=True) != cut:
        raise ValueError('The prefix cut cannot be reconstructed from its region')
    state = model.prefix_row(row, depth)
    performed = tuple(set(map(tuple, layer)) for layer in layers)
    pins = [flag if edge in layer else -flag
            for layer, gates in zip(performed, model.g, strict=True) for edge, flag in gates.items()]
    if not model.S.solve(assumptions=pins):
        raise ValueError('The pinned baseline is outside the prefix model')
    selected = set(model.S.get_model())
    image = sum(1 << wire for wire, flag in enumerate(state)
                if flag is True or not isinstance(flag, bool) and flag in selected)
    if image != inputs:
        raise ValueError('The symbolic prefix does not implement its forced swaps')
    flags = [model.g[depth + t][a, b] for t, a, b in cut.moves]
    flags.extend(neg(state[wire]) for wire in bit_positions(cut.inputs))
    need = cut.inputs.bit_count() - (cut.outputs & outputs).bit_count() - cut.wire_capacity
    guard = model.new_var()
    require_at_least(model, flags, need, (guard,))
    if model.S.solve(assumptions=[*pins, guard]) or not model.S.solve(assumptions=[*pins, -guard]):
        raise ValueError('The mandatory-prefix cut does not reject the pinned merger')
    bank = Path(__file__).with_name('results') / 'six-wire-path-prefix-cuts.json.gz'
    records = read_records(bank)['cuts']
    for word, offset, region in records:
        if word not in rows or not 0 <= offset <= 6:
            raise ValueError('A saved prefix cut is outside the shared obligation')
        region_cut(17, model.g[offset:], region, upward=True)
    model.S.delete()
    print(f'Three mandatory layers expose a shared rank bottleneck. Replayed {len(records)} saved regions.')


if __name__ == '__main__':
    check_transport()
    check_rank_paths()
    check_paired_paths()
    check_ordered_paths()
    check_interval_cuts()
    check_bundle_profiles()
    check_host_first_intervals()
    check_guarded_first_routes()
    check_signed_preparation_budgets()
    check_rank_capacity_cuts()
    check_rank_flow_cuts()
    check_prefix_flow_cuts()
    check_first_intervals()
    check_shared_ending()
    check_adjacent_thresholds()
    check_encoding()
