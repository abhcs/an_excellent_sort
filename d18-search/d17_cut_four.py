"""Use checked D(17) signed-image exclusions at cuts four and five."""

from array import array
from collections import Counter, OrderedDict, defaultdict, deque
from contextlib import closing
from functools import cached_property, lru_cache, partial
import gzip
from itertools import combinations, islice, product
import json
from operator import getitem

from r0381_obligation_cover import layers_key, map_image, third_image
from r0381_sparse_thirds import HAND, HERE, WIDTH, edges_in, fastcore
from d17_fifth_intersection import checked_prefix
from d17_residual_replay import (
    ALTERNATE_CUTS, ARCHIVE, CUTS, EXCEPTIONAL_COVER, EXTRA_CUTS, FOURTH_COMPATIBILITY,
    verify_cut_premise, width11_references,
)
from diamond_classes import mapped_image
from diamond_slice_discover import Library, compile_search, opened_search
from fifth_preimage_orientations import oriented_preimage_support
from signed_fourth_cover import BITS, INCIDENT, first_native_signed_fiber, load_fiber_visitor, packed_signed_fibers


NARROW = 11
FULL_NARROW = (1 << NARROW) - 1
POSITIVE_REFERENCES = {106, 115}
WITNESS_CACHE_SIZE = 128
FIBER_CACHE_SIZE = 16_384
FIVE_LAYER_MINIMA = {9: 84, 10: 110, 11: 120}
SUPPLEMENTAL_MINIMA = {**FIVE_LAYER_MINIMA, 10: 105}
FIFTH_SCOPE_MINIMUM = 1_024
FIFTH_SCOPE_WITNESSES = 256
FIFTH_PROJECTION_FIBERS = 16
FIFTH_PROJECTION_MINIMUM = 100
FIFTH_TEN_WIRE_FIBERS = 8
FIFTH_TEN_WIRE_MINIMUM = 150
PACKED_TRACK_MINIMUM = 128
EDGE_WIRES = {edge: (1 << edge[0]) | (1 << edge[1]) for edge in BITS}
FOURTH_FAMILY_PROOF = HERE / 'results' / 'r0381-d17-fourth-families.json'
FOURTH_PREIMAGE_PROOF = HERE / 'results' / 'r0381-d17-fourth-preimages.json'
DOUBLE_RELEASE_PROOF = HERE / 'results' / 'r0381-d17-double-release.json'


def archive_state(path):
    state = path.stat()
    return state.st_ino, state.st_size, state.st_mtime_ns, state.st_ctime_ns


def fourth_family_archive():
    return read_fourth_family_archive(FOURTH_FAMILY_PROOF, archive_state(FOURTH_FAMILY_PROOF))


@lru_cache(maxsize=2)
def read_fourth_family_archive(path, _file_state):
    families = {}
    for record in json.loads(path.read_text()):
        layers = layers_key(record['layers'])
        if len(layers) != 3 or layers in families:
            raise ValueError('Invalid three-layer start in the fourth family archive')
        families[layers] = record['rules'], record.get('widened_rules', ())
    return families


def archived_fourth_families():
    return {layers: direct for layers, (direct, _) in fourth_family_archive().items()}


def double_release_archive():
    return read_fourth_family_archive(DOUBLE_RELEASE_PROOF, archive_state(DOUBLE_RELEASE_PROOF))


def fourth_preimage_archive():
    return read_fourth_preimage_archive(FOURTH_PREIMAGE_PROOF, archive_state(FOURTH_PREIMAGE_PROOF))


@lru_cache(maxsize=1)
def read_fourth_preimage_archive(path, _file_state):
    archive = json.loads(path.read_text())
    proofs = [(int(packed, 16), tuple(map(tuple, matching)), (ref, dual, tuple(order)))
              for packed, matching, (ref, dual, order) in archive['proofs']]
    placements = {}
    used = set()
    for record in archive['starts']:
        layers = layers_key(record['layers'])
        if len(layers) != 3 or layers in placements:
            raise ValueError('Invalid three-layer start in the fourth preimage archive')
        rules = []
        for ref, fixed, dual, order in record['placements']:
            if type(ref) is not int or not 0 <= ref < len(proofs):
                raise ValueError('Invalid support reference in the fourth preimage archive')
            rules.append((proofs[ref], fixed, dual, tuple(order)))
            used.add(ref)
        placements[layers] = tuple(rules)
    if len(used) != len(proofs):
        raise ValueError('The fourth preimage archive has unused supports')
    return placements


@lru_cache(maxsize=3)
def packed_state_blocks(width):
    """Expand each byte of a packed fiber to sorted native unsigned shorts."""
    blocks = []
    for first in range(0, 1 << width, 8):
        block = [b'']
        for word in range(first, first + 8):
            state = array('H', [word]).tobytes()
            block.extend(prefix + state for prefix in tuple(block))
        blocks.append(tuple(block))
    return tuple(blocks)


class SignedImageBank:
    def __init__(self, search, images, width, option, minimum, *, budget=350):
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
        state_blocks = packed_state_blocks(width)

        @lru_cache(maxsize=FIBER_CACHE_SIZE)
        def match_fiber(fiber):
            packed = fiber.to_bytes((fiber.bit_length() + 7) // 8, 'little')
            if len(packed) > len(state_blocks):
                raise ValueError('A signed fiber contains states beyond its width')
            states = array('H')
            states.frombytes(b''.join(map(getitem, state_blocks, packed)))
            return library.includes(states, budget=budget, ambient=width, allow_equal=True)

        self.match_fiber = match_fiber
        self.mapped_witnesses = OrderedDict()
        self.reused = 0

    @cached_property
    def unordered(self):
        return {ref: unordered_pairs(self.width, image) for ref, image in self.images.items()}

    def mapped_scope(self, ref, order):
        return sum(BITS[tuple(sorted((order[a], order[b])))] for a, b in self.unordered[ref])

    def checked_map(self, match, wires, fixed, image):
        ref, dual, permutation = match
        if sorted(permutation) != list(range(self.width)):
            raise ValueError('A D(17) cut witness has an invalid permutation')
        order = tuple(wires[wire] for wire in permutation)
        mapped = frozenset(word | fixed for word in mapped_image(self.images[ref], order, dual))
        if not mapped <= image:
            raise ValueError('A D(17) image fails its signed inclusion check')
        return (ref, fixed, dual, order), mapped

    def match_signed_fiber(self, image, real, fixed, fiber):
        match = self.match_fiber(fiber)
        if match is None:
            return None
        return self.checked_map(match, tuple(edges_in(real)), fixed, image)

    def discover(self, counter, image, *, stream=False, include_fiber=False):
        with closing(packed_signed_fibers(counter, image, self.width, self.option, stream=stream)) as fibers:
            for real, fixed, fiber in fibers:
                match = self.match_signed_fiber(image, real, fixed, fiber)
                if match is not None:
                    if include_fiber:
                        yield *match, (fiber, tuple(edges_in(real)))
                    else:
                        yield match

    def excludes_image(self, image):
        if len(image) < self.library.minimum:
            return False
        match = self.match_fiber(sum(1 << word for word in image))
        if match is None:
            return False
        self.checked_map(match, range(self.width), 0, frozenset(image))
        return True

    def witness(self, counter, image, *, stream=False):
        for known, mapped in reversed(self.mapped_witnesses.items()):
            if mapped <= image:
                self.mapped_witnesses.move_to_end(known)
                self.reused += 1
                return known
        visitor = load_fiber_visitor(counter)
        if visitor is None:
            with closing(self.discover(counter, image, stream=stream)) as candidates:
                first = next(candidates, None)
        else:
            first = first_native_signed_fiber(visitor, image, self.width, self.library.minimum,
                                              partial(self.match_signed_fiber, image))
        if first is not None:
            known, mapped = first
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


@lru_cache(maxsize=2)
def archived_five_layer_templates(*, supplemental=False):
    """Load D(17) prefixes whose archived exclusions leave five layers."""
    minima = SUPPLEMENTAL_MINIMA if supplemental else FIVE_LAYER_MINIMA
    paths = (EXTRA_CUTS, ALTERNATE_CUTS, FOURTH_COMPATIBILITY, EXCEPTIONAL_COVER) if supplemental else (CUTS,)
    by_width = {width: {} for width in minima}
    for path in paths:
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
            key = (source, ref) if supplemental else ref
            by_width[width][key] = prefix
    return by_width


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
        self.search_source = HAND / 'diamond_slice_search.c' if search_binary is None else search_binary
        self.search = opened_search(compile_search(directory) if search_binary is None else search_binary)
        super().__init__(self.search, images, NARROW, '--d17-eleven-wire-bank', 288)
        self.five_layer_banks = {}
        self.supplemental_banks = {}
        self.last_hard_slices = None
        self.last_fourth_families = None
        self.replayed_preimages = {}
        self.recent_fifth_supports = deque(maxlen=WITNESS_CACHE_SIZE)

    @property
    def five_layer_templates(self):
        return archived_five_layer_templates()

    @property
    def supplemental_templates(self):
        return archived_five_layer_templates(supplemental=True)

    def five_layer_bank(self, width):
        if width not in self.five_layer_banks:
            images = {ref: fastcore.outputs(width, prefix)
                      for ref, prefix in self.five_layer_templates[width].items()}
            self.five_layer_banks[width] = SignedImageBank(
                self.search, images, width, f'--d17-cut5-{width}', FIVE_LAYER_MINIMA[width],
            )
        return self.five_layer_banks[width]

    def fifth_witness(self, counter, image, *, widths=tuple(FIVE_LAYER_MINIMA)):
        for width in widths:
            if (witness := self.five_layer_bank(width).witness(counter, image, stream=width == 9)) is not None:
                return witness
        return None

    def screen_fifths(self, counter, image, fifths):
        """Use checked D(17) exclusions before replaying individual fifths."""
        if len(fifths) < FIFTH_SCOPE_MINIMUM:
            return fifths
        bank = self.five_layer_bank(9)
        masks = [sum(BITS[edge] for edge in fifth) for fifth in fifths]
        live = list(zip(fifths, masks, strict=True))
        active = 0
        for mask in masks:
            active |= mask
        checked = set()
        fibers = {}
        with closing(bank.discover(counter, image, stream=True, include_fiber=True)) as witnesses:
            for (ref, fixed, _, order), _, (packed, wires) in islice(witnesses, FIFTH_SCOPE_WITNESSES):
                if packed.bit_count() >= FIFTH_PROJECTION_MINIMUM:
                    fibers[packed, wires] = fixed
                scope = bank.mapped_scope(ref, order) & active
                if scope in checked:
                    continue
                checked.add(scope)
                live = [(fifth, mask) for fifth, mask in live if mask & scope]
                if not live:
                    return []
        largest = sorted(fibers, key=lambda row: (-row[0].bit_count(), row))[:FIFTH_PROJECTION_FIBERS]
        for packed, wires in largest:
            live = screen_projected_fifths(live, tuple(edges_in(packed)), wires, bank)
            if not live:
                return []
        seeds = [(wires, fibers[packed, wires]) for packed, wires in largest[:FIFTH_TEN_WIRE_FIBERS]]
        for source, wires in ten_wire_fibers(image, seeds):
            live = screen_projected_fifths(live, source, wires, bank)
            if not live:
                break
        return [fifth for fifth, _ in live]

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

    def hard_slices(self, counter, image):
        """Retain the checked cut-three witnesses for the fifth-layer replay."""
        key = counter, image
        if self.last_hard_slices is not None and self.last_hard_slices[0] == key:
            return self.last_hard_slices[1]
        slices = set()
        for (ref, high, _, order), _ in self.discover(counter, image):
            real = sum(1 << v for v in order)
            unordered = self.mapped_scope(ref, order)
            slices.add((real, high, unordered))
        ordered = tuple(sorted(slices, key=lambda row: (row[2].bit_count(), row)))
        self.last_hard_slices = key, ordered
        return ordered

    def fourth_scopes(self, counter, image, legal):
        """Each hard slice needs at least one comparison between unordered real wires."""
        legal_mask = sum(BITS[edge] for edge in legal)
        scopes = {unordered & legal_mask for _, _, unordered in self.hard_slices(counter, image)}
        return sorted(scopes, key=lambda scope: (scope.bit_count(), scope))

    def screen(self, counter, image, fourths):
        remaining = []
        for fourth in fourths:
            child = fastcore.apply_layer(WIDTH, image, fourth)
            if self.witness(counter, child) is None:
                remaining.append(fourth)
        return remaining

    def checked_fourth_families(self, image, layers):
        key = layers_key(layers), image
        direct_archive = fourth_family_archive()
        preimage_archive = fourth_preimage_archive()
        double_archive = double_release_archive()
        starts = direct_archive.keys() | preimage_archive.keys() | double_archive.keys()
        source = key[0]
        if source not in starts:
            # Different three-layer realizations can produce the same physical image.
            source = next((archived for archived in sorted(starts)
                           if third_image(archived) == image), source)
        records = (direct_archive.get(source, ((), ())), preimage_archive.get(source, ()),
                   double_archive.get(source, ((), ()))[0])
        verified = set()
        if self.last_fourth_families is not None:
            old_records, old_key, old_result, old_verified = self.last_fourth_families
            if old_key == key:
                if old_records == records:
                    return old_result
                verified = old_verified.copy()
        (direct, widened), preimages, double = records
        result = []
        for width, groups in ((self.width, direct), (self.width + 1, widened), (self.width + 2, double)):
            for real, fixed, scope, forbidden in groups:
                if width == self.width:
                    cuts = [(pattern, ()) for pattern in forbidden]
                else:
                    cuts = [(row[0], tuple(zip(row[1::2], row[2::2], strict=True))) for row in forbidden]
                result.append(self.check_fourth_family(image, width, real, fixed, scope, cuts, verified))
        placed = defaultdict(set)
        for support, fixed, dual, order in preimages:
            scope, pattern = self.check_fourth_preimage(image, support, fixed, dual, order)
            placed[scope].add(pattern)
        result.extend((scope, frozenset(patterns)) for scope, patterns in placed.items())
        result = tuple(result)
        self.last_fourth_families = records, key, result, verified
        return result

    def check_fourth_preimage(self, image, support, fixed, dual, order):
        """Replay the narrow exclusion and lift its effective comparisons to a checked cut-three slice."""
        if support not in self.replayed_preimages:
            packed, matching, witness = support
            ref, complementary, _ = witness
            if (not 0 < packed.bit_length() <= 1 << self.width or packed < 0
                    or type(ref) is not int or ref not in self.images or type(complementary) is not bool):
                raise ValueError('Invalid D(17) refutation in a fourth preimage support')
            words = frozenset(edges_in(packed))
            unordered = unordered_pairs(self.width, words)
            if (len({wire for edge in matching for wire in edge}) != 2 * len(matching)
                    or not set(matching) <= unordered):
                raise ValueError('Invalid effective matching on a fourth preimage support')
            child = fastcore.apply_layer(self.width, words, matching)
            self.checked_map(witness, range(self.width), 0, child)
            self.replayed_preimages[support] = words, unordered, matching
        words, unordered, matching = self.replayed_preimages[support]
        if (type(dual) is not bool or not 0 <= fixed < 1 << WIDTH or len(order) != self.width
                or len(set(order)) != self.width or any(not 0 <= v < WIDTH or fixed >> v & 1 for v in order)):
            raise ValueError('Invalid signed placement of a fourth preimage support')
        flip = self.full if dual else 0
        mapped = map_image((word ^ flip for word in words), order, False)
        if any((fixed | word) not in image for word in mapped):
            raise ValueError('A fourth preimage support is absent from the target signed image')
        translated = {(a, b): BITS[tuple(sorted((order[a], order[b])))] for a, b in unordered}
        return sum(translated.values()), sum(translated[edge] for edge in matching)

    def check_fourth_family(self, image, width, real, fixed, scope, cuts, verified):
        if (not 0 <= real < 1 << WIDTH or real.bit_count() != width
                or not 0 <= fixed < 1 << WIDTH or real & fixed or not cuts):
            raise ValueError('Invalid signed source for a fourth projection family')
        wires = tuple(edges_in(real))
        source = tuple(sum(1 << i for i, wire in enumerate(wires) if word >> wire & 1)
                       for word in fibers(image, real).get(fixed, ()))
        if not source:
            raise ValueError('The archived fourth family has no signed source in this image')
        edges = [(BITS[wires[a], wires[b]], (a, b)) for a, b in sorted(unordered_pairs(width, source))]
        if scope != sum(bit for bit, _ in edges):
            raise ValueError('The fourth projection scope differs from the verified signed fiber')
        for pattern, fixed_outputs in cuts:
            proof = real, fixed, pattern, fixed_outputs
            if proof in verified:
                continue
            comparators = tuple(edge for bit, edge in edges if pattern & bit)
            endpoints = {wire for edge in comparators for wire in edge}
            if pattern < 0 or pattern & ~scope or len(endpoints) != 2 * len(comparators):
                raise ValueError('Invalid archived fourth projection')
            positions = [output for output, _ in fixed_outputs]
            if (len(positions) != width - self.width or positions != sorted(set(positions))
                    or any(not 0 <= output < width or sign not in (0, 1) for output, sign in fixed_outputs)):
                raise ValueError('Invalid fixed outputs on an archived fourth projection')
            child = fastcore.apply_layer(width, source, comparators)
            # Removing a higher output leaves the indices of the lower outputs intact.
            for output, sign in reversed(fixed_outputs):
                child = fix_projected_wire(child, output, sign)
            if not self.excludes_image(child):
                raise ValueError('The archived fourth projection lacks a checked D(17) exclusion')
            verified.add(proof)
        return scope, frozenset(pattern for pattern, _ in cuts)


def fix_projected_wire(image, wire, sign):
    low = (1 << wire) - 1
    return frozenset((word & low) | ((word >> 1) & ~low) for word in image if (word >> wire & 1) == sign)


def fourth_family_excludes(fourth, families):
    mask = sum(BITS[edge] for edge in fourth)
    return any((mask & scope) in forbidden for scope, forbidden in families)


def fourth_family_screen(families):
    """Index forbidden projections by a comparison that must occur in the fourth."""
    frequency = Counter(bit for _, patterns in families for pattern in patterns for bit in edges_in(pattern))
    by_edge = defaultdict(lambda: defaultdict(set))
    empty_scopes = set()
    for scope, patterns in families:
        for pattern in patterns:
            if not pattern:
                empty_scopes.add(scope)
                continue
            anchor = min(edges_in(pattern), key=frequency.__getitem__)
            by_edge[1 << anchor][scope].add(pattern)
    index = {edge: tuple(groups.items()) for edge, groups in by_edge.items()}

    def excludes(fourth):
        edges = tuple(BITS[edge] for edge in fourth)
        mask = sum(edges)
        return (any(not mask & scope for scope in empty_scopes)
                or any(mask & scope in patterns for edge in edges for scope, patterns in index.get(edge, ())))

    return excludes


def screen_fourth_families(fourths, families):
    excludes = fourth_family_screen(families)
    return [fourth for fourth in fourths if not excludes(fourth)]


def shared_track_positions(fourth, hard_slices):
    fourth_edges = [(1 << a, 1 << b, BITS[a, b]) for a, b in fourth]
    checked = set()
    for real, high, unordered in hard_slices:
        routed = real
        used = 0
        for lo, hi, edge in fourth_edges:
            if unordered & edge:
                used |= lo | hi
            # A real value crosses a zero to its right or a one to its left.
            if (real & lo and not ((real | high) & hi)) or (real & hi and high & lo):
                routed ^= lo | hi
        placement = routed, used
        if placement in checked:
            continue
        checked.add(placement)
        yield placement


@lru_cache(maxsize=4_096)
def edges_within(wires):
    return sum(BITS[edge] for edge in combinations(edges_in(wires), 2))


@lru_cache(maxsize=4_096)
def edges_incident_to(wires):
    mask = 0
    for wire in edges_in(wires):
        mask |= INCIDENT[wire]
    return mask


def packed_track_fifths(fifths, active, positions):
    """Check all required track scopes by a union indexed by fifth edges."""
    scopes = {edges_within(real) & edges_incident_to(used) & active for real, used in positions}
    if 0 in scopes:
        return []
    if not scopes:
        return fifths
    hits_by_edge = [0] * len(BITS)
    for i, scope in enumerate(scopes):
        bit = 1 << i
        for edge in edges_in(scope):
            hits_by_edge[edge] |= bit
    required = (1 << len(scopes)) - 1
    survivors = []
    for fifth in fifths:
        hits = 0
        for edge in fifth:
            hits |= hits_by_edge[BITS[edge].bit_length() - 1]
            if hits == required:
                survivors.append(fifth)
                break
    return survivors


def shared_track_fifths(fourth, fifths, hard_slices):
    """A six-layer exclusion needs interacting projections of layers four and five."""
    if not fifths or not hard_slices:
        return fifths
    fifth_edges = {edge for fifth in fifths for edge in fifth}
    positions = shared_track_positions(fourth, hard_slices)
    if len(fifths) >= PACKED_TRACK_MINIMUM:
        return packed_track_fifths(fifths, sum(BITS[edge] for edge in fifth_edges), positions)
    active = [(BITS[edge], EDGE_WIRES[edge]) for edge in fifth_edges]
    live = [(fifth, sum(BITS[edge] for edge in fifth)) for fifth in fifths]
    for routed, used in positions:
        scope = sum(bit for bit, wires in active if routed & wires == wires and used & wires)
        live = [(fifth, mask) for fifth, mask in live if mask & scope]
        if not live:
            break
    return [fifth for fifth, _ in live]


def unordered_pairs(width, image):
    full = (1 << width) - 1
    return (set(fastcore.nonredundant(width, image))
            & set(fastcore.nonredundant(width, {word ^ full for word in image})))


def screen_projected_fifths(live, image, wires, bank):
    width = len(wires)
    unordered = unordered_pairs(width, image)
    edges = [(BITS[wires[a], wires[b]], (a, b)) for a, b in sorted(unordered)]
    scope = sum(bit for bit, _ in edges)
    # Deterministic swaps and comparisons with sentinels only move real tracks.
    rejected = set()
    for pattern in {mask & scope for _, mask in live}:
        projected = tuple(edge for bit, edge in edges if bit & pattern)
        child = fastcore.apply_layer(width, image, projected)
        if width == bank.width:
            excluded = bank.excludes_image(child)
        else:
            excluded = has_nine_wire_refutation(bank, child, projected)
        if excluded:
            rejected.add(pattern)
    if not rejected:
        return live
    return [(fifth, mask) for fifth, mask in live if (mask & scope) not in rejected]


def enlarged_fibre_placements(image, seeds, added, minimum, limit):
    placements = set()
    for wires, fixed in seeds:
        real = sum(1 << wire for wire in wires)
        spare = (wire for wire in range(WIDTH) if not real >> wire & 1)
        for extra in combinations(spare, added):
            free = real | sum(1 << wire for wire in extra)
            placements.add((free, fixed & ~free))
    fibers = []
    for real, fixed in placements:
        source = [word for word in image if word & ~real == fixed]
        if len(source) >= minimum:
            fibers.append((len(source), tuple(edges_in(real)), fixed, source))
    for _, wires, fixed, source in sorted(fibers, reverse=True)[:limit]:
        narrow = tuple(sum(1 << index for index, wire in enumerate(wires) if word >> wire & 1)
                       for word in source)
        yield narrow, wires, fixed


def ten_wire_fibers(image, seeds):
    for narrow, wires, _ in enlarged_fibre_placements(
            image, seeds, 1, FIFTH_TEN_WIRE_MINIMUM, FIFTH_TEN_WIRE_FIBERS):
        yield narrow, wires


def has_smaller_signed_refutation(bank, image, order, remove):
    """Check each choice of output wires to fix once, in the given order."""
    for index, wire in enumerate(order[:len(order) - remove + 1]):
        bit = 1 << wire
        low = bit - 1
        groups = [], []
        for word in image:
            groups[bool(word & bit)].append((word & low) | ((word >> 1) & ~low))
        if remove == 1:
            if any(map(bank.excludes_image, groups)):
                return True
        else:
            remaining = tuple(other - (other > wire) for other in order[index + 1:])
            for group in sorted(groups, key=len, reverse=True):
                if (len(group) >= bank.library.minimum
                        and has_smaller_signed_refutation(bank, group, remaining, remove - 1)):
                    return True
    return False


def has_nine_wire_refutation(bank, image, projected, *, width=10):
    endpoints = tuple(dict.fromkeys(wire for edge in projected for wire in edge))
    order = (*endpoints, *(i for i in range(width) if i not in endpoints))
    return has_smaller_signed_refutation(bank, image, order, width - 9)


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
    unordered = unordered_pairs(WIDTH, source)
    return (sum(BITS[edge] for edge in unordered),
            sum(BITS[edge] for edge in fifth if edge in unordered))


def checked_oriented_support(bank, image, matching, witness, free, reverse):
    """Verify an oriented preimage against a checked hard output image."""
    ref, fixed, dual, order = witness
    if (len(order) != bank.width or len(set(order)) != len(order)
            or any(type(wire) is not int or not 0 <= wire < WIDTH for wire in order)
            or type(fixed) is not int or not 0 <= fixed < 1 << WIDTH
            or any(fixed >> wire & 1 for wire in order) or type(dual) is not bool):
        raise ValueError('Invalid signed hard output placement')
    if type(ref) is not int or ref not in bank.images:
        raise ValueError('Unknown hard output reference')
    target = frozenset(fixed | word for word in mapped_image(bank.images[ref], order, dual))
    source = oriented_preimage_support(image, matching, target, free, reverse)
    cut = checked_fifth_pattern(source, matching, target)
    if cut is None or cut[1] != sum(BITS[matching[i]] for i in edges_in(free)):
        raise ValueError('The recorded orientations do not yield their forbidden projection')
    return source, cut


class FifthCutFamilies:
    """Reuse a checked support wherever it lies inside the cut-four image."""

    def __init__(self, image, earlier):
        self.image = image
        self.earlier = earlier
        self.patterns = {pattern for source, pattern in earlier if source <= image}

    def covers(self, fifth):
        if not self.patterns:
            return False
        matching = sum(BITS[edge] for edge in fifth)
        return any(matching & scope == pattern for scope, pattern in self.patterns)

    def learn(self, fifth, witness, bank):
        _, _, _, order = witness
        mapped = bank.five_layer_banks[len(order)].mapped_witnesses[witness]
        gates = [((1 << a) | (1 << b), 1 << b) for a, b in fifth]
        source = []
        for output in mapped:
            if output in self.image:
                source.append(output)
                continue
            # Only an output pair 01 can have come from a swapped input.
            switchable = [wires for wires, high in gates if output & wires == high]
            candidates = (output ^ sum(swaps)
                          for count in range(1, len(switchable) + 1)
                          for swaps in combinations(switchable, count))
            word = next((word for word in candidates if word in self.image), None)
            if word is None:
                raise ValueError('No input word produces a checked D(17) witness word')
            source.append(word)
        source = frozenset(source)
        pattern = checked_fifth_pattern(source, fifth, mapped)
        if pattern is None:
            raise ValueError('The selected support failed its D(17) fifth projection check')
        self.patterns.add(pattern)
        self.earlier.append((source, pattern))
