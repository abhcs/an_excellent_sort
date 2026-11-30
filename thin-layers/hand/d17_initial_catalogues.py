"""Check the next-matching bounds for two sortable D(17) references."""

import argparse
from functools import cache
import gzip
from hashlib import sha256
import json
from pathlib import Path

from d17_fifth_intersection import edge_bits
from d17_fourth_compatibility import checked_slice
from d17_residual_replay import (
    ARCHIVE, CUTS, RESULTS, verify_cut_premise, verify_fifth_intersections,
    verify_replayed_templates, width11_references,
)
from diamond_block_replay import token_backend
from diamond_classes import group_images, mapped_image
from diamond_slice_replay import digest
from late_layer_rules import d17_frontier, selected_matchings


CATALOGUES = RESULTS / 'd17-initial-positive-catalogues.json'
NARROW = 11
REFERENCES = {106, 115}


def read_catalogues():
    proof = json.loads(CATALOGUES.read_text())
    source, cuts = (path.read_bytes() for path in (ARCHIVE, CUTS))
    if proof['sources'] != [sha256(data).hexdigest() for data in (source, cuts)]:
        raise ValueError('The source archives of the D(17) catalogue bounds changed')
    data = json.loads(gzip.decompress(source))
    prefixes = width11_references(data['width11']['refs'])
    rows = {}
    for ref, masks in proof['catalogues']:
        if (ref in rows or ref not in REFERENCES or ref not in prefixes or not masks
                or any(type(mask) is not int or not 0 <= mask < 1 << len(edge_bits(NARROW)) for mask in masks)
                or masks != sorted(set(masks))):
            raise ValueError(f'Invalid D(17) catalogue bound for reference {ref}')
        rows[ref] = frozenset(masks)
    if rows.keys() != REFERENCES:
        raise ValueError('The initial catalogue bounds do not cover both references')
    return prefixes, json.loads(gzip.decompress(cuts)), rows


def verify_catalogues(cache_dir):
    prefixes, archive, expected = read_catalogues()
    frontiers = []
    for ref, prefix in prefixes.items():
        _, mask = d17_frontier((NARROW, prefix, True))
        if mask:
            frontiers.append({'representative': ref, 'fourths': list(selected_matchings(NARROW, mask))})
    _, grouped, _ = group_images(frontiers, prefixes, NARROW)
    classes = [row for row, _ in grouped]
    images = [image for _, image in grouped]
    if digest(classes) != archive['class_digest']:
        raise ValueError('The width-11 fourth class order differs from the cut archive')

    requested = {}
    for i, row in enumerate(classes):
        members = [(ref, fourth) for ref, fourth, *_ in [row['representative'], *row['members']]
                   if ref in expected]
        if members:
            requested[i] = members
    direct = {row[0]: row for row in archive['binary']}
    intersections = {row[0]: row for row in archive.get('fifth_intersections', ())}
    links = {target: (source, dual, perm) for target, source, dual, perm in archive['inclusions']}

    @cache
    def terminal(i):
        if i in direct:
            return 'signed', i
        if i in intersections:
            return 'intersection', i
        if i not in links:
            return 'open', i
        source, dual, perm = links[i]
        if (not 0 <= source < len(classes) or type(dual) is not bool or sorted(perm) != list(range(NARROW))
                or not mapped_image(images[source], perm, dual) < set(images[i])):
            raise ValueError(f'Invalid strict D(17) inclusion for class {i}')
        return terminal(source)

    leaves = {terminal(i) for i in requested}
    signed = sorted(i for kind, i in leaves if kind == 'signed')
    fifths = sorted(i for kind, i in leaves if kind == 'intersection')
    templates = archive['templates']
    depths = archive['template_depths']
    template_ids = sorted({direct[i][1] for i in signed})
    replay = {i: counts for i, *counts in archive['replayed_templates']}
    records = []
    for index, ref in enumerate(template_ids):
        if depths[ref] == 9:
            records.append([index, *replay[ref]])
        else:
            verify_cut_premise(*templates[ref], depths[ref])
    with token_backend(replay_cache=cache_dir) as binary:
        verify_replayed_templates([templates[i] for i in template_ids], [depths[i] for i in template_ids],
                                  records, binary=binary)
        for i in signed:
            _, ref, real, fixed, dual, perm = direct[i]
            checked_slice(set(images[i]), templates, ref, real, fixed, dual, perm, templates[ref][0], ambient=NARROW)
        verify_fifth_intersections(prefixes, classes, images, [intersections[i] for i in fifths], binary=binary)

    # A class with no checked refutation still contributes all its requested rows.
    bits = edge_bits(NARROW)
    actual = {ref: set() for ref in expected}
    for i, members in requested.items():
        if terminal(i)[0] == 'open':
            for ref, fourth in members:
                actual[ref].add(sum(bits[tuple(edge)] for edge in fourth))
    if actual != expected:
        raise ValueError('The checked initial catalogue bounds differ from the archive')
    print('Verified D(17) catalogue bounds', {ref: len(rows) for ref, rows in actual.items()}, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--narrow-replay-cache', type=Path, metavar='DIR')
    verify_catalogues(parser.parse_args().narrow_replay_cache)
