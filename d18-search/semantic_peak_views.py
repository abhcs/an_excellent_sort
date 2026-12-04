"""Use sparse two-layer images to rule out a shared fifth matching."""

from argparse import ArgumentParser
from array import array
from collections import Counter, defaultdict
from itertools import combinations
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from typing import NamedTuple

from cut_three_sparse_images import compile_visitor, sparse_two_layer_images
from d17_cut_four import SignedImageBank, edges_incident_to, fourth_family_screen, unordered_pairs
from diamond_classes import mapped_image
from diamond_slice_discover import Library, compile_search, opened_search
from fifth_slice_families import checked_layers
from fourth_preimage_families import cut_three_image
from late_layer_rules import matchings
from r0381_sparse_thirds import HERE, WIDTH, edges_in, fastcore
from replay_fourth_frontier import check_archive_coverage
from signed_fourth_cover import BITS, first_native_signed_fiber, peak_matchable, peak_partition


ARCHIVE = HERE / 'results' / 'r0169-4047-fourth-frontier.json'
EDGES = tuple(BITS)
IDENTITY = tuple(range(WIDTH))


class View(NamedTuple):
    ref: tuple
    fixed: int
    dual: bool
    order: tuple

    @property
    def real(self):
        return sum(1 << wire for wire in self.order)

    def shape(self, bank):
        allowed = {tuple(sorted((self.order[a], self.order[b]))) for a, b in bank.unordered[self.ref]}
        return self.real, set(combinations(sorted(self.order), 2)) - allowed


def sparse_banks(search):
    for width in (11, 12):
        images = sparse_two_layer_images(width, width // 2 - 1)
        full = (1 << width) - 1
        entries = [(ref, dual, sorted(word ^ (full if dual else 0) for word in image))
                   for ref, image in sorted(images.items(), key=lambda row: len(row[1]))
                   for dual in (False, True)]
        library = Library(search, entries)
        retained = {}
        for ref, image in images.items():
            match = library.includes(array('H', sorted(image)), budget=-1, ambient=width)
            if match is None:
                retained[ref] = image
                continue
            smaller, dual, permutation = match
            if not mapped_image(images[smaller], permutation, dual) < image:
                raise ValueError('Invalid strict subsumption between sparse images')
        bank = SignedImageBank(search, retained, width, None, library.minimum, budget=-1)
        yield width, len(images), bank


def semantic_views(visitor, bank, image):
    found = {}

    def visit(real, fixed, fiber):
        if real not in found and fiber & 1 and fiber >> bank.full & 1:
            match = bank.match_signed_fiber(image, real, fixed, fiber)
            if match is not None:
                found[real] = View(*match[0])

    first_native_signed_fiber(visitor, image, bank.width, bank.library.minimum, visit)
    return tuple(found.values())


def route(view, swaps):
    order = list(IDENTITY)
    for index in edges_in(swaps):
        a, b = EDGES[index]
        order[a], order[b] = b, a
    return View(view.ref, sum(1 << order[wire] for wire in edges_in(view.fixed)),
                view.dual, tuple(order[wire] for wire in view.order))


def checked_view(banks, view, image):
    width = len(view.order)
    if (width not in banks or len(set(view.order)) != width
            or any(type(wire) is not int or not 0 <= wire < WIDTH for wire in view.order)
            or type(view.fixed) is not int or not 0 <= view.fixed < 1 << WIDTH
            or view.fixed & view.real or type(view.dual) is not bool):
        raise ValueError('Invalid signed view')
    bank = banks[width]
    _, words = bank.checked_map((view.ref, view.dual, tuple(range(width))), view.order, view.fixed, image)
    return words


def fourth_family(parent, fourth, records, banks):
    """Derive a scope for a contradiction on the complete fifth mate graph."""
    core = list(records)
    if peak_matchable(EDGES, [shape for _, shape in core]):
        return None
    for i in reversed(range(len(core))):
        other = core[:i] + core[i + 1:]
        if not peak_matchable(EDGES, [shape for _, shape in other]):
            core = other

    gates = [(1 << a, 1 << b) for a, b in fourth]
    preimages = {word ^ sum(lo | hi for lo, hi in gates if word & lo and not word & hi): word
                 for word in sorted(parent)}
    seed = sum(BITS[edge] for edge in fourth)
    scope = seen_swap = seen_stay = 0
    projections = []
    for view, _ in core:
        support = frozenset(preimages[word] for word in checked_view(banks, view, preimages.keys()))
        effective = sum(BITS[edge] for edge in unordered_pairs(WIDTH, support))
        swaps = sum(BITS[edge] for edge in fastcore.nonredundant(WIDTH, support)) & ~effective
        base = route(view, seed & swaps)
        incident = edges_incident_to(base.real)
        seen_swap |= incident & swaps
        seen_stay |= incident & ~swaps
        scope |= effective
        projections.append((base, swaps))
    # Unmarked deterministic gates must route the reals by one common permutation.
    stable_scope = scope | seen_swap
    scope |= seen_swap & seen_stay
    return (scope, seed & scope), (stable_scope, seed & stable_scope), tuple(projections)


def check_transport(parent, fourth, projections, banks):
    mask = sum(BITS[edge] for edge in fourth)
    image = fastcore.apply_layer(WIDTH, parent, fourth)
    views = tuple(route(view, mask & swaps) for view, swaps in projections)
    for view in views:
        checked_view(banks, view, image)
    if peak_matchable(EDGES, [view.shape(banks[len(view.order)]) for view in views]):
        raise ValueError('The transported views still allow a peak matching')


def check_proofs(manifest, banks):
    parent = cut_three_image(manifest)
    active = set(fastcore.nonredundant(WIDTH, parent))
    covered = set()
    for proof in manifest['proofs']:
        fourth, = checked_layers(WIDTH, (proof['fourth'],), 1)
        image = fastcore.apply_layer(WIDTH, parent, fourth)
        records = []
        for ref, fixed, dual, order in proof['views']:
            view = View(tuple(map(tuple, ref)), fixed, dual, tuple(order))
            checked_view(banks, view, image)
            records.append((view, view.shape(banks[len(order)])))
        rule = fourth_family(parent, fourth, records, banks)
        if rule is None:
            raise ValueError('The source views still allow a peak matching')
        (scope, pattern), _, projections = rule
        forced = tuple(edge for edge in EDGES if BITS[edge] & pattern)
        if not set(forced) <= active:
            raise ValueError('The family forces a redundant fourth comparison')
        occupied = {wire for edge in forced for wire in edge}
        free = [wire for wire in IDENTITY if wire not in occupied]
        eligible = {edge for edge in active if not BITS[edge] & scope}
        for rest in matchings(free):
            if len(forced) + len(rest) >= WIDTH // 2 - 1 and set(rest) <= eligible:
                candidate = tuple(sorted((*forced, *rest)))
                check_transport(parent, candidate, projections, banks)
                covered.add(candidate)
    counts = Counter(map(len, covered))
    print(f'{len(manifest["proofs"]):,} rules exclude {sum(counts.values()):,} distinct fourths '
          f'with only nonredundant comparisons on {manifest["case"]}, fixed third {manifest["third"]}. '
          f'Of these, {counts[8]:,} have size eight and {counts[9]:,} have size nine.')
    return covered


def audit(manifest, fourths, sample, visitor, banks):
    parent = cut_three_image(manifest)
    counts = Counter()
    families = {}
    stable_families = defaultdict(set)
    for fourth in sample:
        image = fastcore.apply_layer(WIDTH, parent, fourth)
        records = []
        for width, bank in banks.items():
            views = semantic_views(visitor, bank, image)
            counts[width, 'fourths'] += bool(views)
            counts[width, 'supports'] += len(views)
            records.extend((view, view.shape(bank)) for view in views)
        shapes = [shape for _, shape in records]
        active = fastcore.nonredundant(WIDTH, image)
        if peak_matchable(active, shapes):
            continue
        counts['excluded'] += 1
        counts['needs width twelve'] += peak_matchable(active, [shape for shape in shapes
                                                                 if shape[0].bit_count() == 11])
        reals = tuple(sorted({real for real, _ in shapes}))
        counts['support parity alone'] += peak_partition(reals) is None
        rule = fourth_family(parent, fourth, records, banks)
        if rule is not None:
            counts['complete graph'] += 1
            key, (stable_scope, stable_pattern), projections = rule
            families.setdefault(key, projections)
            stable_families[stable_scope].add(stable_pattern)

    indexed = defaultdict(set)
    for scope, pattern in families:
        indexed[scope].add(pattern)
    excludes = fourth_family_screen(tuple(indexed.items()))
    stable_excludes = fourth_family_screen(tuple(stable_families.items()))
    covered = 0
    for fourth in fourths:
        if not excludes(fourth):
            continue
        covered += 1
        mask = sum(BITS[edge] for edge in fourth)
        projections = next(projections for (scope, pattern), projections in families.items() if mask & scope == pattern)
        check_transport(parent, fourth, projections, banks)
    return counts, len(families), sum(map(stable_excludes, fourths)), covered


def main():
    parser = ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--archive', type=Path, default=ARCHIVE)
    source.add_argument('--proof', type=Path, help='check a saved family certificate')
    parser.add_argument('--sample', type=int, default=1024, help='use zero for the entire archive')
    args = parser.parse_args()
    manifest = json.loads((args.proof or args.archive).read_bytes())
    if args.proof is None:
        fourths = sorted(check_archive_coverage(manifest, args.archive.parent))
        if not 0 <= args.sample <= len(fourths):
            parser.error('The sample must fit in the archive')
        sample = Random(718126).sample(fourths, args.sample) if args.sample else fourths
    with TemporaryDirectory(prefix='d18-semantic-peaks-') as directory:
        search = opened_search(compile_search(directory))
        banks = {}
        for width, total, bank in sparse_banks(search):
            banks[width] = bank
            print(f'{width} reals. Retained {len(bank.images):,} of {total:,} templates.', flush=True)
        if args.proof is not None:
            check_proofs(manifest, banks)
            return
        visitor = compile_visitor(directory)
        counts, rules, stable, covered = audit(manifest, fourths, sample, visitor, banks)
    for width in banks:
        print(f'{width} reals. {counts[width, "supports"]:,} supports over {counts[width, "fourths"]:,} fourths.')
    print(f'{counts["excluded"]:,} of {len(sample):,} checked fourths excluded. '
          f'{counts["needs width twelve"]:,} use a twelve-real requirement, '
          f'{counts["support parity alone"]:,} close by support parity alone, '
          f'{counts["complete graph"]:,} close with the complete mate graph.')
    print(f'{rules:,} family rules cover {covered:,} of {len(fourths):,} archived fourths. '
          f'Fixing each real placement covers {stable:,}.')


if __name__ == '__main__':
    main()
