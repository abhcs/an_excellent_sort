"""Apply checked one-comparison sparse witnesses to saved third matchings."""

from argparse import ArgumentParser
from collections import defaultdict
from functools import reduce
from hashlib import sha256
import json
from operator import or_
from pathlib import Path

from augmentation_cover import third_symmetries
from r0381_obligation_cover import COVER, WIDTH, layers_key, prefix_image
from signed_fourth_cover import BITS, edges_in
from sparse_third_projections import (
    EDGES, checked_families, columns_from_masks, merge_families, read_records, second_slots, write_records,
)


def covered_rows(masks, rows, profiles, live):
    """Mark matching rows covered by a witness, with witness indices as bit columns."""
    profiles = tuple(profiles)
    forbidden = columns_from_masks([mask for mask, _, _ in profiles])
    charged = columns_from_masks([mask for _, mask, _ in profiles])
    free = sum(1 << i for i, (_, mask, _) in enumerate(profiles) if not mask)
    width = max(WIDTH // 2, max(k for _, _, k in profiles)).bit_length()
    slots = [sum(1 << i for i, (_, _, k) in enumerate(profiles) if k >> bit & 1)
             for bit in range(width)]
    all_profiles = (1 << len(profiles)) - 1
    for row in rows:
        edges = tuple(edges_in(masks[row]))
        allowed = all_profiles
        for edge in edges:
            allowed &= ~forbidden[edge]
            if not allowed:
                break
        if not allowed:
            continue
        if not allowed & free:
            # Add one for each charged edge, with one counter per witness.
            used = [0] * width
            for edge in edges:
                carry = allowed & charged[edge]
                for bit in range(width):
                    if not carry:
                        break
                    used[bit], carry = used[bit] ^ carry, used[bit] & carry
            equal = allowed
            smaller = 0
            for count, cap in zip(reversed(used), reversed(slots), strict=True):
                smaller |= equal & cap & ~count
                equal &= ~(count ^ cap)
                if smaller or not equal:
                    break
            if not (smaller or equal):
                continue
        live[row] = 0


def anchor_survivors(masks, patterns, group, *, report=None):
    """Find surviving rows by testing only witnesses whose anchor occurs in the row."""
    live = bytearray(b'\x01') * len(masks)
    incidence = [[] for _ in EDGES]
    for row, mask in enumerate(masks):
        for edge in edges_in(mask):
            incidence[edge].append(row)
    relabelings = {tuple(BITS[tuple(sorted((p[a], p[b])))] for a, b in EDGES) for p, _ in group}
    by_anchor = defaultdict(set)
    for required, forbidden, charged, capacity in patterns:
        if required.bit_count() != 1:
            raise ValueError('A one-comparison witness requires exactly one anchor')
        by_anchor[required.bit_length() - 1].add((forbidden, charged, capacity))
    for anchor, profiles in sorted(by_anchor.items(), key=lambda item: (-len(item[1]), item[0])):
        destinations = defaultdict(list)
        for relabeling in relabelings:
            destinations[relabeling[anchor].bit_length() - 1].append(relabeling)
        for destination, orders in destinations.items():
            rows = [row for row in incidence[destination] if live[row]]
            if not rows:
                continue
            support = reduce(or_, (masks[row] for row in rows), 0)
            transported = set()
            for forbidden, charged, capacity in profiles:
                bans, charges = tuple(edges_in(forbidden)), tuple(edges_in(charged))
                for order in orders:
                    hard = sum(order[i] for i in bans) & support
                    charge = sum(order[i] for i in charges) & support
                    transported.add((hard, charge, capacity if charge else 0))
            covered_rows(masks, rows, transported, live)
        if report is not None:
            report(EDGES[anchor], sum(live))
    return live


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--families', type=Path, action='append', required=True)
    parser.add_argument('--frontier-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--remaining-dir', type=Path)
    args = parser.parse_args()
    bank = merge_families(args.families, keep_slot_profiles=True)
    start = bank['start']
    prefix = next(layers_key(row['layers']) for row in map(json.loads, COVER.read_bytes().splitlines())
                  if row['case_id'] == start)
    image = prefix_image(prefix)
    profiles = set(map(second_slots, checked_families(bank['rules'], image)))
    print(f'{len(profiles):,} checked witness profiles', flush=True)
    frontiers = sorted(args.frontier_dir.glob('idle-*.json.gz'))
    if not frontiers:
        parser.error('No exported idle-pair frontiers were found')
    counts = []
    masks = []
    for path in frontiers:
        frontier = read_records(path)
        census = frontier['census']
        before = census.get('remaining_orbits', census['legal_orbits'] - census['excluded_orbits'])
        if frontier['start'] != start or len(frontier['masks']) != before:
            raise ValueError(f'Inconsistent idle-pair frontier in {path}')
        counts.append((path.name, census, len(masks), before))
        masks.extend(frontier['masks'])
    live = anchor_survivors(masks, profiles, third_symmetries(image),
                            report=lambda edge, left: print(f'{edge} -> {left:,} remaining', flush=True))
    if args.remaining_dir:
        args.remaining_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for filename, census, offset, before in counts:
        remaining = [masks[i] for i in range(offset, offset + before) if live[i]]
        row = dict(census, anchored_excluded=before - len(remaining), remaining_orbits=len(remaining))
        rows.append(row)
        print(json.dumps(row), flush=True)
        if args.remaining_dir:
            write_records(args.remaining_dir / filename, dict(start=start, census=row, masks=remaining))
    if args.output:
        hashes = [sha256(path.read_bytes()).hexdigest() for path in args.families]
        write_records(args.output, dict(start=start, idle_orbits=rows, profile_sha256=hashes))


if __name__ == '__main__':
    main()
