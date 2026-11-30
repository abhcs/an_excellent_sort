#!/usr/bin/env python3
"""Check common fifth-matching obstructions on four-layer D(18) prefixes."""

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from fifth_matching_screen import screen_count
from nine_wire_two_layer import CERTIFICATE as TWO_LAYER_PROOF, COVER, WIRES, orbits
from sixth_matching_compatibility import AMBIENT, HAND, HERE, NARROW, signed_inputs
from component_clauses import fourth_clauses
from d17_fifth_intersection import checked_prefix, edge_bits, nonredundant_mask
from d17_fourth_compatibility import checked_slice, edges_in, lift
from diamond_block_replay import run_prefix
from diamond_classes import fastcore, mapped_image
from diamond_slice_replay import check_layers


CERTIFICATE = HERE / 'results' / 'half-blind-fifth.json.gz'


def automorphism_generators(image):
    automorphisms, _ = fastcore.automorphisms(image, NARROW)
    known = {WIRES}
    generators = []
    for perm, dual in automorphisms:
        if perm in known:
            continue
        if mapped_image(image, perm, dual) != image:
            raise ValueError('An automorphism fails to preserve its nine-wire image')
        generators.append(perm)
        todo = list(known)
        for previous in todo:
            for generator in generators:
                new = tuple(generator[i] for i in previous)
                if new not in known:
                    known.add(new)
                    todo.append(new)
    return generators


def first_matching_orbits(width, image):
    active = fastcore.nonredundant(width, image)
    return orbits(set(active), automorphism_generators(image))


def first_has_completion(binary, width, layers):
    prefix, first = layers[:-1], layers[-1]
    result = run_prefix(binary, layers, idle=True, channels=width, depth=8,
                        component_clauses=fourth_clauses(width, prefix, first), projected=True)
    if len(result) < 7 or result[6] not in ('FOUND', 'none'):
        raise ValueError('Incomplete first-matching replay')
    return result[6] == 'FOUND'


def orbit_catalogue(binary, width, prefix):
    image = fastcore.outputs(width, prefix)
    classes = first_matching_orbits(width, image)
    allowed = {first for first in sorted(set(classes.values()))
               if first_has_completion(binary, width, (*prefix, first))}
    bits = edge_bits(width)
    return sorted(sum(bits[edge] for edge in layer) for layer, ref in classes.items() if ref in allowed)


def shared_orbit_catalogues(binary, width, prefixes, jobs, *, excluded_prefixes=(), selection=None):
    """Replay one five-layer completion query per verified cut-three image class."""
    buckets = defaultdict(dict)
    # The archived D(17) images already have a negative completion result.
    for prefix in excluded_prefixes:
        image = fastcore.outputs(width, prefix)
        size, _, _, invariant = fastcore.child_keys(width, image, ((),))[0]
        buckets[size, invariant][image] = None

    queries = []
    projected = []
    count = archived = 0
    bits = edge_bits(width)
    wires = tuple(range(width))

    def candidate_keys(prefix):
        image = fastcore.outputs(width, prefix)
        classes = first_matching_orbits(width, image)
        representatives = sorted(set(classes.values()))
        keys = fastcore.child_keys(width, image, representatives)
        return image, classes, tuple(zip(representatives, keys, strict=True))

    requested = {} if selection is None else {i: candidate_keys(prefixes[i]) for i in selection}
    relevant = {(size, invariant) for _, _, candidates in requested.values()
                for _, (size, _, _, invariant) in candidates}
    for number, prefix in enumerate(prefixes):
        selected = selection is None or number in requested
        image, classes, candidates = requested[number] if number in requested else candidate_keys(prefix)
        references = {}
        for first, (size, _, _, invariant) in candidates:
            key = size, invariant
            if not selected and key not in relevant:
                continue
            child = fastcore.apply_layer(width, image, first)
            group = buckets[key]
            if child in group:
                index = group[child]
            else:
                # The fingerprint only selects candidates. Check the whole
                # image before transferring any five-layer completion result.
                for reference, index in group.items():
                    witness = fastcore.equivalent(reference, child, width, budget=10_000)
                    if witness is None:
                        continue
                    order, dual = witness
                    if tuple(sorted(order)) != wires or mapped_image(reference, order, dual) != child:
                        raise ValueError('A shared narrow completion query failed its image equivalence check')
                    break
                else:
                    index = len(queries)
                    group[child] = index
                    queries.append((*prefix, first))
            if selected:
                references[first] = index
                archived += index is None
        if selected:
            count += len(candidates)
            projected.append([(sum(bits[edge] for edge in layer), references[ref])
                              for layer, ref in classes.items() if references[ref] is not None])

    # An earlier parent can supply the representative of a selected child.
    # Replay just the representatives needed to assemble the selected rows.
    required = (range(len(queries)) if selection is None
                else sorted({index for rows in projected for _, index in rows}))
    print(f'{count:,} nine-wire completion queries reduce to {len(required):,} distinct replays. '
          f'{archived:,} queries reuse D(17) exclusions.', flush=True)
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        results = pool.map(partial(first_has_completion, binary, width), (queries[index] for index in required))
        allowed = dict(zip(required, results, strict=True))
    return [sorted(mask for mask, index in rows if allowed[index]) for rows in projected]


def verify_source_archive(proof):
    cover = COVER.read_bytes()
    earlier = TWO_LAYER_PROOF.read_bytes()
    if sha256(cover).hexdigest() != proof['cover_sha256'] or sha256(earlier).hexdigest() != proof['pairs_sha256']:
        raise ValueError('The two-layer cover or sampled fourth layers changed')
    roots = list(map(json.loads, cover.splitlines()))
    pairs = json.loads(gzip.decompress(earlier))['cover_pairs']
    return [row['layers'] + pair for row, pair in zip(roots, pairs, strict=True)]


def verify_parent(binary, prefix, witnesses, templates, catalogues):
    if len(prefix) != 4 or not witnesses:
        raise ValueError('Expected four wide layers and at least one signed witness')
    for layer in prefix:
        check_layers([layer], set(range(AMBIENT)))
        if any(a >= b for a, b in layer):
            raise ValueError('Expected min-first prefix comparators')
    image = fastcore.outputs(AMBIENT, prefix)
    views = []
    for ref, real, fixed, dual, perm, input_real, input_fixed in witnesses:
        restricted = signed_inputs(input_real, input_fixed)
        for depth, layer in enumerate(prefix, 1):
            restricted = fastcore.apply_layer(AMBIENT, restricted, layer)
            if depth <= 2 and len(restricted) != 1 << NARROW:
                raise ValueError('A signed restriction failed to blind the first two layers')
        checked_slice(restricted, templates, ref, real, fixed, dual, perm, NARROW, ambient=AMBIENT)
        free = list(edges_in(real))
        active, masks = catalogues[ref]
        views.append(lift(active, masks, [free[j] for j in perm], ambient=AMBIENT))
    if screen_count(binary, nonredundant_mask(AMBIENT, image), views):
        raise ValueError('A fifth matching survives the signed restrictions')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=5)
    args = parser.parse_args()
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    prefixes = verify_source_archive(proof)
    templates = [(NARROW, checked_prefix(NARROW, layers, depth=2)) for layers, _ in proof['templates']]
    records = proof['parents']
    cases = [case for case, _ in records]
    if cases != sorted(set(cases)) or any(not 0 <= case < len(prefixes) for case in cases):
        raise ValueError('Invalid or repeated four-layer prefix identifiers')

    with TemporaryDirectory(prefix='d18-half-blind-fifth-') as directory:
        token = Path(directory) / 'tokcore2'
        counter = Path(directory) / 'matching-scope-count'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(token)], check=True)
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'matching_scope_count.cpp'),
                        '-o', str(counter)], check=True)

        def regenerate(row):
            (width, prefix), (_, expected) = row
            allowed = orbit_catalogue(token, width, prefix)
            if allowed != expected or not allowed:
                raise ValueError(f'Changed or empty catalogue for {prefix}')
            return nonredundant_mask(width, fastcore.outputs(width, prefix)), allowed

        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            catalogues = list(pool.map(regenerate, zip(templates, proof['templates'])))

            def replay(record):
                case, witnesses = record
                verify_parent(counter, prefixes[case], witnesses, templates, catalogues)

            list(pool.map(replay, records))

    print(f'{len(records)} of {len(prefixes)} sampled four-layer starts closed '
          f'with {len(templates)} nonempty nine-wire catalogues')


if __name__ == '__main__':
    main()
