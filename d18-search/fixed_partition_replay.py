"""Replay selected native partitions of a fixed third and their suffix proofs."""

from argparse import ArgumentParser
from functools import cache, partial
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

from d17_cut_four import D17CutBank
from fifth_slice_families import checked_layers
from rank_family_isolation import compile_rank_isolation
from rank_layer_projection import screen_projected_fourths
from r0381_sparse_thirds import COVER, HERE, WIDTH, edge_bits
from signed_branch_replay import (
    CERTIFICATE, SINGLETON_MATCHING, SINGLETON_PREFIX, compile_fiber_counter, compile_token,
    fixed_tail_context, merge_catalogue, replay_catalogues, replay_fixed_fourths, replay_tail_partitions,
    screen_third,
)
from signed_fourth_cover import fourth_partition_plan, projection_input, read_fourth_worker


def replay(manifest, checkpoints, directory, *, rank_families=False):
    start = next(row['layers'] for row in map(json.loads, COVER.read_bytes().splitlines())
                 if row['case_id'] == manifest['case'])
    prefix = checked_layers(WIDTH, start, 2)
    third, = checked_layers(WIDTH, (manifest['third'],), 1)
    expected = {row['index']: row for row in manifest['partitions']}
    if not expected or len(expected) != len(manifest['partitions']):
        raise ValueError('The partition archive must name distinct partitions')
    family_replays = {index: row['rank_family_replay'] for index, row in expected.items()
                      if rank_families and 'rank_family_replay' in row}
    expected_tails = expected | family_replays
    stock = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    counter = compile_fiber_counter(directory)
    token = compile_token(directory, replay_cache=checkpoints / 'narrow-replays')
    bank = D17CutBank(directory)
    native, choice = (directory / name for name in ('signed_mate_screen', 'matching_atlas_screen'))
    for binary in (native, choice):
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / f'{binary.name}.cpp'), '-o', str(binary)],
                       check=True)
    templates, atlas = replay_catalogues(token, stock['templates'], 2, 1)
    mergers = {shape: merge_catalogue(token, shape, 1)[:2] for shape in (3, 4)}
    header = projection_input(templates, atlas, require_complete=True)

    def selected_partitions(command, request, _directory, *, workers, snapshot):
        if sha256(request.encode()).hexdigest() != manifest['native_request_sha256']:
            raise ValueError('The native request for the archived partitions changed')
        plan = fourth_partition_plan(command, request)
        if (sha256(json.dumps(plan).encode()).hexdigest() != manifest['native_plan_sha256']
                or expected.keys() - set(plan)):
            raise ValueError('The native plan for the archived partitions changed')
        skipped = set(plan) - expected.keys()
        source = directory / 'native-request.txt'
        source.write_text(' '.join(map(str, (len(skipped), *sorted(skipped)))) + '\n' + request)
        native_rows = {}

        def save(index, count, rows):
            entry = expected[index]
            if (count != entry['native_candidates']
                    or sha256('\n'.join(rows).encode()).hexdigest() != entry['projected_rows_sha256']):
                raise ValueError(f'The native census changed in partition {index}')
            native_rows[index] = count, rows

        with source.open() as stream:
            with subprocess.Popen([*command, '--checkpoint'], stdin=stream, stdout=subprocess.PIPE,
                                  text=True) as worker:
                read_fourth_worker(worker, skipped.copy(), plan, save)
        print(f'Checked {len(native_rows):,} of {len(plan):,} native partitions.', flush=True)
        return [index for index in plan if index in expected], native_rows

    # Use the stock fourth-screen request and substitute only the native
    # partition driver. Other searches and receipts keep their own coverage.
    with patch('signed_fourth_cover.checkpointed_fourth_partitions', selected_partitions):
        image, states, count, _, partitions = screen_third(
            third, prefix=prefix, counter=counter, mate_screen=native, header=header, catalogue_join=True,
            rich_slices=True, sparse_eleven=True, fourth_symmetries=True, fixed_views=True, fixed_third=True,
            early_cut_bank=bank, checkpoint_dir=checkpoints, partitioned=True, snapshot=True,
        )
    if dict((index, len(rows)) for index, rows in partitions) != {
            index: row['projected'] for index, row in expected.items()}:
        raise ValueError('The decoded native matching lists changed')

    @cache
    def sixth_catalogues():
        templates, atlas = replay_catalogues(token, stock['sixth_templates'], 3, 1)
        singleton = sum(edge_bits(9)[edge] for edge in SINGLETON_MATCHING)
        extra_templates, extra_atlas = replay_catalogues(token, [(SINGLETON_PREFIX, [singleton])], 3, 1)
        return [*templates, *extra_templates], [*atlas, *extra_atlas]

    context = fixed_tail_context(prefix, third, counter, choice, templates, atlas, mergers, bank,
                                 True, sha256(CERTIFICATE.read_bytes()).hexdigest())
    verify = partial(replay_fixed_fourths, prefix, third, counter, choice, templates, atlas, mergers,
                     sixth_catalogues, bank, True, image, states, report=False,
                     fourth_families=bank.checked_fourth_families(image, (*prefix, third)))
    tails = checkpoints / 'fourth-tails'
    tails.mkdir(parents=True, exist_ok=True)
    if family_replays:
        mates = directory / 'matching_atlas_mates'
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / f'{mates.name}.cpp'), '-o', str(mates)],
                       check=True)
        isolation = compile_rank_isolation(directory)
    pending = []
    for index, rows in partitions:
        row = expected_tails[index]
        if index in family_replays:
            rows, counts = screen_projected_fourths(
                mates, isolation, prefix, third, rows, counter, templates, atlas, mergers,
                max_options=row['option_limit'], report=True,
            )
            if list(counts) != row['counts']:
                raise ValueError(f'The projected rank-family census changed in partition {index}')
            print(f'Partition {index} excludes {sum(counts):,} fourths before listing fifths.', flush=True)
        if rows:
            pending.append((index, rows))
        elif row['after_views'] or any(row['suffix_counts']):
            raise ValueError(f'The empty suffix frontier changed in partition {index}')
    pending.sort(key=lambda item: len(item[1]))
    for index, _, after, counts, reused in replay_tail_partitions(tails, context, pending, verify, workers=1):
        row = expected_tails[index]
        if after != row['after_views'] or tuple(counts) != tuple(row['suffix_counts']):
            raise ValueError(f'The suffix replay changed in partition {index}')
        print(f'Partition {index} closed with {counts[0]:,} fifths. Receipt reused {reused}.', flush=True)
    print(f'Excluded {count:,} fourth candidates across {len(partitions):,} partitions.', flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--fourth-checkpoints', type=Path, required=True)
    parser.add_argument('--rank-families', action='store_true', help='replay archived early rank-family proofs')
    args = parser.parse_args()
    with TemporaryDirectory(prefix='d18-fixed-partition-') as temporary:
        replay(json.loads(args.manifest.read_bytes()), args.fourth_checkpoints, Path(temporary),
               rank_families=args.rank_families)


if __name__ == '__main__':
    main()
