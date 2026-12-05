"""Prove the eight-comparison preparation bound for six layers on eleven wires."""

from array import array
from ast import literal_eval
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from d17_cut_four import D17CutBank, SignedImageBank, unordered_pairs
from diamond_classes import mapped_image
from fifth_slice_families import checked_layers
from prefix_compression import restriction_state, restrictions
from preparation_image_cover import ImageRepresentatives, preparation_images
from r0381_sparse_thirds import HERE, edges_in, fastcore


WIDTH = 11
FULL = (1 << WIDTH) - 1
FIVE_LAYER_BOUNDS = ((10, 9), (9, 7))


def repeats_wire(gates):
    return len({wire for edge in gates for wire in edge}) < 2 * len(gates)


def first_matching_demands(prefix):
    demands = {}
    for width, lower in FIVE_LAYER_BOUNDS:
        for signs in restrictions(WIDTH, width):
            gates, order, _ = restriction_state(prefix, signs)
            landing = sum(1 << i for i, track in enumerate(order) if signs[track])
            demands[landing] = max(demands.get(landing, 0), lower - len(gates))
    return demands


def perfect_covers(graph, free):
    if not free:
        yield ()
        return
    a_bit = free & -free
    a = a_bit.bit_length() - 1
    free ^= a_bit
    for b in edges_in(graph[a] & free):
        for rest in perfect_covers(graph, free ^ (1 << b)):
            yield ((a, b), *rest)


def first_matchings(prefix, image):
    graph = [0] * WIDTH
    for a, b in unordered_pairs(WIDTH, image):
        graph[a] |= 1 << b
        graph[b] |= 1 << a
    demands = first_matching_demands(prefix)
    # Seven preparatory gates and C_5(11) >= 11 force at least four more.
    for size in (4, 5):
        for idle in combinations(range(WIDTH), WIDTH - 2 * size):
            occupied = FULL ^ sum(1 << v for v in idle)
            forced = set()
            for landing, demand in demands.items():
                used = landing & occupied
                allowance = size - demand
                if used.bit_count() <= allowance:
                    continue
                if used.bit_count() == 2 and allowance == 1:
                    forced.add(used)
                else:
                    break
            else:
                remaining = occupied
                edges = []
                for pair in sorted(forced):
                    a, b = edges_in(pair)
                    if remaining & pair != pair or not graph[a] >> b & 1:
                        break
                    remaining ^= pair
                    edges.append((a, b))
                else:
                    for rest in perfect_covers(graph, remaining):
                        yield tuple(sorted((*edges, *rest)))


def excludes_by_smaller_count(prefix):
    return any(len(restriction_state(prefix, signs)[0]) < lower
               for width, lower in FIVE_LAYER_BOUNDS for signs in restrictions(WIDTH, width))


def five_layer_image_cover(bank):
    children = ImageRepresentatives(WIDTH)
    counts = Counter()
    exact = SignedImageBank(bank.search, bank.images, WIDTH, None, bank.library.minimum, budget=-1)
    for image, comparisons in preparation_images(WIDTH, 7):
        prefix = tuple((edge,) for edge in comparisons)
        if fastcore.outputs(WIDTH, prefix) != image:
            raise ValueError('The recorded preparation produces the wrong image')
        for signs in restrictions(WIDTH, 10):
            gates, _, _ = restriction_state(prefix, signs)
            if len(gates) < 4 or (len(gates) == 4 and repeats_wire(gates)):
                counts['one sentinel'] += 1
                break
        else:
            if any(len(restriction_state(prefix, signs)[0]) < 3 for signs in restrictions(WIDTH, 9)):
                counts['two sentinels'] += 1
            elif exact.excludes_image(image):
                counts['six-layer D(17) image'] += 1
            else:
                counts['apply first matching'] += 1
                live = False
                for first in first_matchings(prefix, image):
                    counts['first matchings'] += 1
                    prepared = (*prefix, first)
                    if excludes_by_smaller_count(prepared):
                        continue
                    live = True
                    counts['after exact pruning'] += 1
                    children.add(fastcore.apply_layer(WIDTH, image, first), prepared)
                counts['parents after exact pruning'] += live
    return counts, children.rows()


def narrow_exclusion(image, sources):
    states = array('H', sorted(image))
    for width, source in sources.items():
        if width == WIDTH:
            match = source.library.includes(states, budget=-1, ambient=WIDTH, allow_equal=True)
            if match is None:
                continue
            ref, dual, order = match
            fixed = 0
        else:
            match = source.library.signed(width, states, budget=-1, ambient=WIDTH)
            if match is None:
                continue
            ref, real, fixed, dual, order = match
            wires = tuple(edges_in(real))
            order = tuple(wires[index] for index in order)
        if not {fixed | word for word in mapped_image(source.images[ref], order, dual)} <= image:
            raise ValueError('The narrow five-layer image inclusion failed')
        return width
    return None


def sparse_eleven_sorter():
    log = HERE.parent / 'thin-layers' / 'logs' / 'sat14_first_layer.log'
    row = next(line for line in log.read_text().splitlines() if line.startswith('11 8 3\t'))
    network = checked_layers(WIDTH, literal_eval(row.split('NETWORK ', maxsplit=1)[1]), 8)
    if fastcore.outputs(WIDTH, network) != frozenset((1 << WIDTH) - (1 << i) for i in range(WIDTH + 1)):
        raise ValueError('The eleven-wire sharpness sorter failed')
    return network


def check_twelve_wire_sharpness():
    proof = json.loads((HERE / 'results' / 'twelve-wire-six-layer-preparation.json').read_bytes())
    prefix = checked_layers(12, proof['preparation'], 2)
    suffix = checked_layers(12, proof['suffix'], 6)
    if (sum(map(len, prefix)) != 10
            or fastcore.outputs(12, (*prefix, *suffix)) != frozenset((1 << 12) - (1 << i) for i in range(13))):
        raise ValueError('The twelve-wire sharpness sorter failed')
    print('Verified C_6(12) = 10, including the rescheduled sorter on all 4,096 binary inputs.')


def check_seven_layer_counterexample(network):
    """A two-layer sparse image can have a seven-layer sorting continuation."""
    first, *suffix = network
    split = (first[:2], first[2:], *suffix)
    if (len(first) != 3 or len(suffix) != 7
            or fastcore.outputs(WIDTH, split) != frozenset(FULL ^ ((1 << i) - 1) for i in range(WIDTH + 1))):
        raise ValueError('The seven-layer sparse-image counterexample failed')
    print('Verified the seven-layer continuation after two capped layers on all 2,048 inputs.')


def main():
    with TemporaryDirectory(prefix='d18-six-layer-preparation-') as directory:
        bank = D17CutBank(Path(directory))
        counts, children = five_layer_image_cover(bank)
        print(dict(counts), flush=True)
        sources = {width: bank.five_layer_bank(width) for width in (9, 10, WIDTH)}
        witnesses = Counter()
        for image, layers in children:
            if (width := narrow_exclusion(image, sources)) is None:
                raise ValueError(f'No five-layer refutation for {layers}')
            witnesses[width] += 1
        print(f'All {len(children):,} distinct five-layer images close. Witness widths {dict(witnesses)}.')

    network = sparse_eleven_sorter()
    if sum(map(len, network[:2])) != 8:
        raise ValueError('The eleven-wire sharpness sorter failed')
    print('Verified C_6(11) = 8, including the positive control on all 2,048 binary inputs.')
    check_seven_layer_counterexample(network)
    check_twelve_wire_sharpness()


if __name__ == '__main__':
    main()
