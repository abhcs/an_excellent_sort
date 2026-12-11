"""Exhaustive small checks for transporting and encoding suffix rank intervals."""

from itertools import combinations, permutations, product
from random import Random

from check_late_pair_contacts import matchings
from common_merger_first_ranks import (
    accepted_rank_masks, activity_intervals, common_activity_intervals, first_matching_feasible,
)
from common_merger_host_search import HostModel, required_output_ranks
from netsat import apply_layers, prefix_images, sorted_mask, verify_all
from paired_rank_paths import adjacent_pair_reach, common_pair_requirements
from relabel import relabel_vec, untangle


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
            model = HostModel(width, 4, set().union(*hosts), 'cadical195', endgame=True)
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


if __name__ == '__main__':
    check_transport()
    check_rank_paths()
    check_paired_paths()
    check_first_intervals()
    check_encoding()
