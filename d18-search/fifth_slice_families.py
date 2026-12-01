"""Reuse exact five-layer signed exclusions through families of fifth matchings."""

from argparse import ArgumentParser
from collections import defaultdict
from functools import cache, cached_property, lru_cache
import gzip
from hashlib import sha256
import json
import os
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
from r0381_sparse_thirds import COVER, HERE, WIDTH, cut_three_symmetry_orders, fastcore
from signed_fourth_cover import BITS, decode_fourth_matchings, edges_in


DEFAULT_PROOFS = tuple(HERE / 'results' / f'r0169-4667-{ordinal}-fifth-slice.json'
                       for ordinal in ('first', 'second'))
# The last v1 checker used these same exclusions with fresh screens for every fourth.
LEGACY_REPLAY_SHA256 = 'f918a955b3486787fd246855904973a10edde7b41bffd7117654c369ac0ba4e7'
REMAINING = 5
EDGES = tuple(BITS)
EDGE_INDICES = {edge: i for i, edge in enumerate(EDGES)}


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


def fifth_orbit_representatives(image, fifths, *, screened_edges=None):
    """Keep one matching per orbit. A complete screen also rules out missing orbit members."""
    orders = cut_three_symmetry_orders(image)
    if not orders:
        return fifths, 0
    lifts = tuple(tuple(BITS[tuple(sorted((order[a], order[b])))] for a, b in EDGES)
                  for order in orders)
    if screened_edges is not None:
        active = tuple(EDGE_INDICES[edge] for edge in screened_edges)
        available = sum(BITS[EDGES[edge]] for edge in active)
        lifts = tuple(lift for lift in lifts if sum(lift[edge] for edge in active) == available)
        if not lifts:
            return fifths, 0
    pending = {sum(BITS[edge] for edge in fifth): fifth for fifth in fifths}
    if screened_edges is not None and any(mask & ~available for mask in pending):
        raise ValueError('A projected fifth uses an edge outside the screened graph')
    survivors = set(pending) if screened_edges is not None else None
    representatives = []
    excluded = 0
    while pending:
        mask, fifth = pending.popitem()
        selected = tuple(EDGE_INDICES[edge] for edge in fifth)
        orbit = {sum(lift[edge] for edge in selected) for lift in lifts}
        if survivors is not None and not orbit <= survivors:
            excluded += 1 + sum(pending.pop(other, None) is not None for other in orbit if other != mask)
            continue
        representatives.append(fifth)
        for other in orbit:
            pending.pop(other, None)
    return representatives, excluded


def counted_extensions(active, scope, pattern):
    if pattern & ~active:
        return 0
    occupied = sum(EDGE_WIRES[EDGES[i]] for i in edges_in(pattern))
    return baseline(active & ~scope & ~edges_incident_to(occupied))


def read_journal_fourths(path):
    with path.open('rb') as stream:
        records = (json.loads(line) for line in stream if line.endswith(b'\n'))
        return set(decode_fourth_matchings(row for _, _, batch in records for row in batch))


def journal_coverage(fourths, parent, supports):
    from signed_branch_replay import shifted_edges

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
    def __init__(self, directory, supports, fourth):
        super().__init__(directory)
        self.supports = supports
        self.fourth = fourth

    def screen_fifths(self, counter, image, fifths):
        from signed_branch_replay import shifted_edges

        remaining = screen_fifths(image, fifths, self.supports)
        print(f'Signed slice families exclude {len(fifths) - len(remaining):,} of '
              f'{len(fifths):,} projected fifths.', flush=True)
        representatives, excluded = fifth_orbit_representatives(
            image, remaining, screened_edges=shifted_edges(image, self.fourth),
        )
        print(f'Cut-four symmetries transfer {excluded:,} fifths to earlier exclusions '
              f'and reduce the other {len(remaining) - excluded:,} '
              f'to {len(representatives):,} representatives.', flush=True)
        return super().screen_fifths(counter, image, representatives)


def prepare_fourth_replay(directory, token):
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
    bank = D17BankWithFiveLayerSlices(directory, (), ())
    inclusions = NineWireCatalogueInclusions(bank.search, counter, templates, atlas)

    @cache
    def sixth_catalogues():
        singleton = sum(edge_bits(9)[edge] for edge in SINGLETON_MATCHING)
        records = [*proof['sixth_templates'], (SINGLETON_PREFIX, [singleton])]
        return replay_catalogues(token, records, 3, 1)

    def replay(layers, supports):
        prefix, third, fourth = layers[:2], layers[2], layers[3]
        image, _, _, states = cut_three(prefix, third, counter, rich_slices=True)
        bank.supports, bank.fourth = supports, fourth
        replay_fixed_fourths(prefix, third, counter, choice, templates, atlas, mergers, sixth_catalogues,
                             bank, True, image, states, [fourth], report=True, nine_inclusions=inclusions)

    return replay


@lru_cache(maxsize=1)
def legacy_rules_json(supports):
    return json.dumps(sorted((sorted(source), scope, pattern) for source, scope, pattern in supports))


class FixedFourthReplay:
    """Keep checked catalogues, compiled screens, and signed witnesses for a replay sequence."""

    def __init__(self, directory, token, proof_cache):
        self.directory = directory
        self.token = token
        self.proof_cache = proof_cache
        self.parent_layers = None
        self.parent = None

    @cached_property
    def replay(self):
        return prepare_fourth_replay(self.directory, self.token)

    @cached_property
    def receipt_context(self):
        from signed_branch_replay import CERTIFICATE, fixed_third_receipt_directory

        stock = fixed_third_receipt_directory(self.proof_cache, sha256(CERTIFICATE.read_bytes()).hexdigest()).name
        current = sha256(f'd18-fixed-fourth-v2 {stock}'.encode())
        current.update(sha256(Path(__file__).read_bytes()).digest())
        legacy = sha256(f'd18-fixed-fourth-v1 {stock}'.encode())
        legacy.update(bytes.fromhex(LEGACY_REPLAY_SHA256))
        return current, legacy

    def checked_legacy_receipt(self, receipts, layers, supports, options):
        from fcntl import LOCK_SH, flock

        key = self.receipt_context[1].copy()
        rules = legacy_rules_json(supports)
        # Match the v1 JSON encoding of (layers, rules, options).
        key.update(f'[{json.dumps(layers[:4])}, {rules}, {json.dumps(options)}]'.encode())
        try:
            with (receipts / (key.hexdigest() + '.receipt')).open('rb') as receipt:
                flock(receipt, LOCK_SH)
                return receipt.read() == b'checked\n'
        except FileNotFoundError:
            return False

    def check(self, layers, supports):
        if self.proof_cache is None:
            self.replay(layers, supports)
            return

        from fcntl import LOCK_EX, flock

        parent_layers = layers_key(layers[:3])
        if parent_layers != self.parent_layers:
            self.parent_layers = parent_layers
            self.parent = fastcore.outputs(WIDTH, self.parent_layers)
        image = fastcore.apply_layer(WIDTH, self.parent, layers[3])
        supports = frozenset(supports)
        effective = tuple(rule for rule in supports if rule[0] <= image)
        rules = sorted((sorted(source), scope, pattern) for source, scope, pattern in effective)
        options = sorted((name, value) for name, value in os.environ.items() if name.startswith('TOK_'))
        key = self.receipt_context[0].copy()
        key.update(json.dumps((layers[:4], rules, options)).encode())
        receipts = self.proof_cache / 'fixed-fourths'
        receipts.mkdir(parents=True, exist_ok=True)
        with (receipts / (key.hexdigest() + '.receipt')).open('a+b') as receipt:
            flock(receipt, LOCK_EX)
            receipt.seek(0)
            if receipt.read() == b'checked\n':
                print('Reused the completed seed fourth replay.', flush=True)
                return
            if self.checked_legacy_receipt(receipts, layers, supports, options):
                print('Reused the completed seed fourth replay.', flush=True)
            else:
                self.replay(layers, effective)
            receipt.truncate(0)
            receipt.write(b'checked\n')


def replay_seed_fourth(directory, token, layers, supports):
    prepare_fourth_replay(directory, token)(layers, supports)


def replay_closed_fourth(directory, token, layers, supports, proof_cache):
    FixedFourthReplay(directory, token, proof_cache).check(layers, supports)


def fourth_inclusions(fourths, parent, closed):
    """Transfer an unconditional six-layer exclusion by direct image inclusion."""
    if len(closed) * 2 != WIDTH:
        raise ValueError('The replay requires a perfect fourth for unconditional image transfers')
    source = fastcore.apply_layer(WIDTH, parent, closed)
    return [fourth for fourth in sorted(fourths - {closed})
            if source <= fastcore.apply_layer(WIDTH, parent, fourth)]


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('proofs', nargs='*', type=Path, default=DEFAULT_PROOFS)
    parser.add_argument('--fourth-journal', type=Path)
    parser.add_argument('--narrow-replay-cache', type=Path)
    parser.add_argument('--closed-fourth-cache', type=Path)
    parser.add_argument('--replay-seed-fourth', action='store_true')
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        directory = Path(directory)
        token = compile_token(directory, replay_cache=args.narrow_replay_cache)
        seed = None
        supports = set()
        for path in args.proofs:
            record = json.loads(path.read_bytes())
            layers, parent, family = checked_family(token, record)
            image = fastcore.apply_layer(WIDTH, parent, layers[3])
            if screen_fifths(image, [layers[4]], family):
                raise ValueError('The fifth matching failed the signed support screen')
            if seed is None:
                seed = layers, parent
            supports.update(family)
            print(f'Checked a {record["image_size"]}-state {record["width"]}-wire exclusion and '
                  f'{len(family):,} signed support placements.', flush=True)
        layers, parent = seed
        fourths = None
        if args.fourth_journal is not None:
            fourths = read_journal_fourths(args.fourth_journal)
            journal_coverage(fourths, parent, supports)
        if args.replay_seed_fourth:
            replay_closed_fourth(directory, token, layers, supports, args.closed_fourth_cache)
            if len(layers[3]) * 2 == WIDTH:
                print('All six-layer completions of the seed fourth are excluded.', flush=True)
                if fourths is not None:
                    transfers = fourth_inclusions(fourths, parent, layers[3])
                    print(f'{len(transfers):,} other journal fourths are excluded by direct image inclusion.')
                    for fourth in transfers:
                        print(json.dumps(fourth))
            else:
                print('All normalized suffixes of the seed fourth are excluded.', flush=True)


if __name__ == '__main__':
    main()
