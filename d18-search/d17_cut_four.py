"""Use checked D(17) eleven-wire exclusions with six layers left at cut four."""

from array import array
from collections import OrderedDict
import gzip
import json

from r0381_sparse_thirds import WIDTH, edges_in, fastcore
from d17_residual_replay import ARCHIVE, width11_references
from diamond_slice_discover import Library, compile_search, opened_search
from signed_fourth_cover import BITS, packed_signed_fibers


NARROW = 11
FULL_NARROW = (1 << NARROW) - 1
POSITIVE_REFERENCES = {106, 115}
WITNESS_CACHE_SIZE = 128


class D17CutBank:
    """The closed references in the original D(17) width-11 family."""

    def __init__(self, directory):
        with gzip.open(ARCHIVE, 'rt') as stream:
            refs = width11_references(json.load(stream)['width11']['refs'])
        if len(refs) != 50 or not POSITIVE_REFERENCES <= refs.keys():
            raise ValueError('The original D(17) width-11 reference family changed')
        # The D(17) residual replay excludes all remaining references in six layers.
        self.images = {ref: fastcore.outputs(NARROW, prefix) for ref, prefix in refs.items()
                       if ref not in POSITIVE_REFERENCES}
        self.unordered = {
            ref: set(fastcore.nonredundant(NARROW, image)) &
                 set(fastcore.nonredundant(NARROW, {word ^ FULL_NARROW for word in image}))
            for ref, image in self.images.items()
        }
        ordered = sorted(self.images.items(), key=lambda entry: len(entry[1]))
        entries = [(ref, dual, sorted(word ^ (FULL_NARROW if dual else 0) for word in image))
                   for ref, image in ordered for dual in (False, True)]
        self.library = Library(opened_search(compile_search(directory)), entries)
        if self.library.minimum != 288:
            raise ValueError('The cut-fiber scanner threshold changed')
        self.mapped_witnesses = OrderedDict()
        self.reused = 0

    def discover(self, counter, image):
        for real, fixed, fiber in packed_signed_fibers(counter, image, NARROW, '--d17-eleven-wire-bank'):
            words = array('H', edges_in(fiber))
            match = self.library.includes(words, budget=350, ambient=NARROW, allow_equal=True)
            if match is not None:
                ref, dual, permutation = match
                if tuple(sorted(permutation)) != tuple(range(NARROW)):
                    raise ValueError('A D(17) cut witness has an invalid permutation')
                wires = tuple(edges_in(real))
                order = tuple(wires[wire] for wire in permutation)
                flip = FULL_NARROW if dual else 0
                mapped = frozenset(fixed | sum(1 << order[wire] for wire in edges_in(word ^ flip))
                                   for word in self.images[ref])
                if not mapped <= image:
                    raise ValueError('A D(17) image fails its cut-four inclusion check')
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
