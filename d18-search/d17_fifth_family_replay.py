#!/usr/bin/env python3
"""Replay checked cut-five families as constraints on the fifth matching."""

import argparse
from collections import defaultdict
from functools import lru_cache
import gzip
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from d17_cut_four import (
    D17CutBank, archived_five_layer_templates, checked_fifth_pattern, double_release_archive, edges_incident_to,
    edges_within, fibers, fourth_family_archive, fourth_preimage_archive, shared_track_positions, unordered_pairs,
)
from d17_fifth_intersection import checked_prefix, matching_masks, nonredundant_mask
from d17_fourth_compatibility import checked_slice, extensions, lift
from d17_residual_replay import ARCHIVE, width11_references
from diamond_classes import mapped_image
from diamond_slice_replay import check_layers
from half_blind_fifth import first_has_completion
from late_layer_rules import d17_frontier, matchings, selected_matchings
from nine_wire_merge_atlas import merge_catalogue
from r0381_block_merger import compile_fiber_counter, compile_token, replay_catalogues
from r0381_obligation_cover import map_image
from r0381_sparse_thirds import CERTIFICATE, COVER, HERE, WIDTH, edge_bits, edges_in, fastcore, image_lookup
from signed_branch_replay import (
    FIXED_THIRD_LEMMAS, enumerate_shifted_fifths_batch, prepare_fifth_problems, shifted_edges, sorted_pair_views,
)
from signed_fourth_cover import BITS


PROOF = HERE / 'results' / 'r0381-d17-fifth-families.json'
FIFTH_SUPPORT_TRANSFERS = HERE / 'results' / 'r0381-d17-fifth-support-transfers.json.gz'
FIFTH_SUPPORT_PREIMAGES = HERE / 'results' / 'r0381-d17-fifth-support-preimages.json.gz'
FIFTH_SUPPORT_PREIMAGE_PLACEMENTS = HERE / 'results' / 'r0381-d17-fifth-support-preimage-placements.json.gz'
NARROW = 9
NARROW_BITS = edge_bits(NARROW)
WIDE_EDGES = tuple(edge_bits(WIDTH))


def matching(layer):
    check_layers([layer], set(range(WIDTH)))
    if any(a >= b for a, b in layer):
        raise ValueError('Expected a min-first matching in the family proof')
    return tuple(sorted(map(tuple, layer)))


@lru_cache(maxsize=1024)
def allowed_rows(scope, excluded):
    return tuple(row for row in matching_masks(NARROW) if row & ~scope == 0 and row not in excluded)


def narrow_projections(image, recipes, bank):
    groups = defaultdict(set)
    for real, fixed, fifth, (ref, high, dual, order) in recipes:
        if not (0 <= real < 1 << WIDTH and 0 <= fixed < 1 << WIDTH and 0 <= high < 1 << WIDTH
                and not real & fixed and real.bit_count() == NARROW
                and type(dual) is bool and len(set(order)) == len(order) == NARROW
                and all(0 <= wire < WIDTH for wire in order) and not any(high >> wire & 1 for wire in order)):
            raise ValueError('Invalid signed placement in the family proof')
        source = fibers(image, real).get(fixed, ())
        template = bank.five_layer_templates[NARROW][ref]
        flip = (1 << NARROW) - 1 if dual else 0
        mapped = {high | sum(1 << order[v] for v in edges_in(word ^ flip))
                  for word in fastcore.outputs(NARROW, template)}
        checked = checked_fifth_pattern(source, matching(fifth), mapped)
        if checked is None:
            raise ValueError('The archived image does not occur in the claimed fifth-layer family')
        dest = tuple(edges_in(real))
        index = {wire: i for i, wire in enumerate(dest)}
        scope, pattern = checked
        narrow_scope = narrow_pattern = 0
        for k in edges_in(scope):
            a, b = WIDE_EDGES[k]
            bit = NARROW_BITS[index[a], index[b]]
            narrow_scope |= bit
            if pattern >> k & 1:
                narrow_pattern |= bit
        groups[dest, narrow_scope].add(narrow_pattern)
    return groups


def check_fifth_supports(records):
    """Verify each portable cut-four support against one archived D(17) image."""
    templates = archived_five_layer_templates()[NARROW]
    refs = {ref for _, _, (ref, _, _) in records}
    if any(type(ref) is not int or ref not in templates for ref in refs):
        raise ValueError('Unknown D(17) reference of a portable fifth support')
    references = {ref: fastcore.outputs(NARROW, templates[ref]) for ref in refs}
    supports = []
    for source, layer, (ref, dual, order) in records:
        if (not source or source != sorted(set(source))
                or any(type(word) is not int or not 0 <= word < 1 << NARROW for word in source)
                or type(dual) is not bool or sorted(order) != list(range(NARROW))):
            raise ValueError('Invalid portable fifth support')
        source = frozenset(source)
        projected, = checked_prefix(NARROW, [layer], depth=1)
        scope = unordered_pairs(NARROW, source)
        hard = mapped_image(references[ref], order, dual)
        if not set(projected) <= scope or fastcore.apply_layer(NARROW, source, projected) != hard:
            raise ValueError('A portable support does not give its D(17) exclusion after the projected fifth')
        supports.append((source, scope, projected, hard))
    return supports


def transported_fifth_projection(image, support, fixed, dual, order):
    source, scope, projected, hard = support
    if (type(fixed) is not int or not 0 <= fixed < 1 << WIDTH or type(dual) is not bool
            or len(order) != NARROW or len(set(order)) != NARROW
            or any(type(v) is not int or not 0 <= v < WIDTH or fixed >> v & 1 for v in order)):
        raise ValueError('Invalid placement of a portable fifth support')
    placed = frozenset(fixed | word for word in mapped_image(source, order, dual))
    if not placed <= image:
        raise ValueError('A portable fifth support is absent from the cut-four image')
    effective = tuple(tuple(sorted((order[a], order[b]))) for a, b in projected)
    output_order = list(order)
    for a, b in projected:
        if (order[a] > order[b]) != dual:
            output_order[a], output_order[b] = output_order[b], output_order[a]
    expected = {fixed | word for word in mapped_image(hard, output_order, dual)}
    if fastcore.apply_layer(WIDTH, placed, effective) != expected:
        raise ValueError('A portable fifth support fails its routed projection check')
    return (sum(BITS[tuple(sorted((order[a], order[b])))] for a, b in scope),
            sum(BITS[edge] for edge in effective))


def replay_fifth_support_transfers():
    with gzip.open(FIFTH_SUPPORT_TRANSFERS, 'rt') as stream:
        archive = json.load(stream)
    supports = check_fifth_supports(archive['supports'])
    used = set()
    for layers, cases in archive['starts']:
        root = tuple(matching(layer) for layer in layers)
        if len(root) != 3 or not cases:
            raise ValueError('Expected fourth matchings of a fixed third in the portable fifth archive')
        image = fastcore.outputs(WIDTH, root)
        projection_count = tested = covered = complete = 0
        fourths = set()
        for layer, placements, candidates in cases:
            fourth = matching(layer)
            if fourth in fourths:
                raise ValueError('Duplicate fourth in the portable fifth archive')
            fourths.add(fourth)
            child = fastcore.apply_layer(WIDTH, image, fourth)
            projections = set()
            for ref, fixed, dual, order in placements:
                if type(ref) is not int or not 0 <= ref < len(supports):
                    raise ValueError('Unknown portable fifth support')
                used.add(ref)
                projections.add(transported_fifth_projection(child, supports[ref], fixed, dual, order))
            projection_count += len(projections)
            fifths = {sum(BITS[edge] for edge in matching(candidate)) for candidate in candidates}
            if not fifths or len(fifths) != len(candidates):
                raise ValueError('Duplicate or missing fifth candidates in the portable fifth archive')
            count = sum(any(mask & scope == pattern for scope, pattern in projections) for mask in fifths)
            covered += count
            tested += len(fifths)
            complete += count == len(fifths)
        print(f'{projection_count:,} transported fifth projections on {len(fourths):,} sample fourths. '
              f'{covered:,} of {tested:,} fifths excluded, covering all listed fifths on {complete:,} fourths.')
    if len(used) != len(supports):
        raise ValueError('Unused portable fifth support')
    print(f'{len(used):,} nine-wire supports checked against their D(17) exclusions.')


def routed_fifth_preimages(fourth, rules):
    mask = sum(BITS[edge] for edge in fourth)
    for scope, pattern, swaps, index, dest in rules:
        if mask & scope != pattern:
            continue
        order = list(range(WIDTH))
        for edge in edges_in(mask & swaps):
            a, b = WIDE_EDGES[edge]
            order[a], order[b] = b, a
        yield -index - 1, tuple(order[v] for v in dest[:NARROW])


def fifth_preimage_views(fourth, rules, supports, selected):
    for index, wires in routed_fifth_preimages(fourth, rules):
        _, forbidden_scope, forbidden_matching, _ = supports[index]
        lifted = {(a, b): BITS[tuple(sorted((wires[a], wires[b])))] for a, b in forbidden_scope}
        projection = sum(lifted.values()), sum(lifted[edge] for edge in forbidden_matching)
        if projection in selected:
            yield projection, (sum(NARROW_BITS[e] for e in forbidden_scope),
                               sum(NARROW_BITS[e] for e in forbidden_matching), wires)


def read_fifth_support_preimages():
    from nine_wire_catalogue_transfers import compact_preimage, transport_preimage

    with gzip.open(FIFTH_SUPPORT_PREIMAGES, 'rt') as stream:
        starts = json.load(stream)
    yield from starts
    with gzip.open(FIFTH_SUPPORT_PREIMAGE_PLACEMENTS, 'rt') as stream:
        destinations = json.load(stream)
    for layers, placements, examples in destinations:
        rules = []
        for origin, index, fixed, dual, order in placements:
            if (type(origin) is not int or not 0 <= origin < len(starts)
                    or type(index) is not int or not 0 <= index < len(starts[origin][1])):
                raise ValueError('Unknown source of a portable fifth preimage')
            preimage = compact_preimage(starts[origin][1][index])
            rules.append(transport_preimage(preimage, fixed, dual, tuple(order)))
        yield layers, rules, examples


def replay_fifth_support_preimages(records, jobs, replay_cache):
    """Verify cut-three placements and join their exclusions with the earlier catalogues."""
    from nine_wire_catalogue_families import checked_family_rule, nine_family_starts
    from nine_wire_catalogue_transfers import transported_nine_records
    from r0381_obligation_cover import layers_key
    from r0381_sparse_thirds import signed_views, write_atlas
    from signed_branch_replay import bounded_join_flags, cut_three, write_bounded_views

    with gzip.open(FIFTH_SUPPORT_TRANSFERS, 'rt') as stream:
        supports = check_fifth_supports(json.load(stream)['supports'])
    starts = list(read_fifth_support_preimages())
    selection = tuple(sorted({ref for _, _, examples in starts for _, views, _ in examples for ref, _ in views}))
    references = {i: source for i, (source, _, _, _) in enumerate(supports)}
    with TemporaryDirectory(prefix='d18-portable-fifths-') as temporary:
        directory = Path(temporary)
        token = compile_token(directory, replay_cache=replay_cache)
        templates, atlas = replay_catalogues(token, records, 2, jobs, selection=selection)
        indices = {ref: i for i, ref in enumerate(selection)}
        catalogue_sources = {ref: fastcore.outputs(NARROW, prefix)
                             for ref, prefix in zip(selection, templates, strict=True)}
        counter = compile_fiber_counter(directory)
        binary = directory / 'matching-atlas-screen'
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'matching_atlas_screen.cpp'), '-o', str(binary)],
                       check=True)
        locate = image_lookup(templates, allow_missing=True)
        for layers, raw_rules, examples in starts:
            root = tuple(matching(layer) for layer in layers)
            if len(root) != 3 or not raw_rules or not examples:
                raise ValueError('Invalid fixed third in the fifth support preimages')
            image, _, _, states = cut_three(root[:2], root[2], counter, rich_slices=True)
            rules = {checked_family_rule(image, raw, references) for raw in raw_rules}
            raw_catalogues = (*nine_family_starts().get(layers_key(root), ()), *transported_nine_records(root))
            relevant = [raw for raw in raw_catalogues if raw[2] in catalogue_sources]
            for ref in {raw[2] for raw in relevant}:
                scope = sum(NARROW_BITS[e] for e in unordered_pairs(NARROW, catalogue_sources[ref]))
                if atlas[indices[ref]][0] != scope:
                    raise ValueError('A transported catalogue must project onto unordered pairs')
            prior_rules = {checked_family_rule(image, raw, catalogue_sources) for raw in relevant}
            enlarged = atlas.copy()
            domains = {}
            work = []
            for layer, views, projections in examples:
                fourth = matching(layer)
                possible = set(signed_views(fourth, states, locate))
                possible.update((indices[ref], wires) for ref, wires in routed_fifth_preimages(fourth, prior_rules))
                required = {(indices[ref], tuple(wires)) for ref, wires in views}
                if not required <= possible:
                    raise ValueError('An early fifth proof uses an unavailable catalogue view')
                selected = set(map(tuple, projections))
                placed = dict(fifth_preimage_views(fourth, rules, supports, selected))
                if not selected or placed.keys() != selected:
                    raise ValueError('An early fifth proof is missing a projected exclusion')
                for scope, pattern, wires in placed.values():
                    key = scope, pattern
                    if key not in domains:
                        domains[key] = len(enlarged)
                        enlarged.append((scope, allowed_rows(scope, frozenset((pattern,)))))
                    required.add((domains[key], wires))
                used = {v for edge in fourth for v in edge}
                work.append((required, [edge for edge in WIDE_EDGES if used.intersection(edge)]))
            request = StringIO()
            write_atlas(request, enlarged)
            for i, (views, active) in enumerate(work):
                write_bounded_views(request, i, views, enlarged, active)
            if any(bounded_join_flags(binary, request, len(work))):
                raise ValueError('The early join retains a fifth in the preimage archive')
            print(f'{len(rules):,} cut-three preimages checked. {len(work):,} fourths excluded by the early join.')


def replay_families(records, prefixes, counter, screen, templates, atlas, mergers, bank):
    base_atlas = [*atlas, *mergers.values()]
    refs = {k: len(atlas) + i for i, k in enumerate(mergers)}
    locate = image_lookup(templates, allow_missing=True)
    for name, expected, recipes in records:
        case, third, _ = FIXED_THIRD_LEMMAS[name]
        fourths = {matching(fourth): rows for fourth, rows in recipes}
        if len(fourths) != len(recipes):
            raise ValueError('The family proof repeats a fourth matching')
        prepared = prepare_fifth_problems(prefixes[case], [(third, fourth) for fourth in fourths],
                                          counter, locate, refs, rich_slices=True,
                                          fixed_sixth_products=None, saved_fibers=None)
        enlarged = base_atlas.copy()
        references = {}
        problems = []
        images = []
        for _, fourth, image, _, _, views, active in prepared:
            resolved = False
            for (dest, scope), excluded in narrow_projections(image, fourths[fourth], bank).items():
                key = scope, frozenset(excluded)
                rows = allowed_rows(*key)
                if not rows:
                    resolved = True
                    break
                if key not in references:
                    references[key] = len(enlarged)
                    enlarged.append((scope, rows))
                views.add((references[key], dest))
            if not resolved:
                images.append(image)
                problems.append((views, active))
        candidates = enumerate_shifted_fifths_batch(screen, enlarged, problems)
        total = sum(map(len, candidates))
        if total != expected:
            raise ValueError(f'The family proof leaves {total} fifths for {name}')
        for image, fifths in zip(images, candidates, strict=True):
            for fifth in fifths:
                cut_five = fastcore.apply_layer(WIDTH, image, fifth)
                if bank.fifth_witness(counter, cut_five, widths=(NARROW,)) is None:
                    raise ValueError(f'The family proof retains fifth {fifth} in {name}')
        print(f'{name}. {total:,} fifths generated after the family cuts. All are excluded.', flush=True)


def paired_idle_prefix(prefix):
    second = (*prefix[1][:6], (12, 15), (13, 17), (14, 16))
    third = ((0, 1), (2, 4), (3, 5), (6, 8), (7, 10), (9, 17), (11, 15), (12, 14), (13, 16))
    return prefix[0], second, third


def paired_idle_image(prefix):
    return fastcore.outputs(WIDTH, paired_idle_prefix(prefix))


def paired_idle_8033_prefix(prefix):
    second = (*prefix[1][:6], (12, 17), (13, 14), (15, 16))
    third = ((0, 1), (2, 4), (3, 8), (5, 10), (6, 7), (9, 14), (11, 15), (12, 13), (16, 17))
    return prefix[0], second, third


def refined_fifth_domain(image, fiber, atlas, refs, active, bank):
    """Use a full cut-four fiber to refine its sorted-pair catalogue."""
    real, fixed, _ = fiber
    wires = tuple(edges_in(real))
    source = frozenset(sum(1 << i for i, wire in enumerate(wires) if word >> wire & 1)
                       for word in fibers(image, real)[fixed])
    ref, dest = next(sorted_pair_views((fiber,), refs))
    scope, rows = lift(*atlas[ref], dest, ambient=WIDTH)
    unordered = unordered_pairs(NARROW, source)
    edge_map = {BITS[wires[a], wires[b]].bit_length() - 1: (a, b) for a, b in unordered}
    full_scope = sum(1 << edge for edge in edge_map)
    extra = [WIDE_EDGES[i] for i in edges_in(full_scope & ~scope)]
    if scope & ~full_scope or len({wire for edge in extra for wire in edge}) != 2 * len(extra):
        raise ValueError('The full signed fiber does not extend the sorted-pair scope')
    allowed = sum(BITS[edge] for edge in active) & full_scope
    eligible = ((row, used) for row, used in rows if not row & ~allowed)
    remaining = []
    tried = 0
    for mask in extensions(scope, eligible, allowed, ambient=WIDTH):
        layer = tuple(edge_map[i] for i in edges_in(mask))
        tried += 1
        if not bank.excludes_image(fastcore.apply_layer(NARROW, source, layer)):
            remaining.append(sum(NARROW_BITS[edge] for edge in layer))
    narrow_scope = sum(NARROW_BITS[edge] for edge in unordered)
    return wires, (narrow_scope, tuple(sorted(remaining))), (len(source), tried, len(remaining))


def check_atlas_child_placement(image, source, order, fixed, dual):
    """Verify a signed copy of a narrow atlas child in a wide image."""
    if (len(order) != NARROW or len(set(order)) != NARROW or not 0 <= fixed < 1 << WIDTH
            or any(not 0 <= wire < WIDTH or fixed >> wire & 1 for wire in order) or type(dual) is not bool):
        raise ValueError('Invalid signed placement of an atlas child')
    if not all((word | fixed) in image for word in mapped_image(source, order, dual)):
        raise ValueError('The atlas child fails its signed inclusion check')


def refuted_atlas_child(token, records, reference, first):
    layers = checked_prefix(NARROW, (*records[reference][0], first), depth=3)
    if first_has_completion(token, NARROW, layers):
        raise ValueError('The atlas child admits a five-layer completion')
    return fastcore.outputs(NARROW, layers)


def replay_refined_catalogue_example(prefix, counter, screen, token, records, jobs, bank):
    """Verify a fourth exclusion by intersecting seven narrow catalogues."""
    *prefix, third = paired_idle_prefix(prefix)
    fourth = ((0, 14), (1, 10), (2, 3), (4, 9), (5, 16), (6, 17), (7, 11), (8, 13))
    placements = (
        (21, (1, 4, 14, 7, 9, 8, 3, 5, 13)),
        (30, (1, 5, 3, 7, 6, 8, 16, 4, 14)),
        (37, (6, 1, 7, 8, 5, 4, 16, 14, 13)),
        (44, (11, 5, 1, 14, 13, 0, 8, 4, 7)),
        (47, (7, 0, 13, 11, 14, 17, 1, 10, 5)),
    )
    templates, atlas = replay_catalogues(token, records, 2, jobs,
                                         selection=tuple(ref for ref, _ in placements))
    mergers = {k: merge_catalogue(token, k, jobs)[:2] for k in (3, 4)}
    original = {(i, dest) for i, (_, dest) in enumerate(placements)}
    fibers_to_refine = (
        (158378, 99328, ((1, 9), (3, 13), (7, 11), (14, 17))),
        (16894, 241152, ((2, 3), (8, 5), (14, 1))),
    )
    base = [*atlas, *mergers.values()]
    refs = {k: len(atlas) + i for i, k in enumerate(mergers)}
    prepared = prepare_fifth_problems(prefix, [(third, fourth)], counter, image_lookup(templates, allow_missing=True),
                                      refs, rich_slices=True, fixed_sixth_products=None, saved_fibers=None)
    _, _, image, scanned, _, views, active = next(prepared)
    if not original <= views or not set(fibers_to_refine) <= set(scanned):
        raise ValueError('A refined catalogue example is missing a checked view')
    selected = original.copy()
    counts = []
    narrow = bank.five_layer_bank(NARROW)
    for fiber in fibers_to_refine:
        wires, domain, count = refined_fifth_domain(image, fiber, base, refs, active, narrow)
        selected.add((len(base), wires))
        base.append(domain)
        counts.append(count)
    if counts != [(188, 967, 818), (299, 90, 2)]:
        raise ValueError(f'The refined catalogue census changed to {counts}')
    if enumerate_shifted_fifths_batch(screen, base, [(selected, active)])[0]:
        raise ValueError('The seven-view refinement leaves a fifth')
    print('Target 11858. Seven views, including two refined fibers, exclude the fourth.')


def effective_shared_track_edges(bank, image, fourth, reference, fixed, dual, order):
    """Check the edges that can reuse a real track effectively on this hard slice."""
    if (len(order) != bank.width or len(set(order)) != bank.width or not 0 <= fixed < 1 << WIDTH
            or any(not 0 <= wire < WIDTH or fixed >> wire & 1 for wire in order) or type(dual) is not bool):
        raise ValueError('Invalid signed placement of a hard shared-track reference')
    wires = sorted(order)
    _, placed = bank.checked_map((reference, dual, tuple(wires.index(v) for v in order)), wires, fixed, image)
    real = sum(1 << wire for wire in order)
    ((routed, marked),) = shared_track_positions(fourth, [(real, fixed, bank.mapped_scope(reference, order))])
    output = fastcore.apply_layer(WIDTH, placed, fourth)
    eligible = edges_within(routed) & edges_incident_to(marked)
    return {edge for edge in unordered_pairs(WIDTH, output) if BITS[edge] & eligible}


def fourth_route_orders(seed, fourth):
    """Try undoing fixed swaps in the seed and applying them in the new fourth."""
    old, new = set(seed), set(fourth)
    orders = {tuple(range(WIDTH))}
    for a, b in (*sorted(old - new), *sorted(new - old)):
        swap = {a: b, b: a}
        orders |= {tuple(swap.get(v, v) for v in order) for order in orders}
    return sorted(orders)


def transported_track_views(child, orders, placements, sources, indices):
    views = set()
    for ref, order, fixed, dual in placements:
        index = indices[ref]
        for route in orders:
            wires = tuple(route[v] for v in order)
            high = sum(1 << route[v] for v in edges_in(fixed))
            if all((word | high) in child for word in mapped_image(sources[index], wires, dual)):
                views.add((index, wires))
    return views


def replay_effective_track_example(prefix, screen, token, records, jobs, bank):
    """Check the shared-track proof and transport its catalogue views to nearby fourths."""
    placements = (
        (4, (2, 13, 7, 5, 11, 12, 14, 16, 17), 33024, False),
        (4, (14, 17, 7, 13, 11, 12, 5, 16, 8), 32768, False),
        (None, (2, 13, 6, 5, 7, 16, 14, 17, 11), 37120, False),
        (58, (1, 6, 14, 4, 7, 5, 2, 11, 16), 176384, False),
        (20, (2, 5, 8, 11, 14, 7, 4, 12, 16), 172032, False),
        (20, (2, 11, 0, 5, 14, 16, 12, 4, 7), 172288, True),
        (20, (4, 7, 16, 6, 14, 0, 1, 11, 2), 176416, False),
        (20, (5, 6, 3, 14, 11, 13, 7, 2, 4), 233728, True),
        (20, (11, 14, 9, 5, 6, 16, 13, 7, 4), 168192, True),
        (20, (11, 14, 15, 12, 16, 2, 5, 13, 8), 131072, False),
        (20, (11, 16, 15, 12, 17, 2, 5, 13, 8), 0, False),
        (20, (13, 16, 4, 11, 14, 8, 12, 5, 6), 163840, True),
        (20, (14, 16, 17, 11, 13, 6, 5, 12, 8), 32768, False),
        (15, (16, 12, 11, 8, 13, 14, 7, 4, 5), 163840, True),
    )
    selected = tuple(sorted({ref for ref, _, _, _ in placements if ref is not None}))
    templates, atlas = replay_catalogues(token, records, 2, jobs, selection=selected)
    # None selects the sorted four-pair catalogue.
    indices = {ref: i for i, ref in enumerate((*selected, None))}
    four_pairs = [tuple((2 * i, 2 * i + 1) for i in range(4))]
    sources = [fastcore.outputs(NARROW, layers) for layers in (*templates, four_pairs)]
    base = [*atlas, merge_catalogue(token, 4, jobs)[:2]]

    image = paired_idle_image(prefix)
    seed = ((0, 11), (1, 2), (3, 6), (4, 13), (5, 8), (7, 16), (9, 14), (10, 12))
    replacements = (
        ((10, 12), ((12, 15),)), ((10, 12), ((12, 17),)),
        ((4, 13), ((13, 15),)), ((4, 13), ((13, 17),)),
        ((0, 11), ((0, 15),)), ((0, 11), ((0, 17),)),
        ((0, 11), ((0, 17), (11, 15))), ((0, 11), ((11, 15),)),
    )
    fourths = [seed, *(matching([edge for edge in seed if edge != old] + list(new))
                       for old, new in replacements)]
    counts = []
    for fourth in fourths:
        child = fastcore.apply_layer(WIDTH, image, fourth)
        views = transported_track_views(child, fourth_route_orders(seed, fourth), placements, sources, indices)
        scope = effective_shared_track_edges(bank, image, fourth, 13, 1 << 17, True,
                                            (4, 5, 15, 10, 11, 14, 9, 16, 13, 8, 1))
        fifths, = enumerate_shifted_fifths_batch(screen, base, [(views, shifted_edges(child, fourth))])
        if not views or any(not scope.isdisjoint(fifth) for fifth in fifths):
            raise ValueError(f'The effective shared-track family retains a fifth for {fourth}')
        counts.append((len(views), len(fifths)))
    if counts[0] != (14, 36):
        raise ValueError('The seed effective shared-track census changed')
    print('Target 11858. Fourteen checked views leave 36 fifths, all excluded by D(17) reference 13.')
    print(f'The transported views and the same reference exclude all {len(replacements)} alternate fourths. '
          f'Their joins leave {sum(n for _, n in counts[1:]):,} fifths in total.')


def replay_atlas_scope_example(prefix, counter, screen, token, records, jobs):
    """Close fourths on two starts with one refuted nine-wire atlas child."""
    ordinary = (
        (0, (7, 14, 1, 9, 8, 16, 0, 13, 6)),
        (0, (7, 14, 5, 9, 8, 16, 4, 13, 6)),
        (1, (10, 11, 17, 7, 14, 5, 16, 8, 4)),
        (4, (1, 0, 16, 9, 8, 13, 11, 3, 7)),
        (6, (0, 7, 1, 8, 9, 16, 17, 14, 11)),
        (6, (1, 13, 4, 8, 9, 11, 15, 14, 16)),
        (13, (0, 8, 1, 3, 7, 17, 9, 11, 16)),
        (13, (0, 13, 1, 8, 3, 7, 9, 16, 17)),
        (15, (16, 7, 9, 4, 13, 8, 3, 6, 1)),
        (17, (16, 14, 5, 13, 10, 15, 11, 4, 7)),
        (19, (8, 0, 17, 7, 1, 11, 16, 10, 14)),
        (20, (13, 3, 16, 9, 11, 0, 8, 1, 15)),
        (59, (2, 0, 16, 13, 7, 17, 9, 1, 11)),
    )
    paired = (
        (0, 1, 2, 9, 6, 13, 8, 7, 3),
        (0, 1, 7, 11, 8, 14, 13, 16, 9),
        (1, 4, 7, 11, 8, 14, 13, 16, 9),
    )
    other = (
        (1, (4, 10, 7, 1, 16, 14, 15, 6, 13)),
        (1, (12, 1, 2, 10, 6, 13, 15, 16, 14)),
        (4, (1, 12, 15, 2, 6, 11, 14, 5, 13)),
        (4, (12, 1, 3, 2, 5, 6, 9, 11, 13)),
        (4, (12, 1, 3, 2, 5, 6, 13, 11, 14)),
        (4, (13, 14, 6, 10, 15, 7, 4, 16, 8)),
        (13, (6, 11, 7, 12, 4, 15, 10, 8, 13)),
        (13, (6, 11, 7, 13, 4, 15, 10, 8, 14)),
        (22, (12, 1, 2, 6, 15, 10, 14, 17, 16)),
        (26, (2, 5, 10, 4, 8, 11, 13, 14, 6)),
        (26, (4, 6, 2, 10, 1, 15, 14, 13, 11)),
        (30, (13, 14, 12, 1, 2, 6, 17, 11, 5)),
        (32, (6, 13, 7, 14, 12, 1, 16, 10, 15)),
    )
    cases = (
        (11858, paired_idle_prefix(prefix),
         ((0, 15), (1, 10), (2, 9), (3, 16), (4, 5), (6, 13), (7, 11), (8, 14)),
         ordinary, paired, (7, 8, 4, 9, 16, 10, 11, 17, 15), 16416, 1),
        (8033, paired_idle_8033_prefix(prefix),
         ((0, 12), (1, 10), (3, 11), (4, 8), (5, 15), (6, 16), (9, 13), (14, 17)),
         other, (), (6, 1, 11, 9, 16, 13, 7, 4, 14), 165120, 4),
    )
    selection = tuple(sorted({ref for ref, _ in (*ordinary, *other)}))
    templates, atlas = replay_catalogues(token, records, 2, jobs, selection=selection)
    refs = {k: len(atlas) + i for i, k in enumerate((3, 4))}
    base = [*atlas, *(merge_catalogue(token, k, jobs)[:2] for k in refs)]
    indices = {ref: i for i, ref in enumerate(selection)}
    locate = image_lookup(templates, allow_missing=True)
    child = refuted_atlas_child(token, records, 59, ((0, 4), (1, 8), (3, 5)))
    if len(child) != 96:
        raise ValueError('The refuted atlas image changed')
    scope = sum(NARROW_BITS[edge] for edge in unordered_pairs(NARROW, child))
    domain = scope, tuple(row for row in matching_masks(NARROW) if row and row & ~scope == 0)
    for target, (*start, third), fourth, ordinary_views, paired_views, order, fixed, expected in cases:
        selected = {(indices[ref], dest) for ref, dest in ordinary_views}
        selected.update((refs[4], dest) for dest in paired_views)
        prepared = prepare_fifth_problems(start, [(third, fourth)], counter, locate, refs, rich_slices=True,
                                          fixed_sixth_products=None, saved_fibers=None)
        _, _, image, _, _, views, active = next(prepared)
        if not selected <= views:
            raise ValueError(f'Target {target} is missing a checked catalogue view')
        if len(enumerate_shifted_fifths_batch(screen, base, [(selected, active)])[0]) != expected:
            raise ValueError(f'Target {target} has a different ordinary catalogue census')
        check_atlas_child_placement(image, child, order, fixed, False)
        scope_views = selected | {(len(base), order)}
        if enumerate_shifted_fifths_batch(screen, [*base, domain], [(scope_views, active)])[0]:
            raise ValueError(f'Target {target} retains a fifth after the atlas scope')
        print(f'Target {target}. A shared refuted atlas child and {len(selected)} catalogue views exclude the fourth.')


def replay_eleven_wire_catalogue_example(prefix, counter, screen, token, records, jobs):
    """Check one D(18) fourth using two D(17) next-matching frontiers."""
    *prefix, third = paired_idle_prefix(prefix)
    fourth = ((0, 2), (1, 3), (4, 12), (5, 8), (6, 14), (7, 13), (10, 17), (11, 16))
    ordinary = (
        (4, (12, 2, 16, 14, 9, 7, 5, 11, 3)),
        (17, (3, 5, 11, 12, 13, 14, 10, 16, 17)),
        (17, (3, 5, 15, 2, 10, 16, 13, 14, 7)),
        (17, (10, 13, 16, 14, 3, 5, 2, 11, 0)),
        (17, (15, 12, 8, 14, 10, 16, 13, 5, 7)),
        (20, (7, 11, 16, 14, 9, 0, 1, 2, 3)),
        (20, (11, 13, 7, 12, 9, 8, 14, 5, 6)),
        (20, (14, 5, 8, 12, 9, 7, 11, 13, 16)),
        (21, (1, 0, 14, 2, 3, 7, 11, 13, 16)),
        (21, (2, 1, 14, 5, 3, 7, 11, 13, 16)),
        (34, (14, 1, 5, 7, 16, 2, 13, 3, 15)),
    )
    paired = (
        (2, 12, 3, 5, 6, 14, 7, 11, 9),
        (2, 12, 3, 5, 11, 16, 14, 10, 13),
        (2, 12, 3, 5, 11, 16, 14, 13, 10),
        (2, 13, 3, 5, 9, 10, 11, 16, 14),
    )
    selection = tuple(sorted({ref for ref, _ in ordinary}))
    templates, atlas = replay_catalogues(token, records, 2, jobs, selection=selection)
    indices = {ref: i for i, ref in enumerate(selection)}
    pair_refs = {pairs: len(atlas) + i for i, pairs in enumerate((3, 4))}
    atlas = [*atlas, *(merge_catalogue(token, pairs, jobs)[:2] for pairs in pair_refs)]
    prepared = prepare_fifth_problems(prefix, [(third, fourth)], counter, image_lookup(templates, allow_missing=True),
                                      pair_refs, rich_slices=True, fixed_sixth_products=None, saved_fibers=None)
    _, _, image, _, _, views, active = next(prepared)
    selected_views = {(indices[ref], order) for ref, order in ordinary}
    selected_views.update((pair_refs[4], order) for order in paired)
    if not selected_views <= views:
        raise ValueError('The eleven-wire example is missing a checked nine-wire view')
    live, = enumerate_shifted_fifths_batch(screen, atlas, [(selected_views, active)])
    counts = [len(live)]
    with gzip.open(ARCHIVE, 'rt') as stream:
        references = width11_references(json.load(stream)['width11_extra']['refs'])
    proofs = (
        (349, 163840, False, (3, 5, 12, 8, 9, 7, 10, 13, 11, 14, 16)),
        (584, 164096, True, (5, 12, 3, 2, 16, 14, 11, 13, 10, 9, 7)),
    )
    bits = edge_bits(11)
    masks = [sum(BITS[edge] for edge in layer) for layer in live]
    for ref, fixed, dual, order in proofs:
        narrow = references[ref]
        selected = sorted(order)
        checked_slice(image, [(11, narrow)], 0, sum(1 << v for v in selected), fixed, dual,
                      [selected.index(v) for v in order], 11, ambient=WIDTH)
        _, allowed = d17_frontier((11, narrow, True))
        rows = (sum(bits[edge] for edge in layer) for layer in selected_matchings(11, allowed))
        scope, lifted = lift(nonredundant_mask(11, fastcore.outputs(11, narrow)), rows, order, ambient=WIDTH)
        domain = {mask for mask, _ in lifted}
        masks = [mask for mask in masks if (mask & scope) in domain]
        counts.append(len(masks))
    if counts != [101, 62, 0]:
        raise ValueError(f'The eleven-wire fifth-matching census changed to {counts}')
    print('Target 11858. Two D(17) matching frontiers reduce 101 wide fifths to 62 and then zero.')


def replay_transported_fiber_example(prefix, counter, screen, token, records, jobs, bank):
    """Use an atlas placement at cut three to find a full D(17) fiber at cut four."""
    *prefix, third = paired_idle_prefix(prefix)
    fourth = ((1, 17), (2, 12), (3, 13), (5, 10), (6, 9), (7, 14), (8, 15), (11, 16))
    child = refuted_atlas_child(token, records, 58, ((1, 4), (2, 6), (3, 5)))
    seed_order = (12, 9, 8, 7, 11, 14, 13, 4, 10)
    seed_fixed = 229408
    cut_three = fastcore.outputs(WIDTH, [*prefix, third])
    check_atlas_child_placement(cut_three, child, seed_order, seed_fixed, False)
    seed = frozenset(seed_fixed | word for word in mapped_image(child, seed_order, False))
    unordered = unordered_pairs(WIDTH, seed)
    inverted = set(fastcore.nonredundant(WIDTH, seed))
    if set(fourth) & unordered or set(fourth) & (inverted - unordered) != {(5, 10)}:
        raise ValueError('The fourth acts differently on the atlas placement')
    route = list(range(WIDTH))
    route[5], route[10] = 10, 5
    order = tuple(route[wire] for wire in seed_order)
    fixed, = map_image([seed_fixed], tuple(route), False)

    templates, atlas = replay_catalogues(token, records, 2, jobs, selection=(4, 29, 58))
    refs = {k: len(atlas) + i for i, k in enumerate((3, 4))}
    base = [*atlas, *(merge_catalogue(token, k, jobs)[:2] for k in refs)]
    selected = {
        (0, (0, 1, 3, 12, 7, 11, 6, 13, 9)),
        (1, (6, 4, 13, 11, 5, 8, 16, 9, 14)),
        (2, (11, 12, 13, 0, 1, 8, 16, 14, 17)),
        (refs[4], (9, 14, 11, 16, 12, 4, 13, 5, 17)),
    }
    prepared = prepare_fifth_problems(prefix, [(third, fourth)], counter, image_lookup(templates, allow_missing=True),
                                      refs, rich_slices=True, fixed_sixth_products=None, saved_fibers=None)
    _, _, image, _, _, views, active = next(prepared)
    if not selected <= views or len(enumerate_shifted_fifths_batch(screen, base, [(selected, active)])[0]) != 265:
        raise ValueError('The four ordinary views have a different census')
    check_atlas_child_placement(image, child, order, fixed, False)
    wires = tuple(sorted(order))
    real = sum(1 << wire for wire in wires)
    source = frozenset(sum(1 << i for i, wire in enumerate(wires) if word >> wire & 1)
                       for word in fibers(image, real)[fixed])
    unordered = unordered_pairs(NARROW, source)
    active = set(active)
    scope = sum(NARROW_BITS[edge] for edge in unordered)
    allowed = sum(NARROW_BITS[a, b] for a, b in unordered if (wires[a], wires[b]) in active)
    narrow = bank.five_layer_bank(NARROW)
    edges = tuple(NARROW_BITS)
    rows = []
    for row in matching_masks(NARROW):
        if row & ~allowed:
            continue
        projected = tuple(edges[i] for i in edges_in(row))
        if not narrow.excludes_image(fastcore.apply_layer(NARROW, source, projected)):
            rows.append(row)
    if len(source) != 267 or len(rows) != 172:
        raise ValueError('The transported full fiber has a different census')
    selected.add((len(base), wires))
    base.append((scope, rows))
    if enumerate_shifted_fifths_batch(screen, base, [(selected, active)])[0]:
        raise ValueError('The transported full fiber leaves a fifth')
    print('Target 11858. Four catalogue views and one transported full fiber exclude all 265 fifths.')


def replay_cross_fourth_example(prefix):
    seed_fourth = ((0, 10), (1, 8), (2, 13), (3, 17), (4, 5), (6, 9), (7, 14), (11, 16))
    seed_fifth = ((0, 3), (1, 11), (2, 15), (4, 8), (5, 10), (6, 7), (9, 13), (14, 16))
    target_fourth = ((0, 10), (1, 8), (2, 13), (4, 5), (6, 9), (7, 14), (11, 16), (15, 17))
    target_fifth = ((0, 7), (1, 13), (2, 6), (3, 15), (4, 8), (5, 10), (9, 11), (14, 16))
    real = sum(1 << wire for wire in (4, 7, 8, 10, 11, 12, 13, 14, 17))
    ones = (1 << 15) | (1 << 16)
    base = fibers(paired_idle_image(prefix), real).get(ones, ())
    complement = (1 << WIDTH) - 1
    swaps = set(fastcore.nonredundant(WIDTH, base))
    rises = set(fastcore.nonredundant(WIDTH, {word ^ complement for word in base}))
    unordered = swaps & rises
    if len(base) != 144 or set(seed_fourth) & unordered != set(target_fourth) & unordered:
        raise ValueError('The fourths disagree on the unordered pairs of the cut-three fiber')

    fixed_swaps = swaps - rises
    routes = []
    for fourth in (seed_fourth, target_fourth):
        route = list(range(WIDTH))
        for a, b in set(fourth) & fixed_swaps:
            route[a], route[b] = b, a
        routes.append(route)
    order = tuple(routes[1][wire] for wire in routes[0])
    seed = fastcore.apply_layer(WIDTH, base, seed_fourth)
    target = fastcore.apply_layer(WIDTH, base, target_fourth)
    if len(seed) != 128 or map_image(seed, order, False) != target:
        raise ValueError('The fourth-layer route fails to carry the whole signed source')

    template = archived_five_layer_templates()[NARROW][2915]
    real_order = (10, 8, 11, 17, 13, 14, 12, 5, 7)
    hard = {ones | sum(1 << real_order[i] for i in edges_in(word ^ ((1 << NARROW) - 1)))
            for word in fastcore.outputs(NARROW, template)}
    pattern = checked_fifth_pattern(seed, seed_fifth, hard)
    if len(hard) != 104 or pattern is None:
        raise ValueError('The seed fifth does not contain the checked D(17) refutation')
    scope, forbidden = pattern
    relabelled = [BITS[tuple(sorted((order[a], order[b])))] for a, b in WIDE_EDGES]
    target_scope = sum(relabelled[i] for i in edges_in(scope))
    target_pattern = sum(relabelled[i] for i in edges_in(forbidden))
    if sum(BITS[edge] for edge in target_fifth) & target_scope != target_pattern:
        raise ValueError('The target fifth misses the transported forbidden projection')
    print('Target 11858. The second fourth and fifth inherit the 104-state D(17) exclusion.')


def replay_ten_wire_example(prefix):
    fourth = ((0, 12), (1, 7), (2, 3), (4, 5), (6, 9), (10, 17), (11, 16), (13, 14))
    fifth = ((1, 3), (4, 10), (5, 11), (6, 13), (7, 16), (8, 14), (9, 12))
    real = sum(1 << w for w in (4, 5, 7, 8, 9, 10, 11, 12, 13, 14))
    ones = sum(1 << w for w in (15, 16, 17))
    cut_four = fastcore.apply_layer(WIDTH, paired_idle_image(prefix), fourth)
    source = fibers(cut_four, real).get(ones, ())
    if len(source) != 278:
        raise ValueError('The ten-wire source fiber changed')

    after = fastcore.apply_layer(WIDTH, source, fifth)
    reference = fastcore.outputs(NARROW, archived_five_layer_templates()[NARROW][2985])
    order = (10, 11, 7, 5, 14, 8, 4, 13, 12)
    for flip in (0, (1 << NARROW) - 1):
        hard = {ones | sum(1 << order[i] for i in edges_in(word ^ flip)) for word in reference}
        if hard <= after:
            break
    else:
        raise ValueError('The fifth does not contain the archived image on the output fiber with wire 9 zero')
    for sign in (0, 1):
        single = [word for word in source if (word >> 12 & 1) == sign]
        if hard <= fastcore.apply_layer(WIDTH, single, fifth):
            raise ValueError('The example must use both input signs on wire 12')
    print('Target 11858. A 278-state ten-wire fiber produces the 90-state D(17) refutation after the fifth.')


def replay_cross_target_example(prefix, bank):
    source_wires = (0, 1, 2, 3, 6, 7, 9, 11, 13, 14, 16)
    real = sum(1 << wire for wire in source_wires)
    fixed = sum(1 << wire for wire in (4, 5, 8, 10, 15, 17))
    source = tuple(sum(1 << i for i, wire in enumerate(source_wires) if word >> wire & 1)
                   for word in fibers(paired_idle_image(prefix), real)[fixed])
    projected = ((2, 5), (3, 7), (4, 8), (6, 10))
    child = fastcore.apply_layer(11, source, projected)
    seed = 10, True, (10, 8, 5, 1, 0, 2, 7, 3, 9, 6, 4)
    _, hard = bank.checked_map(seed, range(11), 0, child)

    preimages = {}
    for word in sorted(source):
        output, = fastcore.apply_layer(11, (word,), projected)
        if output in hard:
            preimages[output] = word
    if preimages.keys() != hard or len(preimages) != 312:
        raise ValueError('The 11858 preimages fail to cover the hard child')
    support = frozenset(preimages.values())

    target = fastcore.outputs(WIDTH, paired_idle_8033_prefix(prefix))
    order = (11, 16, 1, 2, 3, 4, 13, 6, 9, 5, 14)
    fixed = sum(1 << wire for wire in (7, 8, 10, 15, 17))
    transferred = {word | fixed for word in map_image(support, order, False)}
    fourth = ((0, 13), (1, 12), (2, 15), (3, 9), (4, 8), (6, 17), (7, 11), (10, 14))
    scope = unordered_pairs(11, support)
    target_scope = {tuple(sorted((order[a], order[b]))) for a, b in scope}
    if not transferred <= target or set(fourth) & target_scope != {(3, 9)}:
        raise ValueError('The 8033 fourth fails the transferred preimage conditions')

    output = fastcore.apply_layer(WIDTH, transferred, fourth)
    reals = tuple(wire for wire in range(WIDTH) if len({word >> wire & 1 for word in output}) == 2)
    if len(output) != len(hard) or len(reals) != 11:
        raise ValueError('The transferred output loses part of the D(17) refutation')
    narrow = frozenset(sum(1 << i for i, wire in enumerate(reals) if word >> wire & 1) for word in output)
    equivalent = fastcore.equivalent(bank.images[10], narrow, 11)
    if equivalent is None:
        raise ValueError('The transferred output is missing its D(17) reference')
    permutation, dual = equivalent
    bank.checked_map((10, dual, permutation), range(11), 0, narrow)
    print('The 8033 fourth inherits the 312-state D(17) exclusion from preimages on 11858.')


def replay_r0004_fourth_families(prefix):
    families = (
        (((0, 3), (1, 10), (5, 14), (7, 15), (8, 11)),
         ((2, 7), (3, 16), (4, 8), (6, 11), (9, 10), (12, 14), (15, 17)),
         30, False, (9, 8, 7, 10, 6, 11, 14, 15, 16, 13, 17), 320,
         (10, 4, 2, 9, 11, 6, 12, 15, 16, 13, 17), (), 47),
        (((0, 3), (1, 5), (7, 11), (8, 15), (10, 14)),
         ((2, 8), (3, 12), (4, 7), (5, 16), (6, 15), (9, 14), (11, 13)),
         27, True, (13, 11, 12, 17, 7, 15, 8, 16, 2, 14, 6), 340,
         (13, 11, 12, 17, 4, 15, 2, 16, 8, 9, 6), ((6, 15),), 49),
    )
    with TemporaryDirectory(prefix='d18-r0004-fourth-families-') as temporary:
        bank = D17CutBank(temporary)
        for third, partial, ref, dual, order, size, portable_order, effective, scope_size in families:
            free = set(range(WIDTH)) - {wire for edge in matching(partial) for wire in edge}
            if len(free) != 4 or free & set(order) != {max(free)}:
                raise ValueError('The family lacks one high real wire among its four free wires')
            zeros = sum(1 << wire for wire in free if wire < max(free))
            image = fastcore.outputs(WIDTH, [*prefix, matching(third)])
            preimages = {word for word in image if not word & zeros}
            output = set(fastcore.apply_layer(WIDTH, preimages, partial))
            refuted = set(mapped_image(bank.images[ref], order, dual))
            if len(refuted) != size or not refuted <= output:
                raise ValueError(f'The fourth family lost its D(17) reference {ref}')
            # The three free low wires are fixed at zero. Every free completion
            # preserves these words and leaves the only free real wire in place.
            completions = list(matchings(sorted(free)))
            if len(completions) != 10 or any(
                    set(fastcore.apply_layer(WIDTH, refuted, completion)) != refuted
                    for completion in completions):
                raise ValueError('A free comparison changes the shared refutation')
            target = set(mapped_image(bank.images[ref], portable_order, dual))
            support = set()
            for out in target:
                choices = {out}
                for a, b in effective:
                    if not (out >> a & 1) and out >> b & 1:
                        choices.update(word ^ ((1 << a) | (1 << b)) for word in tuple(choices))
                if not choices & image:
                    raise ValueError('Missing a cut-three preimage for the portable proof')
                support.add(min(choices & image))
            scope = unordered_pairs(WIDTH, support)
            if (len(scope) != scope_size or set(fastcore.apply_layer(WIDTH, support, effective)) != target
                    or any((set(partial) | set(rest)) & scope != set(effective) for rest in completions)):
                raise ValueError('The portable proof has a different effective comparison pattern')
            print(f'D(17) reference {ref} covers all ten fourths with effective pattern {effective} '
                  f'on {scope_size} unordered pairs.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--cross-fourth-example', action='store_true',
                        help='verify the shared D(17) fifth projection for two fourth matchings')
    parser.add_argument('--ten-wire-example', action='store_true',
                        help='verify a nine-wire D(17) exclusion formed by a fifth on ten real wires')
    parser.add_argument('--verify-fourth-families', action='store_true',
                        help='verify the archived D(17) exclusions for families of fourth matchings')
    parser.add_argument('--r0004-fourth-families', action='store_true',
                        help='verify two fourth families on the n18-r0004 size-five frontier')
    parser.add_argument('--verify-catalogue-families', action='store_true',
                        help='check the transported D(17) catalogue placements at cut three')
    parser.add_argument('--cross-target-example', action='store_true',
                        help='verify the transfer of an 11858 fourth proof to 8033')
    parser.add_argument('--verify-fifth-support-transfers', action='store_true',
                        help='check the portable D(17) supports at cut four and their projected fifths')
    parser.add_argument('--verify-fifth-support-preimages', action='store_true',
                        help='verify cut-three support placements and recheck their early joins')
    parser.add_argument('--refined-catalogue-example', action='store_true',
                        help='verify the seven-view fourth exclusion from refined cut-four fibers')
    parser.add_argument('--atlas-scope-example', action='store_true',
                        help='verify two fourth exclusions using one refuted atlas child')
    parser.add_argument('--effective-track-example', action='store_true',
                        help='verify the effective shared-track proof and its nearby transfers')
    parser.add_argument('--eleven-wire-catalogue-example', action='store_true',
                        help='verify a fourth exclusion using two eleven-wire D(17) matching frontiers')
    parser.add_argument('--transported-fiber-example', action='store_true',
                        help='verify a fourth exclusion with a transported atlas placement and D(17) cuts')
    parser.add_argument('--narrow-replay-cache', type=Path, metavar='DIR',
                        help='reuse completed narrow catalogue proofs from this directory')
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    cover = COVER.read_bytes()
    if sha256(cover).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    prefixes = {row['case_id']: row['layers'] for row in map(json.loads, cover.splitlines())}
    if args.r0004_fourth_families:
        replay_r0004_fourth_families(prefixes['n18-r0004'])
        return
    if args.cross_fourth_example:
        replay_cross_fourth_example(prefixes['n18-r0381'])
    if args.ten_wire_example:
        replay_ten_wire_example(prefixes['n18-r0381'])
    if args.verify_fifth_support_transfers:
        replay_fifth_support_transfers()
    if args.verify_fifth_support_preimages:
        replay_fifth_support_preimages(proof['templates'], args.jobs, args.narrow_replay_cache)
    if args.verify_catalogue_families:
        from d17_catalogue_families import PROOF as CATALOGUE_PROOF, catalogue_families, read_catalogue_families
        from d17_catalogue_preimages import catalogue_preimage_starts, extend_catalogue_families
        from d17_initial_catalogue_transfers import extend_initial_catalogues, initial_preimage_starts
        from d17_cut_four import archive_state
        from nine_wire_catalogue_families import extend_nine_catalogue_families, nine_family_starts
        from nine_wire_catalogue_transfers import nine_transfers, transported_nine_records

        local = read_catalogue_families(CATALOGUE_PROOF, archive_state(CATALOGUE_PROOF))
        supports, placements = catalogue_preimage_starts()
        initial_supports, initial_placements = initial_preimage_starts()
        nine_placements = nine_family_starts()
        _, nine_destinations = nine_transfers()
        with TemporaryDirectory(prefix='d18-catalogue-preimages-') as temporary:
            token = compile_token(Path(temporary), replay_cache=args.narrow_replay_cache)
            templates, atlas = replay_catalogues(token, proof['templates'], 2, args.jobs)
            starts = local.keys() | placements.keys() | initial_placements.keys()
            starts |= nine_placements.keys() | nine_destinations.keys()
            for layers in sorted(starts):
                image = fastcore.outputs(WIDTH, layers)
                families, new = extend_catalogue_families(image, layers, catalogue_families(image, layers))
                families, initial = extend_initial_catalogues(image, layers, families)
                transferred = transported_nine_records(layers)
                _, nine = extend_nine_catalogue_families(image, layers, families, templates, atlas,
                                                       transferred=transferred)
                print(f'{len(local.get(layers, ()))} local, {new} transferred and {initial} initial '
                      f'D(17) catalogue placements, and {nine} nine-wire preimages '
                      f'({len(transferred)} transferred) checked for third {layers[-1]}.')
        print(f'{len(supports) + len(initial_supports)} narrow preimage proofs checked.')
    if args.verify_fourth_families or args.cross_target_example:
        with TemporaryDirectory(prefix='d18-fourth-families-') as temporary:
            bank = D17CutBank(temporary)
            if args.cross_target_example:
                replay_cross_target_example(prefixes['n18-r0381'], bank)
            if args.verify_fourth_families:
                starts = fourth_family_archive().keys() | fourth_preimage_archive().keys() | double_release_archive().keys()
                for raw in sorted(starts):
                    layers = tuple(matching(layer) for layer in raw)
                    families = bank.checked_fourth_families(fastcore.outputs(WIDTH, layers), layers)
                    patterns = sum(len(forbidden) for _, forbidden in families)
                    print(f'{patterns:,} fourth projections checked on {len(families)} signed fibers for third {layers[-1]}.')
    other_example = any((args.cross_fourth_example, args.ten_wire_example,
                         args.verify_fourth_families, args.verify_catalogue_families, args.cross_target_example,
                         args.verify_fifth_support_transfers, args.verify_fifth_support_preimages))
    catalogue_example = any((args.refined_catalogue_example, args.atlas_scope_example,
                             args.effective_track_example, args.eleven_wire_catalogue_example,
                             args.transported_fiber_example))
    if other_example and not catalogue_example:
        return
    with TemporaryDirectory(prefix='d18-fifth-families-') as temporary:
        directory = Path(temporary)
        token = compile_token(directory, replay_cache=args.narrow_replay_cache)
        counter = compile_fiber_counter(directory)
        screen = directory / 'matching-atlas-screen'
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'matching_atlas_screen.cpp'), '-o', str(screen)], check=True)
        if args.refined_catalogue_example:
            replay_refined_catalogue_example(prefixes['n18-r0381'], counter, screen, token,
                                             proof['templates'], args.jobs, D17CutBank(directory))
        if args.atlas_scope_example:
            replay_atlas_scope_example(prefixes['n18-r0381'], counter, screen, token, proof['templates'], args.jobs)
        if args.effective_track_example:
            replay_effective_track_example(prefixes['n18-r0381'], screen, token, proof['templates'], args.jobs,
                                           D17CutBank(directory))
        if args.eleven_wire_catalogue_example:
            replay_eleven_wire_catalogue_example(prefixes['n18-r0381'], counter, screen, token,
                                                proof['templates'], args.jobs)
        if args.transported_fiber_example:
            replay_transported_fiber_example(prefixes['n18-r0381'], counter, screen, token,
                                             proof['templates'], args.jobs, D17CutBank(directory))
        if not catalogue_example:
            templates, atlas = replay_catalogues(token, proof['templates'], 2, args.jobs)
            mergers = {k: merge_catalogue(token, k, args.jobs)[:2] for k in (3, 4)}
            replay_families(json.loads(PROOF.read_text()), prefixes, counter, screen, templates, atlas,
                            mergers, D17CutBank(directory))


if __name__ == '__main__':
    main()
