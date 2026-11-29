#!/usr/bin/env python3
"""Verify the signed catalogue row cover for a fourth-matching family."""

import argparse
from collections import defaultdict
from functools import cache
import gzip
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from r0381_block_merger import replay_catalogues
from r0381_sparse_thirds import CERTIFICATE, COVER, HAND, WIDTH, edge_bits, fastcore, mate_constraints, trace_cut
from n0116_signed_family import WIDE_BITS, WIDE_GEOMETRY, check_embedding, signed_product
from d17_fourth_compatibility import edges_in, extensions, join, lift
from signed_fourth_cover import peak_matchable, projection_input, screen_fourths
from two_layer_cover import type_step


RECORD = Path(__file__).resolve().parent / 'results' / 'r0116-row-cover.json'
R0379_RECORD = RECORD.with_name('r0379-three-pair-rows.json')


def matching_mask(layer):
    wires = [v for edge in layer for v in edge]
    if len(set(wires)) != len(wires):
        raise ValueError('A recorded layer repeats a wire')
    return sum(WIDE_BITS[tuple(edge)] for edge in layer)


def real_change_scope(fiber, signs):
    """Find comparisons that can change a real value or its physical position."""
    real = sum(1 << v for v, sign in enumerate(signs) if not sign)
    swaps = set(fastcore.nonredundant(WIDTH, fiber))
    return sum(WIDE_BITS[e] for e, ends in WIDE_GEOMETRY if ends & real and e in swaps)


def pairwise_rows(views):
    """Delete each projected row that has no compatible row in another view."""
    views = tuple(views)
    scopes = [scope for scope, _ in views]
    rows = [domain for _, domain in views]
    pairs = tuple(permutations(range(len(scopes)), 2))
    sweeps = 0

    @cache
    def occupied(mask):
        return sum(WIDE_GEOMETRY[i][1] for i in edges_in(mask))

    while True:
        previous = tuple(map(len, rows))
        for a, b in pairs:
            overlap = scopes[a] & scopes[b]
            choices = defaultdict(set)
            for mask, wires in rows[b]:
                choices[mask & overlap].add(wires)
            remaining = []
            for mask, wires in rows[a]:
                shared = mask & overlap
                unmatched = wires ^ occupied(shared)
                if any(unmatched & other == 0 for other in choices.get(shared, ())):
                    remaining.append((mask, wires))
            rows[a] = remaining
        sizes = tuple(map(len, rows))
        if sizes == previous:
            return rows, sweeps
        sweeps += 1
        if 0 in sizes:
            return rows, sweeps


def replay_selected(token, proof, names, depth, views, jobs):
    refs = sorted({view[3] for view in views})
    templates, atlas = replay_catalogues(token, [proof[names][ref] for ref in refs], depth, jobs)
    return dict(zip(refs, zip(templates, atlas, strict=True), strict=True))


def verify(prefix, record, fifth, sixth):
    third, fourth = (tuple(map(tuple, record[key])) for key in ('third', 'fourth'))
    matching_mask(third)
    fourth_mask = matching_mask(fourth)
    image = fastcore.outputs(WIDTH, [*prefix, third])
    wide = fastcore.apply_layer(WIDTH, image, fourth)
    fourth_scope = 0

    def cut_four(real, positive, pairs):
        nonlocal fourth_scope
        fiber, signs = signed_product(image, real, positive, pairs)
        # This check preserves the complete signed output of the fourth layer.
        fourth_scope |= sum(WIDE_BITS[e] for e in fastcore.nonredundant(WIDTH, fiber))
        return fastcore.apply_layer(WIDTH, fiber, fourth), type_step(signs, fourth)

    lifted = []
    for real, positive, pairs, ref, dest in record['fifth_views']:
        output, signs = cut_four(real, positive, pairs)
        template, (scope, rows) = fifth[ref]
        check_embedding(output, signs, template, dest)
        lifted.append(lift(scope, rows, dest, ambient=WIDTH))

    effects = []
    first_counts = None
    for effect in record['sixth_effects']:
        layer = tuple(map(tuple, effect['fifth']))
        selected = matching_mask(layer)
        sensitive = 0
        views = []
        atlas = []
        for real, positive, pairs, ref, dest in effect['views']:
            output, signs = cut_four(real, positive, pairs)
            sensitive |= real_change_scope(output, signs)
            template, catalogue = sixth[ref]
            check_embedding(fastcore.apply_layer(WIDTH, output, layer), type_step(signs, layer), template, dest)
            views.append((len(atlas), tuple(dest)))
            atlas.append(catalogue)
        if selected & ~sensitive:
            raise ValueError('A fifth-layer effect contains an irrelevant comparison')
        effects.append((sensitive, selected))

        check = mate_constraints(atlas)
        exclusions = check(views[1:], include_bans=True)
        if exclusions is None:
            raise ValueError('The supporting views must provide mate bans for this proof')
        _, banned = exclusions
        _, rows = lift(*atlas[0], views[0][1], ambient=WIDTH)
        if any(mask & banned == 0 for mask, _ in rows):
            raise ValueError('A row of the target sixth catalogue remains')
        if first_counts is None:
            individual = [check([view], include_bans=True)[1] for view in views[1:]]
            first_counts = len(rows), tuple(sum(mask & blocked == 0 for mask, _ in rows)
                                             for blocked in individual)
    if first_counts != (43, (13, 16)):
        raise ValueError('The first three-view row cover changed')

    all_edges = (1 << len(WIDE_BITS)) - 1
    scope, partial = join(lifted, all_edges)
    common = list(extensions(scope, partial, all_edges, ambient=WIDTH))
    active = sum(WIDE_BITS[e] for e in fastcore.nonredundant(WIDTH, wide))
    if (scope.bit_count(), len(partial), len(common), sum(m & ~active == 0 for m in common)) != (85, 3, 76, 28):
        raise ValueError('The fifth matching census changed')
    if any(not any(m & s == required for s, required in effects) for m in common):
        raise ValueError('A fifth matching falls outside the signed row cover')

    core = fourth_mask & fourth_scope
    used = sum(WIDE_GEOMETRY[i][1] for i in edges_in(core))
    fourths = set(extensions(fourth_scope, {(core, used)}, all_edges, ambient=WIDTH))
    if fourths != {fourth_mask, fourth_mask ^ WIDE_BITS[0, 6]}:
        raise ValueError('The fourth-matching family changed')
    print(f'{len(fourths)} fourth matchings. All {len(common)} fifths are covered by '
          f'{len(effects)} signed row obstructions.', flush=True)


def verify_r0379_fifths(prefix, record, fifth, native_screen=None):
    third = tuple(map(tuple, record['third']))
    matching_mask(third)
    image = fastcore.outputs(WIDTH, [*prefix, third])
    all_edges = (1 << len(WIDE_BITS)) - 1
    product = record['eleven_real']
    real, positive, pairs = (product[key] for key in ('real', 'positive', 'pairs'))
    paired_wires = {v for pair in pairs for v in pair}
    if (len(set(real)) != 11 or len(pairs) > 4 or len(paired_wires) != 2 * len(pairs)
            or not paired_wires <= set(real) or set(positive).intersection(real)):
        raise ValueError('The eleven-real product does not meet the S11 premise')
    _, eleven_signs = signed_product(image, real, positive, pairs)
    paired = {tuple(sorted(edge)) for edge in pairs}
    narrow_edges = tuple(edge_bits(9))
    if native_screen is not None:
        templates, catalogues = zip(*fifth.values(), strict=True)
        header = projection_input(templates, catalogues)
        eleven_input = [(sum(1 << v for v in real), sum(1 << v for v in positive), pairs)]
    for example in record['fourths']:
        fourth = tuple(map(tuple, example['fourth']))
        fourth_mask = matching_mask(fourth)

        def checked_view(view):
            wires, positive, pairs, ref, dest = view
            fiber, signs = signed_product(image, wires, positive, pairs)
            output = fastcore.apply_layer(WIDTH, fiber, fourth)
            template, catalogue = fifth[ref]
            check_embedding(output, type_step(signs, fourth), template, dest)
            return ref, tuple(dest)

        domains = [lift(*fifth[ref][1], dest, ambient=WIDTH)
                   for ref, dest in map(checked_view, example['views'])]
        counts = [len(join(domains[:i], all_edges)[1]) for i in range(1, len(domains) + 1)]
        rows, sweeps = pairwise_rows(domains)
        if counts != example['counts'] or counts[-1] or all(rows) or sweeps != 1:
            raise ValueError('A three-pair fifth-layer contradiction changed')

        if sum(a in real and b in real and (a, b) not in paired for a, b in fourth) > 4:
            raise ValueError('The projected fourth exceeds the S11 comparison allowance')
        eleven = sum(1 << v for v, sign in enumerate(type_step(eleven_signs, fourth)) if sign == 0)
        if tuple(edges_in(eleven)) != tuple(product['destination']):
            raise ValueError('The eleven-real routing changed')
        atlas, views, peaks = [], [], []
        for ref, dest in map(checked_view, example['peak_views']):
            scope, rows = fifth[ref][1]
            if any(row.bit_count() != 4 for row in rows):
                raise ValueError('A nine-wire catalogue does not require four fifth comparisons')
            ordered = [tuple(sorted((dest[a], dest[b]))) for i, (a, b) in enumerate(narrow_edges)
                       if not scope >> i & 1]
            peaks.append((sum(1 << v for v in dest), ordered))
            views.append((len(atlas), dest))
            atlas.append((scope, rows))
        constraints = mate_constraints(atlas)(views, include_bans=True)
        if constraints is None:
            raise ValueError('The selected nine-wire mate restrictions already contradict each other')
        _, banned = constraints
        active = {edge for edge, mask in WIDE_BITS.items() if not banned & mask}
        if not peak_matchable(active, peaks) or peak_matchable(active, [(eleven, ()), *peaks]):
            raise ValueError('The joint nine- and eleven-wire omission proof changed')
        if native_screen is not None:
            projected = []
            for wires, high, ordered, _, _ in example['peak_views']:
                signs = tuple(0 if v in wires else 1 if v in high else -1 for v in range(WIDTH))
                projected.append(trace_cut(signs, {tuple(edge) for edge in ordered}))
            scopes = [(fourth_mask, len(fourth))]
            base = screen_fourths(native_screen, header, projected, fourth, scopes, omissions=True)
            combined = screen_fourths(native_screen, header, projected, fourth, scopes, omissions=True,
                                     eleven_slices=eleven_input)
            if base != (1, [fourth]) or combined != (1, []):
                raise ValueError('The native S11 omission proof disagrees with the certificate')
        print(f'Fourth {fourth}. Joined fifth rows {counts}. S11 excludes the joint omission budgets.',
              flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=3)
    parser.add_argument('--r0379-fifths', action='store_true',
                        help='replay six fifth-layer contradictions using a single three-pair catalogue')
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    record = json.loads((R0379_RECORD if args.r0379_fifths else RECORD).read_text())
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    source = COVER.read_bytes()
    if sha256(source).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    prefix = next(row['layers'] for row in map(json.loads, source.splitlines())
                  if row['case_id'] == record['case'])
    with TemporaryDirectory(prefix='d18-row-cover-') as temporary:
        token = Path(temporary) / 'tokcore2'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(token)], check=True)
        if args.r0379_fifths:
            views = [view for example in record['fourths'] for key in ('views', 'peak_views') for view in example[key]]
            fifth = replay_selected(token, proof, 'templates', 2, views, args.jobs)
            native_screen = Path(temporary) / 'signed-mate-screen'
            subprocess.run(['c++', '-O3', '-std=c++17', str(Path(__file__).with_name('signed_mate_screen.cpp')),
                            '-o', str(native_screen)], check=True)
            verify_r0379_fifths(prefix, record, fifth, native_screen)
            return
        fifth = replay_selected(token, proof, 'templates', 2, record['fifth_views'], args.jobs)
        sixth = replay_selected(token, proof, 'sixth_templates', 3,
                                [view for effect in record['sixth_effects'] for view in effect['views']], args.jobs)
        verify(prefix, record, fifth, sixth)


if __name__ == '__main__':
    main()
