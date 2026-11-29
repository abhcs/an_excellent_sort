"""Use checked D(17) eleven-wire exclusions with six layers left at cut four."""

from array import array
import gzip
import json

from r0381_sparse_thirds import WIDTH, edges_in, fastcore
from d17_residual_replay import ARCHIVE, width11_references
from diamond_slice_discover import Library, compile_search, opened_search
from signed_fourth_cover import packed_signed_fibers


NARROW = 11
FULL_NARROW = (1 << NARROW) - 1
POSITIVE_REFERENCES = {106, 115}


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
        ordered = sorted(self.images.items(), key=lambda entry: len(entry[1]))
        entries = [(ref, dual, sorted(word ^ (FULL_NARROW if dual else 0) for word in image))
                   for ref, image in ordered for dual in (False, True)]
        self.library = Library(opened_search(compile_search(directory)), entries)
        if self.library.minimum != 288:
            raise ValueError('The cut-fiber scanner threshold changed')

    def witness(self, counter, image):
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
                mapped = {fixed | sum(1 << order[wire] for wire in edges_in(word ^ flip))
                          for word in self.images[ref]}
                if not mapped <= image:
                    raise ValueError('A D(17) image fails its cut-four inclusion check')
                return ref, fixed, dual, order
        return None

    def screen(self, counter, image, fourths):
        remaining = []
        for fourth in fourths:
            child = fastcore.apply_layer(WIDTH, image, fourth)
            if self.witness(counter, child) is None:
                remaining.append(fourth)
        return remaining
