"""Assemble cut-two D(17) witnesses from reusable component images."""

from argparse import ArgumentParser
from collections import defaultdict
from functools import cache, lru_cache
from itertools import combinations, product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple

from augmentation_cover import third_symmetries
from block_merger_transfer import components
from cut_three_sparse_images import compile_visitor, sparse_first, sparse_two_layer_images
from d17_cut_four import SignedImageBank, unordered_pairs
from diamond_classes import mapped_image
from diamond_slice_discover import compile_search, opened_search
from r0381_obligation_cover import COVER, WIDTH, fastcore, layers_key, prefix_image
from r0381_sparse_thirds import generators
from signed_fourth_cover import BITS, edges_in
from sparse_merger_scopes import D17_CAPS
from sparse_third_projections import (checked_families, find_projections, projection_lookup, route_placement,
                                     slot_profile, write_records)


MAX_LOCAL_WIDTH = 8


class Factor(NamedTuple):
    wires: tuple
    fixed: int
    first: tuple
    second: tuple


def oriented(layer, order, complement=False):
    return tuple((order[b], order[a]) if complement else (order[a], order[b]) for a, b in layer)


def placed_word(word, order):
    return sum(1 << order[i] for i in edges_in(word))


@cache
def local_templates(width, first_count, cap):
    """Group local two-layer images by the size of their second matching."""
    first = sparse_first(first_count)
    profiles = defaultdict(dict)
    for second, image in sparse_two_layer_images(width, first_count, second_cap=cap).items():
        profiles[len(second)][first, second] = image
    return tuple(profiles.values())


def local_fibers(width, image):
    """Yield one fixed assignment for each distinct fiber containing both extremes."""
    for mask in range(1 << width):
        wires = tuple(edges_in(mask))
        local = {wire: 1 << i for i, wire in enumerate(wires)}
        groups = defaultdict(int)
        for word in image:
            packed = sum(local[wire] for wire in edges_in(word & mask))
            groups[word & ~mask] |= 1 << packed
        full = (1 << len(wires)) - 1
        distinct = {}
        for fixed, fiber in groups.items():
            if fiber & 1 and fiber >> full & 1:
                distinct.setdefault(fiber, fixed)
        for fiber, fixed in distinct.items():
            yield wires, fixed, fiber


class ComponentWitnesses:
    """Share the fiber proofs of each checked component image."""

    def __init__(self, search, cap):
        self.search = search
        self.cap = cap
        self.images = defaultdict(list)

    @cache
    def banks(self, width):
        return tuple(SignedImageBank(self.search, images, width, None,
                                     min(map(len, images.values())), budget=-1)
                     for size in range(min(self.cap, width // 2) + 1)
                     for images in local_templates(width, size, self.cap))

    @cache
    def preparations(self, width, fiber):
        if width < 2:
            return (((), ()),)
        options = []
        for bank in self.banks(width):
            match = bank.match_fiber(fiber)
            if match is not None:
                ref, dual, order = match
                bank.checked_map(match, range(width), 0, frozenset(edges_in(fiber)))
                options.append(tuple(oriented(layer, order, dual) for layer in ref))
        return tuple(options)

    @cache
    def fibers(self, width, image):
        return tuple(Factor(wires, fixed, oriented(first, wires), oriented(second, wires))
                     for wires, fixed, fiber in local_fibers(width, image)
                     for first, second in self.preparations(len(wires), fiber))

    @cache
    def representative(self, width, image):
        _, _, _, signature = fastcore.child_keys(width, image, ((),))[0]
        matches = self.images[width, signature]
        for source in matches:
            witness = fastcore.equivalent(source, image, width, budget=60_000)
            if witness is None:
                continue
            if mapped_image(source, *witness) != image:
                raise ValueError('A local component equivalence failed direct replay')
            return source, witness
        matches.append(image)
        return image, (tuple(range(width)), False)

    def placed(self, block, prefix, condition=(), *, tail=()):
        position = {wire: i for i, wire in enumerate(block)}
        layers = tuple(tuple((position[a], position[b]) for a, b in layer if a in position)
                       for layer in prefix)
        width = len(block)
        image = fastcore.outputs(width, layers)
        if condition:
            mask = sum(1 << position[wire] for wire, _ in condition)
            fixed = sum(1 << position[wire] for wire, value in condition if value)
            image = frozenset(word for word in image if word & mask == fixed)
            if not image:
                return {}
        if tail:
            tail = tuple((position[a], position[b]) for a, b in tail if a in position)
            if tail:
                image = fastcore.apply_layer(width, image, tail)
        return self.placed_image(block, image)

    @lru_cache(maxsize=4096)
    def placed_image(self, block, image):
        width = len(block)
        representative, (order, dual) = self.representative(width, image)
        destination = tuple(block[i] for i in order)
        options = defaultdict(list)
        for factor in self.fibers(width, representative):
            fixed = factor.fixed
            if dual:
                fixed ^= ((1 << width) - 1) ^ sum(1 << wire for wire in factor.wires)
            options[len(factor.wires), len(factor.first), len(factor.second)].append(Factor(
                tuple(destination[i] for i in factor.wires), placed_word(fixed, destination),
                oriented(factor.first, destination, dual), oriented(factor.second, destination, dual),
            ))
        return options


def fitting_products(parts, width, cap):
    """Join witnesses using only their real widths and two preparation budgets."""

    @cache
    def feasible(i, remaining, first, second):
        if i == len(parts):
            return remaining == 0
        return any(w <= remaining and a <= first and b <= second
                   and feasible(i + 1, remaining - w, first - a, second - b)
                   for w, a, b in parts[i])

    def assemble(i, remaining, first, second):
        if i == len(parts):
            yield ()
            return
        for (w, a, b), choices in parts[i].items():
            if w <= remaining and a <= first and b <= second and feasible(i + 1, remaining - w, first - a, second - b):
                for rest in assemble(i + 1, remaining - w, first - a, second - b):
                    for factor in choices:
                        yield factor, *rest

    if feasible(0, width, cap, cap):
        yield from assemble(0, width, cap, cap)


@cache
def reference_scope(width, second):
    image = fastcore.outputs(width, (sparse_first(D17_CAPS[width]), second))
    return tuple(unordered_pairs(width, image))


def packed_witness(width, factors):
    """Pad the first layer and untangle the second within the signed placement."""
    real = tuple(wire for factor in factors for wire in factor.wires)
    fixed = sum(factor.fixed for factor in factors)
    first = tuple(edge for factor in factors for edge in factor.first)
    second = tuple(edge for factor in factors for edge in factor.second)
    occupied = {v for edge in first for v in edge}
    idle = tuple(v for v in real if v not in occupied)
    # The leading idle wires in this order fill any unused first-layer slots.
    order = [wire for edge in first for wire in edge] + list(idle)
    position = {wire: i for i, wire in enumerate(order)}
    standard = []
    for a, b in second:
        i, j = position[a], position[b]
        if i > j:
            i, j = j, i
            order[i], order[j] = order[j], order[i]
        standard.append((i, j))
    standard = tuple(sorted(standard))
    scope = sum(BITS[tuple(sorted((order[a], order[b])))] for a, b in reference_scope(width, standard))
    return dict(scope=scope, required=(), second=standard, fixed=fixed, order=tuple(order), complement=False)


def remember_witness(records, witness, retain_slots):
    chargeable = capacity = 0
    if retain_slots:
        required = sum(BITS[edge] for edge in witness['required'])
        pattern = slot_profile(witness['scope'], required, witness['order'], witness['second'])
        chargeable, capacity = pattern.chargeable, pattern.capacity
    records.setdefault((witness['scope'], chargeable, capacity), witness)


def undominated_slots(records):
    """Within a common scope, more chargeable edges and slots cover more thirds."""
    groups = defaultdict(list)
    for scope, chargeable, capacity in records:
        groups[scope].append((chargeable, capacity))
    for scope, choices in groups.items():
        frontier = []
        for chargeable, capacity in sorted(choices, key=lambda item: (-item[1], -item[0].bit_count(), item[0])):
            if any(chargeable & ~other == 0 for other in frontier):
                continue
            frontier.append(chargeable)
            yield (scope, chargeable, capacity)


def compact_families(records, group):
    """Keep one checked candidate per orbit of a scope and its spare-slot profile."""
    edges = tuple(BITS)
    maps = [tuple(BITS[tuple(sorted((order[a], order[b])))] for a, b in edges)
            for order, _ in generators(group)]
    remaining = set(records)
    for profile in sorted(records):
        if profile not in remaining:
            continue
        yield records[profile]
        visited = {profile}
        pending = [profile]
        for current, chargeable, capacity in pending:
            positions = tuple(edges_in(current))
            charged = tuple(edges_in(chargeable))
            for mapping in maps:
                moved = (sum(mapping[i] for i in positions), sum(mapping[i] for i in charged), capacity)
                if moved not in visited:
                    visited.add(moved)
                    pending.append(moved)
        remaining.difference_update(visited)


def packed_products(parts, widths, *, swaps=0, required=()):
    used = {wire for edge in required for wire in edge}
    allowed = sum(bit for edge, bit in BITS.items() if used.isdisjoint(edge))
    anchor = sum(BITS[edge] for edge in required)
    transport = edge_transport(swaps)
    for width in widths:
        for selected in fitting_products(parts, width, D17_CAPS[width]):
            witness = packed_witness(width, selected)
            if swaps:
                witness['fixed'], witness['order'] = route_placement(witness['fixed'], witness['order'], swaps)
                witness['scope'] = sum(transport[i] for i in edges_in(witness['scope']))
            witness['scope'] = (witness['scope'] & allowed) | anchor
            witness['required'] = required
            yield witness


def assemble_families(prefix, blocks, witness_bank, widths, *, retain_slots=False, required=()):
    if required:
        prefix = (*prefix, required)
    parts = tuple(witness_bank.placed(block, prefix) for block in blocks)
    records = {}
    products = 0
    for witness in packed_products(parts, widths, required=required):
        remember_witness(records, witness, retain_slots)
        products += 1
    return records, products


def retain_families(records, group, *, retain_slots, all_scopes):
    if retain_slots:
        records = {key: records[key] for key in undominated_slots(records)}
    kept = list(records.values() if all_scopes else compact_families(records, group))
    return kept, len(records)


def image_of_edge(edge, permutation):
    a, b = edge
    return tuple(sorted((permutation[a], permutation[b])))


def component_anchor_families(prefix, blocks, bank, widths, image, *, crossing, max_cutsets,
                              retain_slots, all_scopes):
    """Require one third comparison and reuse the local component images."""
    active = set(fastcore.nonredundant(WIDTH, image))
    internal = {edge for block in blocks for edge in combinations(block, 2)}
    available = active - internal if crossing else active & internal
    group = third_symmetries(image)
    families = []
    anchors = products = profiles = 0
    while available:
        edge = min(available)
        anchors += 1
        available.remove(edge)
        if not all_scopes:
            available.difference_update(image_of_edge(edge, order) for order, _ in group)
        if crossing:
            records, count = crossing_anchor_records(prefix, bank, widths, (edge,), max_cutsets=max_cutsets,
                                                      retain_slots=retain_slots)
        else:
            records, count = assemble_families(prefix, blocks, bank, widths, retain_slots=retain_slots,
                                               required=(edge,))
        stabilizer = {(order, dual) for order, dual in group if image_of_edge(edge, order) == edge}
        kept, profile_count = retain_families(records, stabilizer, retain_slots=retain_slots,
                                              all_scopes=all_scopes)
        families.extend(kept)
        products += count
        profiles += profile_count
    return families, products, profiles, anchors


def minimum_separations(prefix, maximum):
    """Enumerate the smallest sets of second-layer gates that split long components."""
    first, second = prefix
    for size in range(1, maximum + 1):
        choices = []
        for cut in combinations(second, size):
            reduced = first, tuple(edge for edge in second if edge not in cut)
            blocks = components(reduced)
            if max(map(len, blocks)) <= MAX_LOCAL_WIDTH:
                choices.append((cut, reduced, blocks))
        if choices:
            yield from sorted(choices, key=lambda row: sum(len(block) ** 2 for block in row[2]))
            return


@cache
def edge_transport(swaps):
    _, permutation = route_placement(0, range(WIDTH), swaps)
    return tuple(BITS[tuple(sorted((permutation[a], permutation[b])))] for a, b in BITS)


def minimum_anchor_separations(prefix, required, maximum):
    """Choose minimum separators after pulling required gates back through their routing."""
    first, second = prefix
    for size in range(maximum + 1):
        choices = []
        for cut in combinations(second, size):
            reduced = first, tuple(edge for edge in second if edge not in cut)
            routes = []
            for swapped in product((0, 1), repeat=size):
                swaps = sum(BITS[edge] for edge, swap in zip(cut, swapped, strict=True) if swap)
                _, permutation = route_placement(0, range(WIDTH), swaps)
                pulled = oriented(required, permutation)
                blocks = components((*reduced, pulled))
                if max(map(len, blocks)) <= MAX_LOCAL_WIDTH:
                    routes.append((swapped, swaps, pulled, blocks))
            if routes:
                choices.append((cut, reduced, routes))
        if choices:
            yield from sorted(choices, key=lambda row: (
                min(sum(len(block) ** 2 for block in blocks) for _, _, _, blocks in row[2]), -len(row[2])))
            return


def crossing_anchor_records(prefix, bank, widths, required, *, max_cutsets, retain_slots):
    records = {}
    products = 0
    choices = minimum_anchor_separations(prefix, required, WIDTH - min(widths))
    for cutsets, (cut, reduced, routes) in enumerate(choices):
        if cutsets == max_cutsets:
            break
        for swapped, swaps, pulled, blocks in routes:
            for sides in product((0, 1), repeat=len(cut)):
                fixed = {edge[side]: side ^ swap for edge, side, swap in zip(cut, sides, swapped, strict=True)}
                parts = tuple(bank.placed(block, reduced, tuple((v, fixed[v]) for v in block if v in fixed),
                                          tail=pulled) for block in blocks)
                for witness in packed_products(parts, widths, swaps=swaps, required=required):
                    remember_witness(records, witness, retain_slots)
                    products += 1
    return records, products


def separated_families(prefix, bank, widths, *, max_cutsets=None, retain_slots=False):
    """Freeze one input of each separator and combine the independent conditioned images."""
    records = {}
    products = 0
    cutsets = 0
    choices = minimum_separations(prefix, WIDTH - min(widths))
    for cut, reduced, blocks in choices:
        if cutsets == max_cutsets:
            break
        cutsets += 1
        for states in product(((0, 0), (1, 1), (0, 1), (1, 0)), repeat=len(cut)):
            # Every frozen input is idle in the reduced second layer.
            pairs = tuple(zip(cut, states, strict=True))
            fixed = {edge[side]: value for edge, (side, value) in pairs}
            swaps = sum(BITS[edge] for edge, (side, value) in pairs if side != value)
            parts = tuple(bank.placed(block, reduced, tuple((v, fixed[v]) for v in block if v in fixed))
                          for block in blocks)
            for witness in packed_products(parts, widths, swaps=swaps):
                remember_witness(records, witness, retain_slots)
                products += 1
    return records, products, cutsets


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--case', action='append', required=True)
    parser.add_argument('--width', type=int, action='append', choices=tuple(D17_CAPS))
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--all-scopes', action='store_true', help='retain physical placements before orbit compression')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--separate-components', action='store_true',
                      help='split long alternating components by freezing one input of each separator')
    mode.add_argument('--internal-anchors', action='store_true',
                      help='require one internal third comparison on starts with components of at most eight wires')
    mode.add_argument('--cross-component-anchors', action='store_true',
                      help='require a third comparison that joins different cut-two components')
    parser.add_argument('--max-cutsets', type=int, help='limit the number of minimum separators checked per start')
    parser.add_argument('--retain-slot-profiles', action='store_true',
                        help='keep incomparable spare-slot profiles for the same unordered-pair scope')
    args = parser.parse_args()
    if args.max_cutsets is not None and (
            not (args.separate_components or args.cross_component_anchors) or args.max_cutsets < 1):
        parser.error('--max-cutsets requires a separator mode and a positive limit')
    requested = set(args.case)
    rows = [row for row in map(json.loads, COVER.read_bytes().splitlines()) if row['case_id'] in requested]
    if len(rows) != len(requested):
        parser.error('The selection contains an unknown two-layer start')
    widths = tuple(sorted(set(args.width or (11,))))
    anchored = args.internal_anchors or args.cross_component_anchors
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix='d18-component-sparse-') as directory:
        search = opened_search(compile_search(directory))
        bank = ComponentWitnesses(search, max(D17_CAPS[w] for w in widths))
        visitor = None
        direct = {}
        for row in rows:
            case = row['case_id']
            prefix = layers_key(row['layers'])
            image = prefix_image(prefix)
            blocks = components(prefix)
            cutsets = 0
            if anchored:
                if args.internal_anchors and max(map(len, blocks)) > MAX_LOCAL_WIDTH:
                    parser.error(f'{case} has a component that is too large for --internal-anchors')
                kept, products, profiles, anchors = component_anchor_families(
                    prefix, blocks, bank, widths, image, crossing=args.cross_component_anchors,
                    max_cutsets=args.max_cutsets, retain_slots=args.retain_slot_profiles, all_scopes=args.all_scopes,
                )
                suffix = f' From {anchors:,} required comparisons.'
            elif max(map(len, blocks)) <= MAX_LOCAL_WIDTH:
                records, products = assemble_families(prefix, blocks, bank, widths,
                                                     retain_slots=args.retain_slot_profiles)
            elif args.separate_components:
                records, products, cutsets = separated_families(prefix, bank, widths, max_cutsets=args.max_cutsets,
                                                               retain_slots=args.retain_slot_profiles)
            else:
                # A complete fiber scan avoids enumerating every small-real subset of a large component.
                if visitor is None:
                    visitor = compile_visitor(directory)
                records = {}
                products = 0
                for width in widths:
                    if width not in direct:
                        refs = sparse_two_layer_images(width, D17_CAPS[width])
                        library = SignedImageBank(search, refs, width, None, min(map(len, refs.values())), budget=-1)
                        direct[width] = library, projection_lookup(library, 0)
                    rules, _ = find_projections(visitor, image, *direct[width])
                    for rule in rules:
                        remember_witness(records, rule.family_record(), args.retain_slot_profiles)
            if not anchored:
                group = None if args.all_scopes else third_symmetries(image)
                kept, profiles = retain_families(records, group, retain_slots=args.retain_slot_profiles,
                                                 all_scopes=args.all_scopes)
                suffix = f' From {cutsets:,} separator sets.' if cutsets else ''
            checked = tuple(checked_families(kept, image))
            write_records(args.output_dir / f'{case}-component-families.json.gz', dict(start=case, rules=kept))
            print(f'{case}. {products:,} products, {profiles:,} profiles, {len(checked):,} checked placements.{suffix}',
                  flush=True)
        print(f'{sum(map(len, bank.images.values())):,} distinct component images across {len(rows):,} starts.')


if __name__ == '__main__':
    main()
