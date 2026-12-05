"""Reuse smaller image proofs by projecting entire families through a matching."""

from argparse import ArgumentParser
from collections import OrderedDict, defaultdict
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from typing import NamedTuple

from augmentation_cover import third_symmetries
from cut_three_sparse_images import D17_CAPS, checked_proofs, sparse_first
from d17_cut_four import unordered_pairs
from diamond_classes import mapped_image
from r0381_obligation_cover import COVER, WIDTH, fastcore, layers_key, map_image, prefix_image
from r0381_third_cover import pack_image, packed_layer
from signed_fourth_cover import BITS, edges_in
from sparse_third_projections import (
    EDGES, checked_families, columns_from_masks, covered_slot_columns, covered_slot_masks,
    keep_cover_rows, merge_families, read_records, slot_profile, symmetric_slot_patterns, write_records,
)


EDGE_INDEX = {edge: i for i, edge in enumerate(EDGES)}


def matching_mate_columns(columns):
    @lru_cache(maxsize=1024)
    def mates(wire, choices):
        result = 0
        for mate in edges_in(choices):
            result |= columns[EDGE_INDEX[tuple(sorted((wire, mate)))]]
        return result

    return mates


def rows_with_preimage(word, options, candidates, mates):
    """Keep matchings for which a same-weight input has the requested pair sums."""
    accepted = 0
    for other in options:
        compatible = candidates & ~accepted
        if not compatible:
            break
        left, right = word & ~other, other & ~word
        if right < left:
            left, right = right, left
        for wire in edges_in(left):
            compatible &= mates(wire, right)
            if not compatible:
                break
        accepted |= compatible
    return accepted


class PreparedImage(NamedTuple):
    forbidden: int
    chargeable: int
    capacity: int
    missing: tuple
    packed: int


def prepare_images(records, image, group):
    """Check each lifted sparse template once and index its missing words by rank."""
    ranks = defaultdict(list)
    for word in sorted(image):
        ranks[word.bit_count()].append(word)
    templates = {}
    placed = {}
    for row in records:
        width, second = row['width'], layers_key((row['second'],))[0]
        key = width, second
        if key not in templates:
            templates[key] = fastcore.outputs(width, (sparse_first(D17_CAPS[width]), second))
        words = {row['fixed'] | word
                 for word in mapped_image(templates[key], tuple(row['order']), row['complement'])}
        for permutation, dual in sorted(group):
            witness = frozenset(map_image(words, permutation, dual))
            order = tuple(permutation[wire] for wire in row['order'])
            placement = witness, tuple(sorted(order[i] for edge in second for i in edge)), D17_CAPS[width] - len(second)
            placed.setdefault(placement, (order, second))
    prepared = set()
    for (witness, _, _), (order, second) in placed.items():
        scope = sum(BITS[edge] for edge in unordered_pairs(WIDTH, witness))
        _, forbidden, charged, capacity = slot_profile(scope, 0, order, second)
        missing = tuple(sorted(witness.difference(image), key=lambda word: (len(ranks[word.bit_count()]), word)))
        prepared.add(PreparedImage(forbidden, charged, capacity, missing, pack_image(witness)))
    return tuple(sorted(prepared)), ranks


def projected_image_rows(masks, image, prepared, ranks, *, direct_limit=16):
    """Return candidate indices with a refuted sparse preparation in their image."""
    columns = columns_from_masks(masks)
    mates = matching_mate_columns(columns)
    remaining = (1 << len(masks)) - 1
    parent = pack_image(image)
    row_support = OrderedDict()

    @lru_cache(maxsize=2048)
    def child(row):
        layer = tuple(EDGES[i] for i in edges_in(masks[row]))
        return layer, packed_layer(parent, layer)

    def project(word, possible):
        # The pair-sum test for this word is shared by every placed image.
        checked, supported = row_support.pop(word, (0, 0))
        unchecked = possible & ~checked
        if unchecked:
            supported |= rows_with_preimage(word, ranks[word.bit_count()], unchecked, mates)
            checked |= unchecked
        row_support[word] = checked, supported
        if len(row_support) > 256:
            row_support.popitem(last=False)
        return possible & supported

    covered = set()
    for forbidden, chargeable, capacity, missing, witness in prepared:
        possible = covered_slot_columns(columns, remaining, ((forbidden, chargeable, capacity),))
        for word in missing:
            if possible.bit_count() <= direct_limit:
                break
            possible = project(word, possible)
        else:
            covered.update(edges_in(possible))
            remaining ^= possible
            continue
        for row in edges_in(possible):
            layer, actual = child(row)
            if packed_layer(witness, layer) & ~actual == 0:
                covered.add(row)
                remaining ^= 1 << row
    return covered


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--proofs', type=Path, action='append', required=True)
    parser.add_argument('--families', type=Path, action='append', default=[])
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--frontier-dir', type=Path)
    source.add_argument('--cover', type=Path, help='filter a saved image cover while keeping its verified targets')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--remaining-dir', type=Path)
    args = parser.parse_args()
    if args.cover:
        if args.remaining_dir:
            parser.error('--remaining-dir requires --frontier-dir')
        cover = read_records(args.cover)
        start = cover['start']
    else:
        paths = sorted(args.frontier_dir.glob('idle-*.json.gz'))
        if not paths:
            parser.error('No exported idle-pair frontier found')
        start = read_records(paths[0])['start']
    prefix = next(layers_key(row['layers']) for row in map(json.loads, COVER.read_bytes().splitlines())
                  if row['case_id'] == start)
    image = prefix_image(prefix)
    group = third_symmetries(image)
    records = []
    for path in args.proofs:
        checked_proofs(path)
        records.extend(read_records(path))
    prepared, ranks = prepare_images(records, image, group)
    print(f'{len(prepared):,} placed sparse images', flush=True)
    patterns = ()
    if args.families:
        family_bank = merge_families(args.families, keep_slot_profiles=True)
        if family_bank['start'] != start:
            raise ValueError('The pulled-back families belong to a different two-layer start')
        active = set(fastcore.nonredundant(WIDTH, image))
        patterns = symmetric_slot_patterns(checked_families(family_bank['rules'], image), active, group)
    hashes = [sha256(path.read_bytes()).hexdigest() for path in (*args.proofs, *args.families)]

    def screen(masks):
        pulled = set(covered_slot_masks(masks, patterns)) if patterns and masks else set()
        pending = [i for i in range(len(masks)) if i not in pulled]
        projected = projected_image_rows([masks[i] for i in pending], image, prepared, ranks) if pending else set()
        return pulled, {pending[i] for i in projected}

    if args.cover:
        fixed = set(map(int, cover['fixed_lemmas']))
        open_rows = [i for i, row in enumerate(cover['coverage']) if row['target'] not in fixed]
        masks = [sum(BITS[tuple(edge)] for edge in cover['coverage'][i]['third']) for i in open_rows]
        pulled, projected = screen(masks)
        excluded = {open_rows[i] for i in pulled | projected}
        keep_cover_rows(cover, [row for i, row in enumerate(cover['coverage']) if i not in excluded])
        counts = dict(before=len(masks), pulled_back_excluded=len(pulled), projected_excluded=len(projected),
                      remaining=len(masks) - len(excluded), source_sha256=hashes)
        cover.setdefault('projected_image_passes', []).append(counts)
        print(json.dumps(counts), flush=True)
        if args.output:
            write_records(args.output, cover)
        return

    if args.remaining_dir:
        args.remaining_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for path in paths:
        data = read_records(path)
        census, masks = data['census'], data['masks']
        if data['start'] != start or len(masks) != census['remaining_orbits']:
            raise ValueError(f'Inconsistent idle-pair frontier in {path}')
        pulled, projected = screen(masks)
        excluded = pulled | projected
        row = dict(census, pulled_back_excluded=len(pulled), projected_excluded=len(projected),
                   remaining_orbits=len(masks) - len(excluded))
        rows.append(row)
        print(json.dumps(row), flush=True)
        if args.remaining_dir:
            write_records(args.remaining_dir / path.name, dict(start=start, census=row,
                          masks=[mask for i, mask in enumerate(masks) if i not in excluded]))
    if args.output:
        write_records(args.output, dict(start=start, idle_orbits=rows, source_sha256=hashes))


if __name__ == '__main__':
    main()
