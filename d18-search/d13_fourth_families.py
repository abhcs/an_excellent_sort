#!/usr/bin/env python3
"""Replay fourth-matching exclusions from the D(13) lower bound."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from d17_cut_four import unordered_pairs
from d17_fourth_compatibility import extensions
from r0381_block_merger import compile_fiber_counter
from r0381_obligation_cover import layers_key, map_image
from r0381_sparse_thirds import COVER, HERE, WIDTH, edges_in, fastcore
from signed_branch_replay import cut_three
from signed_fourth_cover import BITS, fourth_scopes
from signed_row_cover import matching_mask
from two_layer_path_shift import fourth_path_conflicts


RECORD = HERE / 'results' / 'd13-fourth-families.json'
NARROW = 13


def checked_pattern(image, references, rule):
    """Check a signed preimage and return the fourth projection it excludes."""
    fourth = layers_key((rule['fourth'],))[0]
    seed = matching_mask(fourth)
    real, fixed = rule['source_real'], rule['source_high']
    packed = int(rule['source_words'], 16)
    if (not 0 < real < 1 << WIDTH or real.bit_count() != NARROW
            or not 0 <= fixed < 1 << WIDTH or fixed & real
            or packed <= 0 or packed.bit_length() > 1 << NARROW):
        raise ValueError('Invalid signed preimage for the D(13) reference')
    source = {fixed | word for word in map_image(edges_in(packed), tuple(edges_in(real)), False)}
    if not source <= image:
        raise ValueError('The D(13) preimage is absent from the cut-three image')

    ref, output_high, dual, order = rule['target']
    if (ref not in references or type(dual) is not bool
            or not 0 <= output_high < 1 << WIDTH or len(set(order)) != NARROW
            or len(order) != NARROW
            or any(not 0 <= wire < WIDTH or output_high >> wire & 1 for wire in order)):
        raise ValueError('Invalid signed placement of the D(13) reference')
    flip = (1 << NARROW) - 1 if dual else 0
    narrow = references[ref]
    support = {output_high | word for word in map_image((word ^ flip for word in narrow), tuple(order), False)}
    if fastcore.apply_layer(WIDTH, source, fourth) != support:
        raise ValueError('The seed fourth does not map its signed preimage onto the D(13) image')

    # Comparisons outside this scope only route values on the signed preimage.
    # Every fourth with the same effective comparisons therefore has the same
    # image there up to wire permutation, even if its fixed wires move.
    scope = sum(BITS[edge] for edge in unordered_pairs(WIDTH, source))
    return scope, seed & scope


def family_counts(patterns, legal, bounds, conflicts):
    allowed = sum(BITS[edge] for edge in legal)
    candidates = set()
    for scope, required in patterns:
        if required & ~allowed:
            continue
        occupied = sum(1 << wire for edge, bit in BITS.items() if required & bit for wire in edge)
        candidates.update(extensions(scope, {(required, occupied)}, allowed, ambient=WIDTH))
    passing = sum(
        all((mask & scope).bit_count() >= minimum for scope, minimum in bounds)
        and all(mask & conflict != conflict for conflict in conflicts)
        for mask in candidates
    )
    return len(candidates), passing


def read_cover(path):
    return {row['case_id']: layers_key(row['layers'])
            for row in map(json.loads, Path(path).read_text().splitlines())}


def main():
    starts = read_cover(COVER)
    references = {case: fastcore.outputs(NARROW, prefix)
                  for case, prefix in read_cover(HERE / 'prefixes' / 'complete13.jsonl').items()}
    records = json.loads(RECORD.read_bytes())
    covered = set()
    total = count_passing = 0
    with TemporaryDirectory(prefix='d18-d13-fourth-families-') as temporary:
        counter = compile_fiber_counter(Path(temporary))
        for record in records:
            case = record['case']
            third = layers_key((record['third'],))[0]
            matching_mask(third)
            if (case, third) in covered:
                raise ValueError('Duplicate third in the D(13) fourth families')
            covered.add((case, third))
            prefix = starts[case]
            image, ordinary, slices, _ = cut_three(prefix, third, counter, rich_slices=True)
            patterns = {checked_pattern(image, references, rule) for rule in record['rules']}
            if not patterns or len(patterns) != len(record['rules']):
                raise ValueError('Empty or duplicate D(13) fourth projection')
            legal, bounds = fourth_scopes(prefix, third, image, ordinary, slices)
            conflicts = [sum(BITS[edge] for edge in conflict)
                         for conflict in fourth_path_conflicts(prefix, third, legal)]
            count, passing = family_counts(patterns, legal, bounds, conflicts)
            if [count, passing] != record['counts']:
                raise ValueError('The fourth-family counts differ from the archive')
            total += count
            count_passing += passing
            print(f'{case} {third}. {len(patterns)} patterns exclude {count:,} fourths, '
                  f'including {passing:,} after count and layer-shift tests.', flush=True)
    print(f'Total {total:,} fourths, including {count_passing:,} after the earlier tests.')


if __name__ == '__main__':
    main()
