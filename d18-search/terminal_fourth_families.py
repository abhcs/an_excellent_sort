"""Replay fourth families from the joint fifth- and last-matching test."""

from argparse import ArgumentParser
from collections import defaultdict
from functools import cache
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple

from d17_fifth_intersection import edge_bits, nonredundant_mask
from d17_fourth_compatibility import edge_geometry, edges_in, extensions, join, lift
from diamond_block_replay import compile_token, run_prefix
from diamond_classes import mapped_image
from half_blind_fifth import CERTIFICATE, verify_source_archive
from preparation_image_cover import image_signature
from sixth_matching_compatibility import AMBIENT, NARROW, fastcore, signed_inputs
from terminal_matching_compatibility import maximal_final_masks, project_final
from two_layer_cover import half_blind_family, type_step


CONTROLS = ((128, 1), (133, 8), (196, 10), (231, 1), (252, 7),
            (254, 1), (332, 1), (336, 1), (406, 2))
BITS = edge_bits(AMBIENT)
NARROW_EDGES = tuple(edge_bits(NARROW))
GEOMETRY = edge_geometry(AMBIENT)
ALL_EDGES = (1 << len(BITS)) - 1


class View(NamedTuple):
    reference: int
    shift: int
    dual: bool
    destinations: tuple


def image_locator(images):
    bins = defaultdict(list)
    for index, image in enumerate(images):
        bins[image_signature(NARROW, image)].append(index)

    @cache
    def locate(image):
        for reference in bins[image_signature(NARROW, image)]:
            result = fastcore.equivalent(images[reference], image, NARROW, budget=250_000)
            if result is not None:
                if mapped_image(images[reference], *result) != image:
                    raise ValueError('The signed cut-four equivalence failed')
                return reference, *result
        return None

    return locate


def signed_views(prefix, locate):
    """Find exact cut-four images and their preimage scopes at cut three."""
    views = {}
    for real, initial in half_blind_family(AMBIENT, prefix[:2]).items():
        at_two = type_step(initial, prefix[1])
        high = sum(1 << i for i, value in enumerate(at_two) if value > 0)
        cut_three = fastcore.apply_layer(AMBIENT, signed_inputs(real, high), prefix[2])
        cut_four = fastcore.apply_layer(AMBIENT, cut_three, prefix[3])
        fixed = min(cut_four)
        if high.bit_count() != fixed.bit_count():
            raise ValueError('A signed placement changed the number of high sentinels')
        wires = tuple(edges_in(fixed ^ max(cut_four)))
        if len(wires) != NARROW:
            raise ValueError('The signed placement has the wrong real width')
        narrow = frozenset(sum(1 << i for i, v in enumerate(wires) if word >> v & 1) for word in cut_four)
        match = locate(narrow)
        if match is None:
            continue
        reference, order, dual = match
        view = View(reference, AMBIENT - NARROW - high.bit_count(), dual, tuple(wires[i] for i in order))
        free = min(cut_three) ^ max(cut_three)
        swapping = nonredundant_mask(AMBIENT, cut_three)
        scope = sum(1 << i for i in edges_in(swapping) if GEOMETRY[i][1] & free)
        if view not in views or scope.bit_count() < views[view].bit_count():
            views[view] = scope
    return views


def joined_fifths(views, atlas):
    return join([lift(*atlas[view.reference], view.destinations, ambient=AMBIENT)
                 for view in views], ALL_EDGES)[1]


def closes(views, fifths, atlas, endings, completes):
    """Check every remaining projection of the fifth and last layer."""
    lifts = [tuple(BITS[tuple(sorted((view.destinations[a], view.destinations[b])))]
                   for a, b in NARROW_EDGES) for view in views]
    patterns = {tuple(project_final(last, view.shift, NARROW, dual=view.dual) for view in views)
                for last in endings}
    for fifth, _ in sorted(fifths):
        first = [tuple(NARROW_EDGES[i] for i in edges_in(atlas[view.reference][0]) if fifth & lifted[i])
                 for view, lifted in zip(views, lifts, strict=True)]
        for pattern in sorted(patterns):
            if all(completes(view.reference, projected, last)
                   for view, projected, last in zip(views, first, pattern, strict=True)):
                return False
    return True


def review(binary, prefixes, templates, atlas, locate):
    queries = defaultdict(dict)

    @cache
    def completes(reference, first, last):
        known = queries[reference, first]
        # An allowed last matching can be padded on its idle wires.
        for ending, allowed in known.items():
            if allowed and not ending & ~last:
                return True
            if not allowed and not last & ~ending:
                return False
        prefix = (*templates[reference], first)
        result = run_prefix(binary, prefix, idle=True, block_mode=5, channels=NARROW,
                            depth=len(prefix) + 5, projected=True, final_mask=last)
        if result[6] not in ('FOUND', 'none'):
            raise ValueError('Incomplete fixed-end replay')
        known[last] = result[6] == 'FOUND'
        return known[last]

    endings = maximal_final_masks(AMBIENT)
    all_families = {}
    for case, expected in CONTROLS:
        prefix = prefixes[case]
        views = signed_views(prefix, locate)
        selected = tuple(sorted(views))
        fifths = joined_fifths(selected, atlas)
        if len(fifths) != expected or not closes(selected, fifths, atlas, endings, completes):
            raise ValueError(f'The terminal compatibility check changed at case {case}')
        for view in sorted(selected, key=lambda view: (-views[view].bit_count(), view)):
            reduced = tuple(row for row in selected if row != view)
            choices = joined_fifths(reduced, atlas)
            if closes(reduced, choices, atlas, endings, completes):
                selected, fifths = reduced, choices
        if not fifths:
            raise ValueError('The unconditional join closed after dropping a restriction')
        scope = 0
        for view in selected:
            scope |= views[view]
        required = sum(BITS[edge] for edge in prefix[3]) & scope
        occupied = sum(GEOMETRY[i][1] for i in edges_in(required))
        active = nonredundant_mask(AMBIENT, fastcore.outputs(AMBIENT, prefix[:3]))
        family = set(extensions(scope, {(required, occupied)}, active, ambient=AMBIENT))
        all_families[case] = (scope, required, family)
        print(f'Case {case}. {expected:,} first-only choices. '
              f'{len(selected)} views exclude a family of {len(family):,} fourth matchings.', flush=True)
    print(f'{sum(map(len, queries.values())):,} distinct narrow replay requests answer '
          f'{completes.cache_info().currsize:,} distinct fixed-end queries.')
    return all_families


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--narrow-replay-cache', type=Path)
    args = parser.parse_args()
    archive = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    original = verify_source_archive(archive)
    prefixes = tuple(tuple(tuple(map(tuple, layer)) for layer in prefix) for prefix in original)
    earlier = {case for case, _ in archive['parents']}
    if any(case in earlier for case, _ in CONTROLS):
        raise ValueError('A sampled four-layer closure is already in the earlier archive')
    templates = tuple(tuple(tuple(map(tuple, layer)) for layer in prefix)
                      for prefix, _ in archive['templates'])
    images = tuple(fastcore.outputs(NARROW, prefix) for prefix in templates)
    atlas = tuple((nonredundant_mask(NARROW, image), rows)
                  for image, (_, rows) in zip(images, archive['templates'], strict=True))
    with TemporaryDirectory(prefix='d18-fourth-terminal-') as directory:
        binary = compile_token(Path(directory), replay_cache=args.narrow_replay_cache, fixed_ending=True)
        families = review(binary, prefixes, templates, atlas, image_locator(images))
    print(f'{len(families):,} sampled four-layer prefixes closed beyond the earlier half-blind archive. '
          f'The families cover {sum(len(family) for _, _, family in families.values()):,} fourth matchings.')


if __name__ == '__main__':
    main()
