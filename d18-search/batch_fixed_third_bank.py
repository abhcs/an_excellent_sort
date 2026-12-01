"""Replay registered batched proofs once and use them in standalone image covers."""

from argparse import ArgumentParser, Namespace
from fcntl import LOCK_EX, flock
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from batch_fixed_third_replay import run
from d17_cut_four import unordered_pairs
from r0381_obligation_cover import (
    IDENTITY, WIDTH, fixed_lemma_prefixes, layers_key, map_image, prefix_image, reuse_fixed_lemmas, third_image,
)
from r0381_sparse_thirds import CERTIFICATE, COVER, HERE
from signed_branch_replay import (
    fixed_third_receipt_directory, load_fixed_third_receipts, read_fixed_third, save_fixed_third_receipt,
)


RESULTS = HERE / 'results'
CUT_TWO_PLACEMENTS = RESULTS / 'r0169-cut-two-proof-placements.json'
PROOFS = {
    'n18-r0169/4667': dict(
        fixed_third=RESULTS / 'r0169-fixed-size-nine-rep4667.json',
        projection_proof=RESULTS / 'r0169-4667-fourth-preimage-families.json',
        fifth_support=(
            RESULTS / 'r0169-4667-first-fifth-slice.json',
            RESULTS / 'r0169-4667-second-fifth-slice.json',
        ),
        seed_lifts=RESULTS / 'r0169-4667-closed-fourth-fifth-lifts.json',
        batch_size=96,
    ),
}


def batch_receipts(stock_receipts, proof):
    identity = sha256(f'fixed-third-batch-v1 {stock_receipts.name}'.encode())
    dependencies = (
        Path(__file__), HERE / 'batch_fixed_third_replay.py', HERE / 'closed_fourth_fifth_lifts.py',
        HERE / 'fifth_slice_families.py', HERE / 'fourth_preimage_families.py',
        proof['fixed_third'], proof['projection_proof'], *proof['fifth_support'], proof['seed_lifts'],
    )
    for path in dependencies:
        identity.update(sha256(path.read_bytes()).digest())
    options = sorted((name, value) for name, value in os.environ.items() if name.startswith('TOK_'))
    identity.update(json.dumps((proof['batch_size'], options)).encode())
    return stock_receipts.parent.parent / 'batch-fixed-thirds' / identity.hexdigest()


def checked_batch_lemmas(checkpoints, names):
    proof_digest = sha256(CERTIFICATE.read_bytes()).hexdigest()
    stock_receipts = fixed_third_receipt_directory(checkpoints, proof_digest)
    _, lemmas = load_fixed_third_receipts(stock_receipts)
    for name in names:
        proof = PROOFS[name]
        prefix, third = read_fixed_third(proof['fixed_third'])
        layers = (*prefix, third)
        receipts = batch_receipts(stock_receipts, proof)
        receipts.mkdir(parents=True, exist_ok=True)
        with (receipts / 'replay.lock').open('a+b') as lock:
            flock(lock, LOCK_EX)
            _, saved = load_fixed_third_receipts(receipts)
            if layers not in saved:
                args = Namespace(fourth_checkpoints=checkpoints, **proof)
                with TemporaryDirectory(prefix='d18-batch-fourth-') as directory:
                    run(args, Path(directory))
                save_fixed_third_receipt(receipts, layers)
            else:
                print(f'Reused completed proof for {name}.', flush=True)
        lemmas[layers] = name
    return lemmas


def checked_third_scopes(prefixes, lemmas):
    """Require an effective third comparison on each checked hard image."""
    proofs = {name: layers for layers, name in lemmas.items()}
    for row in json.loads(CUT_TWO_PLACEMENTS.read_bytes()):
        case, name = row['case'], row['lemma']
        if name not in proofs:
            continue
        order, dual = tuple(row['order']), row['complement']
        if tuple(sorted(order)) != IDENTITY or type(dual) is not bool:
            raise ValueError('A cut-two placement must be a signed permutation')
        mapped = map_image(third_image(proofs[name]), order, dual)
        if not mapped <= prefix_image(prefixes[case]):
            raise ValueError(f'A cut-two placement for {case} does not contain the hard image')
        yield dict(case=case, lemma=name, edges=sorted(unordered_pairs(WIDTH, mapped)))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--fourth-checkpoints', type=Path, required=True)
    parser.add_argument('--proof', choices=tuple(PROOFS), action='append')
    parser.add_argument('--cover', type=Path, help='existing standalone image cover')
    parser.add_argument('--output', type=Path, help='save the cover after applying the checked proofs')
    parser.add_argument('--third-scopes', type=Path, help='save required third-comparison scopes')
    args = parser.parse_args()
    if (args.cover is None) != (args.output is None):
        parser.error('--cover and --output must be supplied together')
    cover = None if args.cover is None else json.loads(args.cover.read_bytes())
    lemmas = checked_batch_lemmas(args.fourth_checkpoints, args.proof or PROOFS)
    prefixes = {row['case_id']: layers_key(row['layers'])
                for row in map(json.loads, COVER.read_bytes().splitlines())}
    lemmas |= fixed_lemma_prefixes(prefixes)
    if cover is not None:
        reuse_fixed_lemmas(cover, prefixes, lemmas=lemmas)
        args.output.write_text(json.dumps(cover) + '\n')
        print(cover['counts'], flush=True)
    if args.third_scopes is not None:
        scopes = list(checked_third_scopes(prefixes, lemmas))
        args.third_scopes.write_text(json.dumps(scopes) + '\n')
        print(f'Checked {len(scopes):,} required third-comparison scopes.', flush=True)


if __name__ == '__main__':
    main()
