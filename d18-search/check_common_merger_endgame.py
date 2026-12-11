"""Exhaustive small checks for transporting and encoding suffix rank intervals."""

from itertools import permutations, product
from random import Random

from check_late_pair_contacts import matchings
from common_merger_host_search import HostModel
from netsat import apply_layers, prefix_images, sorted_mask, verify_all
from relabel import relabel_vec, untangle


def has_intervals(width, suffix):
    reachable = [{wire} for wire in range(width)]
    for layer in reversed(suffix):
        for a, b in layer:
            reachable[a] = reachable[b] = reachable[a] | reachable[b]
    return all(max(ranks) - min(ranks) + 1 == len(ranks) for ranks in reachable)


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
    check_encoding()
