#!/usr/bin/env python3
"""Replay normalized third matchings with checked early D(17) scopes."""

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import cache, partial
import gzip
from hashlib import sha256
import json
from multiprocessing import get_context
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from augmentation_cover import compile_size_five_screen
from d17_cut_four import D17CutBank, fourth_preimage_archive
from d17_cut_two_transport import CutTwoTransport
from d17_fifth_intersection import edge_bits
from dense_third_census import six_frontier
from r0381_block_merger import (
    SINGLETON_MATCHING, SINGLETON_PREFIX, compile_fiber_counter, compile_token,
    replay_catalogues,
)
from r0381_obligation_cover import layers_key
from r0381_sparse_thirds import CERTIFICATE, COVER, HERE, WIDTH, fastcore
from rich_size_five_census import SCOPED_SIZE_FIVE_COUNTS
from nine_wire_merge_atlas import merge_catalogue
from signed_branch_replay import replay_sixths, rich_size_five_thirds, screen_rich_third
import signed_fourth_cover as fourth_cover


CASE = 'n18-r0004'


class MissingOrdinaryJournal(Exception):
    pass


def completed_fourths(command, request, directory, *, workers):
    """Read an exact prior request without running missing ordinary partitions."""
    path = fourth_cover.fourth_checkpoint_path(command, request, directory)
    if not path.is_file():
        raise MissingOrdinaryJournal
    with path.open('rb') as journal:
        saved = fourth_cover.read_fourth_partitions(journal, repair=False)
    if not saved:
        raise MissingOrdinaryJournal
    order = fourth_cover.fourth_partition_plan(command, request)
    if saved.keys() - set(order):
        raise ValueError('The ordinary checkpoint has a partition outside its plan')
    if len(order) != len(saved):
        raise MissingOrdinaryJournal
    rows = [row for index in order for row in saved[index][1]]
    return [*rows, f'c {sum(saved[index][0] for index in order)}']


def replay_third(task, *, prefix, archived, ordinary, scoped, screen, bank, transport, finish):
    index, third = task
    layers = (*prefix, third)
    families = ()
    if layers in archived:
        image = fastcore.outputs(WIDTH, layers)
        families = bank.checked_fourth_families(image, layers)
    prior = [('ordinary', ordinary, None)]
    if transport is not None:
        prior.append(('D17 scopes', scoped, bank))
    for source, directory, early in prior:
        if directory is None:
            continue
        try:
            with patch.object(fourth_cover, 'checkpointed_fourths', completed_fourths):
                count, projected, fourths = screen(third, families, checkpoint_dir=directory,
                                                   early_cut_bank=early)
        except MissingOrdinaryJournal:
            continue
        break
    else:
        source, early = 'D17 scopes', bank
        if transport is not None:
            source = 'D17 transported scopes'
            early = SimpleNamespace(fourth_scopes=partial(transport.fourth_scopes, third))
        count, projected, fourths = screen(third, families, checkpoint_dir=scoped, early_cut_bank=early)
    remaining, fifths = finish(third, fourths)
    return (index, third, source, count, projected, len(fourths), remaining, fifths)


def prepare_worker(run):
    global replay_work
    replay_work = run


def check_third(task):
    return replay_work(task)


def prepare_finish(prefix, counter, choice, templates, atlas, mergers, bank, sixth_catalogues):
    def finish(third, fourths):
        if not fourths:
            return 0, (0, 0, 0, 0)
        image = fastcore.outputs(WIDTH, (*prefix, third))
        remaining = bank.screen(counter, image, fourths)
        if not remaining:
            return 0, (0, 0, 0, 0)
        counts = replay_sixths(
            prefix, [(third, fourth) for fourth in remaining], counter, choice, templates,
            atlas, mergers, None, None, rich_slices=True, expected=None, pairwise_mates=True,
            rank_tail=True, cut_five_bank=bank, sixth_catalogues=sixth_catalogues,
        )
        return len(remaining), counts

    return finish


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', default=CASE)
    parser.add_argument('--size', type=int, choices=(5, 6), default=5)
    parser.add_argument('--scoped-checkpoints', type=Path, required=True)
    parser.add_argument('--ordinary-checkpoints', type=Path)
    parser.add_argument('--narrow-replay-cache', type=Path)
    parser.add_argument('--carry-cut-two', action='store_true',
                        help='reuse signed D(17) placements from the common two-layer image')
    parser.add_argument('--indices', type=int, nargs=2, metavar=('FIRST', 'LAST'),
                        help='Replay this inclusive interval of zero-based representatives')
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    if args.jobs < 1 or (args.indices and not 0 <= args.indices[0] <= args.indices[1]):
        parser.error('Expected a nonnegative interval and a positive job count')

    cover = COVER.read_bytes()
    proof = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    if sha256(cover).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    case = next((row for row in map(json.loads, cover.splitlines()) if row['case_id'] == args.case), None)
    if case is None:
        parser.error(f'Unknown two-layer case {args.case}')
    prefix = layers_key(case['layers'])
    with TemporaryDirectory(prefix=f'{args.case}-size-{args.size}-') as tmp:
        directory = Path(tmp)
        if args.size == 5:
            thirds = rich_size_five_thirds(args.case, prefix, screen=compile_size_five_screen(directory))
            expected = SCOPED_SIZE_FIVE_COUNTS.get(args.case)
            if expected is not None and len(thirds) != expected:
                raise ValueError(f'The {args.case} size-five representative census changed')
        else:
            _, labelled, orbits, maximal, thirds = six_frontier(case)
            print(f'{args.case}. {labelled:,} size-six thirds in {orbits:,} orbits. '
                  f'{maximal:,} pass actual-image augmentation and {len(thirds):,} remain.', flush=True)
        first, last = args.indices or (0, len(thirds) - 1)
        if args.indices and last >= len(thirds):
            parser.error(f'The representative indices must be less than {len(thirds):,}')
        if not thirds:
            print(f'{args.case} has no size-{args.size} thirds after the structural rules.', flush=True)
            return

        counter = compile_fiber_counter(directory, name='nine_real_fibers')
        mate, choice = (directory / name for name in ('signed_mate_screen', 'matching_atlas_screen'))
        for binary in (mate, choice):
            subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / f'{binary.name}.cpp'),
                            '-o', str(binary)], check=True)
        token = compile_token(directory, replay_cache=args.narrow_replay_cache)
        templates, atlas = replay_catalogues(token, proof['templates'], 2, args.jobs)
        header = fourth_cover.projection_input(templates, atlas, require_complete=True)
        mergers = {k: merge_catalogue(token, k, args.jobs)[:2] for k in (3, 4)}
        bank = D17CutBank(directory)
        transport = None
        if args.carry_cut_two:
            transport = CutTwoTransport(bank, counter, fastcore.outputs(WIDTH, prefix),
                                        args.scoped_checkpoints / 'cut-two-placements')

        @cache
        def sixth_catalogues():
            singleton = sum(edge_bits(9)[edge] for edge in SINGLETON_MATCHING)
            records = [*proof['sixth_templates'], (SINGLETON_PREFIX, [singleton])]
            return replay_catalogues(token, records, 3, 1)

        screen = partial(screen_rich_third, prefix=prefix, counter=counter, mate_screen=mate,
                         choice_screen=choice, header=header, templates=templates, atlas=atlas,
                         mergers=mergers, six_wire_paths=True, retain_fourth=True, sparse_eleven=True,
                         fourth_rewrite_order='lexicographic', fourth_symmetries=True, fixed_views=True,
                         catalogue_join=True)
        finish = prepare_finish(prefix, counter, choice, templates, atlas, mergers, bank, sixth_catalogues)
        run = partial(replay_third, prefix=prefix, archived=fourth_preimage_archive(),
                      ordinary=args.ordinary_checkpoints, scoped=args.scoped_checkpoints, screen=screen,
                      bank=bank, transport=transport, finish=finish)
        tasks = [(index, thirds[index]) for index in range(first, last + 1)]
        with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context('fork'),
                                 initializer=prepare_worker, initargs=(run,)) as pool:
            futures = [pool.submit(check_third, task) for task in tasks]
            for future in as_completed(futures):
                print(json.dumps(future.result()), flush=True)
    print(f'{args.case} excludes all {last - first + 1} requested size-{args.size} thirds.', flush=True)


if __name__ == '__main__':
    main()
