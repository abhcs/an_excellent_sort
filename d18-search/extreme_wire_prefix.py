"""Reuse ordinary prefix images across all placements of a restored extreme wire."""

import argparse
import json
from collections import Counter
from pathlib import Path

import fastcore
from extreme_wire_hole import layer_choices
from netsat import apply_layers, verify_all
from rank_activity import (
    final_matchings, final_support, nonredundant_columns, rank_columns, shared_final_columns,
)


def saturated_first_layers(width, layer):
    """Extend all submatchings of an almost-perfect first template."""
    idle = set(range(width)) - {wire for gate in layer for wire in gate}
    if len(idle) != 1:
        raise ValueError('The first-layer template must have one idle ordinary wire')
    free, = idle
    yield (*layer, (free, width))
    for a, b in layer:
        rest = tuple(gate for gate in layer if gate != (a, b))
        yield (*rest, (a, width), tuple(sorted((b, free))))
        yield (*rest, (b, width), tuple(sorted((a, free))))


def apply_image(width, image, layer):
    if fastcore.available:
        return fastcore.apply_layer(width, image, layer)
    return frozenset(apply_layers((layer,), word) for word in image)


def keep_minimal(images, image, path):
    if not any(prior <= image for prior in images):
        for prior in tuple(images):
            if image < prior:
                del images[prior]
        images[image] = path


def optional_layer(width, current, ordinary):
    successors = {}
    for wire in range(width + 1):
        contact = ((wire, width),) if wire < width else ()
        partial = {}
        for image, prefix in current.items():
            keep_minimal(partial, apply_image(width + 1, image, contact), (*prefix, contact))
        for gate in ordinary:
            if wire in gate:
                continue
            for image, path in tuple(partial.items()):
                keep_minimal(partial, apply_image(width + 1, image, (gate,)),
                             (*path[:-1], (*path[-1], gate)))
        successors.update(partial)
    return successors


def lifted_images(width, layers, *, saturate_first=False, optional_layers=()):
    """Keep a reachable subset of every possible image after the fixed ordinary prefix."""
    current = {frozenset(range(1 << (width + 1))): ()}
    counts = []
    for index, layer in enumerate(layers):
        layer = tuple(map(tuple, layer))
        wires = {wire for gate in layer for wire in gate}
        if len(wires) != 2 * len(layer) or any(not 0 <= a < b < width for a, b in layer):
            raise ValueError('The ordinary prefix must use standard matchings')
        if index in optional_layers and not (index == 0 and saturate_first):
            successors = optional_layer(width, current, layer)
        else:
            successors = {}
            choices = (saturated_first_layers(width, layer) if index == 0 and saturate_first
                       else layer_choices(width, layer))
            for choice in choices:
                for image, prefix in current.items():
                    next_image = apply_image(width + 1, image, choice)
                    successors.setdefault(next_image, (*prefix, choice))
        current = {}
        for image in sorted(successors, key=len):
            if not any(prior <= image for prior in current):
                current[image] = successors[image]
        counts.append((len(successors), len(current)))
    return current, counts


def ending_rank_obstruction(width, image, depth, three_activity, *, joint_limit=None):
    packed = rank_columns(width, image)
    columns, interval, _ = packed
    finals = (1 << len(final_matchings(width))) - 1
    for column in columns:
        finals &= final_support(width, depth, *interval(column))
    if not finals:
        return 'rank cones'
    active = nonredundant_columns(columns)
    if depth >= 3:
        supported, _ = shared_final_columns(packed, active, remaining=depth - 2, matching_check=True)
        if not finals & supported:
            return 'two-layer rank activities'
        finals &= supported
    if depth >= 4 and three_activity:
        from rank_layer_projection import rank_mate_finals

        neighbors = [[None] for _ in range(width)]
        for a, b in active:
            neighbors[a].append(b)
            neighbors[b].append(a)
        if not finals & rank_mate_finals(width, image, neighbors, depth, joint=True,
                                       packed=packed, joint_limit=joint_limit):
            return 'three-layer rank activities'
    return None


def check_prefix(width, layers, remaining, *, three_activity=False, saturate_first=False, optional_layers=()):
    if remaining < 1:
        raise ValueError('At least one suffix layer must remain')
    images, counts = lifted_images(width, layers, saturate_first=saturate_first, optional_layers=optional_layers)
    results = Counter()
    for image, prefix in images.items():
        reason = ending_rank_obstruction(width + 1, image, remaining, three_activity)
        if reason is None and remaining == 3 and fastcore.available:
            from three_layer_endings import find_ending

            answer = find_ending(width + 1, image)
            if answer.excludes:
                reason = 'exact three-layer ending'
            elif answer.suffix is not None:
                lifted = (*prefix, *answer.suffix)
                if not verify_all(width + 1, lifted):
                    raise ValueError('The restored network fails direct verification')
                return {'result': 'sorter found', 'layers': lifted, 'image_counts': counts}
        results[reason or 'open'] += 1
    return {'result': 'inconclusive' if results['open'] else 'excluded',
            'image_counts': counts, 'proof_counts': dict(results)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('network', type=Path)
    parser.add_argument('--cut', type=int, required=True)
    parser.add_argument('--depth', type=int, required=True)
    parser.add_argument('--dual', action='store_true')
    parser.add_argument('--three-activity', action='store_true')
    parser.add_argument('--saturate-first', action='store_true',
                        help='allow any submatching of the ordinary first-layer template')
    parser.add_argument('--optional', type=int, nargs='+', default=(),
                        help='treat the ordinary gates in these one-based layers as optional')
    args = parser.parse_args()
    data = json.loads(args.network.read_text())
    width, layers = data['n'], data['layers']
    if not 0 <= args.cut <= len(layers):
        parser.error('the cut must be within the supplied network')
    if any(not 1 <= layer <= args.cut for layer in args.optional):
        parser.error('optional layers must be within the prefix')
    if args.dual:
        layers = [[(width - 1 - b, width - 1 - a) for a, b in layer] for layer in layers]
    result = check_prefix(width, layers[:args.cut], args.depth - args.cut,
                          three_activity=args.three_activity, saturate_first=args.saturate_first,
                          optional_layers={layer - 1 for layer in args.optional})
    print(json.dumps(result))


if __name__ == '__main__':
    main()
