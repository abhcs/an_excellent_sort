#!/usr/bin/env python3
"""Replay small D(18) matching conflicts using the D(17) compatibility check."""

from collections import Counter
from functools import cache
import gzip
from hashlib import sha256
from itertools import permutations
import json

from r0381_sparse_thirds import (
    CERTIFICATE, HERE, WIDTH, checked_prefix, edge_bits, fastcore, image_lookup, narrow_layers,
    signed_views, trace_cut,
)
from d17_fifth_intersection import nonredundant_mask
from d17_fourth_compatibility import extensions, join, lift
from diamond_slice_replay import check_layers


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


def min_first_layers(layers, depth):
    if len(layers) != depth:
        raise ValueError(f'Expected {depth} layers in a fourth-family prefix')
    check_layers(layers, set(range(WIDTH)))
    if any(type(a) is not int or type(b) is not int or a >= b for layer in layers for a, b in layer):
        raise ValueError('A fourth family requires min-first comparisons')
    return tuple(tuple(map(tuple, layer)) for layer in layers)


def replay_fourth_families(archive, templates, atlas):
    prefix = min_first_layers(archive['prefix'], 3)
    image = fastcore.outputs(WIDTH, prefix)
    bits = edge_bits(WIDTH)
    all_edges = sum(bits.values())
    locate = image_lookup(templates, allow_missing=True)
    checked = 0

    @cache
    def incompatible(views):
        return not join([lift(*atlas[ref], wires, ambient=WIDTH) for ref, wires in views], all_edges)[1]

    for record in archive['proofs']:
        states = []
        if len(record['inputs']) not in (2, 3):
            raise ValueError('A fourth family needs two or three cut-three slices')
        for signs, pairs in record['inputs']:
            if (len(signs) != WIDTH or signs.count(0) != NARROW
                    or any(type(sign) is not int or sign not in (-1, 0, 1) for sign in signs)):
                raise ValueError('Invalid signs in the fourth family')
            first, = min_first_layers([pairs], 1)
            if any(signs[wire] for edge in first for wire in edge):
                raise ValueError('A sorted pair in the fourth family uses a fixed wire')
            state = trace_cut(tuple(signs), set(first))
            ones = sum(1 << wire for wire, sign in enumerate(signs) if sign > 0)
            real = state[2]
            words = fastcore.outputs(NARROW, [narrow_layers(len(first), 0)[0]])
            embedded = {ones | sum(1 << wire for i, wire in enumerate(real) if word >> i & 1)
                        for word in words}
            if not embedded <= image:
                raise ValueError('A fourth-family slice is absent at cut three')
            states.append(state)

        need, = min_first_layers([record['needed']], 1)
        seed, = min_first_layers([record['seed']], 1)
        need_mask = sum(bits[edge] for edge in need)
        banned = {tuple(edge) for edge in record['banned']}
        if not banned <= bits.keys() or not set(need) <= set(seed) or banned.intersection(seed):
            raise ValueError('The fourth-family seed does not satisfy its conditions')
        ban_mask = sum(bits[edge] for edge in banned)
        scope = sum(bits[edge] for edge in set().union(*(state[3] for state in states)))
        if (need_mask | ban_mask) & ~scope:
            raise ValueError('A fourth-family condition is outside the views')
        occupied = sum(1 << wire for edge in need for wire in edge)
        # Comparisons outside the scope cannot change either projected view.
        possible = extensions(0, {(need_mask, occupied)}, scope & ~ban_mask, ambient=WIDTH)
        for mask in possible:
            fourth = tuple(edge for edge, bit in bits.items() if mask & bit)
            views = tuple(signed_views(fourth, states, locate))
            if len(views) != len(states) or not incompatible(canonical_views(views)):
                raise ValueError(f'A local fourth matching escapes its family {fourth}')
            checked += 1
    return len(archive['proofs']), checked


def main():
    """Use the pinned row lists that the signed branch replay verifies."""
    archive = json.loads(ARCHIVE.read_bytes())
    source = CERTIFICATE.read_bytes()
    if archive['catalogue_sha256'] != sha256(source).hexdigest():
        raise ValueError('The recorded narrow catalogues changed')
    records = json.loads(gzip.decompress(source))['templates']
    templates = [checked_prefix(NARROW, prefix, depth=2) for prefix, _ in records]
    atlas = [(nonredundant_mask(NARROW, fastcore.outputs(NARROW, prefix)), rows)
             for prefix, (_, rows) in zip(templates, records, strict=True)]
    counts = replay(archive, atlas)
    print(f'Checked {counts[2]} two-view and {counts[3]} three-view exclusions.')
    if 'fourth_families' in archive:
        families, checked = replay_fourth_families(archive['fourth_families'], templates, atlas)
        print(f'Checked {families} fourth families over {checked} local fourth matchings.')


if __name__ == '__main__':
    main()
