#!/usr/bin/env python3
"""Replay small D(18) matching conflicts using the D(17) compatibility check."""

from collections import Counter
from functools import cache
import gzip
from hashlib import sha256
from itertools import permutations
import json

from r0381_sparse_thirds import CERTIFICATE, HERE, WIDTH, checked_prefix, edge_bits, fastcore
from d17_fifth_intersection import nonredundant_mask
from d17_fourth_compatibility import join, lift


NARROW = 9
ARCHIVE = HERE / 'results' / 'r0381-small-view-compatibility.json'


def canonical_views(views):
    """Ignore physical wire names and the order in which views were found."""
    representatives = []
    for order in permutations(views):
        labels = {}
        representatives.append(tuple(
            (ref, tuple(labels.setdefault(wire, len(labels)) for wire in destination))
            for ref, destination in order
        ))
    return min(representatives)


def replay(archive, atlas):
    all_edges = sum(edge_bits(WIDTH).values())
    seen = set()
    counts = Counter()

    @cache
    def mapped(ref, wires):
        return lift(*atlas[ref], wires, ambient=WIDTH)

    for record in archive['conflicts']:
        if len(record) not in (2, 3):
            raise ValueError('A small-view proof must use two or three views')
        group = []
        for ref, wires in record:
            if (type(ref) is not int or not 0 <= ref < len(atlas) or len(wires) != NARROW
                    or any(type(wire) is not int or not 0 <= wire < WIDTH for wire in wires)
                    or len(set(wires)) != NARROW):
                raise ValueError('Invalid catalogue or wire order in a small-view proof')
            group.append((ref, tuple(wires)))
        shape = tuple(group)
        if shape != canonical_views(shape) or shape in seen:
            raise ValueError('Noncanonical or repeated small-view proof')
        if join([mapped(*view) for view in shape], all_edges)[1]:
            raise ValueError(f'A common matching survives the stored views {shape}')
        seen.add(shape)
        counts[len(shape)] += 1
    return counts


def main():
    """Use the pinned row lists that the signed branch replay verifies."""
    archive = json.loads(ARCHIVE.read_bytes())
    source = CERTIFICATE.read_bytes()
    if archive['catalogue_sha256'] != sha256(source).hexdigest():
        raise ValueError('The recorded narrow catalogues changed')
    records = json.loads(gzip.decompress(source))['templates']
    atlas = [(nonredundant_mask(NARROW, fastcore.outputs(NARROW, checked_prefix(NARROW, prefix, depth=2))),
              rows) for prefix, rows in records]
    counts = replay(archive, atlas)
    print(f'Checked {counts[2]} two-view and {counts[3]} three-view exclusions.')


if __name__ == '__main__':
    main()
