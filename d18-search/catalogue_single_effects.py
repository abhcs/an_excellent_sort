"""Refute singleton projections of portable third-matching supports."""

from argparse import ArgumentParser
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from balanced_eleven_views import comparison_scopes, product_views
from catalogue_third_families import archived_families, checked_families, checked_source, portable_supports
from conditional_fifth_catalogue import ConditionalScreen, FifthCatalogues, checked_families as fifth_placements
from cut_three_sparse_images import sparse_two_layer_images
from d17_cut_four import D17CutBank, SignedImageBank, unordered_pairs
from d17_mixed_catalogues import compile_mixed_screen
from fourth_catalogue_join import place_catalogue
from preparation_comparisons import minimal_scopes
from projected_catalogue_cover import NARROW, narrow_catalogues, signed_lifts
from r0381_block_merger import compile_fiber_counter
from r0381_obligation_cover import WIDTH, fastcore, prefix_image
from r0381_sparse_thirds import (
    cut_three_symmetry_orders, generators, image_lookup, read_enumerated_matchings, signed_views, validate_generators,
)
from signed_branch_replay import VIEW_COUNTS, bounded_join_flags, write_bounded_views
from signed_fourth_cover import (
    BITS, image_slices, load_fiber_visitor, prepare_fourth_list, projection_input, screen_fourths,
)
from sparse_third_projections import read_records
from wide_fourth_catalogue import checked_nine_catalogues, checked_placements, save_results


def compact_signed_group(width, image):
    """Check the action on the real wires before extending it to padding."""
    group, complete = fastcore.automorphisms(image, width, maxg=3000, budget=1_200_000)
    if not complete:
        return ()
    # Allow two assignments to the padding so a compact dual extends to a
    # global dual of the padded image. Only the compact action is used below.
    padding = tuple(range(width, WIDTH))
    high = sum(1 << wire for wire in padding)
    padded = set(image) | {word | high for word in image}
    extended = {(tuple(order) + padding, dual) for order, dual in group}
    validate_generators(padded, generators(extended), extended)
    return group


def unordered_edge_orbits(width, image):
    """Replay compact signed symmetries before quotienting the repair edges."""
    unordered = unordered_pairs(width, image)
    group = compact_signed_group(width, image)
    if not group:
        return tuple((edge, (edge,)) for edge in sorted(unordered))
    pending = set(unordered)
    result = []
    for a, b in sorted(unordered):
        if (a, b) not in pending:
            continue
        orbit = {tuple(sorted((order[a], order[b]))) for order, _ in group}
        if not orbit <= pending or (a, b) not in orbit:
            raise ValueError('Invalid orbit of unordered comparison edges')
        result.append(((a, b), tuple(sorted(orbit))))
        pending.difference_update(orbit)
    return tuple(result)


class SevenLayerScreen:
    def __init__(self, directory, replay_cache):
        self.counter = compile_fiber_counter(directory)
        self.visitor = load_fiber_visitor(self.counter)
        self.bank = D17CutBank(directory)
        self.screen = directory / 'signed_mate_screen'
        source = Path(__file__).with_name('signed_mate_screen.cpp')
        subprocess.run(['c++', '-O3', '-std=c++17', str(source), '-o', str(self.screen)], check=True)
        templates, self.atlas = checked_nine_catalogues(directory, replay_cache)
        self.header = projection_input(templates, self.atlas, require_complete=True)
        self.locate = image_lookup(templates, allow_missing=True)
        self.mixed = compile_mixed_screen(directory)
        self.fifths = FifthCatalogues(self.bank, replay_cache)
        self.catalogue = narrow_catalogues(self.bank, replay_cache)
        images = {second: image for second, image in sparse_two_layer_images(NARROW, 2).items() if len(second) == 2}
        self.placements = SignedImageBank(self.bank.search, images, NARROW, None,
                                          min(map(len, images.values())), budget=-1)

    def fifth_problems(self, width, fourths, states, placements):
        routed = {}
        for fourth, _ in fourths:
            narrow = self.fifths.views(fourth, placements)
            if all(self.fifths.rows[ref] for ref, _ in narrow):
                routed[fourth] = narrow
        if not routed:
            return None, []
        mixture = ConditionalScreen(self.mixed, self.atlas, self.fifths, routed)
        jobs = []
        for fourth, output in fourths:
            if fourth not in routed:
                continue
            views = mixture.routed_views(fourth, 0)
            for ref, order in signed_views(fourth, states, self.locate):
                unused = tuple(wire for wire in range(WIDTH) if wire not in order)
                views.add((ref, order + unused[:NARROW - 9]))
            chosen = sorted(views, key=lambda row: (len(mixture.atlas[row[0]][1]), row))[:VIEW_COUNTS[-1]]
            # Use every unordered pair. The compact image need not be a
            # full comparator-prefix image.
            legal = sorted(unordered_pairs(width, output))
            jobs.append((output, chosen, legal))
        return mixture, jobs

    @staticmethod
    def fifth_request(mixture, jobs):
        request = StringIO()
        request.write(mixture.header)
        for index, (_, views, legal) in enumerate(jobs):
            write_bounded_views(request, index, views, mixture.atlas, legal)
        return request

    def fourths_with_fifths(self, width, fourths, states, placements):
        mixture, jobs = self.fifth_problems(width, fourths, states, placements)
        return sum(bounded_join_flags(self.mixed, self.fifth_request(mixture, jobs), len(jobs))) if jobs else 0

    def check_cut_five(self, width, fourths, states, placements, proved_tails):
        mixture, jobs = self.fifth_problems(width, fourths, states, placements)
        flags = bounded_join_flags(self.mixed, self.fifth_request(mixture, jobs), len(jobs)) if jobs else ()
        live = [job for job, flag in zip(jobs, flags, strict=True) if flag]
        result = dict(after_join=len(live), fifths=0, after_cut_five=0)
        if proved_tails is not None:
            result['after_exact_tail'] = 0
        for start in range(0, len(live), 8):
            batch = live[start:start + 8]
            request = self.fifth_request(mixture, batch)
            replay = subprocess.run([str(self.mixed), '--choice-enumerate'], input=request.getvalue(),
                                    text=True, capture_output=True, check=True)
            rows = read_enumerated_matchings(replay.stdout, len(batch))
            for (output, _, _), fifths in zip(batch, rows, strict=True):
                result['fifths'] += len(fifths)
                for fifth in self.bank.screen_fifths(self.counter, output, fifths):
                    image = fastcore.apply_layer(width, output, fifth)
                    if self.bank.fifth_tail_witness(self.counter, image) is not None:
                        continue
                    result['after_cut_five'] += 1
                    if proved_tails is not None and proved_tails.match_signed_fiber(
                            image, (1 << width) - 1, 0, sum(1 << word for word in image)) is None:
                        result['after_exact_tail'] += 1
        return result

    def replay_preset_fourths(self, fourths, states, eleven, scopes, orders):
        """Replay a proved matching cover after the comparison and symmetry screens."""
        seen = set()
        candidates = []
        total = 0
        for fourth in fourths:
            total += 1
            mask = sum(BITS[edge] for edge in fourth)
            if mask in seen:
                continue
            seen.add(mask)
            seen.update(sum(BITS[tuple(sorted((order[a], order[b])))] for a, b in fourth)
                        for order in orders)
            if all((mask & scope).bit_count() >= minimum for scope, minimum in scopes):
                candidates.append(fourth)
        if not candidates:
            return total, 0, []
        check = prepare_fourth_list(self.screen, self.header, states, eleven_slices=eleven)
        surviving = [fourth for fourth, keep in zip(candidates, check(candidates), strict=True) if keep]
        return total, len(candidates), surviving

    def screen_image(self, width, image, *, tail_limit, accept_fourth=None, check_cut_five=False,
                     compact_symmetry=False, proved_tails=None, preset_fourths=None, extra_scopes=()):
        """Prove seven-layer impossibility when the necessary tests leave no fourth."""
        if not NARROW <= width <= 14 or not image or max(image) >= 1 << width:
            raise ValueError('Expected a nonempty compact image on eleven to fourteen wires')
        if proved_tails is not None and (not check_cut_five or proved_tails.width != width):
            raise ValueError('The exact tails must use the compact width and the cut-five screen')
        legal = unordered_pairs(width, image)
        nine = tuple(image_slices(self.counter, image, maximum=4))
        states = tuple(row[2] for row in nine)
        eleven = product_views(self.visitor, image)
        scopes = list(extra_scopes)
        scopes.extend(comparison_scopes(eleven, legal))
        for real, sorted_pairs, _ in nine:
            if len(sorted_pairs) >= 3:
                continue
            scope = sum(BITS[a, b] for a, b in legal if (a, b) not in sorted_pairs
                        and real >> a & 1 and real >> b & 1)
            scopes.append((scope, 3 - len(sorted_pairs)))
        scopes.extend((scope, 1) for scope in self.bank.fourth_scopes(self.counter, image, legal))
        if compact_symmetry:
            padding = tuple(range(width, WIDTH))
            orders = tuple(sorted({tuple(order) + padding for order, _ in compact_signed_group(width, image)}
                                  - {tuple(range(WIDTH))}))
        else:
            orders = cut_three_symmetry_orders(image)
        scopes = minimal_scopes(scopes, orders)
        if any(scope.bit_count() < minimum for scope, minimum in scopes):
            result = dict(fourths=0, nine=0, eleven=0, after_cut_six=0, after_join=0)
            if check_cut_five:
                result.update(fifths=0, after_cut_five=0)
            if proved_tails is not None:
                result['after_exact_tail'] = 0
            if compact_symmetry:
                result['compact_symmetry'] = True
            return result
        if preset_fourths is not None:
            total, count, fourths = self.replay_preset_fourths(preset_fourths(legal), states, eleven, scopes, orders)
        else:
            count, fourths = screen_fourths(self.screen, self.header, states, legal, scopes, catalogue_join=True,
                                            fixed_views=True, eleven_slices=eleven, symmetries=orders)
            if not scopes and prepare_fourth_list(self.screen, self.header, states, eleven_slices=eleven)([()])[0]:
                fourths.append(())
                count += 1
        copies = checked_placements(self.visitor, image, self.placements) if fourths else set()
        copies |= {(second, tuple(order[v] for v in physical)) for second, physical in copies for order in orders}
        factors = {place_catalogue(second, order, self.catalogue(second)[0]) for second, order in copies}
        factors = sorted(factors, key=lambda factor: len(factor.patterns))
        retained = []
        for fourth in fourths:
            mask = sum(BITS[edge] for edge in fourth)
            if all((mask & scope) in patterns for scope, patterns in factors):
                retained.append(fourth)
        result = dict(fourths=count, nine=len(fourths), eleven=len(retained), after_cut_six=None, after_join=None)
        if preset_fourths is not None:
            result['preset_fourths'] = total
        if compact_symmetry:
            result['compact_symmetry'] = True
        if accept_fourth is not None:
            retained = [fourth for fourth in retained if accept_fourth(fourth)]
            result['after_packing'] = len(retained)
        if check_cut_five:
            result.update(fifths=None, after_cut_five=None)
        if proved_tails is not None:
            result['after_exact_tail'] = None
        if len(retained) > tail_limit:
            return result
        outputs = ((fourth, fastcore.apply_layer(width, image, fourth)) for fourth in retained)
        retained = [(fourth, output) for fourth, output in outputs if self.bank.witness(self.counter, output) is None]
        result.update(after_cut_six=len(retained), after_join=len(retained))
        if check_cut_five and not retained:
            result.update(fifths=0, after_cut_five=0)
            if proved_tails is not None:
                result['after_exact_tail'] = 0
        if retained and (copies or preset_fourths is not None):
            placed = ()
            if copies:
                second, order = min(copies)
                fixed, dual = next(signed_lifts(image, second, order))
                witness = dict(second=second, fixed=fixed, order=order, complement=dual)
                placed = tuple(fifth_placements(image, witness, self.visitor, self.placements))
            if check_cut_five:
                result.update(self.check_cut_five(width, retained, states, placed, proved_tails))
            else:
                result['after_join'] = self.fourths_with_fifths(width, retained, states, placed)
        return result


def checked_repairs(screen, sources, requests, *, tail_limit):
    for reference, edges in sorted(requests.items()):
        wires, support, rule = sources[reference]
        width = len(wires)
        if not NARROW <= width <= 14 or rule.required:
            raise ValueError('Expected a portable zero-effect family')
        orbits = dict(unordered_edge_orbits(width, support))
        if edges is not None and (not edges or not set(edges) <= orbits.keys()):
            raise ValueError('An archived singleton must represent an unordered comparison orbit')
        for edge in sorted(orbits if edges is None else edges):
            child = fastcore.apply_layer(width, support, (edge,))
            counts = screen.screen_image(width, child, tail_limit=tail_limit)
            yield dict(reference=reference, comparison=edge, orbit=orbits[edge], **counts)


def archived_repairs(path, family_digest):
    archive = read_records(path)
    if archive['families_sha256'] != family_digest:
        raise ValueError('The singleton proofs refer to different preimage supports')
    requests = {}
    expected = {}
    for row in archive['rows']:
        reference, edge = row['reference'], tuple(row['comparison'])
        if (row['after_join'] != 0 or type(row['eleven']) is not int or row['eleven'] < 0
                or (reference, edge) in expected):
            raise ValueError('A singleton archive must contain distinct completed exclusions')
        expected[reference, edge] = row
        requests.setdefault(reference, []).append(edge)
    if not requests:
        raise ValueError('The singleton archive contains no completed exclusion')
    return requests, expected


def require_same_repair(row, expected):
    if json.loads(json.dumps(row)) != expected[row['reference'], row['comparison']]:
        raise ValueError('The exact singleton replay disagrees with its archive')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('catalogue', type=Path)
    parser.add_argument('families', type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--reference', type=int, action='append', help='test every singleton on this source')
    mode.add_argument('--proof', type=Path, help='replay only the archived exclusions')
    parser.add_argument('--tail-limit', type=int, default=24)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--replay-cache', type=Path)
    args = parser.parse_args()
    if args.tail_limit < 0:
        parser.error('The tail limit must be nonnegative')
    reads = {path.resolve() for path in (args.catalogue, args.families, args.proof) if path}
    if args.output and args.output.resolve() in reads:
        parser.error('The input and output paths must be distinct')
    family_digest = sha256(args.families.read_bytes()).hexdigest()
    source_case = read_records(args.families)['case']
    families = archived_families(args.families, source_case, sha256(args.catalogue.read_bytes()).hexdigest())
    requests = {reference: None for reference in args.reference or ()}
    expected = {}
    if args.proof:
        requests, expected = archived_repairs(args.proof, family_digest)
    if not requests or any(type(i) is not int or not 0 <= i < len(families) for i in requests):
        parser.error('Expected one or more known preimage references')
    with TemporaryDirectory(prefix='d18-single-effect-') as temporary:
        directory = Path(temporary)
        references = {families[i]['reference'] for i in requests}
        case, proofs, layers = checked_source(args.catalogue, args.replay_cache, directory, references=references)
        if case != source_case:
            raise ValueError('The preimage support uses a different source start')
        parent = prefix_image(layers[0][:2])
        sources = dict(zip(requests, portable_supports(
            checked_families(parent, proofs, layers, [families[i] for i in requests])), strict=True))
        screen = SevenLayerScreen(directory, args.replay_cache)
        closed = []
        tail_limit = max(row['eleven'] for row in expected.values()) if expected else args.tail_limit
        for row in checked_repairs(screen, sources, requests, tail_limit=tail_limit):
            print(row, flush=True)
            if expected:
                require_same_repair(row, expected)
            if row['after_join'] == 0:
                closed.append(row)
                if args.output:
                    save_results(args.output, dict(families_sha256=family_digest, rows=closed))
    print(f'{len(closed):,} singleton comparison orbits excluded.', flush=True)


if __name__ == '__main__':
    main()
