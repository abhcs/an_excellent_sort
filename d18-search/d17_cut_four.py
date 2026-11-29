"""Use checked D(17) signed-image exclusions at cuts four and five."""

from array import array
from collections import OrderedDict
from functools import cached_property
import gzip
import json

from r0381_sparse_thirds import WIDTH, edges_in, fastcore
from d17_fifth_intersection import checked_prefix
from d17_residual_replay import ARCHIVE, CUTS, verify_cut_premise, width11_references
from diamond_slice_discover import Library, compile_search, opened_search
from signed_fourth_cover import BITS, packed_signed_fibers


NARROW = 11
FULL_NARROW = (1 << NARROW) - 1
POSITIVE_REFERENCES = {106, 115}
WITNESS_CACHE_SIZE = 128
FIVE_LAYER_MINIMA = {9: 84, 10: 110, 11: 120}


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
        self.mapped_witnesses = OrderedDict()
        self.reused = 0

    def discover(self, counter, image):
        for real, fixed, fiber in packed_signed_fibers(counter, image, self.width, self.option):
            words = array('H', edges_in(fiber))
            match = self.library.includes(words, budget=350, ambient=self.width, allow_equal=True)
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


class D17CutBank(SignedImageBank):
    """The closed cut-four references and the narrower cut-five archive."""

    def __init__(self, directory):
        with gzip.open(ARCHIVE, 'rt') as stream:
            refs = width11_references(json.load(stream)['width11']['refs'])
        if len(refs) != 50 or not POSITIVE_REFERENCES <= refs.keys():
            raise ValueError('The original D(17) width-11 reference family changed')
        # The D(17) residual replay excludes all remaining references in six layers.
        images = {ref: fastcore.outputs(NARROW, prefix) for ref, prefix in refs.items()
                  if ref not in POSITIVE_REFERENCES}
        self.search = opened_search(compile_search(directory))
        super().__init__(self.search, images, NARROW, '--d17-eleven-wire-bank', 288)
        self.five_layer_banks = {}
        self.unordered = {
            ref: set(fastcore.nonredundant(NARROW, image)) &
                 set(fastcore.nonredundant(NARROW, {word ^ FULL_NARROW for word in image}))
            for ref, image in images.items()
        }

    @cached_property
    def five_layer_templates(self):
        with gzip.open(CUTS, 'rt') as stream:
            archive = json.load(stream)
        records = {record[0] for record in archive['replayed_templates']}
        by_width = {width: {} for width in FIVE_LAYER_MINIMA}
        for ref, ((width, prefix), depth) in enumerate(zip(archive['templates'], archive['template_depths'], strict=True)):
            if depth - len(prefix) != 5 or width not in by_width:
                continue
            if depth == 9:
                if ref not in records:
                    raise ValueError('A D(17) cut-five template has no archived refutation')
                prefix = checked_prefix(width, prefix)
            else:
                verify_cut_premise(width, prefix, depth)
            by_width[width][ref] = prefix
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
