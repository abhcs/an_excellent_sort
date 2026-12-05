#!/usr/bin/env python3
"""Reduce the standalone proof obligations by verified cut-three image inclusions."""

import argparse
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from r0381_third_cover import COVER, FULL, IDENTITY, WIDTH, augmentable_after_layer, fastcore, pack_image


HALF_WIDTH = WIDTH // 2
LOW_MASK = (1 << HALF_WIDTH) - 1
SUFFIX_LAYERS = 7
MERGER_LEMMA = 'n18-r0381-block-merger'
FIXED_IMAGE_INCLUSIONS = Path(__file__).with_name('results') / 'r0381-fixed-image-inclusions.json'


def layers_key(layers):
    return tuple(tuple(sorted(map(tuple, layer))) for layer in layers)


@lru_cache(maxsize=64)
def prefix_image(prefix):
    return fastcore.outputs(WIDTH, prefix)


@lru_cache(maxsize=128)
def third_image(layers):
    return fastcore.apply_layer(WIDTH, prefix_image(layers[:2]), layers[2])


@lru_cache(maxsize=1024)
def permutation_tables(order):
    tables = []
    for segment in (order[:HALF_WIDTH], order[HALF_WIDTH:]):
        table = [0]
        for wire in segment:
            table += [word | 1 << wire for word in table]
        tables.append(table)
    return tables


def map_image(image, order, dual):
    low, high = permutation_tables(order)
    flip = FULL if dual else 0
    return {low[(word ^ flip) & LOW_MASK] | high[(word ^ flip) >> HALF_WIDTH] for word in image}


def compose(outer, inner):
    order, dual = outer
    inner_order, inner_dual = inner
    return tuple(order[wire] for wire in inner_order), dual ^ inner_dual


def inverse(witness):
    order, dual = witness
    result = list(IDENTITY)
    for wire, destination in enumerate(order):
        result[destination] = wire
    return tuple(result), dual


def image_keys(targets):
    by_prefix = defaultdict(list)
    for target in sorted(targets):
        by_prefix[target[:2]].append(target[2])
    result = {}
    for prefix, thirds in by_prefix.items():
        for third, (size, _, _, invariant) in zip(
            thirds, fastcore.child_keys(WIDTH, prefix_image(prefix), thirds), strict=True
        ):
            result[(*prefix, third)] = size, invariant
    return result


def find_equivalent(image, candidates):
    for candidate in candidates:
        reference = third_image(candidate)
        witness = (IDENTITY, False) if reference == image else fastcore.equivalent(
            reference, image, WIDTH, budget=1_000_000
        )
        if witness is not None:
            order, dual = witness
            if (tuple(sorted(order)) != IDENTITY or type(dual) is not bool
                    or map_image(reference, order, dual) != image):
                raise ValueError('A cut-three image equivalence failed direct replay')
            return candidate, witness
    return None


@lru_cache(maxsize=32)
def augmentation_input(prefix):
    image = prefix_image(prefix)
    return pack_image(image), set(fastcore.nonredundant(WIDTH, image))


def augmentation_links(buckets, equivalent, keys):
    links = defaultdict(dict)
    for layers, (representative, to_realization) in equivalent.items():
        prefix, third = layers[:2], layers[2]
        if 2 * len(third) == WIDTH:
            continue
        states, active = augmentation_input(prefix)
        edges = sorted(augmentable_after_layer(states, active, third))
        if not edges:
            continue
        additions = [(edge,) for edge in edges]
        # Individually image-preserving comparisons can be composed. If
        # they are disjoint, the composition still fits in the third layer.
        additions.extend((left, right) for left, right in combinations(edges, 2)
                         if len(set((*left, *right))) == 4)
        extended = [tuple(sorted((*third, *extra))) for extra in additions]
        child_keys = fastcore.child_keys(WIDTH, prefix_image(prefix), extended)
        size, _ = keys[layers]
        for extra, layer, (new_size, _, _, invariant) in zip(additions, extended, child_keys, strict=True):
            if new_size >= size or not (candidates := buckets.get((new_size, invariant))):
                continue
            image = third_image((*prefix, layer))
            if match := find_equivalent(image, candidates):
                target, witness = match
                if target in links.get(representative, {}):
                    continue
                original = third_image(layers)
                if not image <= original:
                    swap = list(IDENTITY)
                    for a, b in extra:
                        if not fastcore.apply_layer(WIDTH, original, ((a, b),)) <= original:
                            swap[a], swap[b] = swap[b], swap[a]
                    witness = compose((tuple(swap), False), witness)
                witness = compose(inverse(to_realization), witness)
                if not map_image(third_image(target), *witness) < third_image(representative):
                    raise ValueError('A strict cut-three augmentation failed direct replay')
                links[representative][target] = witness
    return links


def resolve_augmentations(keys, links, fixed):
    """Choose a checked descendant if one exists, composing the inclusion witnesses."""
    resolved = {}
    for layers in sorted(keys, key=keys.__getitem__):
        if layers in fixed or layers not in links:
            resolved[layers] = layers, (IDENTITY, False)
            continue

        def priority(child):
            target, _ = resolved[child]
            return target not in fixed, keys[target], target, child

        next_layer = min(links[layers], key=priority)
        target, witness = resolved[next_layer]
        resolved[layers] = target, compose(links[layers][next_layer], witness)
    return resolved


def cover_obligations(inventory, prefix, lemmas):
    obligations = []
    for record in inventory['transfer_targets']:
        third = tuple(map(tuple, record['third']))
        order = tuple(record['output_permutation'])
        if sorted(order) != list(IDENTITY):
            raise ValueError('A transfer output map is not a permutation')
        obligations.append((third, layers_key(record['target_layers']), order))
    for third in inventory['direct_thirds']:
        third = tuple(map(tuple, third))
        obligations.append((third, (*prefix, third), IDENTITY))
    if len({third for third, _, _ in obligations}) != len(obligations):
        raise ValueError('The input inventory repeats a source third')

    buckets = defaultdict(list)
    equivalent = {}
    keys = image_keys({target for _, target, _ in obligations})
    for layers, key in keys.items():
        candidates = buckets[key]
        if candidates and (match := find_equivalent(third_image(layers), candidates)):
            equivalent[layers] = match
        else:
            candidates.append(layers)
            equivalent[layers] = layers, (IDENTITY, False)
    representatives = {layers: key for key, members in buckets.items() for layers in members}
    fixed = fixed_matches(representatives, lemmas)
    strict = augmentation_links(buckets, equivalent, keys)
    resolved = resolve_augmentations(representatives, strict, fixed)

    targets = {}
    coverage = []
    for third, layers, order in obligations:
        target, witness = equivalent[layers]
        target, further = resolved[target]
        witness = compose(witness, further)
        order, dual = compose((order, False), witness)
        if not map_image(third_image(target), order, dual) <= third_image((*prefix, third)):
            raise ValueError('A proof target fails to embed in its source third image')
        index = targets.setdefault(target, len(targets))
        coverage.append(dict(third=third, target=index, output_permutation=order, complement=dual))
    counts = dict(source_thirds=len(obligations), input_targets=len(equivalent),
                  distinct_images=sum(map(len, buckets.values())), augmentation_links=len(strict),
                  augmentation_edges=sum(map(len, strict.values())),
                  proof_targets=len(targets))
    cover = dict(start=inventory['start'], width=WIDTH, remaining_layers=SUFFIX_LAYERS,
                 counts=counts, targets=list(targets), coverage=coverage)
    record_fixed_lemmas(cover, fixed, prefix, lemmas)
    return cover


def fixed_lemma_prefixes(prefixes):
    from r0381_block_merger import THIRD
    from signed_branch_replay import FIXED_THIRD_LEMMAS

    fixed = {(*prefixes[case], third): name for name, (case, third, _) in FIXED_THIRD_LEMMAS.items()}
    fixed[(*prefixes['n18-r0381'], THIRD)] = MERGER_LEMMA
    return fixed


def fixed_lemma_buckets(keys):
    buckets = defaultdict(list)
    for layers, key in keys.items():
        buckets[key].append(layers)
    return buckets


@lru_cache(maxsize=1)
def fixed_image_inclusions():
    return json.loads(FIXED_IMAGE_INCLUSIONS.read_bytes())


def fixed_inclusion_matches(requested, lemmas):
    """Replay a recorded inclusion only when its smaller image has a checked suffix proof."""
    matches = {}
    for record in fixed_image_inclusions():
        proof = layers_key(record['proof'])
        if proof not in lemmas:
            continue
        image = third_image(proof)
        for placement in record['placements']:
            target = layers_key(placement['layers'])
            if target not in requested:
                continue
            order, dual = tuple(placement['order']), placement['complement']
            if (tuple(sorted(order)) != IDENTITY or type(dual) is not bool
                    or not map_image(image, order, dual) < third_image(target)):
                raise ValueError('A recorded fixed-third image inclusion failed direct replay')
            matches[target] = proof, order, dual
    return matches


def fixed_matches(keys, lemmas, *, buckets=None):
    if buckets is None:
        buckets = fixed_lemma_buckets(image_keys(lemmas))
    merger = next((layers for layers, name in lemmas.items() if name == MERGER_LEMMA), None)
    if merger is not None:
        from r0381_block_merger import BLOCKS, chain_product

        blocks = {wire: i for i, block in enumerate(BLOCKS) for wire in block}
        product = chain_product()
        if third_image(merger) != product:
            raise ValueError('The fixed merger lemma must have the exact chain-product image')
    matches = {layers: dict(lemma=lemmas[proof], output_permutation=order, complement=dual)
               for layers, (proof, order, dual) in fixed_inclusion_matches(keys, lemmas).items()}
    for layers, key in keys.items():
        candidates = buckets.get(key)
        if candidates and (match := find_equivalent(third_image(layers), candidates)):
            lemma, (order, dual) = match
            matches[layers] = dict(lemma=lemmas[lemma], output_permutation=order, complement=dual)
        elif merger is not None and all(blocks[a] == blocks[b] for layer in layers for a, b in layer):
            # The already sorted words are fixed by every comparison inside their runs.
            if not product <= third_image(layers):
                raise ValueError('The chain product is missing from an internal prefix image')
            matches[layers] = dict(lemma=MERGER_LEMMA, output_permutation=IDENTITY, complement=False)
    return matches


def fixed_augmentation_matches(keys, lemmas, *, buckets=None):
    sources = {layers: (layers, (IDENTITY, False)) for layers in keys if len(layers[2]) < WIDTH // 2}
    if not sources:
        return {}
    if buckets is None:
        buckets = fixed_lemma_buckets(image_keys(lemmas))
    links = augmentation_links(buckets, sources, keys)
    return {source: lemmas[min(targets)] for source, targets in links.items()}


def record_fixed_lemmas(cover, matches, prefix, lemmas):
    targets = [layers_key(raw) for raw in cover['targets']]
    source_layers = [(*prefix, layers_key((row['third'],))[0]) for row in cover['coverage']]
    direct = fixed_inclusion_matches(set(source_layers), lemmas)
    if direct:
        indices = {layers: i for i, layers in enumerate(targets)}
        original_count = len(targets)
        for source, row in zip(source_layers, cover['coverage'], strict=True):
            index = row['target']
            if type(index) is not int or not 0 <= index < original_count:
                raise ValueError('A source third refers to an invalid proof target')
            if targets[index] in matches or source not in direct:
                continue
            proof, order, dual = direct[source]
            if proof not in indices:
                indices[proof] = len(targets)
                targets.append(proof)
            row.update(target=indices[proof], output_permutation=order, complement=dual)
            matches[proof] = dict(lemma=lemmas[proof], output_permutation=IDENTITY, complement=False)
        cover['targets'] = targets
        cover['counts']['proof_targets'] = len(targets)
    reused = {index: matches[layers] for index, layers in enumerate(targets) if layers in matches}
    cover['fixed_lemmas'] = reused
    cover['counts']['reused_targets'] = len(reused)
    cover['counts']['reused_thirds'] = sum(row['target'] in reused for row in cover['coverage'])
    return targets


def require_unfiltered_third_cover(cover):
    withdrawn = ('early_family_sha256', 'filtered_family_sha256', 'filtered_families',
                 'filtered_second_slot_families', 'projected_image_passes')
    if any(key in cover for key in withdrawn):
        raise ValueError('Regenerate the image cover without the withdrawn sparse third-layer filters')
    for entry in cover.get('fixed_lemmas', {}).values():
        name = entry.get('lemma', '') if isinstance(entry, dict) else entry
        if isinstance(name, str) and name.startswith(('D(17) sparse cut-three certificate', 'completed fixed-third receipt')):
            raise ValueError('Regenerate fixed-third attachments from the current proof receipts')


def reuse_fixed_lemmas(cover, prefixes, *, lemmas=None):
    require_unfiltered_third_cover(cover)
    width = cover.setdefault('width', WIDTH)
    depth = cover.setdefault('remaining_layers', SUFFIX_LAYERS)
    if (width, depth) != (WIDTH, SUFFIX_LAYERS):
        raise ValueError('The fixed lemmas apply to 18 wires and seven remaining layers')
    targets = [layers_key(layers) for layers in cover['targets']]
    keys = image_keys(targets)
    if lemmas is None:
        lemmas = fixed_lemma_prefixes(prefixes)
    prefix = prefixes[cover['start']]
    targets = record_fixed_lemmas(cover, fixed_matches(keys, lemmas), prefix, lemmas)
    settled = set()
    for row in cover['coverage']:
        index = row['target']
        if type(index) is not int or not 0 <= index < len(targets):
            raise ValueError('A source third refers to an invalid proof target')
        if index not in cover['fixed_lemmas']:
            continue
        third = layers_key((row['third'],))[0]
        order, dual = tuple(row['output_permutation']), row['complement']
        if (third in settled or sorted(order) != list(IDENTITY) or type(dual) is not bool
                or not map_image(third_image(targets[index]), order, dual) <= third_image((*prefix, third))):
            raise ValueError('A source third fails to transfer to its proved target')
        settled.add(third)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('inventory', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--reuse-fixed-lemmas', action='store_true',
                        help='check fixed proofs against the targets and source thirds of an existing image cover')
    parser.add_argument('--fourth-checkpoints', type=Path, metavar='DIR',
                        help='also use completed fixed-third receipts checked under this proof implementation')
    args = parser.parse_args()
    inventory = json.loads(args.inventory.read_text())
    prefixes = {row['case_id']: layers_key(row['layers']) for row in map(json.loads, COVER.read_text().splitlines())}
    lemmas = fixed_lemma_prefixes(prefixes)
    if args.fourth_checkpoints is not None:
        from r0381_sparse_thirds import CERTIFICATE
        from signed_branch_replay import fixed_third_receipt_directory, load_fixed_third_receipts

        directory = fixed_third_receipt_directory(args.fourth_checkpoints, sha256(CERTIFICATE.read_bytes()).hexdigest())
        _, receipts = load_fixed_third_receipts(directory)
        lemmas = receipts | lemmas
    if args.reuse_fixed_lemmas:
        result = inventory
        reuse_fixed_lemmas(result, prefixes, lemmas=lemmas)
    else:
        result = cover_obligations(inventory, prefixes[inventory['start']], lemmas)
    args.output.write_text(json.dumps(result) + '\n')
    print(result['counts'], flush=True)


if __name__ == '__main__':
    main()
