#!/usr/bin/env python3
"""Replay both fourth-layer classes for one fixed n18-r0116 third."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from d17_cut_four import D17CutBank
from r0381_block_merger import compile_fiber_counter, compile_token, replay_catalogues
from r0381_obligation_cover import layers_key
from r0381_sparse_thirds import CERTIFICATE, COVER, HERE, cut_three_symmetry_orders
from signed_branch_replay import cut_three, fixed_third_receipt_directory, save_fixed_third_receipt
from signed_fourth_cover import BITS, fourth_scopes, matching_slices, projection_input, screen_fourths


CASE = 'n18-r0116'
THIRD = ((0, 1), (2, 10), (4, 14), (6, 7), (8, 16), (12, 13))
CHECKS = {True: (328, 1_537_736), False: (313, 866_935)}


def replay(counter, screen, header, bank, prefix, checkpoints, jobs):
    image, ordinary, fibers, views = cut_three(prefix, THIRD, counter, rich_slices=True)
    if len(image) != 2_618:
        raise ValueError('The fixed cut-three image changed')
    idle = set(range(18)) - {wire for edge in THIRD for wire in edge}
    symmetries = cut_three_symmetry_orders(image)
    eleven = list(matching_slices(counter, image, 4, oriented=True, width=11))
    for uses_idle_pair in (True, False):
        # In the second class the legal graph omits all edges on two third-idle wires.
        legal, scopes = fourth_scopes(prefix, THIRD, image, ordinary, fibers, fixed_third=uses_idle_pair)
        if uses_idle_pair:
            idle_scope = sum(BITS[edge] for edge in legal if set(edge) <= idle)
            if idle_scope.bit_count() != 12:
                raise ValueError('The fourth comparison scope on third-idle wires changed')
            scopes = [(idle_scope, 1), *scopes]
        one_hit = [scope for scope in bank.fourth_scopes(counter, image, legal)
                   if not any(old & scope == old for old, _ in scopes)]
        count, parts = screen_fourths(
            screen, header, views, legal, scopes, omissions=True, catalogue_join=True,
            eleven_slices=eleven, symmetries=symmetries, fixed_views=True,
            one_hit_scopes=one_hit, checkpoint_dir=checkpoints, checkpoint_workers=jobs,
            partitioned=True,
        )
        if any(matchings for _, matchings in parts):
            raise ValueError(f'The projected join has survivors with uses_idle_pair={uses_idle_pair}')
        if (len(parts), count) != CHECKS[uses_idle_pair]:
            raise ValueError(f'The fourth census changed with uses_idle_pair={uses_idle_pair}')
        case = 'uses' if uses_idle_pair else 'avoids'
        print(f'Fourth {case} a third-idle pair. {len(parts)} partitions, {count:,} candidates, zero projected survivors.',
              flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fourth-checkpoints', type=Path, required=True)
    parser.add_argument('--narrow-replay-cache', type=Path)
    parser.add_argument('--receipt-checkpoints', type=Path)
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')

    certificate = CERTIFICATE.read_bytes()
    proof = json.loads(gzip.decompress(certificate))
    cover = COVER.read_bytes()
    if sha256(cover).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    prefix = layers_key(next(row['layers'] for row in map(json.loads, cover.splitlines())
                             if row['case_id'] == CASE))
    with TemporaryDirectory() as tmp:
        directory = Path(tmp)
        counter = compile_fiber_counter(directory)
        token = compile_token(directory, replay_cache=args.narrow_replay_cache)
        templates, atlas = replay_catalogues(token, proof['templates'], 2, args.jobs)
        header = projection_input(templates, atlas, require_complete=True)
        # Use the same executable name so the checkpoint's native binary hash agrees.
        screen = directory / 'signed-mate'
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'signed_mate_screen.cpp'), '-o', str(screen)],
                       check=True)
        replay(counter, screen, header, D17CutBank(directory), prefix, args.fourth_checkpoints, args.jobs)
    if args.receipt_checkpoints is not None:
        proof_digest = sha256(certificate).hexdigest()
        receipts = fixed_third_receipt_directory(args.receipt_checkpoints, proof_digest)
        save_fixed_third_receipt(receipts, (*prefix, THIRD))
    print(f'{CASE} fixed third excluded.', flush=True)


if __name__ == '__main__':
    main()
