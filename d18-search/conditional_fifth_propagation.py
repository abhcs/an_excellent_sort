"""Measure mate propagation on the same signed views as the conditional fifth join."""

from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
from resource import RUSAGE_CHILDREN, getrusage
import subprocess
from tempfile import TemporaryDirectory, TemporaryFile

from conditional_fifth_catalogue import ConditionalScreen, FifthCatalogues, checked_families
from cut_three_sparse_images import checked_images, compile_visitor
from d17_cut_four import D17CutBank, SignedImageBank
from d17_mixed_catalogues import compile_mixed_screen
from diamond_block_replay import compile_token
from fifth_pair_incompatibilities import FifthPairIncompatibilities
from fifth_slice_families import checked_layers
from narrow_fourth_catalogue import FIRST, SECOND_LAYERS, WIDTH as NARROW
from r0381_obligation_cover import COVER
from r0381_sparse_thirds import CERTIFICATE, WIDTH, fastcore, image_lookup, signed_views
from signed_branch_replay import VIEW_COUNTS, compile_fiber_counter, cut_three, replay_catalogues
from sparse_third_projections import read_records, write_records


def native_check(binary, argument, stream):
    stream.seek(0)
    before = getrusage(RUSAGE_CHILDREN)
    result = subprocess.run([str(binary), argument], stdin=stream, text=True, capture_output=True, check=True)
    after = getrusage(RUSAGE_CHILDREN)
    cpu = (after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime)
    return [tuple(map(int, line.split())) for line in result.stdout.splitlines()], cpu


def propagate_and_join(binary, fourths, states, locate, placements, catalogue, atlas, *, baseline=None, pairs=None):
    routed = {}
    counts = Counter()
    for fourth in fourths:
        views = catalogue.views(fourth, placements)
        if any(not catalogue.rows[ref] for ref, _ in views):
            counts['empty_conditional'] += 1
        elif pairs is not None and pairs.rejects(signed_views(fourth, states, locate), views):
            counts['incompatible_pair'] += 1
        else:
            routed[fourth] = views

    screen = ConditionalScreen(binary, atlas, catalogue, routed)
    keys = tuple(routed)
    queued = []
    with TemporaryFile(mode='w+') as stream:
        stream.write(screen.header)
        for start in range(0, len(keys), 128):
            selected, request = screen.requests(keys[start:start + 128], states, locate, max_views=VIEW_COUNTS[-1])
            if selected:
                request.seek(len(screen.header))
                stream.write(request.read())
                queued.extend(enumerate(selected))
        lines, propagated_cpu = native_check(binary, '--compare', stream)
        if baseline is not None:
            previous, baseline_cpu = native_check(baseline, '--bounded-choice', stream)
            if previous != [line[:2] for line in lines]:
                raise ValueError('The ordinary and propagated joins disagree')
            print(f'Native CPU time was {baseline_cpu:.2f}s for the ordinary join and '
                  f'{propagated_cpu:.2f}s with propagation.', flush=True)
    if len(lines) != len(queued):
        raise ValueError('The propagated join omitted a fourth')

    rejected = set()
    rounds = Counter()
    for (index, fourth), line in zip(queued, lines, strict=True):
        actual, admits, reason, passes = line
        if (actual != index or admits not in (0, 1) or reason not in range(3)
                or passes < 0 or (admits and reason)):
            raise ValueError('Invalid propagation or matching result')
        if not admits:
            rejected.add(fourth)
            if reason:
                cause = ('empty_catalogue', 'mandatory_cover')[reason - 1]
                counts[cause] += 1
                rounds[passes] += 1
            else:
                counts['exact_join'] += 1
    remaining = [fourth for fourth in routed if fourth not in rejected]
    return remaining, dict(counts), dict(rounds)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--images', type=Path, required=True)
    parser.add_argument('--residuals', type=Path, required=True)
    parser.add_argument('--replay-cache', type=Path)
    parser.add_argument('--compare-baseline', action='store_true', help='also run the ordinary join on the same input')
    parser.add_argument('--pair-rules', type=Path, help='first replay and apply pairs with incompatible shared projections')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    controls = read_records(args.residuals)
    starts = {checked_layers(WIDTH, row['layers'], 3) for row in controls}
    if len(starts) != len(controls):
        raise ValueError('Repeated three-layer prefix in the residual archive')
    primary = checked_images(args.images, requested=starts)
    stock = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    if sha256(COVER.read_bytes()).hexdigest() != stock['cover_sha256']:
        raise ValueError('The checked atlas belongs to another two-layer cover')

    rows = []
    with TemporaryDirectory(prefix='d18-fifth-propagation-') as temporary:
        directory = Path(temporary)
        binary = directory / 'fifth_mate_propagation'
        source = Path(__file__).with_name('fifth_mate_propagation.cpp')
        subprocess.run(['c++', '-O3', '-std=c++17', str(source), '-o', str(binary)], check=True)
        baseline = compile_mixed_screen(directory) if args.compare_baseline else None
        counter = compile_fiber_counter(directory)
        visitor = compile_visitor(directory)
        token = compile_token(directory, replay_cache=args.replay_cache)
        templates, atlas = replay_catalogues(token, stock['templates'], 2, 1)
        locate = image_lookup(templates, allow_missing=True)
        bank = D17CutBank(directory)
        catalogues = FifthCatalogues(bank, replay_cache=args.replay_cache)
        pairs = FifthPairIncompatibilities(args.pair_rules, atlas, catalogues) if args.pair_rules else None
        preparations = {second: fastcore.outputs(NARROW, (FIRST, second)) for second in SECOND_LAYERS}
        placement_bank = SignedImageBank(bank.search, preparations, NARROW, None,
                                         min(map(len, preparations.values())), budget=-1)

        for row in controls:
            layers = checked_layers(WIDTH, row['layers'], 3)
            if primary[layers]['width'] != NARROW or len(primary[layers]['second']) != 2:
                raise ValueError('Expected a two-by-two eleven-wire preparation')
            fourths = tuple(checked_layers(WIDTH, (fourth,), 1)[0] for fourth in row['fourths'])
            if len(set(fourths)) != len(fourths):
                raise ValueError('Repeated fourth in the residual archive')
            image, _, _, states = cut_three(layers[:2], layers[2], counter, rich_slices=True)
            placements = tuple(checked_families(image, primary[layers], visitor, placement_bank))
            remaining, excluded, rounds = propagate_and_join(binary, fourths, states, locate, placements,
                                                            catalogues, atlas, baseline=baseline, pairs=pairs)
            rows.append(dict(layers=layers, before=len(fourths), excluded=excluded, rounds=rounds, fourths=remaining))
            print(layers[2], len(fourths), excluded, rounds, len(remaining), flush=True)
    if args.output:
        write_records(args.output, rows)


if __name__ == '__main__':
    main()
