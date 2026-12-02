"""Rebuild a fixed third's fourth frontier before checking its fifth proofs."""

from argparse import ArgumentParser
from functools import partial
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from d17_cut_four import D17CutBank
from diamond_block_replay import compile_token
from fifth_slice_families import checked_layers
from r0381_sparse_thirds import CERTIFICATE, COVER, HERE, WIDTH, cut_three_symmetry_orders, fastcore
from signed_branch_replay import compile_fiber_counter, cut_three, merge_catalogue, replay_catalogues, screen_rich_third
from signed_fourth_cover import BITS, fourth_scopes, projection_input, screen_fourths


def frontier_digest(fourths):
    """Fingerprint the full residual set independently of enumeration order."""
    rows = sorted(tuple(sorted(tuple(edge) for edge in fourth)) for fourth in fourths)
    if len(set(rows)) != len(rows):
        raise ValueError('The residual list contains duplicate fourths')
    return sha256(json.dumps(rows, separators=(',', ':')).encode()).hexdigest()


def archive_fourths(manifest, directory, source):
    path = directory / source['file']
    raw = path.read_bytes()
    records = json.loads(gzip.decompress(raw) if path.suffix == '.gz' else raw)
    context = records
    for key in source.get('rows', ()):
        context = records
        records = records[key]
    if isinstance(context, dict) and 'case' in context:
        if any(context[field] != manifest[field] for field in ('case', 'third')):
            raise ValueError(f'{path.name} describes another fixed third')
    for row in records:
        if 'require' in source and source['require'] not in row:
            continue
        data = row[source['matching']] if 'matching' in source else row
        fourth, = checked_layers(WIDTH, (data,), 1)
        yield fourth


def check_archive_coverage(manifest, directory):
    """Check the union of the recorded closures against the residual digest."""
    covered = {fourth for source in manifest['archives'] for fourth in archive_fourths(manifest, directory, source)}
    if (len(covered), frontier_digest(covered)) != (manifest['residual_fourths'], manifest['residual_sha256']):
        raise ValueError(f'The archive union of {len(covered):,} fourths differs from the residual frontier')
    print(f'The proof archives cover the complete saved residual of {len(covered):,} fourths.')
    return covered


def check_transfers(manifest):
    from batch_fixed_third_bank import checked_third_scopes
    from r0381_obligation_cover import fixed_image_inclusions, fixed_inclusion_matches, layers_key

    if 'lemma' not in manifest:
        return
    cover = COVER.read_bytes()
    stock = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    if sha256(cover).hexdigest() != stock['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    prefixes = {row['case_id']: layers_key(row['layers']) for row in map(json.loads, cover.splitlines())}
    proof = (*prefixes[manifest['case']], *layers_key((manifest['third'],)))
    lemmas = {proof: manifest['lemma']}
    scopes = list(checked_third_scopes(prefixes, lemmas))
    targets = {layers_key(row['layers'])
               for record in fixed_image_inclusions() if layers_key(record['proof']) == proof
               for row in record['placements']}
    inclusions = fixed_inclusion_matches(targets, lemmas)
    actual = len(scopes), len(inclusions)
    if actual != (manifest['cut_two_placements'], manifest['cut_three_inclusions']):
        raise ValueError(f'The placement and inclusion counts changed to {actual}')
    print(f'Verified {len(scopes)} cut-two placements and {len(inclusions)} strict cut-three inclusions.')


def replay(manifest, directory, checkpoints, *, structural_only=False, archive_directory=None, workers=1,
           occupancy_join=False, project_cut_two=False):
    stock = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    cover = COVER.read_bytes()
    if sha256(cover).hexdigest() != stock['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    case = next(row for row in map(json.loads, cover.splitlines()) if row['case_id'] == manifest['case'])
    prefix = checked_layers(WIDTH, case['layers'], 2)
    third, = checked_layers(WIDTH, (manifest['third'],), 1)
    cache = None if checkpoints is None else checkpoints / 'narrow-replays'
    token = compile_token(directory, replay_cache=cache)
    counter = compile_fiber_counter(directory)
    templates, atlas = replay_catalogues(token, stock['templates'], 2, 1)
    header = projection_input(templates, atlas, require_complete=True)
    mate_screen = directory / 'signed_mate_screen'
    subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'signed_mate_screen.cpp'),
                    '-o', str(mate_screen)], check=True)
    if structural_only:
        image, ordinary, fibers, states = cut_three(prefix, third, counter, rich_slices=True)
        legal, scopes = fourth_scopes(prefix, third, image, ordinary, fibers, fixed_third=True)
        count, _ = screen_fourths(mate_screen, header, states, legal, scopes, count_only=True, fixed_views=True,
                                  symmetries=cut_three_symmetry_orders(image))
        if count != manifest['structural_fourths']:
            raise ValueError(f'Structural fourth count changed to {count:,}')
        print(f'{count:,} normalized fourths enter the projected test.')
        return

    choice_screen = directory / 'matching_atlas_screen'
    subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'matching_atlas_screen.cpp'),
                    '-o', str(choice_screen)], check=True)
    mergers = {k: merge_catalogue(token, k, 1)[:2] for k in (3, 4)}
    bank = D17CutBank(directory) if archive_directory is not None else None
    archived_families = ()
    if bank is not None:
        covered = check_archive_coverage(manifest, archive_directory)
        full_scope = (1 << len(BITS)) - 1
        patterns = frozenset(sum(BITS[edge] for edge in fourth) for fourth in covered)
        archived_families = ((full_scope, patterns),)
    early_scopes = bank
    if project_cut_two:
        from d17_cut_two_projection import CutTwoProjection

        placements = (checkpoints or directory) / 'cut-two-placements'
        projection = CutTwoProjection(bank, counter, fastcore.outputs(WIDTH, prefix), placements)
        early_scopes = SimpleNamespace(fourth_scopes=partial(projection.fourth_scopes, third))

    screen = partial(screen_rich_third, mate_screen=mate_screen)
    if occupancy_join:
        from r0004_size_five_scopes import occupancy_screen

        # The wrapper also reuses completed partitions from the ordinary join.
        screen, _ = occupancy_screen(screen_rich_third, mate_screen, directory)
    count, projected, residual = screen(
        third, archived_families, prefix=prefix, counter=counter, choice_screen=choice_screen,
        header=header, templates=templates, atlas=atlas, mergers=mergers, sparse_eleven=True,
        fourth_symmetries=True, fixed_views=True, fixed_third=True, checkpoint_dir=checkpoints,
        early_cut_bank=early_scopes, checkpoint_workers=workers,
    )
    if bank is not None:
        if residual:
            raise ValueError(f'{len(residual):,} fourth matchings lack archived exclusions, including {min(residual)}')
        print(f'{count:,} normalized fourths, {projected:,} after projection. '
              'Every projected fourth passes to an archived exclusion or is excluded by the cut-four views.')
        return

    actual = count, projected, len(residual), frontier_digest(residual)
    fields = ('structural_fourths', 'projected_fourths', 'residual_fourths', 'residual_sha256')
    expected = tuple(manifest[name] for name in fields)
    if actual != expected:
        raise ValueError(f'The checked fourth frontier changed to {actual}')
    print(f'{count:,} normalized fourths, {projected:,} after projection, {len(residual):,} after cut-four views.')
    print(f'Residual digest {actual[-1]}')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('--fourth-checkpoints', type=Path)
    parser.add_argument('--fourth-workers', type=int, default=1)
    parser.add_argument('--occupancy-join', action='store_true',
                        help='use the equivalent occupancy join for new fourth partitions')
    parser.add_argument('--project-cut-two', action='store_true',
                        help='also reuse D(17) images projected from the common two-layer prefix')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--structural-only', action='store_true')
    mode.add_argument('--archives-only', action='store_true')
    mode.add_argument('--d17-scopes', action='store_true',
                      help='use checked D(17) hit scopes and check the remaining fourths against the archives')
    args = parser.parse_args()
    if args.fourth_workers < 1:
        parser.error('at least one fourth worker is required')
    if args.fourth_workers > 1 and args.fourth_checkpoints is None:
        parser.error('multiple fourth workers require a checkpoint directory')
    if args.project_cut_two and not args.d17_scopes:
        parser.error('--project-cut-two requires --d17-scopes')
    manifest = json.loads(args.manifest.read_bytes())
    if args.archives_only:
        check_archive_coverage(manifest, args.manifest.parent)
        check_transfers(manifest)
        return
    with TemporaryDirectory(prefix='d18-fourth-frontier-') as tmp:
        replay(manifest, Path(tmp), args.fourth_checkpoints, structural_only=args.structural_only,
               archive_directory=args.manifest.parent if args.d17_scopes else None,
               workers=args.fourth_workers, occupancy_join=args.occupancy_join,
               project_cut_two=args.project_cut_two)


if __name__ == '__main__':
    main()
