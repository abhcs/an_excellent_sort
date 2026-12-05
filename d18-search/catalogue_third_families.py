"""Pull checked overlaps of narrow catalogues back through a whole matching family."""

from argparse import ArgumentParser
from functools import reduce
from hashlib import sha256
import json
from operator import and_, or_
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from augmentation_cover import third_symmetries
from d17_cut_four import D17CutBank, checked_fifth_pattern
from fifth_preimage_guards import incident_mask
from fifth_preimage_orientations import minimum_preimage_supports, oriented_preimage_support
from fifth_slice_families import checked_layers
from projected_catalogue_cover import (
    NARROW, narrow_catalogues, placed_images, replay_proofs, signed_lifts,
)
from r0381_obligation_cover import COVER, WIDTH, fastcore, layers_key, prefix_image, third_image
from signed_fourth_cover import BITS, edges_in
from sparse_third_descent import compile_counter, count_unions, request
from sparse_third_projections import covered_masks, read_records, symmetric_patterns, write_records
from third_product_families import ProductRule, census, checked_rules, checked_transfers, family_graphs


def witness_choices(proof):
    for raw_second, raw_order in proof['chosen']:
        second, = checked_layers(NARROW, (raw_second,), 1)
        yield second, tuple(raw_order)


def target_image(proof, lifts):
    """Combine the signed images in a single proved overlap geometry."""
    words = set()
    for (second, order), (fixed, dual) in zip(witness_choices(proof), lifts, strict=True):
        if (type(fixed) is not int or not 0 <= fixed < 1 << WIDTH or type(dual) is not bool
                or any(fixed >> wire & 1 for wire in order)):
            raise ValueError('Invalid signed lift of an overlap placement')
        words.update(word | fixed for word in placed_images(second, order)[int(dual)])
    return frozenset(words)


def effective_projection(support, third, target, free):
    projection = checked_fifth_pattern(support, third, target)
    required = sum(BITS[third[index]] for index in edges_in(free))
    if projection is None or projection[1] != required:
        raise ValueError('The preimage support does not realize its stated projection')
    return ProductRule(*projection)


def local_rule(rule, legal):
    """Ignore ordered or occupied edges when applying a rule on this start."""
    return ProductRule(rule.required | (rule.scope & legal & ~incident_mask(rule.required)), rule.required)


def learn(parent, proofs, layers, legal):
    families = {}
    for index, (proof, target_layers) in enumerate(zip(proofs, layers, strict=True)):
        third = target_layers[2]
        image = third_image(target_layers)
        lifts = [next(signed_lifts(image, second, order)) for second, order in witness_choices(proof)]
        target = target_image(proof, lifts)
        for support in minimum_preimage_supports(parent, third, target, limit=16):
            projection = checked_fifth_pattern(support, third, target)
            if projection is None:
                raise ValueError('A learned support omitted part of its hard image')
            _, required = projection
            active = set(fastcore.nonredundant(WIDTH, support))
            free = sum(1 << i for i, edge in enumerate(third) if BITS[edge] & required)
            reverse = sum(1 << i for i, edge in enumerate(third) if not (free >> i & 1) and edge in active)
            rule = ProductRule(*projection)
            families.setdefault(local_rule(rule, legal),
                                dict(reference=index, lifts=lifts, free=free, reverse=reverse))
    return tuple(families.values())


def checked_families(parent, proofs, layers, families):
    for record in families:
        index = record['reference']
        if type(index) is not int or not 0 <= index < len(proofs):
            raise ValueError('Unknown overlap proof for a third family')
        target = target_image(proofs[index], record['lifts'])
        third = layers[index][2]
        support = oriented_preimage_support(parent, third, target, record['free'], record['reverse'])
        yield support, effective_projection(support, third, target, record['free'])


def portable_supports(checked):
    """Drop fixed wires while preserving the scope and required comparison labels."""
    for source, rule in checked:
        real = reduce(or_, source) ^ reduce(and_, source)
        wires = tuple(edges_in(real))
        columns = {wire: 1 << i for i, wire in enumerate(wires)}
        image = frozenset(sum(columns[wire] for wire in edges_in(word & real)) for word in source)
        yield wires, image, rule


def residual_census(frontier, prefix, rules):
    remaining, = read_records(frontier)
    thirds = [checked_layers(WIDTH, (third,), 1)[0] for third in remaining['open_thirds']]
    if (remaining['size'] != 6 or any(len(third) != 6 for third in thirds)
            or len(set(thirds)) != len(thirds) or len(thirds) != remaining['remaining']):
        raise ValueError('Expected a distinct size-six residual inventory')
    parent = prefix_image(prefix)
    active = set(fastcore.nonredundant(WIDTH, parent))
    patterns = tuple(symmetric_patterns(rules, active, third_symmetries(parent)))
    covered = {i for i, _, _ in covered_masks(thirds, patterns)}
    opened = [third for i, third in enumerate(thirds) if i not in covered]
    return dict(case=remaining['case'], size=6, before=len(thirds), excluded=len(covered),
                remaining=len(opened), open_thirds=opened)


def larger_census(case, prefix, previous, rules, sizes, directory):
    counter = compile_counter(directory)
    for size in sizes:
        if size == WIDTH // 2:
            parent = prefix_image(prefix)
            active = set(fastcore.nonredundant(WIDTH, parent))
            group = third_symmetries(parent)
            before, total = count_unions(counter, (
                request(0, family_graphs(active, previous), group, ()),
                request(1, family_graphs(active, (*previous, *rules)), group, ()),
            ))
            yield dict(case=case, size=size, prior_exclusions=before[3], excluded=total[3] - before[3],
                       total_exclusions=total[3])
            continue
        before = census(prefix, dict(case=case), previous, directory, counter, size)
        total = census(prefix, dict(case=case), (*previous, *rules), directory, counter, size)
        if not before['excluded'] <= total['excluded'] <= before['before'] == total['before']:
            raise ValueError('The family unions disagree with the previous census')
        yield dict(case=case, size=size, structural_frontier=total['before'],
                   prior_exclusions=before['excluded'], excluded=total['excluded'] - before['excluded'],
                   remaining=total['remaining'])


def checked_source(path, replay_cache, directory, *, references=None):
    """Replay the archived narrow impossibilities for one source start."""
    proofs = read_records(path)
    layers = [checked_layers(WIDTH, proof['layers'], 3) for proof in proofs]
    if not layers or len(set(layers)) != len(layers) or any(proof.get('possible') is not False for proof in proofs):
        raise ValueError('Expected distinct, previously closed fixed thirds')
    prefix = layers[0][:2]
    case = next((row['case_id'] for row in map(json.loads, COVER.read_bytes().splitlines())
                 if layers_key(row['layers']) == prefix), None)
    if not case or any(target[:2] != prefix for target in layers):
        raise ValueError('The source catalogue proofs must belong to one two-layer start')
    screen = directory / 'projected_fourth_screen'
    source = Path(__file__).with_name('projected_fourth_screen.cpp')
    subprocess.run(['c++', '-O3', '-std=c++17', str(source), '-o', str(screen)], check=True)
    catalogue = narrow_catalogues(D17CutBank(directory), replay_cache)
    selected = tuple(range(len(proofs))) if references is None else tuple(sorted(references))
    if any(type(i) is not int or not 0 <= i < len(proofs) for i in selected):
        raise ValueError('Unknown source fixed-third proof')
    _, geometries = replay_proofs([layers[i] for i in selected], [proofs[i] for i in selected], screen, catalogue)
    print(f'{len(selected):,} fixed-third proofs checked using {geometries:,} overlap geometries.', flush=True)
    return case, proofs, layers


def archived_families(path, case, identity):
    archive = read_records(path)
    if archive['case'] != case or archive['proof_sha256'] != identity:
        raise ValueError('The families refer to a different catalogue proof archive')
    return archive['families']


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('catalogue', type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--learn', type=Path, help='save compact matching-family witnesses')
    mode.add_argument('--families', type=Path, help='replay saved matching-family witnesses')
    parser.add_argument('--frontier', type=Path, help='also screen the specified size-six residual')
    parser.add_argument('--self-transfers', type=Path, help='include new signed placements on the source start')
    parser.add_argument('--products', type=Path, help='earlier product preimages for the larger census')
    parser.add_argument('--size', type=int, action='append', choices=(7, 8, 9))
    parser.add_argument('--output', type=Path, help='save the census and any resulting residual')
    parser.add_argument('--replay-cache', type=Path)
    args = parser.parse_args()
    if bool(args.products) != bool(args.size):
        parser.error('A larger census needs both --size and --products')
    if args.self_transfers and not args.families:
        parser.error('Self-transfers require the source family archive')
    reads = {path.resolve() for path in (args.catalogue, args.families, args.frontier, args.products,
                                        args.self_transfers) if path}
    writes = [path.resolve() for path in (args.learn, args.output) if path]
    if reads.intersection(writes) or len(set(writes)) != len(writes):
        parser.error('The input and output paths must be distinct')
    identity = sha256(args.catalogue.read_bytes()).hexdigest()
    rows = []
    with TemporaryDirectory(prefix='d18-catalogue-third-families-') as temporary:
        directory = Path(temporary)
        case, proofs, layers = checked_source(args.catalogue, args.replay_cache, directory)
        prefix = layers[0][:2]
        parent = prefix_image(prefix)
        legal = sum(BITS[edge] for edge in fastcore.nonredundant(WIDTH, parent))
        if args.learn:
            families = learn(parent, proofs, layers, legal)
        else:
            families = archived_families(args.families, case, identity)
        checked = tuple(checked_families(parent, proofs, layers, families))
        rules = tuple(sorted({local_rule(rule, legal) for _, rule in checked}))
        print(f'{len(checked):,} checked preimage supports define {len(rules):,} local matching families.', flush=True)
        if args.learn:
            write_records(args.learn, dict(case=case, proof_sha256=identity, families=families))
        if args.self_transfers:
            relocated = read_records(args.self_transfers)
            if relocated['families_sha256'] != sha256(args.families.read_bytes()).hexdigest():
                raise ValueError('The self-transfers use a different preimage archive')
            placed = [('catalogue', *row) for row in relocated['placements'][case]]
            translated = checked_transfers(parent, placed, {'catalogue': tuple(portable_supports(checked))})
            rules = tuple(sorted(set(rules) | {local_rule(rule, legal) for rule in translated}))
            print(f'{len(placed):,} checked self-transfers give {len(rules):,} combined matching families.', flush=True)
        if args.frontier:
            row = residual_census(args.frontier, prefix, rules)
            if row['case'] != case:
                raise ValueError('The residual uses a different two-layer start')
            rows.append(row)
            print({key: value for key, value in row.items() if key != 'open_thirds'}, flush=True)
        if args.size:
            product, = (row for row in read_records(args.products) if row['case'] == case)
            previous = checked_rules(parent, product['proofs'])
            for row in larger_census(case, prefix, previous, rules, args.size, directory):
                rows.append(row)
                print(row, flush=True)
    if args.output:
        write_records(args.output, rows)


if __name__ == '__main__':
    main()
