"""Combine conditional eleven-wire fifth catalogues with the checked nine-wire atlas."""

from argparse import ArgumentParser
from collections import Counter
from functools import cache
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from cut_three_sparse_images import checked_images, compile_visitor
from d17_cut_four import D17CutBank, SignedImageBank, unordered_pairs
from d17_mixed_catalogues import MixedCatalogueScreen, compile_mixed_screen
from diamond_block_replay import compile_token
from diamond_classes import mapped_image
from fifth_slice_families import checked_layers
from local_fourth_switches import checked_cut_three_group, relabel_matching, relabel_output
from nine_wire_merge_atlas import merge_catalogue
from narrow_fourth_catalogue import (
    BITS as NARROW_BITS, FIRST, SECOND_LAYERS, WIDTH as NARROW, catalogue_cache, checked_symmetries,
    five_layer_witness, load_catalogue_record, possible_fifths, save_catalogue_record,
)
from r0381_obligation_cover import COVER, fastcore
from r0381_sparse_thirds import CERTIFICATE, WIDTH, image_lookup
from signed_branch_replay import (
    SINGLETON_MATCHING, SINGLETON_PREFIX, VIEW_COUNTS, bounded_join_flags, compile_fiber_counter,
    cut_three, finish_fourths, replay_catalogues, replay_sixths,
)
from signed_fourth_cover import BITS, edge_bits, edges_in, first_native_signed_fiber
from sparse_fourth_slots import Preparation, matching_mask, placed_image, routed_extension
from sparse_third_projections import read_records, write_records


def checked_families(image, row, visitor, bank):
    """Find signed preparations and verify each transported placement."""
    primary = Preparation(tuple(map(tuple, row['second'])), (), row['fixed'], tuple(row['order']),
                          row['complement'])
    placements = {primary}
    full = (1 << NARROW) - 1

    def check(real, fixed, fiber):
        if real.bit_count() != NARROW or real & fixed or (real | fixed) >> WIDTH:
            raise ValueError('Invalid signed fiber in a catalogue placement')
        if fiber & 1 and fiber >> full & 1:
            hit = bank.match_signed_fiber(image, real, fixed, fiber)
            if hit is not None:
                (second, fixed, dual, order), _ = hit
                placements.add(Preparation(second, (), fixed, order, dual))
        return None

    first_native_signed_fiber(visitor, image, NARROW, bank.library.minimum, check)
    group = checked_cut_three_group(image)
    copies = set()
    for prep in placements:
        real = sum(1 << wire for wire in prep.order)
        sentinels = ((1 << WIDTH) - 1) ^ real
        for order, dual in group:
            fixed = prep.fixed ^ (sentinels if dual else 0)
            copies.add(Preparation(prep.second, (), sum(1 << order[v] for v in edges_in(fixed)),
                                   tuple(order[v] for v in prep.order), prep.complement ^ dual))

    for prep in sorted(copies):
        source = placed_image(prep)
        if not source <= image:
            raise ValueError('A conditional catalogue placement fails direct image inclusion')
        scope = matching_mask(unordered_pairs(WIDTH, source))
        swaps = matching_mask(fastcore.nonredundant(WIDTH, source)) & ~scope
        yield prep, scope, swaps


class FifthCatalogues:
    def __init__(self, bank, replay_cache=None):
        self.banks = tuple(bank.five_layer_bank(width) for width in (NARROW, 9, 10))
        self.rows = {}
        self.edges = {}
        self.receipts = None
        if replay_cache is not None:
            fingerprint = sha256(Path(__file__).read_bytes()).hexdigest()
            self.receipts = catalogue_cache(replay_cache) / 'conditional-fifths' / fingerprint

    @cache
    def preparation(self, second):
        prefix = FIRST, second
        image = fastcore.outputs(NARROW, prefix)
        return image, checked_symmetries(prefix, image)

    @cache
    def canonical(self, second, fourth):
        _, group = self.preparation(second)
        representative, order, dual = min((relabel_matching(fourth, order), order, dual)
                                          for order, dual in group)
        sends_to_rep = relabel_output(fourth, order, dual)
        return (second, representative), tuple(sorted(range(NARROW), key=sends_to_rep.__getitem__)), dual

    def replay(self, ref):
        if ref in self.rows:
            return
        second, fourth = ref
        image, _ = self.preparation(second)
        child = fastcore.apply_layer(NARROW, image, fourth)
        scope = unordered_pairs(NARROW, child)
        self.edges[ref] = [(a, b, NARROW_BITS[a, b]) for a, b in sorted(scope)]
        directory = None
        if self.receipts is not None:
            key = sha256(json.dumps(ref, separators=(',', ':')).encode()).hexdigest()
            directory = self.receipts / key
            record = load_catalogue_record(directory)
            if record is not None:
                self.rows[ref] = self.checked_rows(record, scope)
                return
        self.rows[ref] = tuple(
            sum(NARROW_BITS[edge] for edge in fifth)
            for fifth in possible_fifths((FIRST, second, fourth), child)
            if five_layer_witness(fastcore.apply_layer(NARROW, child, fifth), self.banks) is None
        )
        if directory is not None:
            save_catalogue_record(directory, self.rows[ref])

    @staticmethod
    def checked_rows(record, scope):
        bits = sum(NARROW_BITS[edge] for edge in scope)
        edges = tuple(NARROW_BITS)
        for mask in record:
            if type(mask) is not int or mask < 0 or mask & ~bits:
                raise ValueError('An invalid pair occurs in the cached fifth catalogue')
            endpoints = {v for i in edges_in(mask) for v in edges[i]}
            if len(endpoints) != 2 * mask.bit_count():
                raise ValueError('The cached fifth catalogue repeats a wire')
        if len(set(record)) != len(record):
            raise ValueError('The cached fifth catalogue repeats a matching')
        return tuple(record)

    def views(self, fourth, placements):
        selected = matching_mask(fourth)
        views = set()
        for prep, scope, swaps in placements:
            narrow, _, routed = routed_extension(selected & scope, selected & swaps, prep.order,
                                                prep.fixed, prep.complement)
            ref, order, _ = self.canonical(prep.second, narrow)
            self.replay(ref)
            views.add((ref, tuple(routed[wire] for wire in order)))
        return views


class ConditionalScreen(MixedCatalogueScreen):
    """Supply the mixed join with the conditional views for each wide fourth."""

    def __init__(self, binary, atlas, catalogues, routed):
        references = {ref for views in routed.values() for ref, _ in views}
        active = SimpleNamespace(rows={ref: catalogues.rows[ref] for ref in sorted(references)},
                                 edges=catalogues.edges)
        super().__init__(binary, atlas, active)
        self.routed = routed

    def routed_views(self, fourth, mask):
        return {(self.reference_ids[ref], order) for ref, order in self.routed[fourth]}


def replay_fourths(fourths, states, locate, placements, catalogues, nine_atlas, binary):
    routed = {}
    excluded = 0
    for fourth in fourths:
        views = catalogues.views(fourth, placements)
        if any(not catalogues.rows[ref] for ref, _ in views):
            excluded += 1
        else:
            routed[fourth] = views
    screen = ConditionalScreen(binary, nine_atlas, catalogues, routed)
    counts = Counter(conditional_only=excluded)
    remaining = []
    keys = tuple(routed)
    for start in range(0, len(keys), 128):
        batch = keys[start:start + 128]
        selected, request = screen.requests(batch, states, locate, max_views=VIEW_COUNTS[-1])
        flags = dict(zip(selected, bounded_join_flags(binary, request, len(selected)), strict=True)) if selected else {}
        survivors = [fourth for fourth in batch if flags.get(fourth, True)]
        remaining.extend(survivors)
        counts['mixed_join'] += len(batch) - len(survivors)
    return remaining, dict(counts)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--images', type=Path, required=True, help='checked placements at cut three')
    parser.add_argument('--residuals', type=Path, required=True, help='fourths left by the nine-wire join')
    parser.add_argument('--replay-cache', type=Path)
    parser.add_argument('--cut-four-screen', action='store_true', help='also check new cut-four views and D(17) images')
    parser.add_argument('--tail-replay', action='store_true', help='replay every fifth and sixth still open')
    parser.add_argument('--proof', type=Path, help='check the replay against a completed proof record')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    records = read_records(args.residuals)
    cut_screen = args.cut_four_screen or args.tail_replay or args.proof is not None
    check_tail = args.tail_replay or args.proof is not None
    starts = {checked_layers(WIDTH, row['layers'], 3) for row in records}
    if len(starts) != len(records):
        raise ValueError('The residual archive repeats a three-layer prefix')
    primary = checked_images(args.images, requested=starts)
    results = []
    with TemporaryDirectory(prefix='d18-conditional-fifth-') as temporary:
        directory = Path(temporary)
        counter = compile_fiber_counter(directory)
        visitor = compile_visitor(directory)
        mixed = compile_mixed_screen(directory)
        bank = D17CutBank(directory)
        catalogues = FifthCatalogues(bank, replay_cache=args.replay_cache)
        templates = {second: fastcore.outputs(NARROW, (FIRST, second)) for second in SECOND_LAYERS}
        placement_bank = SignedImageBank(bank.search, templates, NARROW, None,
                                         min(map(len, templates.values())), budget=-1)
        stock = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
        if sha256(COVER.read_bytes()).hexdigest() != stock['cover_sha256']:
            raise ValueError('The checked atlas belongs to another two-layer cover')
        token = compile_token(directory, replay_cache=args.replay_cache)
        templates, atlas = replay_catalogues(token, stock['templates'], 2, 1)
        locate = image_lookup(templates, allow_missing=True)
        if cut_screen:
            source = Path(__file__).with_name('matching_atlas_screen.cpp')
            nine_screen = directory / 'matching_atlas_screen'
            subprocess.run(['c++', '-O3', '-std=c++17', str(source), '-o', str(nine_screen)], check=True)
            mergers = {pairs: merge_catalogue(token, pairs, 1)[:2] for pairs in (3, 4)}
            refs = {pairs: len(atlas) + i for i, pairs in enumerate(mergers)}
            full_atlas = [*atlas, *mergers.values()]

        @cache
        def sixth_catalogues():
            mask = sum(edge_bits(9)[edge] for edge in SINGLETON_MATCHING)
            return replay_catalogues(token, [*stock['sixth_templates'], (SINGLETON_PREFIX, [mask])], 3, 1)

        for record in records:
            layers = checked_layers(WIDTH, record['layers'], 3)
            if primary[layers]['width'] != NARROW or len(primary[layers]['second']) != 2:
                raise ValueError('Expected a two-by-two eleven-wire preparation')
            fourths = tuple(checked_layers(WIDTH, (fourth,), 1)[0] for fourth in record['fourths'])
            if len(set(fourths)) != len(fourths):
                raise ValueError('The residual archive repeats a fourth')
            prefix, third = layers[:2], layers[2]
            image, _, _, states = cut_three(prefix, third, counter, rich_slices=True)
            placed = tuple(checked_families(image, primary[layers], visitor, placement_bank))
            survivors, counts = replay_fourths(fourths, states, locate, placed, catalogues, atlas, mixed)
            residual_digest = sha256(json.dumps(sorted(fourths), separators=(',', ':')).encode()).hexdigest()
            result = dict(layers=layers, before=len(fourths), residual_sha256=residual_digest,
                          placements=len(placed), catalogues=len(catalogues.rows),
                          excluded=counts, after_mixed=len(survivors))
            print(third, len(fourths), len(placed), len(catalogues.rows), counts, len(survivors), flush=True)
            saved_fibers = {} if check_tail else None
            if cut_screen and survivors:
                cut_counts, survivors = finish_fourths(counter, nine_screen, full_atlas, refs, locate, image,
                                                        states, survivors, saved_fibers=saved_fibers)
                result.update(cut_four_excluded=dict(cut_counts), after_cut_four=len(survivors))
                survivors = bank.screen(counter, image, survivors)
                result['after_d17'] = len(survivors)
                print('Cut four', dict(cut_counts), 'and D(17) image screens leave', len(survivors), flush=True)
            if check_tail and survivors:
                fifth_counts = replay_sixths(
                    prefix, [(third, fourth) for fourth in survivors], counter, nine_screen, templates, atlas,
                    mergers, None, None, rich_slices=True, rank_tail=True, expected=None,
                    saved_fibers={(third, f): saved_fibers[f] for f in survivors if f in saved_fibers},
                    cut_five_bank=bank, sixth_catalogues=sixth_catalogues)
                result['fifth_counts'] = fifth_counts
                survivors = []
            result['fourths'] = survivors
            results.append(result)
    if args.proof:
        proof = read_records(args.proof)
        if not proof or any(row['fourths'] for row in proof) or json.loads(json.dumps(results)) != proof:
            raise ValueError('The terminal replay disagrees with the completed proof record')
    if args.output:
        write_records(args.output, results)


if __name__ == '__main__':
    main()
