"""Reduce saved near-perfect third matchings by checked image inclusions."""

from argparse import ArgumentParser
from collections import defaultdict
from functools import lru_cache
from itertools import combinations
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from augmentation_cover import third_symmetries
from dense_third_switches import checked_switches, compile_switch_counter, permute_edge
from r0381_obligation_cover import COVER, WIDTH, fastcore, layers_key, prefix_image
from r0381_third_cover import pack_image, packed_augmentable_pairs, packed_layer
from signed_fourth_cover import BITS, edges_in
from sparse_third_projections import EDGES, columns_from_masks, covered_slot_masks, read_records, write_records
from two_layer_path_shift import local_six_wire_layer_replacement


EDGE_INDEX = {edge: i for i, edge in enumerate(EDGES)}


def matching_mask(layer):
    return sum(BITS[edge] for edge in layer)


def transport_mask(layer, orders):
    return {matching_mask(permute_edge(edge, order) for edge in layer) for order in orders}


def with_pattern(masks, patterns):
    return set(covered_slot_masks(masks, ((pattern, 0, 0, 0) for pattern in patterns)))


def idle_augmentation(masks, image, idle, *, direct_limit=1200):
    """Return rows on which an active idle comparator can be added in either direction.

    A swapped idle word is in the new image exactly when a parent word with
    those idle values has the same sum on every matched pair. On the changed
    bits this requires the matching to pair each disappearing one with an
    appearing one. Check these implications in batches and replay any small
    remaining batch on the packed image.
    """
    a, b = idle
    idle_mask = (1 << a) | (1 << b)
    sides = {a: defaultdict(set), b: defaultdict(set)}
    for word in image:
        fixed = word & idle_mask
        if fixed.bit_count() == 1:
            sides[fixed.bit_length() - 1][word.bit_count()].add(word ^ fixed)
    if not sides[a] or not sides[b]:
        return set()
    columns = columns_from_masks(masks)
    packed = pack_image(image)
    all_rows = (1 << len(masks)) - 1

    @lru_cache(maxsize=4096)
    def mates(wire, choices):
        result = 0
        for mate in edges_in(choices):
            result |= columns[EDGE_INDEX[tuple(sorted((wire, mate)))]]
        return result

    @lru_cache(maxsize=None)
    def direct(row):
        layer = tuple(EDGES[i] for i in edges_in(masks[row]))
        return bool(packed_augmentable_pairs(packed_layer(packed, layer), (idle,)))

    augmented = 0
    for source, target in ((sides[a], sides[b]), (sides[b], sides[a])):
        obligations = sorted((len(target[weight]), word, weight) for weight, words in source.items()
                             for word in words - target[weight])
        live = all_rows & ~augmented
        for _, word, weight in obligations:
            if live.bit_count() <= direct_limit:
                live = sum(1 << row for row in edges_in(live) if direct(row))
                break
            covered = 0
            for other in target[weight]:
                changed = live & ~covered
                if not changed:
                    break
                removed, added = word & ~other, other & ~word
                if added < removed:
                    removed, added = added, removed
                for wire in edges_in(removed):
                    changed &= mates(wire, added)
                    if not changed:
                        break
                covered |= changed
            live = covered
        augmented |= live
    return set(edges_in(augmented))


def reductions(prefix):
    image = prefix_image(prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    orders = {order for order, _ in third_symmetries(image)}
    with TemporaryDirectory(prefix='d18-near-perfect-switches-') as directory:
        switches, _ = checked_switches(compile_switch_counter(directory), prefix, image, active, (),
                                       after_replacements=False)
    strict = set().union(*(transport_mask(layer, orders) for layer in switches))
    replace = local_six_wire_layer_replacement(prefix, image, active)

    def screen(idle, masks):
        switched = with_pattern(masks, strict)
        augmented = idle_augmentation(masks, image, idle)
        stabilizer = {order for order in orders if permute_edge(idle, order) == idle}
        support = 0
        for mask in masks:
            support |= mask
        edges = [EDGES[i] for i in edges_in(support)]
        replacements = set()
        for first, second in combinations(edges, 2):
            if set(first).isdisjoint(second) and replace((first, second), idle):
                replacements.update(transport_mask((first, second), stabilizer))
        enlarged = with_pattern(masks, replacements)
        removed = switched | augmented | enlarged
        return removed, dict(strict_switch=len(switched), idle_augmentation=len(augmented),
                             six_wire_augmentation=len(enlarged))

    return screen


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--frontier-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--remaining-dir', type=Path)
    args = parser.parse_args()
    frontiers = sorted(args.frontier_dir.glob('idle-*.json.gz'))
    if not frontiers:
        parser.error('No exported idle-pair frontiers were found')
    start = read_records(frontiers[0])['start']
    prefix = next(layers_key(row['layers']) for row in map(json.loads, COVER.read_bytes().splitlines())
                  if row['case_id'] == start)
    screen = reductions(prefix)
    if args.remaining_dir:
        args.remaining_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for path in frontiers:
        frontier = read_records(path)
        census, masks = frontier['census'], frontier['masks']
        idle = tuple(census['idle'])
        before = census.get('remaining_orbits', census['legal_orbits'] - census['excluded_orbits'])
        if frontier['start'] != start or len(masks) != before:
            raise ValueError(f'Inconsistent idle-pair frontier in {path}')
        if masks:
            removed, counts = screen(idle, masks)
        else:
            removed = set()
            counts = dict(strict_switch=0, idle_augmentation=0, six_wire_augmentation=0)
        row = dict(census, **counts, structural_excluded=len(removed), remaining_orbits=before - len(removed))
        rows.append(row)
        print(json.dumps(row), flush=True)
        if args.remaining_dir:
            write_records(args.remaining_dir / path.name, dict(start=start, census=row,
                          masks=[mask for i, mask in enumerate(masks) if i not in removed]))
    if args.output:
        write_records(args.output, dict(start=start, idle_orbits=rows))


if __name__ == '__main__':
    main()
