"""Lift verified nine-wire matching catalogues through signed image inclusions."""

from contextlib import closing
from hashlib import sha256
from pathlib import Path

from d17_cut_four import SignedImageBank, unordered_pairs
from r0381_sparse_thirds import edge_bits, fastcore
from signed_fourth_cover import first_native_signed_fiber, load_fiber_visitor


NARROW = 9
MIN_IMAGE_SIZE = 150
MAX_CATALOGUE_ROWS = 1_000
MAX_ADDITIONAL_VIEWS = 12


class NineWireCatalogueInclusions:
    def __init__(self, search, counter, templates, atlas):
        images = {}
        bits = edge_bits(NARROW)
        for ref, (prefix, (scope, rows)) in enumerate(zip(templates, atlas, strict=True)):
            if len(rows) > MAX_CATALOGUE_ROWS:
                continue
            image = fastcore.outputs(NARROW, prefix)
            if len(image) < MIN_IMAGE_SIZE:
                continue
            if scope != sum(bits[edge] for edge in unordered_pairs(NARROW, image)):
                raise ValueError('A transported nine-wire catalogue must project onto unordered pairs')
            images[ref] = image
        self.counter = counter
        self.visitor = load_fiber_visitor(counter)
        self.bank = SignedImageBank(
            search, images, NARROW, '--d17-cut5-9', min(map(len, images.values())),
        ) if images else None

    def views(self, image, known):
        """Return signed placements whose checked catalogue is absent from the existing views."""
        if self.bank is None:
            return ()
        views = set()

        def add(witness):
            (ref, _, _, order), _ = witness
            view = ref, order
            if view not in known:
                views.add(view)

        if self.visitor is None:
            with closing(self.bank.discover(self.counter, image, stream=True)) as witnesses:
                for witness in witnesses:
                    add(witness)
                    if len(views) == MAX_ADDITIONAL_VIEWS:
                        break
        else:
            def visit(real, fixed, packed):
                witness = self.bank.match_signed_fiber(image, real, fixed, packed)
                if witness is not None:
                    add(witness)
                if len(views) == MAX_ADDITIONAL_VIEWS:
                    return True
                return None

            first_native_signed_fiber(self.visitor, image, NARROW, self.bank.library.minimum, visit)
        return sorted(views)


def nine_wire_inclusion_tail_context(prior):
    context = prior.copy()
    context.update(b'd18-nine-wire-catalogue-inclusions-v1')
    context.update(sha256(Path(__file__).read_bytes()).digest())
    return context
