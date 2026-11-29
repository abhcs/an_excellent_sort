#!/usr/bin/env python3
"""Replay complete sparse third-layer exclusions for D(18) case n18-r0381."""

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from functools import cache, lru_cache
import gzip
from hashlib import sha256
import json
from multiprocessing import get_all_start_methods, get_context
from pathlib import Path
from random import Random
import subprocess
from tempfile import TemporaryDirectory

from half_blind_fifth import orbit_catalogue
from r0381_third_cover import (
    CASE, COVER, IDENTITY, WIDTH, burnside, single_sentinel_scopes,
    symmetry_group, validate_generators, verify_signed_image,
)
from sixth_matching_compatibility import HAND, HERE, checked_prefix
from d17_fifth_intersection import edge_bits, nonredundant_mask, suffix_matchings
from d17_fourth_compatibility import edges_in
from d17_residual_replay import normalized_residual
from diamond_classes import fastcore, mapped_image
from prefix_compression import restriction_state
from two_layer_cover import half_blind_family, type_step


CERTIFICATE = HERE / 'results' / 'r0381-sparse-thirds.json.gz'


def fourth_group(third, group):
    """Act at cut three by untangling the stabilizer of the third matching."""
    edges = set(third)
    result = set()
    for perm, dual in group:
        if {tuple(sorted((perm[a], perm[b]))) for a, b in third} != edges:
            continue
        output = list(perm)
        for a, b in third:
            if (perm[a] > perm[b]) != dual:
                output[a], output[b] = output[b], output[a]
        result.add((tuple(output), dual))
    return result


def generators(group):
    result = []
    known = {(IDENTITY, False)}
    for symmetry in sorted(group, key=lambda row: (sum(i != j for i, j in enumerate(row[0])), row)):
        if symmetry in known:
            continue
        result.append(symmetry)
        todo = list(known)
        for perm, dual in todo:
            for left, reflect in result:
                new = tuple(left[i] for i in perm), dual ^ reflect
                if new not in known:
                    known.add(new)
                    todo.append(new)
    return result


def cut_three_symmetry_orders(image):
    """Get wire permutations for a verified quotient of the fourth matching."""
    found, complete = fastcore.automorphisms(image, WIDTH, maxg=512, budget=200_000)
    if not complete:
        return ()
    group = set(found)
    validate_generators(image, generators(group), group)
    return tuple(sorted({perm for perm, _ in group} - {IDENTITY}))


def image_lookup(templates, *, allow_missing=False):
    keys = tuple(tuple(tuple(map(tuple, layer)) for layer in prefix) for prefix in templates)
    return cached_image_lookup(keys, allow_missing)


@lru_cache(maxsize=4)
def cached_image_lookup(templates, allow_missing):
    images = [fastcore.outputs(9, prefix) for prefix in templates]
    bins = defaultdict(list)
    for ref, image in enumerate(images):
        bins[fastcore.child_keys(9, image, [()])[0][-1]].append(ref)

    @lru_cache(maxsize=32_768)
    def locate(prefix):
        image = fastcore.outputs(9, prefix)
        key = fastcore.child_keys(9, image, [()])[0][-1]
        for ref in bins[key]:
            result = fastcore.equivalent(images[ref], image, 9, budget=120_000)
            if result is not None:
                perm, dual = result
                if mapped_image(images[ref], perm, dual) != image:
                    raise ValueError('An output-image isomorphism failed direct replay')
                return ref, perm
        if not allow_missing:
            raise ValueError(f'Missing narrow image for {prefix}')
        return None

    return locate


def trace_cut(signs, first):
    """Prepare to project the next matching from a signed slice with sorted pairs."""
    bits = edge_bits(9)
    dest = [v for edge in sorted(first) for v in edge]
    dest.extend(v for v in IDENTITY if signs[v] == 0 and v not in dest)
    position = {v: j for j, v in enumerate(dest)}
    effects = {}
    for a, b in edge_bits(WIDTH):
        x, y = signs[a], signs[b]
        if x == y == 0 and (a, b) not in first:
            u, v = position[a], position[b]
            if u < v:
                effects[a, b] = bits[u, v], -1, -1
            else:
                effects[a, b] = bits[v, u], v, u
        elif x == 0 and y < 0:
            effects[a, b] = 0, position[a], b + WIDTH
        elif x > 0 and y == 0:
            effects[a, b] = 0, position[b], a + WIDTH
    return signs, first, tuple(dest), effects


def trace_third(prefix, third):
    """Describe each narrow image as one min-first matching and a physical wire map."""
    result = []
    for signs in half_blind_family(WIDTH, prefix).values():
        at_two = type_step(signs, prefix[1])
        at_three = type_step(at_two, third)
        retained = {edge for edge in third if all(at_two[v] == 0 for v in edge)}
        result.append(trace_cut(at_three, retained))
    return result


@cache
def narrow_layers(first_size, second_mask):
    first = tuple((2 * j, 2 * j + 1) for j in range(first_size))
    edges = tuple(edge_bits(9))
    return first, tuple(edges[j] for j in edges_in(second_mask))


def signed_views(fourth, states, locate):
    for _, first, dest, effects in states:
        route = list(dest)
        second = 0
        for edge in fourth:
            effect = effects.get(edge)
            if effect is None:
                continue
            bit, a, b = effect
            second |= bit
            if b >= WIDTH:
                route[a] = b - WIDTH
            elif a >= 0:
                route[a], route[b] = route[b], route[a]
        known = locate(narrow_layers(len(first), second))
        if known is not None:
            ref, perm = known
            yield ref, tuple(route[k] for k in perm)


def mate_constraints(atlas, *, pairwise=False, isolated_wire=None):
    bits = edge_bits(WIDTH)
    incident = [sum(bit for edge, bit in bits.items() if v in edge) for v in IDENTITY]
    source_edges = tuple(edge_bits(9))
    endpoints = [(1 << a) | (1 << b) for a, b in source_edges]
    selected = (1 << WIDTH) - 1 if isolated_wire is None else 1 << isolated_wire
    summaries = []
    for scope, matches in atlas:
        common, possible = (1 << 9) - 1, 0
        for mask in matches:
            occupied = 0
            for j in edges_in(mask):
                occupied |= endpoints[j]
            common &= occupied
            possible |= mask
        summaries.append((common, tuple(edges_in(scope & ~possible)), tuple(edges_in(possible))))

    @lru_cache(maxsize=32768)
    def restrictions(ref, dest):
        common, absent, possible = summaries[ref]
        lift = tuple(bits[tuple(sorted((dest[a], dest[b])))] for a, b in source_edges)
        required = sum(1 << dest[v] for v in edges_in(common))
        banned = sum(lift[i] for i in absent)
        allowed = sum(lift[i] for i in possible)
        for v in edges_in(required):
            banned |= incident[v] & ~allowed
        return required, banned

    def isolated(required, banned):
        return any(not incident[v] & ~banned for v in edges_in(required & selected))

    def check(views, *, include_bans=False):
        required = banned = 0
        checked = set()
        previous = []
        for view in views:
            if view in checked:
                continue
            checked.add(view)
            need, block = restrictions(*view)
            required |= need
            banned |= block
            if pairwise:
                if isolated(need, block) or any(isolated(need | other, block | excluded)
                                                for other, excluded in previous):
                    return None
                previous.append((need, block))
            elif isolated(required, banned):
                return None
        return (checked, banned) if include_bans else checked

    return check


def signed_prefix_view(prefix, placement, locate, *, blind_layers=0):
    normalized, positions = normalized_residual(prefix, placement)
    if any(normalized[:blind_layers]):
        raise ValueError('A half-blind restriction retained an early comparison')
    _, tracks, _ = restriction_state(prefix, placement)
    free = [tracks.index(v) for v, sign in enumerate(placement) if sign == 0]
    dest = [free[j] for j in sorted(range(9), key=positions.__getitem__)]
    # A contradiction on the catalogued slices suffices.
    known = locate(tuple(tuple(map(tuple, layer)) for layer in normalized[blind_layers:]))
    if known is None:
        return None
    ref, perm = known
    return ref, tuple(dest[j] for j in perm)


def sixth_views(prefix, signs, locate):
    for placement in signs:
        view = signed_prefix_view(prefix, placement, locate, blind_layers=2)
        if view is not None:
            yield view


def write_atlas(stream, atlas):
    print(len(atlas), file=stream)
    for scope, matches in atlas:
        print(scope, len(matches), *matches, file=stream)


def write_views(stream, index, views, atlas):
    views = set(views)
    print(index, len(views), file=stream)
    for ref, dest in sorted(views, key=lambda item: (len(atlas[item[0]][1]), item)):
        print(ref, *dest, file=stream)


def has_shared_matching(screen, path, size, *, catalogue_choice=False):
    arguments = [str(screen)]
    if catalogue_choice:
        arguments.append('--choice')
    with path.open() as stream:
        result = subprocess.run(arguments, stdin=stream, text=True, capture_output=True, check=True)
    rows = [row.split() for row in result.stdout.splitlines()]
    if len(rows) != size or any(len(row) != 2 or row[0] != str(i) or row[1] not in ('0', '1')
                                for i, row in enumerate(rows)):
        raise ValueError('Invalid shared-matching result')
    return [row[1] == '1' for row in rows]


def enumerate_fifths(directory, screen, prefix, fourths, states, atlas, locate, *, catalogue_choice=False):
    image = fastcore.outputs(WIDTH, prefix)
    path = directory / 'enumerate-fifths.txt'
    with path.open('w') as stream:
        write_atlas(stream, atlas)
        for index, fourth in enumerate(fourths):
            write_views(stream, index, signed_views(fourth, states, locate), atlas)
            active = fastcore.nonredundant(WIDTH, fastcore.apply_layer(WIDTH, image, fourth))
            print(len(active), *(v for edge in active for v in edge), file=stream)
    mode = '--choice-enumerate' if catalogue_choice else '--enumerate'
    with path.open() as stream:
        result = subprocess.run([str(screen), mode], stdin=stream, text=True,
                                capture_output=True, check=True)
    return read_enumerated_matchings(result.stdout, len(fourths))


def read_enumerated_matchings(output, size, *, require_match=True):
    matches = [[] for _ in range(size)]
    done = set()
    for row in output.splitlines():
        kind, *fields = row.split()
        index, count, *wires = map(int, fields)
        if not 0 <= index < size or index in done:
            raise ValueError('Unexpected fourth matching in fifth enumeration')
        if kind == 'm':
            fifth = tuple(sorted(zip(wires[::2], wires[1::2], strict=True)))
            if len(fifth) != count:
                raise ValueError('Invalid enumerated fifth matching')
            matches[index].append(fifth)
        elif (kind == 's' and not wires and len(set(matches[index])) == len(matches[index]) == count
              and (count or not require_match)):
            done.add(index)
        else:
            raise ValueError('Invalid fifth enumeration count')
    if len(done) != size:
        raise ValueError('The fifth enumeration missed a fourth matching')
    return matches


def verify_sixths(prefix, third, fourths, fifths, check_mates, locate):
    signs = tuple(half_blind_family(WIDTH, prefix).values())
    for fourth, matchings in zip(fourths, fifths, strict=True):
        for fifth in matchings:
            views = sixth_views([*prefix, third, fourth, fifth], signs, locate)
            if check_mates(views) is not None:
                raise ValueError(f'No isolated mandatory sixth wire after {third}, {fourth}, {fifth}')


def count_tests(prefix, third, states):
    """Necessary scoped comparison counts for the fourth matching."""
    bits = edge_bits(WIDTH)
    tests = dict.fromkeys(single_sentinel_scopes([*prefix, third]), 1)
    for signs, first, _, _ in states:
        bound = 3 - len(first)
        if bound <= 0:
            continue
        scope = sum(bit for edge, bit in bits.items()
                    if edge not in first and all(signs[v] == 0 for v in edge))
        tests[scope] = max(bound, tests.get(scope, 0))
    return sorted(tests.items(), key=lambda item: item[0].bit_count() / item[1])


def verify_branch(directory, screen, prefix, group, atlas, locate, check_mates, sixth_mates, sixth_lookup, branch):
    third, expected_orbits, expected_survivors, expected_open_fourths, expected_fifths = branch
    image = fastcore.outputs(WIDTH, [*prefix, third])
    active = fastcore.nonredundant(WIDTH, image)
    symmetries = fourth_group(third, group)
    gens = generators(symmetries)
    validate_generators(image, gens, symmetries)
    sizes = burnside(active, gens, symmetries)
    if sum(sizes) != expected_orbits:
        raise ValueError(f'Fourth-matching orbit census changed after {third}')

    states = trace_third(prefix, third)
    tests = count_tests(prefix, third, states)
    edges = edge_bits(WIDTH)
    requirements = [({edge for edge, bit in edges.items() if bit & scope}, bound)
                    for scope, bound in tests]
    rest = sorted(symmetries - set(gens))
    Random(18).shuffle(rest)
    fourths = fastcore.canonical_layers(WIDTH, active, 9, gens + rest, requirements=requirements)
    if len(fourths) != expected_survivors:
        raise ValueError(f'The fourth-matching survivor count changed after {third}')
    input_path = directory / 'fifth-catalogues.txt'
    pending = []
    with input_path.open('w') as stream:
        write_atlas(stream, atlas)
        for fourth in fourths:
            views = check_mates(signed_views(fourth, states, locate))
            if views is not None:
                write_views(stream, len(pending), views, atlas)
                pending.append(fourth)
    flags = has_shared_matching(screen, input_path, len(pending), catalogue_choice=True)
    live = [fourth for fourth, flag in zip(pending, flags, strict=True) if flag]
    if len(live) != expected_open_fourths:
        raise ValueError(f'The number of fourth orbits with a fifth changed after {third}')
    fifth_count = 0
    if live:
        fifths = enumerate_fifths(directory, screen, [*prefix, third], live, states, atlas, locate)
        fifth_count = sum(map(len, fifths))
        verify_sixths(prefix, third, live, fifths, sixth_mates, sixth_lookup)
    if fifth_count != expected_fifths:
        raise ValueError(f'The enumerated fifth count changed after {third}')
    print(f'{third}: {sum(sizes):,} fourth-layer orbits closed, {len(fourths):,} passed the counts, '
          f'{fifth_count:,} fifths checked at cut five', flush=True)


def prepare_replay(directory, screen, prefix, group, templates, atlas, sixth_templates, sixth_atlas,
                   four_comparison_refs=()):
    global worker_state
    locate = image_lookup(templates)
    sixth = mate_constraints(sixth_atlas), image_lookup(sixth_templates, allow_missing=True)
    selected = sixth
    if four_comparison_refs:
        selected = (mate_constraints([sixth_atlas[i] for i in four_comparison_refs]),
                    image_lookup([sixth_templates[i] for i in four_comparison_refs], allow_missing=True))
    worker_state = directory, screen, prefix, group, atlas, locate, mate_constraints(atlas), sixth, selected


def replay(item):
    index, branch = item
    directory, *state, sixth, selected = worker_state
    scratch = directory / str(index)
    scratch.mkdir()
    verify_branch(scratch, *state, *(selected if len(branch[0]) == 4 else sixth), branch)


def verify_sparse_cover(prefix, active, root_generators, group, replays, through, two_block_fourths,
                        one_per_square=False, all_internal=False):
    generators_and_others = root_generators + sorted(group - set(root_generators))
    maximum = 4 if two_block_fourths or one_per_square or all_internal else through
    thirds = {(), *fastcore.canonical_layers(WIDTH, active, maximum, generators_and_others)}
    scopes = single_sentinel_scopes(prefix)
    bits = edge_bits(WIDTH)
    sparse = {layer for layer in thirds if len(layer) <= through}
    direct = {layer for layer in sparse if any(not scope & sum(bits[e] for e in layer) for scope in scopes)}
    expected = {2: 55, 3: 417}
    if len(sparse) != expected[through] or len(direct) != 8 or sparse - direct != {
            layer for layer in replays if len(layer) <= through}:
        raise ValueError(f'The cover of third layers with at most {through} comparisons changed')
    if maximum == 4:
        four_comparisons = {layer for layer in thirds if len(layer) == 4}
        covered = set()
        if two_block_fourths:
            two_block = {layer for layer in four_comparisons if len({v // 4 for edge in layer for v in edge}) <= 2}
            if len(two_block) != 6:
                raise ValueError('The census of four-comparison third layers on two blocks changed')
            covered.update(two_block)
        if all_internal:
            internal = {layer for layer in four_comparisons if all(a // 4 == b // 4 for a, b in layer)}
            if len(internal) != 6:
                raise ValueError('The census of internal four-comparison third layers changed')
            covered.update(internal)
        elif one_per_square:
            internal = {layer for layer in four_comparisons
                        if all(a // 4 == b // 4 for a, b in layer) and len({a // 4 for a, _ in layer}) == 4}
            if len(internal) != 3:
                raise ValueError('The census of third layers with one internal comparison per square changed')
            covered.update(internal)
        if len(four_comparisons) != 2308 or covered != {layer for layer in replays if len(layer) == 4}:
            raise ValueError('The cover of four-comparison third layers changed')


def regenerate_catalogue(token, prefix, expected):
    if len(prefix) == 2:
        actual = orbit_catalogue(token, 9, prefix)
    else:
        actual = list(suffix_matchings(token, 9, prefix))
    if actual != expected or not actual:
        raise ValueError(f'The catalogue changed for {prefix}')
    return nonredundant_mask(9, fastcore.outputs(9, prefix)), actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=6)
    parser.add_argument('--branch', type=int, action='append')
    args = parser.parse_args()
    with gzip.open(CERTIFICATE, 'rt') as stream:
        proof = json.load(stream)
    source = COVER.read_bytes()
    if sha256(source).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    branches = []
    for layer, orbits, survivors, *tail in proof['branches']:
        opened, fifths = tail or (0, 0)
        branches.append((tuple(map(tuple, layer)), orbits, survivors, opened, fifths))
    if args.branch is not None and any(not 0 <= index < len(branches) for index in args.branch):
        parser.error(f'--branch must be between 0 and {len(branches) - 1}')
    prefix = json.loads(source.splitlines()[CASE])['layers']
    image = verify_signed_image(prefix)
    root_generators, group = symmetry_group()
    validate_generators(image, root_generators, group)
    active = set(fastcore.nonredundant(WIDTH, image))
    if any(not set(third) <= active or len({v for edge in third for v in edge}) != 2 * len(third)
           for third, *_ in branches):
        raise ValueError('A third-layer branch changed')
    third_orbits = {
        min(tuple(sorted(tuple(sorted((perm[a], perm[b]))) for a, b in third)) for perm, _ in group)
        for third, *_ in branches
    }
    if len(third_orbits) != len(branches):
        raise ValueError('The exclusions refer to overlapping third-layer orbits')
    templates = [checked_prefix(9, layers, depth=2) for layers, _ in proof['templates']]
    sixth_records = proof.get('sixth_templates', [])
    sixth_templates = [checked_prefix(9, layers, depth=3) for layers, _ in sixth_records]
    four_comparison_refs = proof.get('four_comparison_sixth_refs', [])
    if len(set(four_comparison_refs)) != len(four_comparison_refs) or any(
            not 0 <= i < len(sixth_templates) for i in four_comparison_refs):
        raise ValueError('Invalid sixth catalogue references for four-comparison third layers')
    verify_sparse_cover(prefix, active, root_generators, group, third_orbits, proof.get('through', 2),
                        bool(four_comparison_refs), proof.get('one_internal_per_square', False),
                        proof.get('all_internal_fourths', False))
    with TemporaryDirectory(prefix='d18-r0381-') as temporary:
        directory = Path(temporary)
        token = directory / 'tokcore2'
        screen = directory / 'matching-atlas-screen'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(token)], check=True)
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'matching_atlas_screen.cpp'),
                        '-o', str(screen)], check=True)

        def catalogue(row):
            return regenerate_catalogue(token, *row)

        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            atlas = list(pool.map(catalogue, ((prefix, row[1]) for prefix, row in zip(templates, proof['templates']))))
            sixth_atlas = list(pool.map(catalogue, ((prefix, row[1])
                                                  for prefix, row in zip(sixth_templates, sixth_records))))
        print(f'{len(atlas)} fifth and {len(sixth_atlas)} sixth catalogues replayed', flush=True)
        selected = enumerate(branches) if args.branch is None else [(i, branches[i]) for i in dict.fromkeys(args.branch)]
        method = 'fork' if 'fork' in get_all_start_methods() else 'spawn'
        with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context(method),
                                 initializer=prepare_replay,
                                 initargs=(directory, screen, prefix, group, templates, atlas,
                                           sixth_templates, sixth_atlas, four_comparison_refs)) as pool:
            list(pool.map(replay, selected))


if __name__ == '__main__':
    main()
