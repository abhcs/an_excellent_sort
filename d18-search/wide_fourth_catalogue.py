#!/usr/bin/env python3
"""Measure the reuse of narrow fourth catalogues on checked eighteen-wire placements."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
from io import StringIO
from itertools import combinations
import json
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile, TemporaryDirectory, TemporaryFile

from cut_three_sparse_images import checked_images, compile_visitor
from d17_cut_four import D17CutBank, SignedImageBank
from fourth_catalogue_join import accepts_fourth, place_catalogue, prune_catalogues
from narrow_fourth_catalogue import (
    BITS as NARROW_BITS, FIRST, SECOND_LAYERS, WIDTH as NARROW_WIDTH, catalogue_cache, replay_catalogue,
)
from preparation_comparisons import minimal_scopes
from r0381_obligation_cover import COVER, IDENTITY, fastcore, layers_key
from r0381_sparse_thirds import CERTIFICATE, cut_three_symmetry_orders, image_lookup
from signed_branch_replay import compile_fiber_counter, replay_catalogues
from signed_fourth_cover import (
    BITS, edges_in, first_native_signed_fiber, prepare_fourth_list, projection_input, projection_request,
)
from sparse_fourth_image_counts import template_scope, witness_count_scope
from sparse_merger_scopes import require_sparse_suffix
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


def write_anchored_input(request, legal, scopes, symmetries, factors):
    """Serialize the legal graph and placed rows for the native matching checks."""
    print(len(legal), *(INDICES[edge] for edge in sorted(legal)), file=request)
    print(len(scopes), file=request)
    for scope, minimum in scopes:
        print(scope.bit_count(), minimum, *edges_in(scope), file=request)
    print(len(symmetries), file=request)
    for order in symmetries:
        print(*(INDICES[tuple(sorted((order[a], order[b])))] for a, b in EDGES), file=request)
    print(len(factors), file=request)
    for scope, patterns in factors:
        print(scope.bit_count(), len(patterns), *edges_in(scope), file=request)
        for pattern in sorted(patterns):
            print(pattern.bit_count(), *edges_in(pattern), file=request)


def count_anchored(screen, legal, scopes, symmetries, factors, replay, *, guards=None):
    """Fix an allowed narrow projection and search only its wide extensions."""
    request = StringIO()
    write_anchored_input(request, legal, scopes, symmetries, factors)
    command = [str(screen)]
    if replay is None:
        command.append('--count')
    if guards is not None:
        command.append('--fourth-guards')
        frequency = Counter(pair for required, _ in guards for pair in combinations(edges_in(required), 2))
        print(len(guards), file=request)
        for required, extensions in guards:
            trigger = tuple(edges_in(required))
            anchor, partner = (min(combinations(trigger, 2), key=frequency.__getitem__)
                               if len(trigger) > 1 else (trigger[0], len(EDGES)))
            print(anchor, partner, len(trigger), extensions.bit_count(), *trigger, *edges_in(extensions), file=request)
    batch = []
    streamed = survivors = 0
    census = None

    def flush():
        nonlocal survivors
        if batch:
            survivors += sum(replay(batch))
            batch.clear()

    with TemporaryFile() as stream:
        stream.write(request.getvalue().encode())
        stream.seek(0)
        with subprocess.Popen(command, stdin=stream, stdout=subprocess.PIPE) as process:
            for line in process.stdout:
                if line.startswith(b'm ') and census is None and replay is not None:
                    batch.append(tuple(EDGES[int(edge)] for edge in line.split()[1:]))
                    streamed += 1
                    if len(batch) == 8192:
                        flush()
                elif line.startswith(b'c ') and census is None:
                    census = tuple(map(int, line.split()[1:]))
                else:
                    raise ValueError('Invalid anchored matching census output')
            if process.wait():
                raise RuntimeError('The anchored matching search failed')
    fields = 4 if guards is None else 5
    if census is None or len(census) != fields or (replay is not None and streamed != census[0]):
        raise ValueError('The anchored matching census did not report all requested fourths')
    flush()
    return (*census, survivors)


def checked_nine_catalogues(directory, replay_cache):
    from diamond_block_replay import compile_token

    stock = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    if sha256(COVER.read_bytes()).hexdigest() != stock['cover_sha256']:
        raise ValueError('The nine-wire atlas belongs to another two-layer cover')
    token = compile_token(directory, replay_cache=replay_cache)
    return replay_catalogues(token, stock['templates'], 2, 1)


def census(images, controls, *, replay_five, join_placements, projected_join=False, replay_cache=None,
           anchored=False, retained_fourths=None, fifth_pair_rules=None, force_donors=None,
           fourth_preimages=None):
    if retained_fourths is not None and not projected_join:
        raise ValueError('Retaining fourths requires a projected-join replay')
    fifth_guarded = fifth_pair_rules is not None or force_donors is not None
    guarded = fifth_guarded or fourth_preimages is not None
    if guarded and not anchored:
        raise ValueError('Fourth guards require anchored fourth enumeration')
    require_sparse_suffix(6)
    placements = {}
    counts = defaultdict(set)
    requested = {layers_key(control['layers']) for control in controls}
    for path in images:
        for layers, row in checked_images(path, requested=requested).items():
            placements.setdefault(layers, row)
            counts[layers].add(witness_count_scope(row))
    catalogues = {}
    shared_catalogues = catalogue_cache(replay_cache) if replay_cache is not None else None
    with TemporaryDirectory(prefix='d18-wide-fourth-catalogue-') as temporary:
        directory = Path(temporary)
        screen = directory / 'signed_mate_screen'
        source = Path(__file__).with_name('signed_mate_screen.cpp')
        subprocess.run(['c++', '-O3', '-std=c++17', str(source), '-o', str(screen)], check=True)
        if anchored:
            anchored_screen = directory / 'projected_fourth_screen'
            anchor_source = source.with_name('projected_fourth_screen.cpp')
            subprocess.run(['c++', '-O3', '-std=c++17', str(anchor_source), '-o', str(anchored_screen)], check=True)
        visitor = compile_visitor(directory)
        counter = compile_fiber_counter(directory)
        bank = D17CutBank(directory)
        if fourth_preimages is not None:
            from fourth_preimage_families import anchored_preimage_requirements, checked_portable_preimages

            preimages = checked_portable_preimages(fourth_preimages, bank.images)
        if projected_join or fifth_pair_rules is not None:
            nine_templates, nine_atlas = checked_nine_catalogues(directory, replay_cache)
        header = projection_input(nine_templates, nine_atlas, require_complete=True) if projected_join else None
        if join_placements or fifth_guarded:
            templates = {second: fastcore.outputs(NARROW_WIDTH, (FIRST, second)) for second in SECOND_LAYERS}
            placement_bank = SignedImageBank(bank.search, templates, NARROW_WIDTH, None,
                                             min(map(len, templates.values())), budget=-1)
        if fifth_guarded:
            from conditional_fifth_catalogue import FifthCatalogues, checked_families
            from fifth_pair_incompatibilities import FifthPairIncompatibilities
            from fifth_preimage_guards import forced_edge_guards, fourth_guards

            conditional = FifthCatalogues(bank, replay_cache=replay_cache)
            if fifth_pair_rules is not None:
                pair_rules = FifthPairIncompatibilities(fifth_pair_rules, nine_atlas, conditional)
                locate = image_lookup(nine_templates, allow_missing=True)

        def catalogue(second):
            if second not in catalogues:
                basic, _ = replay_catalogue(second, bank, cache=shared_catalogues)
                refined = (replay_catalogue(second, bank, replay_five=True, cache=shared_catalogues)[0]
                           if replay_five else basic)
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
            if join_placements or anchored:
                copies = checked_placements(visitor, frontier.image, placement_bank) if join_placements else set()
                copies.add((second, order))
                for template, placement in copies:
                    matchings = catalogue(template)[2]
                    for symmetry in (IDENTITY, *symmetries):
                        placed = tuple(symmetry[wire] for wire in placement)
                        factors.add(place_catalogue(template, placed, matchings))
            factors = sorted(factors, key=lambda factor: (factor.scope, sorted(factor.patterns)))
            joined = prune_catalogues(factors)
            check = (prepare_fourth_list(screen, header, frontier.states, eleven_slices=frontier.eleven)
                     if projected_join else None)
            replay = check
            remaining_fourths = []
            if retained_fourths is not None:
                def retain_survivors(batch):
                    flags = check(batch)
                    remaining_fourths.extend(fourth for fourth, flag in zip(batch, flags, strict=True) if flag)
                    return flags

                replay = retain_survivors

            record = dict(layers=layers, second=second, placements=len(tables))
            guards = set()
            if fourth_preimages is not None:
                hits, guards = anchored_preimage_requirements(preimages.get(layers, ()), ambient)
                scopes = (*scopes, *hits)
                record.update(fourth_preimage_hits=len(hits), fourth_preimage_guards=len(guards))
            bounds = minimal_scopes(scopes, symmetries)
            if anchored:
                if fifth_guarded:
                    checked = tuple(checked_families(frontier.image, row, visitor, placement_bank))
                    previous = len(guards)
                    if fifth_pair_rules is not None:
                        guards.update(fourth_guards(checked, pair_rules, conditional, ambient,
                                                   states=frontier.states, locate=locate))
                    if force_donors is not None:
                        forced = forced_edge_guards(checked, force_donors.get(layers, ()), conditional, ambient)
                        record['forced_edge_guards'] = len(forced)
                        guards.update(forced)
                    record['fifth_guards'] = len(guards) - previous
                guards = tuple(sorted(guards)) if guarded else None
                count, nodes, anchors, capacity_refutations, *other, projected_after = count_anchored(
                    anchored_screen, frontier.legal, bounds, symmetries, joined, replay, guards=guards)
                expected = control.get('after_catalogues')
                if expected is None and join_placements and replay_five:
                    expected = control.get('after_join')
                if guards is None and expected is not None and count != expected:
                    raise ValueError('The anchored search disagrees with the checked catalogue census')
                if guards is not None:
                    if expected is not None and count > expected:
                        raise ValueError('Fourth guards increased the anchored census')
                    record['guard_refutations'] = other[0]
                record.update(after_catalogues=count, search_nodes=nodes, anchor_projections=anchors,
                              capacity_refutations=capacity_refutations)
            else:
                before, after, refined_after, joint_after, projected_after = count_projections(
                    screen, frontier.legal, bounds, symmetries, tables, basic, refined, joined, replay=replay)
                if before != control['fourths_after']:
                    raise ValueError('The streamed census disagrees with the structural control')
                record.update(before=before, after=after, after_five=refined_after)
                if join_placements:
                    record['after_join'] = joint_after
            if join_placements:
                record.update(factor_sizes=[len(factor.patterns) for factor in factors],
                              supported_sizes=[len(factor.patterns) for factor in joined])
            if projected_join:
                record['after_projected_join'] = projected_after
            if retained_fourths is not None:
                retained_fourths(layers, remaining_fourths)
            yield record


def save_results(path, rows):
    with NamedTemporaryFile(dir=path.parent, suffix=path.suffix, delete=False) as stream:
        temporary = Path(stream.name)
    try:
        write_records(temporary, rows)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--images', type=Path, action='append', required=True, help='checked signed cut-three placements')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--controls', type=Path, help='census with scoped comparison bounds')
    mode.add_argument('--proof', type=Path, help='replay an archive of completed fixed thirds')
    parser.add_argument('--replay-five', action='store_true', help='also use the five-layer catalogue refinement')
    parser.add_argument('--join-placements', action='store_true', help='discover and combine overlapping placements')
    parser.add_argument('--anchored', action='store_true', help='branch on a checked narrow projection first')
    parser.add_argument('--fifth-pair-rules', type=Path, help='turn checked fifth pairs into fourth-layer guards')
    parser.add_argument('--fifth-force-donors', type=Path, help='learn two-wire fifth guards from these fourths')
    parser.add_argument('--fourth-preimages', type=Path, help='apply checked six-layer preimage proofs early')
    parser.add_argument('--projected-join', action='store_true', help='replay the checked nine-wire atlas on the survivors')
    parser.add_argument('--replay-cache', type=Path, help='reuse checked nine-wire and eleven-wire catalogue results')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--surviving-fourths', type=Path, help='save fourths still open after the projected join')
    args = parser.parse_args()
    if (args.fifth_pair_rules or args.fifth_force_donors or args.fourth_preimages) and not args.anchored:
        parser.error('Fourth guards require --anchored')
    if args.surviving_fourths and not (args.projected_join or args.proof):
        parser.error('--surviving-fourths requires a projected-join replay')
    if args.surviving_fourths and args.output and args.output.resolve() == args.surviving_fourths.resolve():
        parser.error('Census counts and surviving fourths need separate output paths')
    proof = None
    if args.proof:
        proof = json.loads(args.proof.read_bytes())
        if not proof or any(row.get('after_projected_join') != 0 for row in proof):
            parser.error('A proof archive must contain only completed projected joins')
        controls = (proof if args.anchored else
                    [dict(layers=row['layers'], fourths_after=row['before']) for row in proof])
    else:
        controls = json.loads(args.controls.read_bytes())

    donors = None
    if args.fifth_force_donors is not None:
        from fifth_slice_families import checked_layers
        from sparse_third_projections import read_records

        donors = {}
        for record in read_records(args.fifth_force_donors):
            layers = checked_layers(len(IDENTITY), record['layers'], 3)
            fourths = tuple(checked_layers(len(IDENTITY), (fourth,), 1)[0] for fourth in record['fourths'])
            if layers in donors or len(set(fourths)) != len(fourths):
                raise ValueError('The donor archive repeats a prefix or fourth')
            donors[layers] = fourths

    residuals = []

    def retain(layers, fourths):
        residuals.append(dict(layers=layers, fourths=fourths))
        save_results(args.surviving_fourths, residuals)

    rows = []
    for row in census(args.images, controls, replay_five=args.replay_five, join_placements=args.join_placements,
                      projected_join=args.projected_join or proof is not None, replay_cache=args.replay_cache,
                      anchored=args.anchored, retained_fourths=retain if args.surviving_fourths else None,
                      fifth_pair_rules=args.fifth_pair_rules, force_donors=donors, fourth_preimages=args.fourth_preimages):
        rows.append(row)
        if args.output and proof is None:
            save_results(args.output, rows)
        print(row['layers'][2], *(row[key] for key in
              ('placements', 'before', 'after', 'after_five', 'after_join', 'after_catalogues',
               'search_nodes', 'anchor_projections', 'capacity_refutations', 'fifth_guards', 'forced_edge_guards',
               'fourth_preimage_hits', 'fourth_preimage_guards', 'guard_refutations', 'after_projected_join')
              if key in row), flush=True)
    if proof is not None:
        metrics = {'search_nodes', 'anchor_projections', 'capacity_refutations', 'guard_refutations'}
        def conclusions(records):
            return [{key: value for key, value in row.items() if key not in metrics} for row in records]

        if conclusions(json.loads(json.dumps(rows))) != conclusions(proof):
            raise ValueError('The projected-join replay disagrees with the archived proof')
        if args.output:
            save_results(args.output, rows)


if __name__ == '__main__':
    main()
