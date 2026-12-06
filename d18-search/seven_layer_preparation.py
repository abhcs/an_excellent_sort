"""Audit the seven-layer preparation count on the complete D(18) cover."""

from collections import Counter
from itertools import combinations
import json

from augmentation_cover import third_representatives
from joint_third_augmentation import joint_third_augmentation
from merger_rank_capacity import normalized_placements
from prefix_compression import restriction_state
from preparation_comparisons import effective_edges, minimum_comparisons
from r0381_sparse_thirds import COVER, WIDTH, edge_bits, fastcore, single_sentinel_scopes
from r0381_third_cover import augmentable_after_layer, augmentable_pairs, pack_image
from rank_activity import required_matchings
from two_layer_path_shift import six_wire_third_replacement, third_replacement


def earlier_seven_layer_comparisons(width):
    """The comparison and odd-width saturation bounds used in the first audit."""
    return max(0, minimum_comparisons(width) - width // 2, 2 * width - 20 if width >= 15 else 0)


def minimum_seven_layer_comparisons(width):
    """Use the checked thirteen-wire base and signed-sentinel deletion."""
    if width >= 13:
        return 2 * width - 19
    return earlier_seven_layer_comparisons(width)


def rejected_thirds(prefix, active, widths):
    """List thirds of size six or larger that miss a new count scope."""
    rejected = set()
    for width in widths:
        need = earlier_seven_layer_comparisons(width)
        graphs = set()
        for signs in normalized_placements(prefix[0], WIDTH, (width,)):
            gates, tracks, functions = restriction_state(prefix, signs)
            if len(gates) >= need:
                continue
            if len(gates) != need - 1:
                raise ValueError('The new comparison scope needs more than one hit')
            columns = tuple(functions.get(track) for track in tracks)
            graphs.add(tuple(sorted(active.difference(effective_edges(columns)))))
        for graph in sorted(graphs):
            rejected.update(tuple(sorted(layer)) for layer in required_matchings(WIDTH, graph, set())
                            if len(layer) >= 6)
    return rejected


def earlier_exclusions(prefix, image, active, rejected):
    """Deduplicate the new exclusions and test the existing early screens."""
    packed = pack_image(image)
    safe = augmentable_pairs(image, active)
    bits = edge_bits(WIDTH)
    scopes = single_sentinel_scopes(prefix)
    replace = third_replacement(prefix, image)
    joint = joint_third_augmentation(image)
    replace_six = six_wire_third_replacement(prefix, image)
    counts = Counter()
    remaining = []
    for third in sorted(rejected):
        idle = sorted(set(range(WIDTH)) - {wire for edge in third for wire in edge})
        mask = sum(bits[edge] for edge in third)
        if any(pair in safe for pair in combinations(idle, 2)):
            counts['static idle augmentation'] += 1
        elif not all(mask & scope for scope in scopes):
            counts['single-sentinel scopes'] += 1
        elif replace(third):
            counts['four-wire replacement'] += 1
        elif augmentable_after_layer(packed, active, third):
            counts['actual-image augmentation'] += 1
        elif joint(third):
            counts['paired augmentation'] += 1
        elif replace_six(third):
            counts['six-wire replacement'] += 1
        else:
            remaining.append(third)
    return counts, remaining


def main():
    cover = list(map(json.loads, COVER.read_text().splitlines()))
    if len(cover) != 411:
        raise ValueError('The two-layer cover changed')
    tested = 0
    for case in cover:
        prefix = tuple(tuple(map(tuple, layer)) for layer in case['layers'])
        first, second = prefix
        if ({wire for edge in first for wire in edge} != set(range(WIDTH))
                or len(first) != WIDTH // 2
                or len({wire for edge in second for wire in edge}) != 2 * len(second)
                or set(first) & set(second)):
            raise ValueError('The first two layers do not satisfy the count hypothesis')
        widths = [width for width in range(15, WIDTH + 1)
                  if len(first) + len(second) - 2 * (WIDTH - width)
                  < earlier_seven_layer_comparisons(width)]
        if not widths:
            continue
        tested += 1
        image = fastcore.outputs(WIDTH, prefix)
        active = set(fastcore.nonredundant(WIDTH, image))
        rejected = rejected_thirds(prefix, active, widths)
        counts, remaining = earlier_exclusions(prefix, image, active, rejected)
        print(f'{case["case_id"]}. Rejected labelled thirds by size '
              f'{dict(sorted(Counter(map(len, rejected)).items()))}.')
        print(f'Earlier exclusions {dict(counts)}.')
        representatives = list(third_representatives(image, remaining))
        print(f'{len(remaining)} labelled thirds remain for the new bound. '
              f'Symmetry classes remaining {len(representatives)}.')
        for third in representatives:
            print(third)
    print(f'The new count can impose a third-layer scope in {tested} of {len(cover)} starts.')


if __name__ == '__main__':
    main()
