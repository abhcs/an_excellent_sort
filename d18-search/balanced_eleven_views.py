"""Force fifth-layer comparisons by balancing a signed eleven-wire preparation."""

from argparse import ArgumentParser
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import subprocess
from tempfile import NamedTemporaryFile, TemporaryDirectory
from typing import NamedTuple

from cut_three_sparse_images import compile_visitor
from r0381_obligation_cover import WIDTH, layers_key, third_image
from signed_fourth_cover import (
    BITS, edges_in, first_native_signed_fiber, fourth_scopes,
    peak_matchable, smallest_directed_matchings,
)

NARROW = 11
FULL_NARROW = (1 << NARROW) - 1
MINIMUM = 2 * 3 ** 5
EDGES = tuple(BITS)


class ProductView(NamedTuple):
    real: int
    high: int
    first: tuple


def product_views(visitor, image):
    """Find signed slices containing products of up to five sorted pairs."""
    views = set()

    def visit(real, high, fiber):
        if fiber & 1 and fiber >> FULL_NARROW & 1:
            wires = tuple(edges_in(real))
            for matching in smallest_directed_matchings(fiber, 5, NARROW):
                first = tuple((wires[a], wires[b]) for a, b in matching)
                views.add(ProductView(real, high, first))

    first_native_signed_fiber(visitor, image, NARROW, MINIMUM, visit)
    return tuple(sorted(views))


def alternating_components(first_mates, second_mates):
    """Find alternating paths starting and ending with first-layer comparisons."""
    for start in first_mates.keys() - second_mates.keys():
        path = [start, first_mates[start]]
        while path[-1] in second_mates:
            path.append(second_mates[path[-1]])
            if path[-1] not in first_mates:
                break
            path.append(first_mates[path[-1]])
        if len(path) % 2 == 0 and path[0] < path[-1]:
            yield path


def can_move_first_pair(first, effective, isolated_only=False):
    """Shift one comparison's layer on an isolated pair or a directed path."""
    first_mates = {a: b for pair in first for a, b in (pair, pair[::-1])}
    second_mates = {a: b for pair in effective for a, b in (pair, pair[::-1])}
    forward = {a for a, _ in first}
    for path in alternating_components(first_mates, second_mates):
        if not isolated_only or len(path) == 2:
            starts = sum(path[i] in forward for i in range(0, len(path), 2))
            if starts in (0, len(path) // 2):
                return True
    return False


def fifth_requirement(view, fourth, *, isolated_only=False):
    """Return the routed peak and sorted pairs, or no S11 requirement."""
    first = view.first
    sorted_pairs = {tuple(sorted(pair)) for pair in first}
    effective = []
    route = {}
    for a, b in fourth:
        left = view.real >> a & 1
        right = view.real >> b & 1
        if left and right:
            if (a, b) not in sorted_pairs:
                effective.append((a, b))
        elif ((left and not (view.high >> b & 1)) or (right and view.high >> a & 1)):
            route.update(((a, b), (b, a)))

    first_count, second_count = len(first), len(effective)
    if first_count <= 4 and second_count <= 4:
        balanced = False
    elif first_count == 5 and second_count <= 3 and can_move_first_pair(first, effective, isolated_only):
        balanced = True
    else:
        return None
    ordered = set()
    if balanced:
        # Each earlier inequality still holds from the lowest possible output
        # of its left endpoint to the highest possible output of its right.
        lower = {b: a for a, b in effective}
        higher = {a: b for a, b in effective}
        ordered.update(effective)
        for a, b in first:
            left = lower.get(a, route.get(a, a))
            right = higher.get(b, route.get(b, b))
            ordered.add(tuple(sorted((left, right))))
    real = sum(1 << route.get(v, v) for v in edges_in(view.real))
    return (real, frozenset(ordered)), balanced


def comparison_scopes(views, legal):
    """A six-layer eleven-wire suffix needs at least eight preparation comparisons."""
    scopes = {}
    for real, _, first in views:
        ordered = {tuple(sorted(edge)) for edge in first}
        scope = sum(BITS[a, b] for a, b in legal
                    if real >> a & 1 and real >> b & 1 and (a, b) not in ordered)
        scopes[scope] = max(8 - len(first), scopes.get(scope, 0))
    return tuple(scopes.items())


def sample_fourths(legal, ranges, sample, rng):
    """Draw distinct feasible matchings from several fourth-layer sizes."""
    choices = {}
    for size in ranges:
        chosen = set()
        for _ in range(120 * sample):
            wires = rng.sample(range(WIDTH), 2 * size)
            fourth = tuple(sorted(tuple(sorted(pair)) for pair in zip(wires[::2], wires[1::2], strict=True)))
            if set(fourth) <= legal:
                chosen.add(fourth)
                if len(chosen) == sample:
                    break
        choices[size] = sorted(chosen)
    return choices


def audit_cover(cover, visitor, counter, sample):
    from signed_branch_replay import cut_three

    rng = Random(1811053)
    totals = Counter()
    fixed = set(map(int, cover['fixed_lemmas']))
    for index, layers in enumerate(map(layers_key, cover['targets'])):
        if index in fixed:
            continue
        prefix, third = layers[:2], layers[2]
        image = third_image(layers)
        views = product_views(visitor, image)
        totals['thirds'] += 1
        totals['thirds with five-pair views'] += any(len(view.first) == 5 for view in views)
        totals['views'] += len(views)
        if not sample:
            continue
        _, ordinary, fibers, _ = cut_three(prefix, third, counter, rich_slices=True)
        legal, existing = fourth_scopes(prefix, third, image, ordinary, fibers, fixed_third=True)
        scopes = comparison_scopes(views, legal)
        row = Counter()
        for fourths in sample_fourths(legal, (7, 8, 9), sample, rng).values():
            for fourth in fourths:
                mask = sum(BITS[edge] for edge in fourth)
                if any((scope & mask).bit_count() < need for scope, need in existing):
                    continue
                row['ordinary scope survivors'] += 1
                if any((scope & mask).bit_count() < need for scope, need in scopes):
                    row['eleven-wire count exclusions'] += 1
                    continue
                old, isolated, new = set(), set(), set()
                for view in views:
                    requirement = fifth_requirement(view, fourth)
                    if requirement is not None:
                        shape, balanced = requirement
                        if not balanced:
                            old.add(shape)
                        elif fifth_requirement(view, fourth, isolated_only=True) is not None:
                            isolated.add(shape)
                        else:
                            new.add(shape)
                if not peak_matchable(EDGES, old):
                    row['old eleven-wire peak exclusions'] += 1
                    continue
                if isolated or new:
                    row['balanced fourths'] += 1
                    if not peak_matchable(EDGES, old | isolated | new):
                        row['balanced peak exclusions'] += 1
                        if peak_matchable(EDGES, old | isolated):
                            row['needs path balance'] += 1
        totals.update(row)
        if sample and (index + 1) % 25 == 0:
            print(index + 1, dict(totals), flush=True)
    return totals


def replay_thirds(records, directory, checkpoints, *, output=None):
    """Check fixed thirds using the shared exact nine-wire atlas."""
    from d17_cut_four import D17CutBank
    from diamond_block_replay import compile_token
    from r0381_sparse_thirds import CERTIFICATE, COVER, HERE
    from signed_branch_replay import (
        compile_fiber_counter, fixed_third_layers, fixed_third_receipt_directory,
        load_fixed_third_receipts, replay_catalogues, save_fixed_third_receipt, screen_third,
    )
    from signed_fourth_cover import projection_input

    starts = {layers_key(row['layers']) for row in map(json.loads, COVER.read_bytes().splitlines())}
    pending = {}
    for record in records:
        prefix, third = fixed_third_layers(record['layers'])
        layers = (*prefix, third)
        count = record.get('structural_candidates')
        if (layers[:2] not in starts or layers in pending
                or (output is None and (type(count) is not int or count < 0))):
            raise ValueError('Invalid or repeated fixed-third exclusion')
        pending[layers] = count

    proof = CERTIFICATE.read_bytes()
    stock = json.loads(gzip.decompress(proof))
    if sha256(COVER.read_bytes()).hexdigest() != stock['cover_sha256']:
        raise ValueError('The nine-wire atlas belongs to another two-layer cover')
    cache = checkpoints / 'narrow-replays' if checkpoints is not None else None
    receipts = fixed_third_receipt_directory(checkpoints, sha256(proof).hexdigest()) if checkpoints else None
    proved = []
    if output is not None and output.exists() and receipts is not None:
        completed, _ = load_fixed_third_receipts(receipts)
        for record in json.loads(output.read_bytes()):
            prefix, third = fixed_third_layers(record['layers'])
            layers = (*prefix, third)
            count = record['structural_candidates']
            if layers in pending and layers in completed and type(count) is int and count >= 0:
                proved.append(record)
                del pending[layers]
        print(f'{len(proved):,} completed fixed thirds reused.', flush=True)
    if not pending:
        return
    token = compile_token(directory, replay_cache=cache)
    templates, atlas = replay_catalogues(token, stock['templates'], 2, 1)
    header = projection_input(templates, atlas, require_complete=True)
    counter = compile_fiber_counter(directory)
    screen = directory / 'signed_mate_screen'
    subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'signed_mate_screen.cpp'), '-o', str(screen)], check=True)
    bank = D17CutBank(directory)
    for layers, expected in pending.items():
        prefix, third = layers[:2], layers[2]
        _, _, checked, _, survivors = screen_third(
            third, prefix=prefix, counter=counter, mate_screen=screen, header=header,
            catalogue_join=True, rich_slices=True, balanced_eleven=True,
            fixed_third=True, fixed_views=True, fourth_symmetries=True, early_cut_bank=bank,
        )
        if output is None and (checked != expected or survivors):
            raise ValueError(f'Expected {expected:,} candidates and no survivors for {third}, '
                             f'got {checked:,} candidates and {len(survivors):,} survivors')
        print(f'{third}. {checked:,} candidates, {len(survivors):,} survivors.', flush=True)
        if survivors:
            continue
        if receipts is not None:
            save_fixed_third_receipt(receipts, layers)
        if output is not None:
            proved.append(dict(layers=layers, structural_candidates=checked))
            with NamedTemporaryFile(mode='w', dir=output.parent, delete=False) as stream:
                temporary = Path(stream.name)
                try:
                    json.dump(proved, stream, separators=(',', ':'))
                    stream.write('\n')
                    stream.close()
                    temporary.replace(output)
                finally:
                    temporary.unlink(missing_ok=True)


def main():
    from r0381_obligation_cover import require_unfiltered_third_cover
    from signed_branch_replay import compile_fiber_counter

    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--cover', type=Path)
    mode.add_argument('--proof', type=Path, help='replay archived fixed-third exclusions')
    mode.add_argument('--discover-cover', type=Path, help='find complete exclusions on the open targets')
    parser.add_argument('--sample', type=int, default=0,
                        help='number of legal fourths to sample per size and target')
    parser.add_argument('--fourth-checkpoints', type=Path,
                        help='reuse checked catalogues and record verified fixed thirds')
    parser.add_argument('--output', type=Path, help='save each newly discovered fixed-third exclusion')
    args = parser.parse_args()
    if args.sample < 0 or (args.sample and not args.cover) or (args.fourth_checkpoints and args.cover):
        parser.error('Sampling uses --cover. Checkpoints use --proof or --discover-cover.')
    if bool(args.output) != bool(args.discover_cover):
        parser.error('Use --output with --discover-cover')
    with TemporaryDirectory(prefix='d18-balanced-eleven-') as temporary:
        directory = Path(temporary)
        if args.proof is not None:
            replay_thirds(json.loads(args.proof.read_bytes()), directory, args.fourth_checkpoints)
            return
        cover = json.loads((args.cover or args.discover_cover).read_bytes())
        require_unfiltered_third_cover(cover)
        if (cover['width'], cover['remaining_layers']) != (WIDTH, 7):
            parser.error('Expected an eighteen-wire cut-three cover')
        if args.discover_cover is not None:
            fixed = set(map(int, cover['fixed_lemmas']))
            records = [dict(layers=layers) for i, layers in enumerate(cover['targets']) if i not in fixed]
            replay_thirds(records, directory, args.fourth_checkpoints, output=args.output)
            return
        counter = compile_fiber_counter(directory) if args.sample else None
        counts = audit_cover(cover, compile_visitor(directory), counter, args.sample)
    print(dict(counts), flush=True)


if __name__ == '__main__':
    main()
