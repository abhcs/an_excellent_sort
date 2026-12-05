#!/usr/bin/env python3
"""Measure the reuse of narrow fourth catalogues on checked eighteen-wire placements."""

from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory, TemporaryFile

from cut_three_sparse_images import checked_images, compile_visitor
from d17_cut_four import D17CutBank, SignedImageBank
from fourth_catalogue_join import accepts_fourth, place_catalogue, prune_catalogues
from narrow_fourth_catalogue import BITS as NARROW_BITS, FIRST, SECOND_LAYERS, WIDTH as NARROW_WIDTH, fourth_catalogue
from preparation_comparisons import minimal_scopes
from r0381_obligation_cover import COVER, IDENTITY, fastcore, layers_key
from r0381_sparse_thirds import CERTIFICATE, cut_three_symmetry_orders
from signed_branch_replay import compile_fiber_counter, replay_catalogues
from signed_fourth_cover import (
    BITS, edges_in, first_native_signed_fiber, prepare_fourth_list, projection_input, projection_request,
)
from sparse_fourth_image_counts import checked_count_scopes, template_scope
from sparse_fourth_slots import fourth_frontier
from sparse_third_projections import write_records


EDGES = tuple(BITS)
INDICES = {edge: index for index, edge in enumerate(EDGES)}
EMPTY_ATLAS = '1\n0 1 0\n0\n'


def routes(second, order, symmetries):
    """Map wide edges in each placed scope to the corresponding narrow pair bits."""
    active = template_scope(len(order), second)
    tables = set()
    for symmetry in (IDENTITY, *symmetries):
        place = tuple(symmetry[wire] for wire in order)
        bits = [0] * len(BITS)
        for a, b in active:
            edge = tuple(sorted((place[a], place[b])))
            bits[INDICES[edge]] = NARROW_BITS[a, b]
        tables.add(tuple(bits))
    return tuple(sorted(tables))


def matching_masks(matchings):
    return {sum(NARROW_BITS[edge] for edge in matching) for matching in matchings}


def checked_placements(visitor, image, bank):
    """Find additional placements of the three narrow preparations."""
    placements = set()

    def check(real, fixed, fiber):
        if real.bit_count() != bank.width or real & fixed or (real | fixed) >> len(IDENTITY):
            raise ValueError('Invalid signed fibre in the eighteen-wire placement')
        if fiber & 1 and fiber >> ((1 << bank.width) - 1) & 1:
            hit = bank.match_signed_fiber(image, real, fixed, fiber)
            if hit is not None:
                (second, _, _, order), _ = hit
                placements.add((second, order))
        return None

    first_native_signed_fiber(visitor, image, bank.width, bank.library.minimum, check)
    return placements


def count_projections(screen, legal, scopes, symmetries, tables, basic, refined, joined, *, replay=None):
    """Stream exact structural fourths from the existing native enumerator."""
    request = projection_request(EMPTY_ATLAS, (), INDICES)
    print(len(legal), *(INDICES[edge] for edge in sorted(legal)), file=request)
    print(len(scopes), file=request)
    for scope, minimum in scopes:
        print(scope.bit_count(), minimum, *edges_in(scope), file=request)
    if symmetries:
        print('0\n0\n0\n0', file=request)  # conflicts, triples, augmentations, slices
        print(len(symmetries), file=request)
        for order in symmetries:
            print(*order, file=request)

    total = basic_count = refined_count = joint_count = 0
    reported = None
    replayed = 0
    batch = []

    def flush():
        nonlocal replayed
        if batch:
            replayed += sum(replay(batch))
            batch.clear()

    with TemporaryFile() as stream:
        stream.write(request.getvalue().encode())
        stream.seek(0)
        with subprocess.Popen([str(screen)], stdin=stream, stdout=subprocess.PIPE) as process:
            for line in process.stdout:
                if line.startswith(b'm ') and reported is None:
                    chosen = tuple(map(int, line.split()[1:]))
                    projections = tuple(sum(table[edge] for edge in chosen) for table in tables)
                    total += 1
                    if all(pattern in basic for pattern in projections):
                        basic_count += 1
                        if all(pattern in refined for pattern in projections):
                            refined_count += 1
                            if not joined or accepts_fourth(sum(1 << edge for edge in chosen), joined):
                                joint_count += 1
                                if replay is not None:
                                    batch.append(tuple(EDGES[index] for index in chosen))
                                    if len(batch) == 8192:
                                        flush()
                elif line.startswith(b'c ') and reported is None:
                    reported = int(line.split()[1])
                else:
                    raise ValueError('Invalid matching census output')
            if process.wait():
                raise RuntimeError('The native fourth census failed')
    if total != reported:
        raise ValueError('The census did not enumerate the entire structural frontier')
    flush()
    return total, basic_count, refined_count, joint_count, replayed


def join_header(directory, replay_cache):
    from diamond_block_replay import compile_token

    stock = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    if sha256(COVER.read_bytes()).hexdigest() != stock['cover_sha256']:
        raise ValueError('The nine-wire atlas belongs to another two-layer cover')
    token = compile_token(directory, replay_cache=replay_cache)
    templates, atlas = replay_catalogues(token, stock['templates'], 2, 1)
    return projection_input(templates, atlas, require_complete=True)


def census(images, controls, *, replay_five, join_placements, projected_join=False, replay_cache=None):
    placements = checked_images(images)
    counts = checked_count_scopes([images])
    catalogues = {}
    with TemporaryDirectory(prefix='d18-wide-fourth-catalogue-') as temporary:
        directory = Path(temporary)
        screen = directory / 'signed_mate_screen'
        source = Path(__file__).with_name('signed_mate_screen.cpp')
        subprocess.run(['c++', '-O3', '-std=c++17', str(source), '-o', str(screen)], check=True)
        visitor = compile_visitor(directory)
        counter = compile_fiber_counter(directory)
        bank = D17CutBank(directory)
        header = join_header(directory, replay_cache) if projected_join else None
        if join_placements:
            templates = {second: fastcore.outputs(NARROW_WIDTH, (FIRST, second)) for second in SECOND_LAYERS}
            placement_bank = SignedImageBank(bank.search, templates, NARROW_WIDTH, None,
                                             min(map(len, templates.values())), budget=-1)

        def catalogue(second):
            if second not in catalogues:
                basic, _ = fourth_catalogue(second, bank)
                refined = fourth_catalogue(second, bank, replay_five=True)[0] if replay_five else basic
                catalogues[second] = matching_masks(basic), matching_masks(refined), refined
            return catalogues[second]

        for control in controls:
            layers = layers_key(control['layers'])
            row = placements[layers]
            width, order = row['width'], tuple(row['order'])
            second = layers_key((row['second'],))[0]
            if width != NARROW_WIDTH or len(second) != 2:
                raise ValueError('A control lacks a checked two-by-two eleven-wire placement')
            basic, refined, _ = catalogue(second)

            frontier = fourth_frontier(layers[:2], layers[2], visitor, counter, bank)
            symmetries = cut_three_symmetry_orders(frontier.image)
            tables = routes(second, order, symmetries)
            ambient = sum(BITS[edge] for edge in frontier.legal)
            scopes = (*frontier.counts, *((scope, 1) for scope in frontier.direct_hits),
                      *((scope & ambient, bound) for scope, bound in counts[layers]))
            factors = set()
            if join_placements:
                copies = checked_placements(visitor, frontier.image, placement_bank)
                copies.add((second, order))
                for template, placement in copies:
                    matchings = catalogue(template)[2]
                    for symmetry in (IDENTITY, *symmetries):
                        placed = tuple(symmetry[wire] for wire in placement)
                        factors.add(place_catalogue(template, placed, matchings))
            factors = sorted(factors, key=lambda factor: (factor.scope, sorted(factor.patterns)))
            joined = prune_catalogues(factors)
            replay = (prepare_fourth_list(screen, header, frontier.states, eleven_slices=frontier.eleven)
                      if projected_join else None)
            before, after, refined_after, joint_after, projected_after = count_projections(
                screen, frontier.legal, minimal_scopes(scopes, symmetries),
                symmetries, tables, basic, refined, joined, replay=replay)
            if before != control['fourths_after']:
                raise ValueError('The streamed census disagrees with the structural control')
            record = dict(layers=layers, second=second, placements=len(tables), before=before,
                          after=after, after_five=refined_after)
            if join_placements:
                record.update(after_join=joint_after, factor_sizes=[len(factor.patterns) for factor in factors],
                              supported_sizes=[len(factor.patterns) for factor in joined])
            if projected_join:
                record['after_projected_join'] = projected_after
            yield record


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--images', type=Path, required=True, help='checked signed cut-three placements')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--controls', type=Path, help='census with scoped comparison bounds')
    mode.add_argument('--proof', type=Path, help='replay an archive of completed fixed thirds')
    parser.add_argument('--replay-five', action='store_true', help='also use the five-layer catalogue refinement')
    parser.add_argument('--join-placements', action='store_true', help='discover and combine overlapping placements')
    parser.add_argument('--projected-join', action='store_true', help='replay the checked nine-wire atlas on the survivors')
    parser.add_argument('--replay-cache', type=Path, help='reuse checked nine-wire atlas receipts')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    proof = None
    if args.proof:
        proof = json.loads(args.proof.read_bytes())
        if not proof or any(row.get('after_projected_join') != 0 for row in proof):
            parser.error('A proof archive must contain only completed projected joins')
        controls = [dict(layers=row['layers'], fourths_after=row['before']) for row in proof]
    else:
        controls = json.loads(args.controls.read_bytes())

    rows = []
    for row in census(args.images, controls, replay_five=args.replay_five, join_placements=args.join_placements,
                      projected_join=args.projected_join or proof is not None, replay_cache=args.replay_cache):
        rows.append(row)
        print(row['layers'][2], *(row[key] for key in
              ('placements', 'before', 'after', 'after_five', 'after_join', 'after_projected_join') if key in row), flush=True)
    if proof is not None and json.loads(json.dumps(rows)) != proof:
        raise ValueError('The projected-join replay disagrees with the archived proof')
    if args.output:
        write_records(args.output, rows)


if __name__ == '__main__':
    main()
