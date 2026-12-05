"""Check cut-two equivalences and transport matching patterns in a proof cover."""

import argparse
from collections import defaultdict
import json
from pathlib import Path

from r0381_obligation_cover import (
    IDENTITY, WIDTH, fastcore, inverse, layers_key, map_image, prefix_image, third_image,
)


def equivalent_prefix_images(prefixes):
    """Return a representative and a checked map to each cut-two image."""
    buckets = defaultdict(list)
    representatives = {}
    for prefix in sorted(set(prefixes)):
        image = prefix_image(prefix)
        (size, _, _, invariant), = fastcore.child_keys(WIDTH, image, ((),))
        bucket = buckets[size, invariant]
        for representative in bucket:
            source = prefix_image(representative)
            witness = (IDENTITY, False) if source == image else fastcore.equivalent(
                source, image, WIDTH, budget=90_000,
            )
            if witness is None:
                continue
            order, dual = witness
            order = tuple(order)
            if (tuple(sorted(order)) != IDENTITY or type(dual) is not bool
                    or map_image(source, order, dual) != image):
                raise ValueError('A cut-two equivalence fails direct replay')
            representatives[prefix] = representative, (order, dual)
            break
        else:
            bucket.append(prefix)
            representatives[prefix] = prefix, (IDENTITY, False)
    return representatives


def project_third(third, placement):
    """Move the third to its representative and return the cut-three wire map."""
    order, dual = placement
    undo, _ = inverse(placement)
    matching = tuple(sorted(tuple(sorted((undo[a], undo[b]))) for a, b in third))
    after = list(range(WIDTH))
    for a, b in matching:
        left, right = order[a], order[b]
        if (left > right) != dual:
            after[left], after[right] = right, left
    return matching, (tuple(after[wire] for wire in order), dual)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cover', type=Path, help='output from r0381_obligation_cover.py')
    args = parser.parse_args()
    cover = json.loads(args.cover.read_bytes())
    targets = [layers_key(row) for row in cover['targets']]
    placements = equivalent_prefix_images(layers[:2] for layers in targets)
    projected = set()
    for layers in targets:
        representative, placement = placements[layers[:2]]
        matching, output_map = project_third(layers[2], placement)
        target = (*representative, matching)
        if map_image(third_image(target), *output_map) != third_image(layers):
            raise ValueError('A cut-three transport fails direct replay')
        projected.add(target)
    print(json.dumps({
        'cut_two_prefixes': len(placements),
        'cut_two_representatives': len({prefix for prefix, _ in placements.values()}),
        'proof_targets': len(targets),
        'projected_target_patterns': len(projected),
    }))


if __name__ == '__main__':
    main()
