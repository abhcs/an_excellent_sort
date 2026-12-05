"""Reuse six eleven-wire fifth-matching catalogues when a preparation cannot balance."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
import json
from math import factorial
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from balanced_eleven_views import (
    can_move_first_pair, comparison_scopes, fifth_requirement, product_views, sample_fourths,
)
from d17_cut_four import D17CutBank, SignedImageBank, SUPPLEMENTAL_MINIMA
from d17_cut_two_projection import inversion_masks, project_third, projected_fiber
from d17_fifth_intersection import edge_bits, nonredundant_mask
from d17_fourth_compatibility import join, lift
from diamond_classes import mapped_image
from preparation_image_cover import image_signature
from r0381_obligation_cover import layers_key
from r0381_sparse_thirds import HERE, WIDTH as AMBIENT, edges_in, fastcore
from relabel import untangle
from signed_fourth_cover import BITS, INCIDENT, fourth_scopes, load_fiber_visitor, peak_matchable
from six_layer_preparation import excludes_by_smaller_count, first_matchings, narrow_exclusion

WIDTH = 11
IMAGE_MAP_BUDGET = 3 * factorial(WIDTH)
FIRST = ((0, 1), (2, 3), (4, 5), (6, 7), (8, 9))
SECONDS = (((1, 2), (3, 4), (7, 8)), ((1, 10), (3, 4), (7, 8)))
PROOF = HERE / 'results' / 'unbalanced-eleven-catalogues.json'
AMBIENT_EDGES = tuple(BITS)
ALL_EDGES = (1 << len(AMBIENT_EDGES)) - 1


def orientations(matching):
    return product(*[(edge, edge[::-1]) for edge in matching])


def image_map(source, target):
    order = fastcore.equivalent(source, target, WIDTH, budget=IMAGE_MAP_BUDGET)
    if order is not None and mapped_image(source, *order) != target:
        raise ValueError('An eleven-wire image map failed direct replay')
    return order


def unbalanced_types():
    """Classify the two path shapes with no untouched preparation pair."""
    buckets = defaultdict(list)
    representatives = []
    orientation_counts = Counter()
    for shape, second in enumerate(SECONDS):
        for left, right in product(orientations(FIRST), orientations(second)):
            if can_move_first_pair(left, right):
                continue
            orientation_counts[shape] += 1
            layers, order = untangle((left, right), range(WIDTH))
            layers = layers_key(layers)
            image = fastcore.outputs(WIDTH, layers)
            if mapped_image(fastcore.outputs(WIDTH, (left, right)), order, False) != image:
                raise ValueError('Untangling changed an eleven-wire preparation image')
            bucket = buckets[image_signature(WIDTH, image)]
            if not any(image_map(other, image) is not None for other in bucket):
                bucket.append(image)
                representatives.append((layers, image))
    if orientation_counts != {0: 96, 1: 64} or len(representatives) != 6:
        raise ValueError('The six unbalanced preparation classes changed')
    return representatives


def fifth_catalogues(directory):
    """Replay all projected fifths, retaining a row unless a proof excludes it."""
    bank = D17CutBank(directory)
    base = {width: bank.five_layer_bank(width) for width in (9, 10, WIDTH)}
    extra = {}
    for width, templates in bank.supplemental_templates.items():
        images = {ref: fastcore.outputs(width, layers) for ref, layers in templates.items()}
        extra[width] = SignedImageBank(bank.search, images, width, None, SUPPLEMENTAL_MINIMA[width])
    bits = edge_bits(WIDTH)

    @lru_cache(maxsize=4096)
    def exclusion(image):
        return narrow_exclusion(image, base) or narrow_exclusion(image, extra)

    for index, (prefix, image) in enumerate(unbalanced_types()):
        counts = Counter()
        live = set()
        for fifth in first_matchings(prefix, image):
            counts['candidate'] += 1
            # Eight comparisons before a six-layer suffix require at least
            # four in its next layer by the checked five-layer count bound.
            if excludes_by_smaller_count((*prefix, fifth)):
                counts['smaller count'] += 1
            elif (width := exclusion(fastcore.apply_layer(WIDTH, image, fifth))) is not None:
                counts[str(width)] += 1
            else:
                live.add(sum(bits[edge] for edge in fifth))
        print(f'{index}. {dict(counts)}, {len(live):,} necessary fifth rows.', flush=True)
        yield dict(layers=prefix, counts=counts, rows=sorted(live))


def lifted_catalogues(records):
    """Memoize maps from narrow projected preparations to the checked tables."""
    buckets = defaultdict(list)
    for record in records:
        image = fastcore.outputs(WIDTH, layers_key(record['layers']))
        scope = nonredundant_mask(WIDTH, image)
        buckets[image_signature(WIDTH, image)].append((image, scope, tuple(record['rows'])))

    @lru_cache(maxsize=8192)
    def lookup(child):
        image = frozenset(edges_in(child))
        for reference, scope, rows in buckets[image_signature(WIDTH, image)]:
            match = image_map(reference, image)
            if match is not None:
                return scope, rows, match[0]
        raise ValueError('An unbalanced eleven-wire view has no checked catalogue')

    @lru_cache(maxsize=4096)
    def product_image(first):
        return sum(1 << word for word in fastcore.outputs(WIDTH, (first,)))

    @lru_cache(maxsize=8192)
    def placed(scope, rows, destination):
        scope, choices = lift(scope, rows, destination, ambient=AMBIENT)
        return scope, tuple(choices)

    def project(view, fourth):
        if len(view.first) != 5:
            return None
        wires = tuple(edges_in(view.real))
        local = {wire: i for i, wire in enumerate(wires)}
        first = tuple((local[a], local[b]) for a, b in view.first)
        parent = product_image(first)
        effective, route, _ = project_third(fourth, local, view.high, parent, inversion_masks(WIDTH))
        if len(effective) != 3 or can_move_first_pair(first, effective):
            return None
        scope, rows, order = lookup(projected_fiber(parent, effective, WIDTH))
        destination = tuple(route.get(wires[i], wires[i]) for i in order)
        return placed(scope, rows, destination)

    return project


def compatible_fifths(domains, peaks):
    """Join necessary catalogue rows with requirements on the same fifth matching."""
    ordered = {edge for _, comparisons in peaks for edge in comparisons}
    active = ALL_EDGES ^ sum(BITS[edge] for edge in ordered)
    scope, choices = join(sorted(domains, key=lambda domain: len(domain[1])), active)
    for forced, occupied in choices:
        if not peaks:
            return True
        blocked = 0
        for wire in edges_in(occupied):
            blocked |= INCIDENT[wire]
        available = (active & ~scope & ~blocked) | forced
        # The only available edge at an occupied wire is its selected mate.
        # Adding that edge to a witness can only help the peak requirements.
        if peak_matchable(tuple(AMBIENT_EDGES[i] for i in edges_in(available)), peaks):
            return True
    return False


def check_catalogues(directory, path=PROOF):
    records = list(fifth_catalogues(directory))
    if json.loads(json.dumps(records)) != json.loads(path.read_bytes()):
        raise ValueError('The archived eleven-wire fifth rows changed')
    return records


def audit_cover(cover, directory, records, sample):
    from signed_branch_replay import compile_fiber_counter, cut_three

    counter = compile_fiber_counter(directory)
    visitor = load_fiber_visitor(counter)
    project = lifted_catalogues(records)
    rng = Random(1811053)
    totals = Counter()
    fixed = set(map(int, cover['fixed_lemmas']))
    for index, layers in enumerate(map(layers_key, cover['targets'])):
        if index in fixed:
            continue
        prefix, third = layers[:2], layers[2]
        image, ordinary, fibers, _ = cut_three(prefix, third, counter, rich_slices=True)
        legal, old = fourth_scopes(prefix, third, image, ordinary, fibers, fixed_third=True)
        views = product_views(visitor, image)
        scopes = (*old, *comparison_scopes(views, legal))
        for fourths in sample_fourths(legal, (7, 8, 9), sample, rng).values():
            for fourth in fourths:
                mask = sum(BITS[edge] for edge in fourth)
                if any((mask & scope).bit_count() < need for scope, need in scopes):
                    continue
                totals['fourths passing count scopes'] += 1
                peaks = {requirement[0] for view in views
                         if (requirement := fifth_requirement(view, fourth)) is not None}
                if not peak_matchable(AMBIENT_EDGES, peaks):
                    totals['prior peak exclusions'] += 1
                    continue
                domains = {domain for view in views if (domain := project(view, fourth)) is not None}
                if not domains:
                    continue
                totals['fourths with an unbalanced view'] += 1
                if not compatible_fifths(domains, ()):
                    totals['exclusions by the new catalogues alone'] += 1
                if not compatible_fifths(domains, peaks):
                    totals['exclusions with the peak requirements'] += 1
    return totals


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--write', type=Path, help='store the replayed rows in this new archive')
    parser.add_argument('--proof', type=Path, default=PROOF)
    parser.add_argument('--cover', type=Path, help='audit the catalogue on fourths from this cover')
    parser.add_argument('--sample', type=int, default=96, help='sample this many fourths per target and size')
    args = parser.parse_args()
    if args.sample < 1 or (args.write and args.cover):
        parser.error('Use a positive sample size and choose either --write or --cover')
    with TemporaryDirectory(prefix='d18-unbalanced-eleven-') as directory:
        directory = Path(directory)
        if args.write is not None:
            records = list(fifth_catalogues(directory))
            args.write.write_text(json.dumps(records, separators=(',', ':')) + '\n')
            return
        records = check_catalogues(directory, args.proof)
        if args.cover is not None:
            cover = json.loads(args.cover.read_bytes())
            if (cover['width'], cover['remaining_layers']) != (AMBIENT, 7):
                parser.error('Expected an eighteen-wire cut-three cover')
            print(dict(audit_cover(cover, directory, records, args.sample)), flush=True)


if __name__ == '__main__':
    main()
