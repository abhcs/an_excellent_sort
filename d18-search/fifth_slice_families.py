"""Reuse exact five-layer signed exclusions through families of fifth matchings."""

from argparse import ArgumentParser
from collections import defaultdict
from functools import cache
import gzip
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from d17_cut_four import (
    D17CutBank, EDGE_WIRES, checked_fifth_pattern, edges_incident_to, fibers, fourth_family_screen,
    preimage_placements,
)
from diamond_block_replay import compile_token, run_prefix
from diamond_slice_replay import check_layers
from fifth_matching_screen import baseline
from r0381_obligation_cover import layers_key, map_image
from r0381_sparse_thirds import COVER, HERE, WIDTH, fastcore
from signed_fourth_cover import BITS, decode_fourth_matchings, edges_in


DEFAULT_PROOF = HERE / 'results' / 'r0169-4667-first-fifth-slice.json'
REMAINING = 5
EDGES = tuple(BITS)


def checked_layers(width, raw, depth):
    if len(raw) != depth:
        raise ValueError(f'Expected {depth} layers on {width} wires')
    layers = layers_key(raw)
    for layer in layers:
        check_layers((layer,), set(range(width)))
        if any(a >= b for a, b in layer):
            raise ValueError('Expected min-first comparisons')
    return layers


def checked_reference(token, record):
    width = record['width']
    if type(width) is not int or not 1 <= width <= 16:
        raise ValueError('The token replay needs a reference of at most sixteen wires')
    prefix = checked_layers(width, record['reference'], 5)
    image = fastcore.outputs(width, prefix)
    if len(image) != record['image_size']:
        raise ValueError('The reference image count changed')
    result = run_prefix(token, prefix, channels=width, depth=len(prefix) + REMAINING,
                        block_mode=5, idle=True, projected=True)
    if result[REMAINING + 1] != 'none':
        raise ValueError('The reference still admits a five-layer completion')
    return image


def preimage_rules(image, fifth, mapped, real, fixed):
    """Recover one signed cut-four support from each eligible source fiber."""
    for before_real, before_fixed in preimage_placements(fifth, real, fixed):
        source = fibers(image, before_real).get(before_fixed, ())
        if len(source) < len(mapped):
            continue
        before = {next(iter(fastcore.apply_layer(WIDTH, (word,), fifth))): word for word in sorted(source)}
        if not mapped <= before.keys():
            continue
        support = frozenset(before[word] for word in mapped)
        projection = checked_fifth_pattern(support, fifth, mapped)
        if projection is None:
            raise ValueError('The fifth projection failed its direct image check')
        yield support, projection


def signed_rules(parent, rules):
    """Transport checked rules along signed relabellings of the cut-three image."""
    orders, complete = fastcore.automorphisms(parent, WIDTH, maxg=512, budget=200_000)
    if not complete:
        orders = [(tuple(range(WIDTH)), False)]
    result = set()
    for order, dual in orders:
        if tuple(sorted(order)) != tuple(range(WIDTH)) or type(dual) is not bool:
            raise ValueError('Invalid signed permutation')
        bits = tuple(BITS[tuple(sorted((order[a], order[b])))] for a, b in EDGES)
        for source, (scope, pattern) in rules:
            # Reorienting a comparison under a signed permutation only
            # permutes its outputs. The unordered edge projection is unchanged.
            result.add((frozenset(map_image(source, order, dual)),
                        sum(bits[i] for i in edges_in(scope)), sum(bits[i] for i in edges_in(pattern))))
    return result


def checked_family(token, record):
    root = next((row['layers'] for row in map(json.loads, COVER.read_bytes().splitlines())
                 if row['case_id'] == record['case']), None)
    if root is None:
        raise ValueError('Unknown two-layer start')
    layers = checked_layers(WIDTH, [*root, *record['layers']], 5)
    narrow = checked_reference(token, record)
    order, fixed = tuple(record['output_wires']), record['fixed_ones']
    if (len(order) != record['width'] or len(set(order)) != len(order)
            or not all(type(v) is int and 0 <= v < WIDTH for v in order)
            or type(fixed) is not int or not 0 <= fixed < 1 << WIDTH):
        raise ValueError('Invalid signed placement')
    real = sum(1 << v for v in order)
    if real & fixed:
        raise ValueError('A real wire is fixed to one')
    mapped = {word | fixed for word in map_image(narrow, order, False)}
    parent = fastcore.outputs(WIDTH, layers[:3])
    image = fastcore.apply_layer(WIDTH, parent, layers[3])
    rules = tuple(preimage_rules(image, layers[4], mapped, real, fixed))
    if not rules:
        raise ValueError('The seed fifth does not contain the checked signed slice')
    return layers, parent, signed_rules(parent, rules)


def placed_rules(image, supports):
    """Return the effective matching patterns excluded for this cut-four image."""
    rules = defaultdict(set)
    for source, scope, pattern in supports:
        if source <= image:
            rules[scope].add(pattern)
    return tuple(rules.items())


def screen_fifths(image, fifths, supports):
    rules = placed_rules(image, supports)
    if not rules:
        return fifths
    excludes = fourth_family_screen(rules)
    return [fifth for fifth in fifths if not excludes(fifth)]


def counted_extensions(active, scope, pattern):
    if pattern & ~active:
        return 0
    occupied = sum(EDGE_WIRES[EDGES[i]] for i in edges_in(pattern))
    return baseline(active & ~scope & ~edges_incident_to(occupied))


def journal_coverage(path, parent, supports):
    from signed_branch_replay import shifted_edges

    with path.open('rb') as stream:
        records = (json.loads(line) for line in stream if line.endswith(b'\n'))
        fourths = set(decode_fourth_matchings(row for _, _, batch in records for row in batch))
    covered = exclusions = 0
    for fourth in sorted(fourths):
        image = fastcore.apply_layer(WIDTH, parent, fourth)
        if rules := placed_rules(image, supports):
            active = sum(BITS[edge] for edge in shifted_edges(image, fourth))
            # Take one largest family to avoid counting overlapping fifths twice.
            count = max(counted_extensions(active, scope, pattern)
                        for scope, patterns in rules for pattern in patterns)
            covered += bool(count)
            exclusions += count
    print(f'{covered:,} of {len(fourths):,} journal fourths have a nonempty excluded family. '
          f'They cover at least {exclusions:,} fifth matchings before the projected join.')


class D17BankWithFiveLayerSlices(D17CutBank):
    def __init__(self, directory, supports):
        super().__init__(directory)
        self.supports = supports

    def screen_fifths(self, counter, image, fifths):
        remaining = screen_fifths(image, fifths, self.supports)
        print(f'Signed slice families exclude {len(fifths) - len(remaining):,} of '
              f'{len(fifths):,} projected fifths.', flush=True)
        return super().screen_fifths(counter, image, remaining)


def replay_seed_fourth(directory, token, layers, supports):
    from nine_wire_catalogue_inclusions import NineWireCatalogueInclusions
    from signed_branch_replay import (
        CERTIFICATE, SINGLETON_MATCHING, SINGLETON_PREFIX, compile_fiber_counter, cut_three, edge_bits,
        merge_catalogue, replay_catalogues, replay_fixed_fourths,
    )

    proof = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    templates, atlas = replay_catalogues(token, proof['templates'], 2, 1)
    mergers = {k: merge_catalogue(token, k, 1)[:2] for k in (3, 4)}
    counter = compile_fiber_counter(directory, name='nine_real_fibers')
    choice = directory / 'matching_atlas_screen'
    subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'matching_atlas_screen.cpp'), '-o', str(choice)],
                   check=True)
    bank = D17BankWithFiveLayerSlices(directory, supports)
    inclusions = NineWireCatalogueInclusions(bank.search, counter, templates, atlas)
    prefix, third, fourth = layers[:2], layers[2], layers[3]
    image, _, _, states = cut_three(prefix, third, counter, rich_slices=True)

    @cache
    def sixth_catalogues():
        singleton = sum(edge_bits(9)[edge] for edge in SINGLETON_MATCHING)
        records = [*proof['sixth_templates'], (SINGLETON_PREFIX, [singleton])]
        return replay_catalogues(token, records, 3, 1)

    replay_fixed_fourths(prefix, third, counter, choice, templates, atlas, mergers, sixth_catalogues,
                         bank, True, image, states, [fourth], report=True, nine_inclusions=inclusions)
    print('All normalized suffixes of the seed fourth are excluded.')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('proof', nargs='?', type=Path, default=DEFAULT_PROOF)
    parser.add_argument('--fourth-journal', type=Path)
    parser.add_argument('--narrow-replay-cache', type=Path)
    parser.add_argument('--replay-seed-fourth', action='store_true')
    args = parser.parse_args()
    record = json.loads(args.proof.read_bytes())
    with TemporaryDirectory() as directory:
        directory = Path(directory)
        token = compile_token(directory, replay_cache=args.narrow_replay_cache)
        layers, parent, supports = checked_family(token, record)
        image = fastcore.apply_layer(WIDTH, parent, layers[3])
        if screen_fifths(image, [layers[4]], supports):
            raise ValueError('The fifth matching failed the signed support screen')
        print(f'Checked a {record["image_size"]}-state {record["width"]}-wire exclusion and '
              f'{len(supports):,} signed support placements.', flush=True)
        if args.fourth_journal is not None:
            journal_coverage(args.fourth_journal, parent, supports)
        if args.replay_seed_fourth:
            replay_seed_fourth(directory, token, layers, supports)


if __name__ == '__main__':
    main()
