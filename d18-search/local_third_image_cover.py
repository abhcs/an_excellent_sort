"""Reuse third-layer image inclusions on isolated cut-two components."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import cache
import json
from pathlib import Path

from block_merger_transfer import components
from late_layer_rules import matchings
from r0381_obligation_cover import (
    SUFFIX_LAYERS, compose, find_equivalent, image_keys, layers_key, map_image, third_image,
)
from r0381_sparse_thirds import COVER, WIDTH, fastcore
from two_layer_path_shift import local_output_inclusion


@cache
def component_replacements(width, prefix):
    """Find one stronger third matching for each local matching when possible."""
    image = fastcore.outputs(width, prefix)
    active = set(fastcore.nonredundant(width, image))
    images = {
        layer: sum(1 << word for word in fastcore.apply_layer(width, image, layer))
        for layer in matchings(list(range(width))) if set(layer) <= active
    }
    priority = {layer: (-len(layer), words.bit_count()) for layer, words in images.items()}
    choices = sorted(images, key=lambda layer: (priority[layer], layer))

    replacements = {}
    for old in images:
        for new in choices:
            if priority[new] >= priority[old]:
                break
            if order := local_output_inclusion(width, ((images[old], images[new]),)):
                replacements[old] = new, order
                break
    return replacements


def local_transfers(prefix, thirds):
    """Apply the cached replacements on each component isolated by the third."""
    catalogues = {}
    owner = {}
    for wires in components(prefix):
        owner.update(dict.fromkeys(wires, wires))
        if 2 <= len(wires) <= 6:
            index = {wire: i for i, wire in enumerate(wires)}
            local = tuple(tuple((index[a], index[b]) for a, b in layer if a in index) for layer in prefix)
            if replacements := component_replacements(len(wires), local):
                catalogues[wires] = index, replacements

    for third in thirds:
        isolated = set(catalogues)
        by_block = defaultdict(list)
        for a, b in third:
            left, right = owner[a], owner[b]
            if left == right:
                by_block[left].append((a, b))
            else:
                isolated.discard(left)
                isolated.discard(right)
        target = set(third)
        output = list(range(WIDTH))
        for wires in sorted(isolated):
            index, replacements = catalogues[wires]
            old = by_block[wires]
            witness = replacements.get(tuple((index[a], index[b]) for a, b in old))
            if witness is None:
                continue
            new, order = witness
            target.difference_update(old)
            target.update((wires[a], wires[b]) for a, b in new)
            for wire, dest in zip(wires, order, strict=True):
                output[wire] = wires[dest]
        target = tuple(sorted(target))
        if target != third:
            yield third, target, tuple(output)


def cover_transfers(case, prefix, thirds):
    moves = list(local_transfers(prefix, thirds))
    normal = {(*prefix, third) for third in thirds}
    buckets = defaultdict(list)
    for layers, key in image_keys(normal).items():
        buckets[len(layers[-1]), key].append(layers)
    images = image_keys({(*prefix, new) for _, new, _ in moves})
    destinations = {}
    coverage = []
    by_size = Counter()
    for old, new, order in moves:
        source = third_image((*prefix, old))
        raw = (*prefix, new)
        image = third_image(raw)
        if (len(new) < len(old) or not map_image(image, order, False) <= source
                or (len(new) == len(old) and len(image) >= len(source))):
            raise ValueError('Invalid decreasing component replacement')
        match = find_equivalent(image, buckets[len(new), images[raw]])
        if match is None:
            continue
        target, witness = match
        output, dual = compose((order, False), witness)
        if not map_image(third_image(target), output, dual) <= source:
            raise ValueError('Invalid normalized component replacement')
        index = destinations.setdefault(target, len(destinations))
        coverage.append(dict(third=old, target=index, output_permutation=output, complement=dual))
        by_size[len(old), len(target[-1])] += 1
    counts = dict(source_thirds=len(coverage), proof_targets=len(destinations))
    print(f'{case}. {len(moves):,} local transfers, {len(coverage):,} to {len(destinations):,} targets in the frontier.',
          flush=True)
    for (old, new), count in sorted(by_size.items()):
        print(f'{count:,} transfers from size {old} to size {new}.', flush=True)
    return dict(start=case, width=WIDTH, remaining_layers=SUFFIX_LAYERS, counts=counts,
                targets=list(destinations), coverage=coverage)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('frontier', type=Path, help='JSON output of dense_third_frontier.py')
    parser.add_argument('output', type=Path, help='image cover for checking completed fixed-third proofs')
    args = parser.parse_args()
    frontier = json.loads(args.frontier.read_bytes())
    case = frontier['start']
    root = next(row for row in map(json.loads, COVER.read_bytes().splitlines()) if row['case_id'] == case)
    thirds = tuple(third for row in frontier['sizes'].values() for third in layers_key(row['thirds']))
    result = cover_transfers(case, layers_key(root['layers']), thirds)
    args.output.write_text(json.dumps(result) + '\n')


if __name__ == '__main__':
    main()
