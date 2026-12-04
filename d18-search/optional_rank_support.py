"""Reuse subset rank proofs across submatchings of a disjoint template."""

import argparse
import json
import random
from pathlib import Path

from extreme_wire_hole import layer_choices
from extreme_wire_prefix import ending_rank_obstruction, lifted_images
from netsat import apply_layers, sorted_mask


def proof_support(width, image, depth, *, minimum_block=4):
    """Keep a checked row subset refuted by the two-activity rank test."""
    fixed = frozenset(sorted_mask(width, k) for k in range(width + 1))
    if minimum_block < 1:
        raise ValueError('The minimum block size must be positive')
    if not fixed <= image:
        raise ValueError('The image must contain the sorted rows')
    if not ending_rank_obstruction(width, image, depth, False):
        return None
    removable = sorted(image - fixed)
    random.Random(1118).shuffle(removable)
    size = max(minimum_block, len(removable) // 2)
    while size >= minimum_block:
        kept = set(removable)
        for start in range(0, len(removable), size):
            chunk = removable[start:start + size]
            trial = kept.difference(chunk)
            if ending_rank_obstruction(width, fixed | trial, depth, False):
                kept = trial
        removable = [row for row in removable if row in kept]
        size //= 2
    return fixed | frozenset(removable)


def choice_bits(size):
    """Return the full label set and those labels choosing each optional gate."""
    count = 1 << size
    all_choices = (1 << count) - 1
    gates = []
    for i in range(size):
        step = 1 << i
        alternating = ((1 << step) - 1) << step
        gates.append(alternating * (all_choices // ((1 << (2 * step)) - 1)))
    return all_choices, gates


def fixed_step(rows, matching):
    result = {}
    for row, labels in rows.items():
        target = apply_layers((matching,), row)
        result[target] = result.get(target, 0) | labels
    return result


def optional_rows(image, comparators):
    """Return each reachable output row and the labels of its submatchings."""
    universe, use_gate = choice_bits(len(comparators))
    rows = dict.fromkeys(image, universe)
    for (a, b), chosen in zip(comparators, use_gate, strict=True):
        result = {}
        for row, labels in rows.items():
            if row >> a & 1 and not row >> b & 1:
                target = row ^ (1 << a) ^ (1 << b)
                if use := labels & chosen:
                    result[target] = result.get(target, 0) | use
                labels &= universe ^ chosen
            if labels:
                result[row] = result.get(row, 0) | labels
        rows = result
    return rows, universe


def covered_labels(rows, support, candidates):
    for row in support:
        candidates &= rows.get(row, 0)
        if not candidates:
            break
    return candidates


def insert_support(bank, support):
    if not any(old <= support for old in bank):
        bank[:] = [old for old in bank if not support < old]
        bank.append(support)


def template_supports(width, layers, cut, depth, bank):
    images, _ = lifted_images(width, layers[:cut], saturate_first=True)
    for image in images:
        if any(support <= image for support in bank):
            continue
        if (support := proof_support(width + 1, image, depth)) is not None:
            insert_support(bank, support)


def cover_optional(width, layers, index, cut, bank):
    """Cover contact schedules and choices in one optional ordinary layer."""
    prefix, _ = lifted_images(width, layers[:index], saturate_first=True)
    optional = layers[index]
    suffix = layers[index + 1:cut]
    totals = {'families': 0, 'closed_families': 0, 'labels': 0, 'closed_labels': 0}

    def finish(rows, universe, layer):
        if layer != len(suffix):
            for matching in layer_choices(width, suffix[layer]):
                finish(fixed_step(rows, matching), universe, layer + 1)
            return
        remaining = universe
        for support in bank:
            remaining ^= covered_labels(rows, support, remaining)
            if not remaining:
                break
        totals['families'] += 1
        totals['closed_families'] += not remaining
        totals['labels'] += universe.bit_count()
        totals['closed_labels'] += (universe ^ remaining).bit_count()

    for image in prefix:
        for contact in range(width + 1):
            choices = tuple(gate for gate in optional if contact not in gate)
            contact_layer = ((contact, width),) if contact < width else ()
            incoming = (apply_layers((contact_layer,), word) for word in image)
            labelled, universe = optional_rows(incoming, choices)
            finish(labelled, universe, 0)
    return totals


def load_bank(path, width, depth):
    payload = json.loads(path.read_text())
    if (payload['width'], payload['depth']) != (width, depth):
        raise ValueError('The bank must have the same width and remaining depth')
    fixed = frozenset(sorted_mask(width, k) for k in range(width + 1))
    bank = []
    for rows in payload['supports']:
        support = frozenset(rows)
        if not fixed <= support or any(not 0 <= row < 1 << width for row in support):
            raise ValueError('The support must contain all sorted rows and use the given width')
        if not ending_rank_obstruction(width, support, depth, False):
            raise ValueError('The stored support failed rank replay')
        insert_support(bank, support)
    return bank


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('networks', nargs='+', type=Path)
    parser.add_argument('--cut', required=True, type=int)
    parser.add_argument('--depth', required=True, type=int)
    parser.add_argument('--optional', required=True, type=int)
    parser.add_argument('--bank', type=Path, help='replay and reuse a bank of stored row supports')
    args = parser.parse_args()
    if not 2 <= args.optional <= args.cut < args.depth:
        parser.error('the optional layer must be after the first layer and within the cut')
    controls = []
    ordinary_width = None
    for network in args.networks:
        row = json.loads(network.read_text())
        width = row['n']
        if args.cut > len(row['layers']) or ordinary_width not in (None, width):
            parser.error('the cut must exist in all networks, of the same width')
        ordinary_width = width
        layers = tuple(tuple(map(tuple, layer)) for layer in row['layers'])
        controls.append((network.name, False, width, layers))
        dual = tuple(tuple((width - 1 - b, width - 1 - a) for a, b in layer) for layer in layers)
        controls.append((network.name, True, width, dual))
    depth = args.depth - args.cut
    if args.bank is None:
        bank = []
        for _, _, width, layers in controls:
            template_supports(width, layers, args.cut, depth, bank)
    else:
        bank = load_bank(args.bank, ordinary_width + 1, depth)
    for filename, dual, width, layers in controls:
        result = cover_optional(width, layers, args.optional - 1, args.cut, bank)
        print(json.dumps(dict(result, network=filename, dual=dual, supports=len(bank))), flush=True)


if __name__ == '__main__':
    main()
