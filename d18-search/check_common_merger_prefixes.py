"""Replay small interval proofs against two fixed four-layer merger prefixes."""

import json

from common_endpoint_merger import SYMMETRIC_ROWS, WIDTH, full_words
from common_merger_host_cover import SORTERS, align, census, select
from d17_fifth_intersection import edge_bits
from d17_fourth_compatibility import lift
from interval_suffix_catalogues import SuffixBank, interval_rows, ordered_join
from netsat import sorted_mask, window
from preparation_image_cover import fastcore
from three_layer_endings import find_ending


INTERVALS = {
    '945': ((6, 7),),
    '1122': ((2, 6), (3, 6), (5, 6), (6, 6), (9, 6)),
}
THREE_LAYER_SUPPORTS = {
    '945': (130785, 130808, 130976, 131057, 131060),
    '1122': (130696, 130800, 130808, 130976, 131012, 131016, 131054, 131060),
}


def common_prefix_images(hosts, layers):
    at_four = at_five = None
    for host in hosts:
        image = full_words(host['ordinary'])
        for layer in layers[:4]:
            image = fastcore.apply_layer(WIDTH, image, layer)
        at_four = image if at_four is None else at_four & image
        image = fastcore.apply_layer(WIDTH, image, layers[4])
        at_five = image if at_five is None else at_five & image
    return at_four, at_five


def check_four_layers(image, intervals, memo):
    views, sizes = [], []
    for start, size in intervals:
        local = interval_rows(WIDTH, image, start, size)
        scope, choices = memo.catalogue(size, local, 4)
        views.append(lift(scope, choices, range(start, start + size), ambient=WIDTH))
        sizes.append(len(choices))
    active = sum(edge_bits(WIDTH)[edge] for edge in fastcore.nonredundant(WIDTH, image))
    possible, _ = ordered_join(WIDTH, views, active)
    if possible:
        raise ValueError('The interval catalogues admit a common first matching')
    return sizes


def check_three_layers(image, support):
    if not set(support) <= image:
        raise ValueError('Some proof rows are absent from the common image')
    start = min(window(row, WIDTH)[0] for row in support)
    stop = max(window(row, WIDTH)[1] for row in support) + 1
    width = stop - start
    rows = set(interval_rows(WIDTH, support, start, width))
    chain = {sorted_mask(width, count) for count in range(width + 1)}
    if not chain <= set(interval_rows(WIDTH, image, start, width)):
        raise ValueError('The projected common image misses part of the sorted chain')
    rows.update(chain)
    ending = find_ending(width, rows, node_limit=0, full_image=False)
    if not ending.excludes or ending.search_nodes:
        raise ValueError('The small support needs a further search')
    return width, ending.final_candidates


def main():
    data = census()
    covered, hosts, _ = select(data, align(data, SYMMETRIC_ROWS))
    memo = SuffixBank(7, node_limit=110)
    for name, layers in json.loads(SORTERS.read_text()).items():
        at_four, at_five = common_prefix_images(hosts, layers)
        sizes = check_four_layers(at_four, INTERVALS[name], memo)
        support = THREE_LAYER_SUPPORTS[name]
        width, finals = check_three_layers(at_five, support)
        print(f'{name} merger prefix excluded at layer four by local catalogue sizes {sizes}.')
        print(f'Its layer-five image also has a {len(support)}-row obstruction on {width} wires'
              f' excluding all {finals} final matchings.')
    print(f'Both prefix exclusions hold on {len(hosts)} images covering {covered} starts.')


if __name__ == '__main__':
    main()
