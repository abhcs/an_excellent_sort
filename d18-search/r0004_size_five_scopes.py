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
from tempfile import NamedTemporaryFile, TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from augmentation_cover import compile_size_five_screen
from d17_cut_four import D17CutBank, double_release_archive, fourth_family_archive, fourth_preimage_archive
from d17_cut_two_transport import CutTwoTransport
from d17_fifth_intersection import edge_bits
from dense_third_census import six_frontier
from r0381_block_merger import (
    SINGLETON_MATCHING, SINGLETON_PREFIX, compile_fiber_counter, compile_token,
    replay_catalogues,
)
from r0381_obligation_cover import fixed_lemma_buckets, fixed_matches, image_keys, layers_key
from r0381_sparse_thirds import CERTIFICATE, COVER, HAND, HERE, WIDTH, fastcore
from rich_size_five_census import SCOPED_SIZE_FIVE_COUNTS
from nine_wire_merge_atlas import merge_catalogue
from signed_branch_replay import (
    fixed_third_receipt_directory, load_fixed_third_receipts, replay_sixths, rich_size_five_thirds,
    screen_rich_third,
)
import signed_fourth_cover as fourth_cover


CASE = 'n18-r0004'


class MissingOrdinaryJournal(Exception):
    pass


def checkpointed_six_frontier(case, directory):
    """Reuse the exact normalized third census across fourth replay batches."""
    from fcntl import LOCK_EX, flock

    inputs = (
        HERE / 'dense_third_census.py', HERE / 'augmentation_cover.py',
        HERE / 'r0381_third_cover.py', HERE / 'r0381_sparse_thirds.py',
        HERE / 'two_layer_cover.py', HERE / 'two_layer_path_shift.py',
        HERE / 'block_merger_transfer.py', HERE / 'joint_third_augmentation.py',
        HAND / 'prefix_compression.py', HAND / 'late_layer_rules.py',
        HAND / 'd17_fifth_intersection.py', HAND / 'd17_fourth_compatibility.py',
        HAND.parent / 'fastcore.py', HAND.parent / 'fastcore.c',
    )
    key = sha256(json.dumps(case, sort_keys=True).encode())
    for path in inputs:
        key.update(sha256(path.read_bytes()).digest())
    path = directory / 'six-frontiers' / (key.hexdigest() + '.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix('.lock').open('a+b') as lock:
        flock(lock, LOCK_EX)
        if not path.is_file():
            result = six_frontier(case)
            with NamedTemporaryFile(dir=path.parent, mode='w', delete=False) as stream:
                try:
                    json.dump(result, stream, separators=(',', ':'))
                    stream.flush()
                    Path(stream.name).replace(path)
                finally:
                    Path(stream.name).unlink(missing_ok=True)
            return result
        name, labelled, orbits, maximal, layers = json.loads(path.read_bytes())
    thirds = [tuple(map(tuple, third)) for third in layers]
    masks = [sum(fourth_cover.BITS[edge] for edge in third) for third in thirds]
    if (name != case['case_id'] or not 0 <= len(thirds) <= maximal <= orbits <= labelled
            or any(len(third) != 6 or len({v for edge in third for v in edge}) != 12
                   for third in thirds)
            or any(left >= right for left, right in zip(masks, masks[1:]))):
        raise ValueError('Invalid saved size-six census')
    print(f'Reusing the size-six census for {name}.', flush=True)
    return name, labelled, orbits, maximal, thirds


def completed_fourths(command, request, directory, *, workers, alternate=None):
    """Read a complete prior request without running missing partitions."""
    binaries = (command[0],) if alternate is None else (command[0], str(alternate))
    for binary in binaries:
        candidate = [binary, *command[1:]]
        path = fourth_cover.fourth_checkpoint_path(candidate, request, directory)
        if not path.is_file():
            continue
        with path.open('rb') as journal:
            saved = fourth_cover.read_fourth_partitions(journal, repair=False)
        if not saved:
            continue
        order = fourth_cover.fourth_partition_plan(candidate, request)
        if saved.keys() - set(order):
            raise ValueError('The fourth checkpoint has a partition outside its plan')
        if len(order) == len(saved):
            rows = [row for index in order for row in saved[index][1]]
            return [*rows, f'c {sum(saved[index][0] for index in order)}']
    raise MissingOrdinaryJournal


def occupancy_checkpoint_command(legacy, command, request, directory):
    """Carry checked legacy partitions into an equivalent occupancy replay."""
    from fcntl import LOCK_EX, LOCK_NB, LOCK_SH, flock

    old_path = fourth_cover.fourth_checkpoint_path(legacy, request, directory)
    if not old_path.is_file():
        return command
    with old_path.open('rb') as original:
        try:
            flock(original, LOCK_SH | LOCK_NB)
        except BlockingIOError:
            return legacy
        old = fourth_cover.read_fourth_partitions(original, repair=False)
        if not old:
            return command
        plan = fourth_cover.fourth_partition_plan(legacy, request)
        if old.keys() - set(plan):
            raise ValueError('The legacy fourth journal includes an unplanned partition')
        if len(plan) == len(old):
            return legacy
        if fourth_cover.fourth_partition_plan(command, request) != plan:
            raise ValueError('The occupancy replay changed the fourth partition plan')
        new_path = fourth_cover.fourth_checkpoint_path(command, request, directory)
        with new_path.open('a+b') as upgraded:
            flock(upgraded, LOCK_EX | LOCK_NB)
            upgraded.seek(0)
            new = fourth_cover.read_fourth_partitions(upgraded)
            if new.keys() - set(plan) or any(new[index] != old[index] for index in new.keys() & old.keys()):
                raise ValueError('The legacy and occupancy fourth journals disagree')
            imported = old.keys() - new.keys()
            for index in plan:
                if index in imported:
                    upgraded.write((json.dumps((index, *old[index])) + '\n').encode())
    if imported:
        print(f'Carried {len(imported):,} verified fourth partitions from {old_path.name}.', flush=True)
    return command


def occupancy_screen(screen, legacy_mate, directory):
    mate = directory / 'signed_mate_occupancy_screen'
    subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / f'{mate.name}.cpp'), '-o', str(mate)], check=True)
    checkpointed = fourth_cover.checkpointed_fourths

    def resume(command, request, checkpoints, *, workers):
        legacy = [str(legacy_mate), *command[1:]]
        command = occupancy_checkpoint_command(legacy, command, request, checkpoints)
        return checkpointed(command, request, checkpoints, workers=workers)

    def replay(third, families, **options):
        with patch.object(fourth_cover, 'checkpointed_fourths', resume):
            return screen(third, families, mate_screen=mate, **options)

    return replay, mate


def replay_third(task, *, prefix, archived, ordinary, scoped, screen, fresh_screen, bank, transport, finish,
                 scope_source='D17 transported scopes', baseline_transport=None, alternate_mate=None):
    index, third = task
    layers = (*prefix, third)
    families = ()
    if layers in archived:
        image = fastcore.outputs(WIDTH, layers)
        families = bank.checked_fourth_families(image, layers)
    prior = [('ordinary', ordinary, None)]
    if transport is not None:
        prior.append(('D17 scopes', scoped, bank))
    if baseline_transport is not None:
        prior.append(('D17 transported scopes', scoped,
                      SimpleNamespace(fourth_scopes=partial(baseline_transport.fourth_scopes, third))))
    read_complete = partial(completed_fourths, alternate=alternate_mate)
    for source, directory, early in prior:
        if directory is None:
            continue
        try:
            with patch.object(fourth_cover, 'checkpointed_fourths', read_complete):
                count, projected, fourths = screen(third, families, checkpoint_dir=directory,
                                                   early_cut_bank=early)
        except MissingOrdinaryJournal:
            continue
        break
    else:
        source, early = 'D17 scopes', bank
        if transport is not None:
            source = scope_source
            early = SimpleNamespace(fourth_scopes=partial(transport.fourth_scopes, third))
        count, projected, fourths = fresh_screen(third, families, checkpoint_dir=scoped, early_cut_bank=early)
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


def fixed_third_exclusions(prefix, thirds, checkpoints, proof_sha256):
    directory = fixed_third_receipt_directory(checkpoints, proof_sha256)
    keys, receipts = load_fixed_third_receipts(directory)
    if not receipts:
        return {}
    sources = {(*prefix, third): index for index, third in enumerate(thirds)}
    exclusions = {sources[layers]: receipts[layers] for layers in sources.keys() & receipts.keys()}
    matches = fixed_matches(image_keys(sources.keys() - receipts.keys()), receipts,
                            buckets=fixed_lemma_buckets(keys))
    exclusions.update((sources[layers], match['lemma']) for layers, match in matches.items())
    return exclusions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', default=CASE)
    parser.add_argument('--size', type=int, choices=(5, 6), default=5)
    parser.add_argument('--transfer-size-six', action='store_true',
                        help='transfer size-six thirds to size seven by checked six-wire replacements')
    parser.add_argument('--scoped-checkpoints', type=Path, required=True)
    parser.add_argument('--ordinary-checkpoints', type=Path)
    parser.add_argument('--fixed-third-checkpoints', type=Path,
                        help='reuse checked fixed-third suffix proofs and archived image inclusions')
    parser.add_argument('--narrow-replay-cache', type=Path)
    parser.add_argument('--carry-cut-two', action='store_true',
                        help='reuse signed D(17) placements from the common two-layer image')
    parser.add_argument('--project-cut-two', action='store_true',
                        help='also project effective third comparisons on the common cut-two fibers')
    parser.add_argument('--occupancy-join', action='store_true',
                        help='combine incident-edge restrictions in new fourth-matching journals')
    parser.add_argument('--indices', type=int, nargs=2, metavar=('FIRST', 'LAST'),
                        help='Replay this inclusive interval of zero-based representatives')
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    if args.jobs < 1 or (args.indices and not 0 <= args.indices[0] <= args.indices[1]):
        parser.error('Expected a nonnegative interval and a positive job count')
    if args.transfer_size_six and args.size != 6:
        parser.error('--transfer-size-six applies to size-six thirds')

    cover = COVER.read_bytes()
    certificate = CERTIFICATE.read_bytes()
    proof = json.loads(gzip.decompress(certificate))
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
            _, labelled, orbits, maximal, thirds = checkpointed_six_frontier(case, args.scoped_checkpoints)
            print(f'{args.case}. {labelled:,} size-six thirds in {orbits:,} orbits. '
                  f'{maximal:,} pass actual-image augmentation and {len(thirds):,} remain.', flush=True)
        first, last = args.indices or (0, len(thirds) - 1)
        if args.indices and last >= len(thirds):
            parser.error(f'The representative indices must be less than {len(thirds):,}')
        if not thirds:
            print(f'{args.case} has no size-{args.size} thirds after the structural rules.', flush=True)
            return
        selected = thirds[first:last + 1]
        fixed = {}
        if args.fixed_third_checkpoints is not None:
            fixed = fixed_third_exclusions(prefix, selected, args.fixed_third_checkpoints,
                                           sha256(certificate).hexdigest())
            for index, lemma in sorted(fixed.items()):
                print(json.dumps(dict(index=first + index, third=selected[index], fixed_proof=lemma)), flush=True)
            print(f'{len(fixed):,} requested size-{args.size} thirds excluded by fixed proofs.', flush=True)
        transfers = {}
        if args.transfer_size_six:
            from six_wire_third_enlargements import six_wire_enlargements

            pending = [index for index in range(len(selected)) if index not in fixed]
            if pending:
                moves = six_wire_enlargements(prefix, [selected[index] for index in pending])
                transfers = {pending[index]: move for index, move in moves.items()}
            for index, (larger, order) in sorted(transfers.items()):
                print(json.dumps(dict(index=first + index, third=selected[index], larger_third=larger,
                                      output_permutation=order)), flush=True)
            print(f'{len(transfers):,} requested size-six thirds transfer to size seven.', flush=True)
        tasks = [(first + index, third) for index, third in enumerate(selected)
                 if index not in transfers and index not in fixed]
        if not tasks:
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
        if args.carry_cut_two or args.project_cut_two:
            image = fastcore.outputs(WIDTH, prefix)
            placements = args.scoped_checkpoints / 'cut-two-placements'
            if args.project_cut_two:
                from d17_cut_two_projection import CutTwoProjection

                transport = CutTwoProjection(bank, counter, image, placements)
            else:
                transport = CutTwoTransport(bank, counter, image, placements)

        @cache
        def sixth_catalogues():
            singleton = sum(edge_bits(9)[edge] for edge in SINGLETON_MATCHING)
            records = [*proof['sixth_templates'], (SINGLETON_PREFIX, [singleton])]
            return replay_catalogues(token, records, 3, 1)

        screen = partial(screen_rich_third, prefix=prefix, counter=counter, mate_screen=mate,
                         choice_screen=choice, header=header, templates=templates, atlas=atlas,
                         mergers=mergers, six_wire_paths=True, retain_fourth=True, sparse_eleven=True,
                         fourth_rewrite_order='lexicographic' if args.size == 5 else 'mask',
                         fourth_symmetries=True, fixed_views=True,
                         catalogue_join=True)
        fresh_screen, alternate_mate = screen, None
        if args.occupancy_join:
            fresh_screen, alternate_mate = occupancy_screen(screen, mate, directory)
        finish = prepare_finish(prefix, counter, choice, templates, atlas, mergers, bank, sixth_catalogues)
        archived = fourth_family_archive().keys() | fourth_preimage_archive().keys() | double_release_archive().keys()
        run = partial(replay_third, prefix=prefix, archived=archived,
                      ordinary=args.ordinary_checkpoints, scoped=args.scoped_checkpoints, screen=screen,
                      fresh_screen=fresh_screen, bank=bank, transport=transport, finish=finish,
                      scope_source='D17 projected scopes' if args.project_cut_two else 'D17 transported scopes',
                      baseline_transport=transport.transport if args.project_cut_two else None,
                      alternate_mate=alternate_mate)
        with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context('fork'),
                                 initializer=prepare_worker, initargs=(run,)) as pool:
            futures = [pool.submit(check_third, task) for task in tasks]
            for future in as_completed(futures):
                print(json.dumps(future.result()), flush=True)
    count_label = 'replayed' if transfers or fixed else 'requested'
    print(f'{args.case} excludes all {len(tasks)} {count_label} size-{args.size} thirds.', flush=True)


if __name__ == '__main__':
    main()
