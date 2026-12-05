"""Audit direct signed copies of two-layer D(17) sparse-start images."""

from argparse import ArgumentParser
import gzip
from hashlib import sha256
from itertools import permutations, product
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from augmentation_cover import third_symmetries
from d17_cut_four import SignedImageBank
from dense_third_switches import COVER, WIDTH, fastcore
from diamond_classes import mapped_image
from diamond_slice_discover import compile_search, opened_search
from r0381_obligation_cover import IDENTITY, fixed_matches, image_keys, layers_key, map_image, third_image
from r0381_sparse_thirds import generators
from r0381_third_cover import burnside
from signed_fourth_cover import fiber_visitor_path, first_native_signed_fiber, load_fiber_visitor
from sparse_merger_scopes import D17_CAPS


PROOFS = Path(__file__).with_name('results') / 'r0381-sparse-cut-three.json.gz'


def sparse_first(cap):
    return tuple((2 * i, 2 * i + 1) for i in range(cap))


def sparse_two_layer_images(width, cap, *, second_cap=None):
    """It suffices to pad the first layer to cap and relabel it to adjacent pairs."""
    first = sparse_first(cap)
    initial = fastcore.outputs(width, (first,))
    maximum = cap if second_cap is None else min(second_cap, width // 2)
    if not first:
        return {sparse_first(size): fastcore.apply_layer(width, initial, sparse_first(size))
                for size in range(maximum + 1)}
    active = set(fastcore.nonredundant(width, initial))
    group = [(tuple(wire for pair in pairs for wire in pair) + idle, dual)
             for dual in (False, True)
             for pairs in permutations(tuple(edge[::-1] if dual else edge for edge in first))
             for idle in permutations(range(2 * cap, width))]
    seconds = [(), *fastcore.canonical_layers(width, active, maximum, group)]
    return {second: fastcore.apply_layer(width, initial, second) for second in seconds}


def compile_visitor(directory):
    source = Path(__file__).with_name('nine_real_fibers.cpp')
    counter = Path(directory) / 'wide-fiber-scan'
    subprocess.run(['c++', '-std=c++17', '-O3', '-fPIC', '-shared', '-DD18_FIBER_VISITOR',
                    str(source), '-o', str(fiber_visitor_path(counter))], check=True)
    return load_fiber_visitor(counter)


def perfect_thirds(prefix):
    image = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    group = third_symmetries(image)
    expected = burnside(active, generators(group), group, idle_sets=(0,))[WIDTH // 2]
    thirds = fastcore.canonical_layers(WIDTH, active, WIDTH // 2, group,
                                       requirements=((active, WIDTH // 2),))
    if len(thirds) != expected or len(set(thirds)) != expected:
        raise ValueError('The perfect-third enumeration disagrees with the orbit count')
    return image, thirds


def matching_slice(visitor, bank, image):
    eligible = 0

    def check(real, high, fiber):
        nonlocal eligible
        # Every comparator-prefix image contains both constant real words.
        if not (fiber & 1 and fiber >> ((1 << bank.width) - 1) & 1):
            return None
        eligible += 1
        return bank.match_signed_fiber(image, real, high, fiber)

    return first_native_signed_fiber(visitor, image, bank.width, bank.library.minimum, check), eligible


def audit(visitor, search, row, widths):
    image, thirds = perfect_thirds(row['layers'])
    for width in widths:
        refs = sparse_two_layer_images(width, D17_CAPS[width])
        minimum = min(map(len, refs.values()))
        bank = SignedImageBank(search, refs, width, None, minimum, budget=-1)
        fibers = hits = 0
        for third in thirds:
            child = fastcore.apply_layer(WIDTH, image, third)
            hit, eligible = matching_slice(visitor, bank, child)
            fibers += eligible
            hits += hit is not None
        yield width, len(refs), minimum, len(thirds), fibers, hits


def checked_proofs(path):
    from fifth_slice_families import checked_layers

    raw = path.read_bytes()
    records = json.loads(gzip.decompress(raw) if path.suffix == '.gz' else raw)
    known = {}
    templates = {}
    for i, row in enumerate(records, 1):
        layers = checked_layers(WIDTH, row['layers'], 3)
        width, fixed = row['width'], row['fixed']
        order, dual = tuple(row['order']), row['complement']
        if (layers in known or type(width) is not int or width not in D17_CAPS
                or type(fixed) is not int or not 0 <= fixed < 1 << WIDTH
                or type(dual) is not bool or len(order) != width or len(set(order)) != width
                or any(type(wire) is not int or not 0 <= wire < WIDTH or fixed >> wire & 1 for wire in order)):
            raise ValueError(f'Invalid sparse cut-three certificate {i}')
        second, = checked_layers(width, (row['second'],), 1)
        cap = D17_CAPS[width]
        if len(second) > cap:
            raise ValueError(f'Sparse cut-three certificate {i} exceeds its preparation cap')
        key = width, second
        if key not in templates:
            templates[key] = fastcore.outputs(width, (sparse_first(cap), second))
        lifted = {fixed | word for word in mapped_image(templates[key], order, dual)}
        if not lifted <= third_image(layers):
            raise ValueError(f'Sparse cut-three certificate {i} fails signed image inclusion')
        known[layers] = f'D(17) sparse cut-three certificate {i}'
    return known


def cover_layers(cover, prefixes):
    if ((cover.get('width', WIDTH), cover.get('remaining_layers', 7)) != (WIDTH, 7)
            or cover['start'] not in prefixes):
        raise ValueError('Sparse cut-three proofs need an eighteen-wire, seven-layer cover')
    targets = [layers_key(layers) for layers in cover['targets']]
    prefix = prefixes[cover['start']]
    sources = [(*prefix, layers_key((row['third'],))[0]) for row in cover['coverage']]
    if (len(set(targets)) != len(targets) or len(set(sources)) != len(sources)
            or any(type(row['target']) is not int or not 0 <= row['target'] < len(targets)
                   for row in cover['coverage'])):
        raise ValueError('The cover repeats a prefix or refers to a missing proof target')
    return targets, sources


def apply_proofs(cover, prefixes, known):
    """Add verified target proofs and reuse verified images on source-only rows."""
    targets, sources = cover_layers(cover, prefixes)
    rows = cover['coverage']
    fixed = {int(index): proof for index, proof in cover['fixed_lemmas'].items()}
    pending = {row['target'] for row in rows}
    before_open = len(pending - fixed.keys())
    before_sources = sum(row['target'] in fixed for row in rows)
    open_targets = [targets[index] for index in pending - fixed.keys()]
    open_sources = [source for source, row in zip(sources, rows, strict=True)
                    if row['target'] not in fixed]
    wanted = set(open_targets).union(open_sources)
    matches = {layers: dict(lemma=known[layers], output_permutation=IDENTITY, complement=False)
               for layers in wanted & known.keys()}
    matches.update(fixed_matches(image_keys(wanted - known.keys()), known))
    indices = {layers: i for i, layers in enumerate(targets)}
    by_name = {name: layers for layers, name in known.items()}
    for index in pending - fixed.keys():
        if targets[index] in matches:
            fixed[index] = matches[targets[index]]
    for source, row in zip(sources, rows, strict=True):
        if row['target'] in fixed or source not in matches:
            continue
        witness = matches[source]
        proof = by_name[witness['lemma']]
        index = indices.setdefault(proof, len(targets))
        if index == len(targets):
            targets.append(proof)
        fixed.setdefault(index, dict(lemma=witness['lemma'], output_permutation=IDENTITY, complement=False))
        row.update(target=index, output_permutation=witness['output_permutation'],
                   complement=witness['complement'])
    for source, row in zip(sources, rows, strict=True):
        if row['target'] not in fixed:
            continue
        if not map_image(third_image(targets[row['target']]), tuple(row['output_permutation']),
                         row['complement']) <= third_image(source):
            raise ValueError('A settled source third does not contain its proof target')
    cover['targets'], cover['fixed_lemmas'] = targets, fixed
    settled = sum(row['target'] in fixed for row in rows)
    open_targets = len({row['target'] for row in rows} - fixed.keys())
    cover['counts'].update(proof_targets=len(targets), reused_targets=len(fixed), reused_thirds=settled)
    return dict(open_targets_before=before_open, open_targets_after=open_targets,
                settled_sources_before=before_sources, settled_sources_after=settled)


def discover_cover(visitor, search, cover, prefixes, widths):
    targets, sources = cover_layers(cover, prefixes)
    fixed = set(map(int, cover['fixed_lemmas']))
    proofs = {}
    for width in widths:
        refs = sparse_two_layer_images(width, D17_CAPS[width])
        bank = SignedImageBank(search, refs, width, None, min(map(len, refs.values())), budget=-1)
        checked = set()

        def discover(layers):
            if layers in proofs or layers in checked:
                return
            checked.add(layers)
            hit, _ = matching_slice(visitor, bank, third_image(layers))
            if hit is not None:
                (second, fixed_bits, dual, order), _ = hit
                proofs[layers] = dict(layers=layers, width=width, second=second,
                                     fixed=fixed_bits, complement=dual, order=order)

        before = len(proofs)
        for i, layers in enumerate(targets):
            if i not in fixed:
                discover(layers)
                if layers in proofs:
                    fixed.add(i)
        for source, row in zip(sources, cover['coverage'], strict=True):
            if row['target'] not in fixed:
                discover(source)
        print(f'{width} reals. {len(proofs) - before:,} inclusions on {len(checked):,} images.', flush=True)
    return list(proofs.values())


def register_proofs(known, checkpoints):
    from r0381_sparse_thirds import CERTIFICATE
    from signed_branch_replay import fixed_third_receipt_directory, save_fixed_third_receipt

    receipts = fixed_third_receipt_directory(checkpoints, sha256(CERTIFICATE.read_bytes()).hexdigest())
    for layers in known:
        save_fixed_third_receipt(receipts, layers)


def transport_second_layer_proofs(path, prefix):
    """Reuse cut-three witnesses when disjoint comparisons are added to layer two."""
    from r0381_third_cover import pack_image, packed_layer, variable_tables
    from sparse_third_projections import read_records, route_placement
    from signed_fourth_cover import BITS

    known = checked_proofs(path)
    parents = {layers[:2] for layers in known}
    if len(parents) != 1:
        raise ValueError('Expected cut-three proofs from one two-layer start')
    parent, = parents
    if parent[0] != prefix[0] or not set(parent[1]) < set(prefix[1]):
        raise ValueError('The destination must extend the same first and second matchings')
    added = tuple(sorted(set(prefix[1]) - set(parent[1])))
    before = pack_image(fastcore.outputs(WIDTH, parent))
    after = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, after))
    group = third_symmetries(after)
    ones = variable_tables(WIDTH)
    choices = []
    for reversed_edges in product((False, True), repeat=len(added)):
        restricted = before
        swaps = 0
        for (a, b), reverse in zip(added, reversed_edges, strict=True):
            if reverse:
                swaps |= BITS[a, b]
                a, b = b, a
            restricted &= ~(ones[a] & ~ones[b])
        _, order = route_placement(0, IDENTITY, swaps)
        choices.append((restricted, order, swaps))

    templates = {}
    transferred = {}
    for row in read_records(path):
        width = row['width']
        second = layers_key((row['second'],))[0]
        key = width, second
        if key not in templates:
            templates[key] = fastcore.outputs(width, (sparse_first(D17_CAPS[width]), second))
        order = tuple(row['order'])
        hard = {row['fixed'] | word for word in mapped_image(templates[key], order, row['complement'])}
        packed = pack_image(hard)
        third = layers_key(row['layers'])[2]
        for restricted, permutation, swaps in choices:
            if packed & ~packed_layer(restricted, third):
                continue
            moved = tuple((permutation[a], permutation[b]) for a, b in third)
            normalized = tuple(sorted(tuple(sorted(edge)) for edge in moved))
            if not active.issuperset(normalized):
                continue
            canonical = min(tuple(sorted(tuple(sorted((p[a], p[b]))) for a, b in normalized)) for p, _ in group)
            if canonical in transferred:
                continue
            fixed, wires = route_placement(row['fixed'], order, swaps)
            undo = sum(BITS[b, a] for a, b in moved if a > b)
            fixed, wires = route_placement(fixed, wires, undo)
            witness = {fixed | word for word in mapped_image(templates[key], wires, row['complement'])}
            if not witness <= fastcore.apply_layer(WIDTH, after, normalized):
                raise ValueError('A transported cut-three witness failed direct inclusion')
            transferred[canonical] = dict(row, layers=(*prefix, normalized), order=wires, fixed=fixed)
    return list(transferred.values())


def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--proofs', type=Path, nargs='?', const=PROOFS,
                      help='verify the saved signed inclusions')
    mode.add_argument('--scan-cover', type=Path,
                      help='discover signed proofs for the open rows of an image cover')
    mode.add_argument('--transport-second', type=Path,
                      help='transport existing proofs to a start with an extended second matching')
    parser.add_argument('--case', default='n18-r0000')
    parser.add_argument('--width', type=int, choices=tuple(D17_CAPS), action='append')
    parser.add_argument('--cover', type=Path, help='apply checked proofs to this existing image cover')
    parser.add_argument('--fourth-checkpoints', type=Path,
                        help='register checked proofs for reuse by the signed branch replay')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if (args.cover is not None or args.fourth_checkpoints is not None) and args.proofs is None:
        parser.error('--cover and --fourth-checkpoints require --proofs')
    if any(path is not None for path in (args.cover, args.scan_cover, args.transport_second)) != (args.output is not None):
        parser.error('--output is required when applying, discovering, or transporting proofs')
    if args.transport_second is not None:
        from sparse_third_projections import write_records

        prefix = next((layers_key(row['layers']) for row in map(json.loads, COVER.read_bytes().splitlines())
                       if row['case_id'] == args.case), None)
        if prefix is None:
            parser.error('Unknown destination case')
        records = transport_second_layer_proofs(args.transport_second, prefix)
        write_records(args.output, records)
        print(f'{len(records):,} transported cut-three proofs at {args.case}.', flush=True)
        return
    if args.proofs is not None or args.scan_cover is not None:
        prefixes = {row['case_id']: layers_key(row['layers'])
                    for row in map(json.loads, COVER.read_bytes().splitlines())}
        if args.proofs is not None:
            known = checked_proofs(args.proofs)
            print(f'{len(known):,} sparse cut-three images verified.', flush=True)
            if args.fourth_checkpoints is not None:
                register_proofs(known, args.fourth_checkpoints)
                print(f'{len(known):,} fixed-third proofs registered for reuse.', flush=True)
            if args.cover is not None:
                cover = json.loads(args.cover.read_bytes())
                print(json.dumps(apply_proofs(cover, prefixes, known)), flush=True)
                args.output.write_text(json.dumps(cover) + '\n')
        else:
            cover = json.loads(args.scan_cover.read_bytes())
            with TemporaryDirectory(prefix='d18-sparse-cut-three-') as temporary:
                records = discover_cover(compile_visitor(temporary), opened_search(compile_search(temporary)),
                                         cover, prefixes, args.width or D17_CAPS)
            raw = (json.dumps(records, separators=(',', ':')) + '\n').encode()
            args.output.write_bytes(gzip.compress(raw, mtime=0) if args.output.suffix == '.gz' else raw)
        return
    row = next((row for row in map(json.loads, COVER.read_bytes().splitlines())
                if row['case_id'] == args.case and len(row['layers'][1]) == WIDTH // 2), None)
    if row is None:
        parser.error('The requested case must have a perfect second layer')
    with TemporaryDirectory(prefix='d18-sparse-cut-three-') as temporary:
        visitor = compile_visitor(temporary)
        search = opened_search(compile_search(temporary))
        for width, refs, minimum, thirds, fibers, hits in audit(visitor, search, row,
                                                               args.width or D17_CAPS):
            print(f'{width} reals. {refs:,} templates with at least {minimum:,} states. '
                  f'{fibers:,} eligible fibers checked across {thirds:,} perfect-third classes. '
                  f'{hits:,} classes excluded.', flush=True)


if __name__ == '__main__':
    main()
