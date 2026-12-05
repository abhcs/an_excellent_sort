"""Verify a complete fixed-third exclusion with shared suffix replay batches."""

from argparse import ArgumentParser
from functools import cache, partial
import gzip
from hashlib import sha256
from itertools import islice, zip_longest
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic

from closed_fourth_fifth_lifts import lift_rules
from d17_cut_four import D17CutBank, fourth_family_screen
from diamond_block_replay import compile_token
from fifth_slice_families import FixedFourthReplay, checked_family, fifth_orbit_representatives, screen_fifths
from fourth_preimage_families import checked_families, cut_three_image
from nine_wire_catalogue_inclusions import NineWireCatalogueInclusions
from r0381_sparse_thirds import COVER, HERE
from signed_branch_replay import (
    CERTIFICATE, SINGLETON_MATCHING, SINGLETON_PREFIX, check_cycle, compile_fiber_counter, edge_bits,
    fixed_tail_context, fixed_third_receipt_directory, merge_catalogue, projection_input, read_fixed_third,
    replay_catalogues, replay_fixed_fourths, replay_tail_receipt, screen_third,
)


class BatchCutBank(D17CutBank):
    def __init__(self, directory):
        super().__init__(directory)
        self.fifth_supports = set()

    def screen_fifths(self, counter, image, fifths):
        remaining = screen_fifths(image, fifths, self.fifth_supports)
        # A surviving fifth represents equivalent surviving fifths. The graph
        # can change between fourths, so absent orbit members play no role.
        representatives, _ = fifth_orbit_representatives(image, remaining)
        return super().screen_fifths(counter, image, representatives)


def run(args, directory):
    start = monotonic()
    prefix, third = read_fixed_third(args.fixed_third)
    certificate = CERTIFICATE.read_bytes()
    stock = json.loads(gzip.decompress(certificate))
    proof_sha256 = sha256(certificate).hexdigest()
    if sha256(COVER.read_bytes()).hexdigest() != stock['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    checkpoints = args.fourth_checkpoints
    narrow_cache = None if checkpoints is None else checkpoints / 'narrow-replays'
    token = compile_token(directory, replay_cache=narrow_cache)
    counter = compile_fiber_counter(directory, name='nine_real_fibers')
    mate_screen = directory / 'signed_mate_screen'
    choice_screen = directory / 'matching_atlas_screen'
    for binary in (mate_screen, choice_screen):
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / f'{binary.name}.cpp'), '-o', str(binary)], check=True)

    @cache
    def family_screen():
        binary = directory / 'signed_mate_screen_families'
        subprocess.run(['c++', '-O3', '-std=c++17', '-DCHECK_FOURTH_FAMILIES',
                        str(HERE / 'signed_mate_screen.cpp'), '-o', str(binary)], check=True)
        return binary

    templates, atlas = replay_catalogues(token, stock['templates'], 2, 1)
    header = projection_input(templates, atlas, require_complete=True)
    mergers = {k: merge_catalogue(token, k, 1)[:2] for k in (3, 4)}
    check_cycle(token)
    bank = BatchCutBank(directory)

    @cache
    def sixth_catalogues():
        singleton = sum(edge_bits(9)[edge] for edge in SINGLETON_MATCHING)
        records = [*stock['sixth_templates'], (SINGLETON_PREFIX, [singleton])]
        return replay_catalogues(token, records, 3, 1)

    parent, states, count, _, screened = screen_third(
        third, prefix=prefix, counter=counter, mate_screen=mate_screen, header=header,
        catalogue_join=True, rich_slices=True, sparse_eleven=True, fourth_symmetries=True,
        balanced_eleven=args.balanced_eleven, fixed_views=True, fixed_third=True,
        early_cut_bank=bank, checkpoint_dir=checkpoints,
        partitioned=checkpoints is not None, family_screen=family_screen,
    )
    fourths = {fourth for _, batch in screened for fourth in batch} if checkpoints is not None else set(screened)
    print(f'{len(fourths):,} projected fourths from {count:,} checked candidates.', flush=True)
    if args.projection_proof is not None:
        proof = json.loads(args.projection_proof.read_bytes())
        if cut_three_image(proof) != parent:
            raise ValueError('The fourth projection proof describes another cut-three image')
        excludes = fourth_family_screen(checked_families(parent, proof['sources'], bank.images))
        unused = {fourth for fourth in fourths if excludes(fourth)}
        fourths.difference_update(unused)
        print(f'D(17) preimages exclude {len(unused):,} fourths.', flush=True)

    seeds = []
    for path in args.fifth_support:
        seed, witness_parent, supports = checked_family(token, json.loads(path.read_bytes()))
        if witness_parent != parent:
            raise ValueError('The fifth support describes another cut-three image')
        seeds.append(seed)
        bank.fifth_supports.update(supports)
    if args.seed_lifts is not None:
        seed = seeds[0]
        # Verify the full seed fourth before using its conditional exclusions.
        seed_directory = directory / 'seed'
        seed_directory.mkdir()
        FixedFourthReplay(seed_directory, token, checkpoints).check(seed, bank.fifth_supports)
        fourths.discard(seed[3])
        records = json.loads(args.seed_lifts.read_bytes())
        bank.fifth_supports.update(rule for _, rule in lift_rules(parent, seed[3], records))

    inclusions = NineWireCatalogueInclusions(bank.search, counter, templates, atlas)
    check = partial(replay_fixed_fourths, prefix, third, counter, choice_screen, templates, atlas,
                    mergers, sixth_catalogues, bank, True, parent, states, report=False, nine_inclusions=inclusions)
    if checkpoints is not None:
        receipts = checkpoints / 'batch-fourth-tails'
        receipts.mkdir(parents=True, exist_ok=True)
        context = fixed_tail_context(prefix, third, counter, choice_screen, templates, atlas, mergers, bank,
                                     True, proof_sha256)
        context.update(fixed_third_receipt_directory(checkpoints, proof_sha256).name.encode())
        for path in (Path(__file__), HERE / 'fifth_slice_families.py'):
            context.update(sha256(path.read_bytes()).digest())
        context.update(json.dumps(sorted((name, value) for name, value in os.environ.items()
                                         if name.startswith('TOK_'))).encode())
        context.update(json.dumps(sorted((sorted(source), scope, pattern)
                                         for source, scope, pattern in bank.fifth_supports)).encode())
    # Interleave the matching sizes. Each batch checks the same proof
    # premises, and the narrow witness cache is shared across batches.
    streams = [iter(sorted(fourth for fourth in fourths if len(fourth) == size))
               for size in sorted(set(map(len, fourths)))]
    ordered = (fourth for row in zip_longest(*streams) for fourth in row if fourth is not None)
    proved = reused = 0
    while batch := list(islice(ordered, args.batch_size)):
        if checkpoints is None:
            check(batch)
        else:
            _, _, saved = replay_tail_receipt(receipts, context, batch, check)
            reused += len(batch) if saved else 0
        proved += len(batch)
        print(f'{proved:,} of {len(fourths):,} remaining fourths checked '
              f'({reused:,} reused) in {monotonic() - start:.1f}s.', flush=True)
    print(f'All completions of {args.fixed_third} are excluded.', flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('fixed_third', type=Path)
    parser.add_argument('--fourth-checkpoints', type=Path)
    parser.add_argument('--projection-proof', type=Path)
    parser.add_argument('--fifth-support', type=Path, action='append', default=[])
    parser.add_argument('--seed-lifts', type=Path)
    parser.add_argument('--batch-size', type=int, default=96)
    parser.add_argument('--balanced-eleven', action='store_true',
                        help='use signed eleven-wire five-pair views in the fourth screen')
    args = parser.parse_args()
    if args.batch_size < 1 or (args.seed_lifts is not None and not args.fifth_support):
        parser.error('Use a positive batch size and supply the seed support before its lifts')
    with TemporaryDirectory(prefix='d18-batch-fourth-') as directory:
        run(args, Path(directory))


if __name__ == '__main__':
    main()
