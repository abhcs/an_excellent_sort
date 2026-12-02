"""Verify a fixed-third archive and reuse its exclusion by image inclusion."""

from argparse import ArgumentParser
from fcntl import LOCK_EX, flock
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

from batch_fixed_third_bank import checked_third_scopes
import fifth_catalogue_transport as transport
import fifth_fiber_rank_replay as dense
import fifth_reference_deficits as deficits
from fifth_slice_families import DEFAULT_PROOFS, checked_layers
from r0381_obligation_cover import layers_key
from r0381_sparse_thirds import CERTIFICATE, COVER, HERE, WIDTH, fastcore
import rank_layer_projection as ranks
from rank_tail_replay import rank_tail
from replay_fourth_frontier import archive_fourths, check_archive_coverage, check_transfers, frontier_digest, replay
from signed_branch_replay import fixed_third_receipt_directory, load_fixed_third_receipts, save_fixed_third_receipt
import sparse_deadline_cuts as deadlines


MANIFEST = HERE / 'results' / 'r0169-4047-fourth-frontier.json'
RANK_PROOFS = (ranks.PROOF, ranks.FRONTIER_PROOF, ranks.JOINT_PROOF, ranks.SCOPED_PROOF)
TRANSPORT_PROOFS = (transport.PROOF, *(HERE / 'results' / f'r0169-{name}-fourths.json.gz' for name in (
    'adaptive-transported', 'oriented-transported', 'shared-track', 'shared-track-rank',
    'rank-family', 'rank-family-tail',
)))
ARCHIVES = {
    'dense': (dense.PROOF,),
    'ranks': RANK_PROOFS,
    'repairs': (deficits.ADAPTIVE_FAMILIES,),
    'deadlines': (deadlines.CONTROLS,),
    'transport': TRANSPORT_PROOFS,
}


def read_archive(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix == '.gz' else raw)


def check_dense(directory, checkpoints, target):
    proof = read_archive(dense.PROOF)
    prefix, third = dense.checked_archive_start(proof, read_archive(CERTIFICATE))
    if (*prefix, third) != target:
        raise ValueError('The dense proof uses another fixed third')
    return dense.replay(directory, checkpoints, proof)


def check_ranks(directory, checkpoints, target):
    proved = set()
    for options in ({}, {'frontier': True}, {'joint': True}, {'scoped': True}):
        layers, fourths = ranks.replay(directory, checkpoints, **options)
        if layers != target:
            raise ValueError('The rank proof uses another fixed third')
        proved.update(fourths)
    return proved


def check_repairs(directory, checkpoints, target):
    prefix, third = dense.checked_archive_start(read_archive(deficits.ADAPTIVE_PREFIX), read_archive(CERTIFICATE))
    if (*prefix, third) != target:
        raise ValueError('The repair proof uses another fixed third')
    for path in DEFAULT_PROOFS:
        record = read_archive(path)
        width = record['width']
        image = fastcore.outputs(width, checked_layers(width, record['reference'], 5))
        if len(image) != record['image_size'] or not rank_tail(width, image, 5).excludes:
            raise ValueError(f'The repair reference {path.name} has no verified exclusion')
    records = read_archive(deficits.ADAPTIVE_FAMILIES)
    needed = {layers_key((row['fourth'],))[0] for row in records if 'rank_tails' in row}
    rows = list(deficits.check_families(
        (row for row in records if layers_key((row['fourth'],))[0] in needed),
        prefix, third, trigger_size=5, unique_fourths=False,
    ))
    return deficits.replay_projections(rows, prefix, third, directory, checkpoints)


def check_deadlines(_directory, _checkpoints, target):
    proof = read_archive(deadlines.CONTROLS)
    prefix, third = dense.checked_archive_start(proof, read_archive(CERTIFICATE))
    if (*prefix, third) != target:
        raise ValueError('The deadline proof uses another fixed third')
    return deadlines.verify(target, proof)


def check_transport(directory, checkpoints, target):
    certificates = tuple(read_archive(path) for path in TRANSPORT_PROOFS)
    return transport.replay_transports(directory, checkpoints, certificates, read_archive(transport.SEEDS))[target]


CHECKS = dict(dense=check_dense, ranks=check_ranks, repairs=check_repairs,
              deadlines=check_deadlines, transport=check_transport)


def expected_archives(manifest, directory):
    owners = {path.name: stage for stage, paths in ARCHIVES.items() for path in paths}
    if {source['file'] for source in manifest['archives']} != owners.keys():
        raise ValueError('The manifest does not list the supported suffix certificates')
    expected = {stage: set() for stage in ARCHIVES}
    for source in manifest['archives']:
        expected[owners[source['file']]].update(archive_fourths(manifest, directory, source))
    return expected


def receipt_directory(checkpoints, manifest_path, manifest):
    stock = fixed_third_receipt_directory(checkpoints, sha256(CERTIFICATE.read_bytes()).hexdigest())
    identity = sha256(f'archived-fixed-third-v1 {stock.name}'.encode())
    proof_manifest = {field: value for field, value in manifest.items()
                      if field not in ('cut_two_placements', 'cut_three_inclusions')}
    identity.update(json.dumps(proof_manifest, sort_keys=True).encode())
    programs = (
        'replay_fourth_frontier.py', 'fifth_catalogue_transport.py', 'fifth_fiber_rank_replay.py',
        'fifth_reference_deficits.py', 'fifth_matching_screen.py', 'rank_layer_projection.py',
        'rank_activity_join.py', 'rank_tail_replay.py', 'rank_family_isolation.py',
        'rank_family_isolation.cpp', 'backward_rank.py', 'matching_atlas_mates.cpp',
        'shared_track_join.py', 'sparse_deadline_cuts.py', 'sparse_merger_scopes.py',
        'component_depth_bound.py', 'merger_rank_capacity.py', 'merger_interval_descent.py',
    )
    inputs = (
        Path(__file__), *(HERE / name for name in programs),
        *(path for paths in ARCHIVES.values() for path in paths),
        *(manifest_path.parent / source['file'] for source in manifest['archives']),
        deficits.PREFIX, *DEFAULT_PROOFS,
    )
    for path in inputs:
        identity.update(sha256(path.read_bytes()).digest())
    options = sorted((name, value) for name, value in os.environ.items() if name.startswith('TOK_'))
    identity.update(json.dumps(options).encode())
    return checkpoints / 'archived-fixed-thirds' / identity.hexdigest()


def store_stage(directory, stage, expected, proved):
    if proved != expected:
        raise ValueError(f'{stage}: verified {len(proved):,} fourths, expected an exact set of {len(expected):,}')
    data = json.dumps((len(proved), frontier_digest(proved))) + '\n'
    with NamedTemporaryFile(dir=directory, mode='w', delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            temporary.replace(directory / f'{stage}.json')
        finally:
            temporary.unlink(missing_ok=True)


def verify_stages(checkpoints, directory, target, expected, stages):
    for stage in stages:
        path = directory / f'{stage}.json'
        fourths = expected[stage]
        if path.is_file():
            if read_archive(path) != [len(fourths), frontier_digest(fourths)]:
                raise ValueError(f'The saved suffix receipt for {stage} does not match its archive')
            print(f'Reused {len(fourths):,} {stage} fourth exclusions.', flush=True)
            continue
        with TemporaryDirectory(prefix=f'd18-{stage}-suffix-') as build:
            proved = CHECKS[stage](Path(build), checkpoints, target)
        store_stage(directory, stage, fourths, proved)
        print(f'Checked {len(proved):,} {stage} fourth exclusions.', flush=True)


def checked_lemma(manifest_path, checkpoints, *, stages=None):
    manifest = read_archive(manifest_path)
    directory = receipt_directory(checkpoints, manifest_path, manifest)
    directory.mkdir(parents=True, exist_ok=True)
    prefix, third = dense.checked_archive_start(manifest, read_archive(CERTIFICATE))
    target = (*prefix, third)
    expected = expected_archives(manifest, manifest_path.parent)
    covered = check_archive_coverage(manifest, manifest_path.parent)
    if set().union(*expected.values()) != covered:
        raise ValueError('The suffix proof obligations differ from the recorded archive')
    with (directory / 'replay.lock').open('a+b') as lock:
        flock(lock, LOCK_EX)
        verify_stages(checkpoints, directory, target, expected, ARCHIVES if stages is None else stages)
        if stages is not None:
            return {}
        _, saved = load_fixed_third_receipts(directory)
        if target not in saved:
            with TemporaryDirectory(prefix='d18-archived-frontier-') as build:
                replay(manifest, Path(build), checkpoints, archive_directory=manifest_path.parent)
            save_fixed_third_receipt(directory, target)
        else:
            print(f'Reused the complete fixed-third proof for {manifest["lemma"]}.', flush=True)
    return {target: manifest['lemma']}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, default=MANIFEST)
    parser.add_argument('--fourth-checkpoints', type=Path, required=True)
    parser.add_argument('--stage', choices=tuple(ARCHIVES), action='append')
    parser.add_argument('--third-scopes', type=Path)
    args = parser.parse_args()
    if args.stage and args.third_scopes:
        parser.error('transferring the lemma requires the complete proof')
    lemmas = checked_lemma(args.manifest, args.fourth_checkpoints, stages=args.stage)
    if not lemmas:
        return
    check_transfers(read_archive(args.manifest))
    if args.third_scopes:
        prefixes = {row['case_id']: layers_key(row['layers']) for row in map(json.loads, COVER.read_bytes().splitlines())}
        scopes = list(checked_third_scopes(prefixes, lemmas))
        args.third_scopes.write_text(json.dumps(scopes) + '\n')


if __name__ == '__main__':
    main()
