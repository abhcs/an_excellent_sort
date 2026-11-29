"""Use checked D(17) signed-image exclusions at cuts four and five."""

from array import array
from collections import OrderedDict, defaultdict
from functools import cached_property, lru_cache
import gzip
from itertools import product
import json

from r0381_sparse_thirds import WIDTH, edges_in, fastcore
from d17_fifth_intersection import checked_prefix
from d17_residual_replay import (
    ALTERNATE_CUTS, ARCHIVE, CUTS, EXCEPTIONAL_COVER, EXTRA_CUTS, FOURTH_COMPATIBILITY,
    verify_cut_premise, width11_references,
)
from diamond_slice_discover import Library, compile_search, opened_search
from signed_fourth_cover import BITS, packed_signed_fibers


NARROW = 11
FULL_NARROW = (1 << NARROW) - 1
POSITIVE_REFERENCES = {106, 115}
WITNESS_CACHE_SIZE = 128
FIBER_CACHE_SIZE = 16_384
FIVE_LAYER_MINIMA = {9: 84, 10: 110, 11: 120}
SUPPLEMENTAL_MINIMA = {**FIVE_LAYER_MINIMA, 10: 105}
FULL_WIDE = (1 << WIDTH) - 1


class SignedImageBank:
    def __init__(self, search, images, width, option, minimum):
        self.images = images
        self.width = width
        self.option = option
        self.full = (1 << width) - 1
        ordered = sorted(images.items(), key=lambda entry: len(entry[1]))
        entries = [(ref, dual, sorted(word ^ (self.full if dual else 0) for word in image))
                   for ref, image in ordered for dual in (False, True)]
        self.library = Library(search, entries)
        if self.library.minimum != minimum:
            raise ValueError('The cut-fiber scanner threshold changed')
        library = self.library

        @lru_cache(maxsize=FIBER_CACHE_SIZE)
        def match_fiber(fiber):
            return library.includes(array('H', edges_in(fiber)), budget=350, ambient=width, allow_equal=True)

        self.match_fiber = match_fiber
        self.mapped_witnesses = OrderedDict()
        self.reused = 0

    def discover(self, counter, image):
        for real, fixed, fiber in packed_signed_fibers(counter, image, self.width, self.option):
            match = self.match_fiber(fiber)
            if match is not None:
                ref, dual, permutation = match
                if tuple(sorted(permutation)) != tuple(range(self.width)):
                    raise ValueError('A D(17) cut witness has an invalid permutation')
                wires = tuple(edges_in(real))
                order = tuple(wires[wire] for wire in permutation)
                flip = self.full if dual else 0
                mapped = frozenset(fixed | sum(1 << order[wire] for wire in edges_in(word ^ flip))
                                   for word in self.images[ref])
                if not mapped <= image:
                    raise ValueError('A D(17) image fails its signed inclusion check')
                yield (ref, fixed, dual, order), mapped

    def witness(self, counter, image):
        for known, mapped in reversed(self.mapped_witnesses.items()):
            if mapped <= image:
                self.mapped_witnesses.move_to_end(known)
                self.reused += 1
                return known
        for known, mapped in self.discover(counter, image):
            self.mapped_witnesses[known] = mapped
            if len(self.mapped_witnesses) > WITNESS_CACHE_SIZE:
                self.mapped_witnesses.popitem(last=False)
            return known
        return None


def cut_five_templates(archive, depths):
    records = {record[0] for record in archive['replayed_templates']}
    for ref, ((width, prefix), depth) in enumerate(zip(archive['templates'], depths, strict=True)):
        if depth - len(prefix) != 5 or width not in FIVE_LAYER_MINIMA:
            continue
        if depth == 9:
            if ref not in records:
                raise ValueError('A D(17) cut-five template has no archived refutation')
            prefix = checked_prefix(width, prefix)
        else:
            verify_cut_premise(width, prefix, depth)
        yield width, ref, prefix


class D17CutBank(SignedImageBank):
    """The closed cut-four references and the narrower cut-five archive."""

    def __init__(self, directory, *, search_binary=None):
        with gzip.open(ARCHIVE, 'rt') as stream:
            refs = width11_references(json.load(stream)['width11']['refs'])
        if len(refs) != 50 or not POSITIVE_REFERENCES <= refs.keys():
            raise ValueError('The original D(17) width-11 reference family changed')
        # The D(17) residual replay excludes all remaining references in six layers.
        images = {ref: fastcore.outputs(NARROW, prefix) for ref, prefix in refs.items()
                  if ref not in POSITIVE_REFERENCES}
        self.search = opened_search(compile_search(directory) if search_binary is None else search_binary)
        super().__init__(self.search, images, NARROW, '--d17-eleven-wire-bank', 288)
        self.five_layer_banks = {}
        self.supplemental_banks = {}
        self.unordered = {
            ref: set(fastcore.nonredundant(NARROW, image)) &
                 set(fastcore.nonredundant(NARROW, {word ^ FULL_NARROW for word in image}))
            for ref, image in images.items()
        }

    @cached_property
    def five_layer_templates(self):
        with gzip.open(CUTS, 'rt') as stream:
            archive = json.load(stream)
        by_width = {width: {} for width in FIVE_LAYER_MINIMA}
        for width, ref, prefix in cut_five_templates(archive, archive['template_depths']):
            by_width[width][ref] = prefix
        return by_width

    @cached_property
    def supplemental_templates(self):
        by_width = {width: {} for width in SUPPLEMENTAL_MINIMA}
        for path in (EXTRA_CUTS, ALTERNATE_CUTS, FOURTH_COMPATIBILITY, EXCEPTIONAL_COVER):
            with gzip.open(path, 'rt') as stream:
                archive = json.load(stream)
            if path == EXCEPTIONAL_COVER:
                archive = archive['width12_cuts']
            if path in (FOURTH_COMPATIBILITY, EXCEPTIONAL_COVER):
                depths = [9] * len(archive['templates'])
            else:
                depths = archive['template_depths']
            source = path.name.removesuffix('.json.gz')
            for width, ref, prefix in cut_five_templates(archive, depths):
                by_width[width][source, ref] = prefix
        return by_width

    def fifth_witness(self, counter, image, *, widths=tuple(FIVE_LAYER_MINIMA)):
        for width in widths:
            if width not in self.five_layer_banks:
                images = {ref: fastcore.outputs(width, prefix)
                          for ref, prefix in self.five_layer_templates[width].items()}
                self.five_layer_banks[width] = SignedImageBank(
                    self.search, images, width, f'--d17-cut5-{width}', FIVE_LAYER_MINIMA[width],
                )
            bank = self.five_layer_banks[width]
            if (witness := bank.witness(counter, image)) is not None:
                return witness
        return None

    def fifth_tail_witness(self, counter, image, *, nine_checked=False):
        """Try the remaining original banks, then the other checked D(17) archives."""
        widths = (10, 11) if nine_checked else tuple(FIVE_LAYER_MINIMA)
        if (witness := self.fifth_witness(counter, image, widths=widths)) is not None:
            return witness
        for width, minimum in SUPPLEMENTAL_MINIMA.items():
            if width not in self.supplemental_banks:
                images = {ref: fastcore.outputs(width, prefix)
                          for ref, prefix in self.supplemental_templates[width].items()}
                option = '--d17-cut5-supplement-10' if width == 10 else f'--d17-cut5-{width}'
                self.supplemental_banks[width] = SignedImageBank(self.search, images, width, option, minimum)
            if (witness := self.supplemental_banks[width].witness(counter, image)) is not None:
                return witness
        return None

    def fourth_scopes(self, counter, image, legal):
        """Each hard slice needs at least one comparison between unordered real wires."""
        scopes = set()
        for (ref, _, _, order), _ in self.discover(counter, image):
            scope = sum(BITS[edge] for a, b in self.unordered[ref]
                        if (edge := tuple(sorted((order[a], order[b])))) in legal)
            scopes.add(scope)
        return sorted(scopes, key=lambda scope: (scope.bit_count(), scope))

    def screen(self, counter, image, fourths):
        remaining = []
        for fourth in fourths:
            child = fastcore.apply_layer(WIDTH, image, fourth)
            if self.witness(counter, child) is None:
                remaining.append(fourth)
        return remaining


def preimage_placements(matching, real, fixed):
    """List input placements that give the specified real and fixed output positions."""
    used = sum((1 << a) | (1 << b) for a, b in matching)
    options = []
    for a, b in matching:
        lo, hi = 1 << a, 1 << b
        edge = lo | hi
        live = real & edge
        high = fixed & edge
        if live == edge:
            options.append(((edge, 0),))
        elif live:
            if high != (hi if live == lo else 0):
                raise ValueError('A fifth comparator sends a fixed value to the wrong output')
            options.append(((lo, hi if high else 0), (hi, lo if high else 0)))
        else:
            if high == lo:
                raise ValueError('A fifth comparator has reversed fixed outputs')
            options.append(((0, lo), (0, hi)) if high == hi else ((0, high),))
    for choice in product(*options):
        yield ((real & ~used) | sum(live for live, _ in choice),
               (fixed & ~used) | sum(high for _, high in choice))


@lru_cache(maxsize=64)
def fibers(image, real):
    groups = defaultdict(list)
    for word in image:
        groups[word & ~real].append(word)
    return groups


def checked_fifth_pattern(source, fifth, mapped):
    if len(source) < len(mapped) or not mapped <= fastcore.apply_layer(WIDTH, source, fifth):
        return None
    unordered = set(fastcore.nonredundant(WIDTH, source))
    unordered.intersection_update(fastcore.nonredundant(WIDTH, {word ^ FULL_WIDE for word in source}))
    return (sum(BITS[edge] for edge in unordered),
            sum(BITS[edge] for edge in fifth if edge in unordered))


class FifthCutFamilies:
    """A checked input fiber refutes every fifth with the same effective comparisons."""

    def __init__(self, image):
        self.image = image
        self.patterns = set()

    def covers(self, fifth):
        if not self.patterns:
            return False
        matching = sum(BITS[edge] for edge in fifth)
        return any(matching & scope == pattern for scope, pattern in self.patterns)

    def learn(self, fifth, witness, bank):
        _, fixed, _, order = witness
        mapped = bank.five_layer_banks[len(order)].mapped_witnesses[witness]
        real = sum(1 << v for v in order)
        for input_real, input_fixed in preimage_placements(fifth, real, fixed):
            source = fibers(self.image, input_real).get(input_fixed, ())
            if (pattern := checked_fifth_pattern(source, fifth, mapped)) is not None:
                self.patterns.add(pattern)
                return
