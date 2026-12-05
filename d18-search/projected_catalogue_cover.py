"""Refute fixed thirds by joining only checked smaller-width projections."""

from argparse import ArgumentParser
from functools import cache, lru_cache
from io import StringIO
from itertools import islice
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from cut_three_sparse_images import checked_images, compile_visitor
from d17_cut_four import D17CutBank, SignedImageBank, unordered_pairs
from diamond_classes import mapped_image
from fifth_slice_families import checked_layers
from fourth_catalogue_join import place_catalogue
from narrow_fourth_catalogue import BITS as NARROW_BITS, FIRST, SECOND_LAYERS, WIDTH as NARROW
from narrow_fourth_catalogue import catalogue_cache, replay_catalogue
from r0381_obligation_cover import IDENTITY, WIDTH, fastcore, layers_key, third_image
from r0381_sparse_thirds import cut_three_symmetry_orders
from signed_fourth_cover import BITS, edges_in
from sparse_fourth_image_counts import template_scope
from sparse_third_projections import read_records
from wide_fourth_catalogue import EDGES, checked_placements, save_results, write_anchored_input


def projected_witness(screen, legal, factors):
    """Find a matching realizing every supplied projection, or prove there is none."""
    if not factors:
        return 0, 0, (), ()
    request = StringIO()
    write_anchored_input(request, legal, (), (), factors)
    result = subprocess.run([str(screen), '--projection-join'], input=request.getvalue(),
                            text=True, capture_output=True, check=True)
    header, *payload = result.stdout.splitlines()
    kind, possible, nodes, *sizes = header.split()
    sizes = tuple(map(int, sizes))
    nodes = int(nodes)
    if (kind != 'p' or possible not in ('0', '1') or nodes < 0
            or len(sizes) != len(factors)
            or any(not 0 <= size <= len(factor.patterns) for size, factor in zip(sizes, factors, strict=True))
            or (possible == '1' and (not nodes or not all(sizes))) or len(payload) != 1):
        raise ValueError('Invalid projected-catalogue join response')
    tag, *indices = payload[0].split()
    indices = tuple(map(int, indices))
    if possible == '0':
        if (tag != 'f' or not indices or tuple(sorted(set(indices))) != indices
                or not 0 <= indices[0] <= indices[-1] < len(factors)):
            raise ValueError('Invalid incompatible projection indices')
        return None, nodes, sizes, indices
    if tag != 'm' or len(set(indices)) != len(indices) or any(not 0 <= i < len(EDGES) for i in indices):
        raise ValueError('Invalid projected-catalogue witness edges')
    matching = tuple(EDGES[i] for i in indices)
    witness = sum(1 << i for i in indices)
    if (not set(matching) <= legal or len({wire for edge in matching for wire in edge}) != 2 * len(matching)
            or any((witness & scope) not in patterns for scope, patterns in factors)):
        raise ValueError('A witness does not realize the selected projections')
    return witness, nodes, sizes, ()


def projection_routes(second, order):
    return {
        BITS[tuple(sorted((order[a], order[b])))]: NARROW_BITS[a, b]
        for a, b in template_scope(NARROW, second)
    }


def join_placements(screen, legal, copies, catalogue):
    """Add failed projections until the join closes or its witness passes every view."""
    routes = {copy: projection_routes(*copy) for copy in sorted(copies)}
    scopes = {copy: sum(bits) for copy, bits in routes.items()}
    active = []
    chosen = []
    witness, nodes, sizes = 0, 0, ()
    covered = 0
    while witness is not None:
        pairs = tuple(1 << index for index in edges_in(witness))
        violated = []
        for copy, route in routes.items():
            _, allowed = catalogue(copy[0])
            projection = sum(route.get(pair, 0) for pair in pairs)
            if projection not in allowed:
                violated.append(copy)
        if not violated:
            break
        untried = sorted(violated, key=lambda row: (-(covered & scopes[row]).bit_count(),
                                                  len(catalogue(row[0])[1]), row))
        for copy in islice(untried, 6):
            chosen.append(copy)
            active.append(place_catalogue(*copy, catalogue(copy[0])[0]))
            covered |= scopes[copy]
            del routes[copy]
        witness, visited, sizes, incompatible = projected_witness(screen, legal, active)
        nodes += visited
        if witness is None:
            chosen = [chosen[index] for index in incompatible]
    return witness is not None, nodes, sizes, chosen, sum(len(factor.patterns) for factor in active)


def narrow_catalogues(bank, replay_cache):
    shared = catalogue_cache(replay_cache) if replay_cache else None

    @cache
    def catalogue(second):
        matchings, _ = replay_catalogue(second, bank, replay_five=True, cache=shared)
        return matchings, {sum(NARROW_BITS[edge] for edge in layer) for layer in matchings}

    return catalogue


def catalogue_cover(layers, paths, directory, bank, screen, catalogue):
    visitor = compile_visitor(directory)
    copies_by_layers = {target: set() for target in layers}
    seconds = set(SECOND_LAYERS)
    for path in paths:
        for target, row in checked_images(path, requested=copies_by_layers).items():
            second, = layers_key((row['second'],))
            if row['width'] == NARROW and len(second) == 2:
                copies_by_layers[target].add((second, tuple(row['order'])))
                seconds.add(second)
    images = {second: fastcore.outputs(NARROW, (FIRST, second)) for second in sorted(seconds)}
    placements = SignedImageBank(bank.search, images, NARROW, None, min(map(len, images.values())), budget=-1)

    for target in layers:
        image = third_image(target)
        legal = unordered_pairs(WIDTH, image)
        copies = copies_by_layers[target] | checked_placements(visitor, image, placements)
        orders = (IDENTITY, *cut_three_symmetry_orders(image)) if copies else ()
        copies = {(second, tuple(order[wire] for wire in placement)) for second, placement in copies for order in orders}
        possible, nodes, sizes, chosen, patterns = join_placements(screen, legal, copies, catalogue)
        yield dict(layers=target, placements=len(copies), chosen=chosen, patterns=patterns,
                   supported=sum(sizes), join_nodes=nodes, possible=possible)


@lru_cache(maxsize=128)
def placed_images(second, order):
    image = fastcore.outputs(NARROW, (FIRST, second))
    return tuple(mapped_image(image, order, dual) for dual in (False, True))


def signed_lifts(image, second, order):
    """Find the fixed bits and sign of every copy on the given wires."""
    # Both all-equal real states occur in the preparation. Their outside
    # pattern identifies the only signed fibres that can contain it.
    real = sum(1 << wire for wire in order)
    for fixed in image:
        if fixed & real or (fixed | real) not in image:
            continue
        for dual, lift in enumerate(placed_images(second, order)):
            if all((word | fixed) in image for word in lift):
                yield fixed, bool(dual)


def contains_placement(image, second, order):
    return next(signed_lifts(image, second, order), None) is not None


def overlap_geometry(copies):
    """Name wires by first occurrence to share checks under relabelling."""
    names = {}
    return tuple((second, tuple(names.setdefault(wire, len(names)) for wire in order)) for second, order in copies)


def replay_proofs(layers, records, screen, catalogue):
    @cache
    def incompatible(geometry):
        factors = [place_catalogue(second, order, catalogue(second)[0]) for second, order in geometry]
        # A signed image inclusion preserves every unordered pair in its
        # scope. The join depends only on the placed smaller preparations.
        legal = {EDGES[index] for factor in factors for index in edges_in(factor.scope)}
        return projected_witness(screen, legal, factors)[3]

    checked = []
    for target, row in zip(layers, records, strict=True):
        copies = []
        image = third_image(target)
        for raw_second, raw_order in row['chosen']:
            second, = checked_layers(NARROW, (raw_second,), 1)
            order = tuple(raw_order)
            if (len(second) != 2 or len(order) != NARROW or len(set(order)) != NARROW
                    or any(type(wire) is not int or not 0 <= wire < WIDTH for wire in order)
                    or not contains_placement(image, second, order)):
                raise ValueError('An archived projection fails its signed cut-three inclusion')
            copies.append((second, order))
        if not copies or len(set(copies)) != len(copies):
            raise ValueError('An archived proof must use distinct checked placements')
        proof = incompatible(overlap_geometry(copies))
        if not proof:
            raise ValueError(f'The projected-catalogue proof failed on {target}')
        checked.append(dict(layers=target, chosen=[copies[i] for i in proof], possible=False))
    return checked, incompatible.cache_info().misses


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--images', type=Path, action='append')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--controls', type=Path)
    mode.add_argument('--proof', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--replay-cache', type=Path)
    args = parser.parse_args()
    records = read_records(args.controls or args.proof)
    layers = [checked_layers(WIDTH, row['layers'], 3) for row in records]
    if not layers or len(set(layers)) != len(layers):
        parser.error('Expected distinct three-layer prefixes')
    if args.proof:
        if args.images or any(row.get('possible') is not False for row in records):
            parser.error('Proof replay uses only an archive of completed exclusions')
    elif not args.images:
        parser.error('Discovery requires an --images placement archive')
    with TemporaryDirectory(prefix='d18-projected-catalogue-cover-') as temporary:
        directory = Path(temporary)
        bank = D17CutBank(directory)
        screen = directory / 'projected_fourth_screen'
        source = Path(__file__).with_name('projected_fourth_screen.cpp')
        subprocess.run(['c++', '-O3', '-std=c++17', str(source), '-o', str(screen)], check=True)
        catalogue = narrow_catalogues(bank, args.replay_cache)
        if args.proof:
            checked, geometries = replay_proofs(layers, records, screen, catalogue)
            if args.output:
                save_results(args.output, checked)
            print(f'{len(layers):,} fixed thirds excluded using {geometries:,} checked overlap geometries.')
            return
        rows = []
        for row in catalogue_cover(layers, args.images, directory, bank, screen, catalogue):
            rows.append(row)
            if args.output:
                save_results(args.output, rows)
            print(len(rows), row['layers'][2], row['placements'], len(row['chosen']),
                  *(row[key] for key in ('patterns', 'supported', 'join_nodes', 'possible')), flush=True)


if __name__ == '__main__':
    main()
