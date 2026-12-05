"""Use signed cut-two fibers to refute families of third matchings."""

import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import gzip
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple

from cut_three_sparse_images import compile_visitor, sparse_first, sparse_two_layer_images
from d17_cut_four import SignedImageBank, unordered_pairs
from d17_cut_two_projection import inversion_masks, projected_fiber
from diamond_classes import mapped_image
from diamond_slice_discover import compile_search, opened_search
from fifth_slice_families import checked_layers
from r0381_obligation_cover import COVER, WIDTH, fastcore, layers_key, prefix_image
from signed_fourth_cover import BITS, edges_in, first_native_signed_fiber
from sparse_merger_scopes import D17_CAPS


EDGES = tuple(BITS)


class Projection(NamedTuple):
    scope: int
    required: int
    swaps: int
    second: tuple
    fixed: int
    order: tuple
    complement: bool

    def family_record(self):
        return dict(scope=self.scope, required=tuple(EDGES[i] for i in edges_in(self.required)),
                    second=self.second, fixed=self.fixed, order=self.order, complement=self.complement)

    def proof(self, prefix, third, mask):
        if mask & self.scope != self.required:
            raise ValueError('The third matching does not have the required projection')
        fixed, order = route_placement(self.fixed, self.order, mask & self.swaps)
        return dict(layers=(*prefix, third), width=len(self.order), second=self.second,
                    fixed=fixed, order=order, complement=self.complement)


class SecondSlots(NamedTuple):
    required: int
    forbidden: int
    chargeable: int
    capacity: int


def second_slots(rule):
    """Allow effective third comparisons on spare wires of the narrow second layer."""
    return slot_profile(rule.scope, rule.required, rule.order, rule.second)


def slot_profile(scope, required, order, second):
    capacity = D17_CAPS[len(order)] - len(second)
    scope ^= required
    if not capacity:
        return SecondSlots(required, scope, 0, 0)
    occupied = {order[i] for edge in second for i in edge}
    idle = sorted(set(order) - occupied)
    chargeable = scope & sum(BITS[edge] for edge in combinations(idle, 2))
    return SecondSlots(required, scope ^ chargeable, chargeable, capacity if chargeable else 0)


def route_placement(fixed, order, swaps):
    position = list(range(WIDTH))
    for index in edges_in(swaps):
        a, b = EDGES[index]
        position[a], position[b] = b, a
        if (fixed >> a ^ fixed >> b) & 1:
            fixed ^= (1 << a) | (1 << b)
    return fixed, tuple(position[wire] for wire in order)


@lru_cache(maxsize=8192)
def sentinel_swaps(real, fixed):
    low = ((1 << WIDTH) - 1) & ~(real | fixed)
    return sum(bit for (a, b), bit in BITS.items()
               if ((real >> a & 1 and low >> b & 1)
                   or (fixed >> a & 1 and (real | low) >> b & 1)))


class NarrowProjection(NamedTuple):
    pattern: tuple
    scope: tuple
    swaps: tuple
    reference: tuple
    complement: bool
    order: tuple


def projection_lookup(bank, maximum, *, strict=False):
    """Prove each distinct narrow projected image once across all starts."""
    width = bank.width
    inversions = inversion_masks(width)
    weight_masks = [0] * (width + 1)
    for word in range(1 << width):
        weight_masks[word.bit_count()] |= 1 << word
    signature = [[sum(word.bit_count() == weight for word in image) for weight in range(width + 1)]
                 for image in bank.images.values()]
    minima = [min(min(row[weight], row[width - weight]) for row in signature) for weight in range(width + 1)]

    def large_enough(fiber):
        return (fiber.bit_count() >= bank.library.minimum
                and all((fiber & mask).bit_count() >= count
                        for mask, count in zip(weight_masks, minima, strict=True)))

    @lru_cache(maxsize=16_384)
    def checked_template(ref, dual, order):
        if sorted(order) != list(range(width)) or type(dual) is not bool:
            raise ValueError('A narrow projection has an invalid signed map')
        words = mapped_image(bank.images[ref], order, dual)
        packed = sum(1 << word for word in words)
        unordered = tuple(edge for edge, (low, high) in inversions.items() if packed & low and packed & high)
        swaps = tuple(edge for edge, (low, high) in inversions.items() if packed & low and not packed & high)
        return packed, unordered, swaps

    @lru_cache(maxsize=16_384)
    def unordered_pairs_in(fiber):
        return tuple(edge for edge, (low, high) in inversions.items() if fiber & low and fiber & high)

    @lru_cache(maxsize=65_536)
    def attest(fiber, pattern, child):
        match = bank.match_fiber(child)
        if match is None:
            return None
        ref, dual, order = match
        order = tuple(order)
        template, template_scope, swaps = checked_template(ref, dual, order)
        output = fastcore.apply_layer(width, tuple(edges_in(fiber)), pattern)
        if template & ~sum(1 << word for word in output):
            raise ValueError('A narrow projection fails the direct inclusion test')
        # After the required gates, the extra gates are disjoint from
        # their endpoints. Only unordered pairs in the witness matter.
        used = sum(1 << v for edge in pattern for v in edge)
        scope = (*pattern, *(edge for edge in (unordered_pairs_in(fiber) if strict else template_scope)
                             if not used & ((1 << edge[0]) | (1 << edge[1]))))
        rest_swaps = tuple(edge for edge in swaps if not used & ((1 << edge[0]) | (1 << edge[1])))
        return NarrowProjection(pattern, scope, rest_swaps, ref, dual, order)

    @lru_cache(maxsize=16_384)
    def lookup(fiber, observed=None):
        if observed is not None:
            proofs = []
            for pattern in observed:
                child = projected_fiber(fiber, pattern, width)
                if large_enough(child) and (proof := attest(fiber, pattern, child)) is not None:
                    proofs.append(proof)
            return tuple(proofs)

        unordered = unordered_pairs_in(fiber)
        proofs = []

        def visit(child, pattern, used, start):
            if not large_enough(child):
                return
            if (proof := attest(fiber, pattern, child)) is not None:
                proofs.append(proof)
            if len(pattern) < maximum:
                for index in range(start, len(unordered)):
                    a, b = edge = unordered[index]
                    endpoints = (1 << a) | (1 << b)
                    if not used & endpoints:
                        visit(projected_fiber(child, (edge,), width), (*pattern, edge), used | endpoints, index + 1)

        visit(fiber, (), 0, 0)
        return tuple(proofs)

    return lookup, unordered_pairs_in


def find_projections(visitor, image, bank, lookup, *, observed=None, maximum=None):
    lookup, unordered_pairs_in = lookup
    rules = {}
    eligible = 0

    def check(real, fixed, fiber):
        nonlocal eligible
        if not (fiber & 1 and fiber >> ((1 << bank.width) - 1) & 1):
            return
        eligible += 1
        wires = tuple(edges_in(real))
        lift = {(a, b): BITS[left, right] for a, left in enumerate(wires)
                for b, right in enumerate(wires) if a < b}
        patterns = None
        if observed is not None:
            active = {lift[edge].bit_length() - 1: edge for edge in unordered_pairs_in(fiber)}
            scope = sum(1 << i for i in active)
            masks = {mask & scope for mask in observed}
            patterns = tuple(sorted(tuple(active[i] for i in edges_in(mask))
                                    for mask in masks if mask.bit_count() <= maximum))
        proofs = lookup(fiber, patterns)
        if not proofs:
            return
        pending = {(sum(lift[edge] for edge in proof.scope), sum(lift[edge] for edge in proof.pattern)): proof
                   for proof in proofs}
        pending = {key: pending[key] for key in pending if key not in rules}
        if pending:
            if len(wires) != bank.width or real & fixed:
                raise ValueError('A cut-two fiber has an invalid signed placement')
            source = {word | fixed for word in mapped_image(edges_in(fiber), wires, False)}
            if not source <= image:
                raise ValueError('A cut-two fiber fails direct inclusion')
            routed_constants = sentinel_swaps(real, fixed)
            for (scope, required), proof in pending.items():
                swaps = routed_constants | sum(lift[edge] for edge in proof.swaps)
                rules[scope, required] = Projection(scope, required, swaps, proof.reference, fixed,
                                                    tuple(wires[i] for i in proof.order), proof.complement)

    first_native_signed_fiber(visitor, image, bank.width, bank.library.minimum, check)
    ordered = sorted(rules.values(), key=lambda rule: (rule.required.bit_count(), rule.scope.bit_count()))
    return tuple(ordered), eligible


def matching_columns(thirds):
    """Index each comparison by the matching rows that contain it."""
    masks = [sum(BITS[edge] for edge in third) for third in thirds]
    return masks, columns_from_masks(masks)


def columns_from_masks(masks):
    size = (len(masks) + 7) // 8
    columns = [bytearray(size) for _ in EDGES]
    for row, mask in enumerate(masks):
        offset, bit = divmod(row, 8)
        for edge in edges_in(mask):
            columns[edge][offset] |= 1 << bit
    return [int.from_bytes(column, 'little') for column in columns]


def covered_masks(thirds, patterns):
    masks, containing = matching_columns(thirds)
    uncovered = (1 << len(thirds)) - 1
    for index, (scope, required) in enumerate(patterns):
        matches = uncovered
        for edge in edges_in(required):
            matches &= containing[edge]
            if not matches:
                break
        if not matches:
            continue
        for edge in edges_in(scope ^ required):
            matches &= ~containing[edge]
            if not matches:
                break
        for row in edges_in(matches):
            yield row, masks[row], index
        uncovered ^= matches
        if not uncovered:
            break


def covered_thirds(thirds, rules):
    for row, mask, index in covered_masks(thirds, ((rule.scope, rule.required) for rule in rules)):
        yield row, mask, rules[index]


def read_records(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix == '.gz' else raw)


def write_records(path, rows):
    raw = (json.dumps(rows, separators=(',', ':')) + '\n').encode()
    path.write_bytes(gzip.compress(raw, mtime=0) if path.suffix == '.gz' else raw)


def merge_families(paths, *, keep_slot_profiles=False):
    archives = [read_records(path) for path in paths]
    start = archives[0]['start']
    rules = {}
    for archive in archives:
        if archive['start'] != start:
            raise ValueError('The family archives describe different two-layer starts')
        for rule in archive['rules']:
            key = rule['scope'], tuple(map(tuple, rule['required']))
            if keep_slot_profiles:
                key = (*key, tuple(map(tuple, rule['second'])), rule['fixed'], tuple(rule['order']), rule['complement'])
            rules.setdefault(key, rule)
    return dict(start=start, rules=list(rules.values()))


def checked_families(records, image):
    """Check each family once on the image after its required comparisons."""
    templates = {}
    seen = set()

    @lru_cache(maxsize=16)
    def prepared(required):
        used = {wire for edge in required for wire in edge}
        allowed = sum(bit for edge, bit in BITS.items() if used.isdisjoint(edge))
        return fastcore.apply_layer(WIDTH, image, required), allowed

    for record in records:
        order = tuple(record['order'])
        width, fixed, dual, scope = len(order), record['fixed'], record['complement'], record['scope']
        if (width not in D17_CAPS or len(set(order)) != width
                or type(fixed) is not int or not 0 <= fixed < 1 << WIDTH or type(dual) is not bool
                or any(type(v) is not int or not 0 <= v < WIDTH or fixed >> v & 1 for v in order)
                or type(scope) is not int or not 0 <= scope < 1 << len(BITS)):
            raise ValueError('Invalid signed projection family')
        required, = checked_layers(WIDTH, (record['required'],), 1)
        pattern = sum(BITS[edge] for edge in required)
        second, = checked_layers(width, (record['second'],), 1)
        cap = D17_CAPS[width]
        placement = scope, pattern, second, fixed, order, dual
        if len(second) > cap or placement in seen:
            raise ValueError('An invalid or repeated sparse preparation family')
        key = width, second
        if key not in templates:
            words = fastcore.outputs(width, (sparse_first(cap), second))
            full = (1 << width) - 1
            inverted = set(fastcore.nonredundant(width, words))
            ascending = set(fastcore.nonredundant(width, {word ^ full for word in words}))
            ordered = tuple(ascending - inverted) + tuple((b, a) for a, b in inverted - ascending)
            templates[key] = words, inverted & ascending, ordered
        words, unordered, ordered = templates[key]
        witness = {fixed | word for word in mapped_image(words, order, dual)}
        parent, allowed = prepared(required)
        if not witness <= parent:
            raise ValueError('A signed witness is absent after its required comparisons')
        needed = pattern | (sum(BITS[tuple(sorted((order[a], order[b])))] for a, b in unordered) & allowed)
        if needed & ~scope:
            raise ValueError('A family omits a comparison that can alter its witness')
        swaps = sentinel_swaps(sum(1 << v for v in order), fixed)
        swaps |= sum(BITS[tuple(sorted((order[a], order[b])))] for a, b in ordered if (order[a] > order[b]) != dual)
        seen.add(placement)
        yield Projection(scope, pattern, swaps & allowed, second, fixed, order, dual)


def lift_cut_three_families(path, prefix, image):
    """Pull known cut-three witnesses back through only their effective comparisons."""
    from cut_three_sparse_images import checked_proofs
    from fifth_preimage_orientations import minimum_preimage_supports

    checked = checked_proofs(path)
    records = {}
    for row in read_records(path):
        layers = layers_key(row['layers'])
        if layers[:2] != prefix or layers not in checked:
            raise ValueError('The cut-three proof belongs to a different two-layer start')
        third = layers[2]
        width, fixed, order, dual = row['width'], row['fixed'], tuple(row['order']), row['complement']
        second = layers_key((row['second'],))[0]
        template = fastcore.outputs(width, (sparse_first(D17_CAPS[width]), second))
        target = frozenset(fixed | word for word in mapped_image(template, order, dual))
        for source in minimum_preimage_supports(image, third, target):
            unordered = unordered_pairs(WIDTH, source)
            active = set(fastcore.nonredundant(WIDTH, source))
            required = tuple(edge for edge in third if edge in unordered)
            undo = sum(BITS[edge] for edge in third if edge in active and edge not in unordered)
            base_fixed, base_order = route_placement(fixed, order, undo)
            witness = frozenset(base_fixed | word for word in mapped_image(template, base_order, dual))
            used = {v for edge in required for v in edge}
            pattern = sum(BITS[edge] for edge in required)
            scope = pattern | sum(BITS[edge] for edge in unordered_pairs(WIDTH, witness)
                                  if used.isdisjoint(edge))
            records.setdefault((scope, pattern), dict(scope=scope, required=required,
                                                       second=second, fixed=base_fixed,
                                                       order=base_order, complement=dual))
    return tuple(checked_families(records.values(), image))


def symmetric_patterns(rules, active, group):
    """Close the forbidden projections under checked cut-two image symmetries."""
    from r0381_sparse_thirds import generators

    allowed = sum(BITS[edge] for edge in active)
    maps = [tuple(BITS[tuple(sorted((order[a], order[b])))] for a, b in EDGES)
            for order, _ in generators(group)]
    pairs = {(rule.scope, rule.required) for rule in rules}
    pending = list(pairs)
    for scope, required in pending:
        scope_edges, selected = tuple(edges_in(scope)), tuple(edges_in(required))
        for order in maps:
            moved = sum(order[i] for i in scope_edges), sum(order[i] for i in selected)
            if moved not in pairs:
                pairs.add(moved)
                pending.append(moved)
    by_required = {}
    for scope, required in pairs:
        if not required & ~allowed:
            by_required.setdefault(required, set()).add(scope & allowed)
    for required, scopes in sorted(by_required.items()):
        minimal = []
        for scope in sorted(scopes, key=lambda s: (s.bit_count(), s)):
            if not any(old & ~scope == 0 for old in minimal):
                minimal.append(scope)
                yield scope, required


def symmetric_slot_patterns(rules, active, group):
    from r0381_sparse_thirds import generators

    allowed = sum(BITS[edge] for edge in active)
    maps = [tuple(BITS[tuple(sorted((order[a], order[b])))] for a, b in EDGES)
            for order, _ in generators(group)]
    patterns = set(map(second_slots, rules))
    pending = list(patterns)
    for required, forbidden, chargeable, capacity in pending:
        r, f, c = (tuple(edges_in(mask)) for mask in (required, forbidden, chargeable))
        for order in maps:
            moved = SecondSlots(sum(order[i] for i in r), sum(order[i] for i in f),
                                sum(order[i] for i in c), capacity)
            if moved not in patterns:
                patterns.add(moved)
                pending.append(moved)
    return {SecondSlots(required, forbidden & allowed, chargeable & allowed, capacity)
            for required, forbidden, chargeable, capacity in patterns if not required & ~allowed}


def covered_slot_columns(containing, uncovered, profiles):
    """Check profiles on columns whose rows already contain their required gates."""
    covered = 0
    for forbidden, chargeable, capacity in sorted(profiles):
        matches = uncovered
        for edge in edges_in(forbidden):
            if not matches:
                break
            matches &= ~containing[edge]
        if matches and chargeable:
            # Entry j tracks rows with at least j charged comparisons so far.
            levels = [matches] + [0] * (capacity + 1)
            for edge in edges_in(chargeable):
                column = containing[edge] & matches
                if column:
                    for j in range(capacity + 1, 0, -1):
                        levels[j] |= levels[j - 1] & column
            matches &= ~levels[-1]
        covered |= matches
        uncovered ^= matches
        if not uncovered:
            break
    return covered


def covered_slot_rows(thirds, patterns):
    """Test each set of required gates on its own smaller matching columns."""
    return covered_slot_masks([sum(BITS[edge] for edge in third) for third in thirds], patterns)


def covered_slot_masks(masks, patterns):
    containing = columns_from_masks(masks)
    groups = defaultdict(list)
    for required, forbidden, chargeable, capacity in patterns:
        groups[required].append((forbidden, chargeable, capacity))
    uncovered = (1 << len(masks)) - 1
    for required, profiles in sorted(groups.items()):
        candidates = uncovered
        for edge in edges_in(required):
            candidates &= containing[edge]
        if not candidates:
            continue
        if required:
            indices = tuple(edges_in(candidates))
            local_columns = columns_from_masks([masks[i] for i in indices])
            covered = covered_slot_columns(local_columns, (1 << len(indices)) - 1, profiles)
            covered = sum(1 << indices[i] for i in edges_in(covered))
        else:
            covered = covered_slot_columns(containing, candidates, profiles)
        yield from edges_in(covered)
        uncovered ^= covered
        if not uncovered:
            return


def perfect_family_counts(prefix, name, records, directory, *, use_second_slots=False):
    """Count the full union of checked families without building any third images."""
    from augmentation_cover import adjacency, third_symmetries
    from sparse_third_descent import BudgetedGraph, compile_counter, count_unions, earlier_patterns, request

    image = prefix_image(prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    group = third_symmetries(image)
    previous = earlier_patterns(prefix, name, image, active)
    graphs = set()
    for rule in checked_families(records, image):
        required = {EDGES[i] for i in edges_in(rule.required)}
        if not required <= active:
            continue
        occupied = {v for edge in required for v in edge}
        if use_second_slots:
            pattern = second_slots(rule)
            extra = {edge for edge in active if occupied.isdisjoint(edge) and not BITS[edge] & pattern.forbidden}
            charged = {edge for edge in extra if BITS[edge] & pattern.chargeable}
            graphs.add(BudgetedGraph(tuple(adjacency(required | extra)), tuple(adjacency(charged)), pattern.capacity))
        else:
            allowed = required | {edge for edge in active
                                  if occupied.isdisjoint(edge) and not BITS[edge] & rule.scope}
            graphs.add(tuple(adjacency(allowed)))
    full_graph = tuple(adjacency(active))
    if use_second_slots:
        full_graph = BudgetedGraph(full_graph, (0,) * WIDTH, 0)
    total, ruled_out = count_unions(compile_counter(directory), (
        request(0, (full_graph,), group, previous),
        request(1, sorted(graphs), group, previous),
    ), budgeted=use_second_slots)
    return dict(family_graphs=len(graphs), labelled=total[2], orbits=total[3],
                excluded_labels=ruled_out[2], excluded_orbits=ruled_out[3],
                after_earlier_transfers=dict(labelled=total[4], orbits=total[5],
                                             excluded_labels=ruled_out[4], excluded_orbits=ruled_out[5]))


def keep_cover_rows(cover, kept):
    """Keep the referenced proof targets and update their row indices."""
    previous = cover['targets']
    indices = {row['target'] for row in kept}
    if any(type(i) is not int or not 0 <= i < len(previous) for i in indices):
        raise ValueError('A kept source has an invalid proof target')
    indices = sorted(indices)
    moved = {old: new for new, old in enumerate(indices)}
    fixed = {moved[int(i)]: proof for i, proof in cover['fixed_lemmas'].items() if int(i) in moved}
    for row in kept:
        row['target'] = moved[row['target']]
    cover.update(coverage=kept, fixed_lemmas=fixed, targets=[previous[i] for i in indices])
    cover['counts'].update(source_thirds=len(kept), proof_targets=len(indices), reused_targets=len(fixed),
                           reused_thirds=sum(row['target'] in fixed for row in kept))


def filter_cover(cover, prefix, saved, *, use_second_slots=False):
    """Apply the symmetry closure of the checked families to a saved frontier."""
    from augmentation_cover import third_symmetries

    image = prefix_image(prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    if saved['start'] != cover['start']:
        raise ValueError('The signed families belong to another start')
    rules = checked_families(saved['rules'], image)
    group = third_symmetries(image)
    rows = cover['coverage']
    thirds = [layers_key((entry['third'],))[0] for entry in rows]
    if use_second_slots:
        patterns = symmetric_slot_patterns(rules, active, group)
        excluded = set(covered_slot_rows(thirds, patterns))
    else:
        patterns = tuple(symmetric_patterns(rules, active, group))
        excluded = {row for row, _, _ in covered_masks(thirds, patterns)}
    kept = [row for i, row in enumerate(rows) if i not in excluded]
    keep_cover_rows(cover, kept)
    return dict(scopes=len(patterns), before=len(rows), excluded=len(excluded), remaining=len(kept))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', action='append')
    parser.add_argument('--maximum', type=int, choices=range(8), default=1)
    parser.add_argument('--width', type=int, choices=tuple(D17_CAPS), default=11)
    parser.add_argument('--strict', action='store_true',
                        help='keep the original unordered fiber scope for a comparison control')
    parser.add_argument('--targeted', action='store_true',
                        help='test only effective projections occurring in the requested source rows')
    parser.add_argument('--budget', type=int, default=-1,
                        help='limit each inclusion search, with -1 for exhaustive discovery')
    parser.add_argument('--cover', type=Path, help='check the source matching rows of an existing image cover')
    parser.add_argument('--output', type=Path, help='save the resulting cut-three certificates')
    parser.add_argument('--family-output', type=Path,
                        help='save used projection families on a cover, or all families of one start')
    parser.add_argument('--families', type=Path, action='append',
                        help='replay saved families, with repeated options forming their union')
    parser.add_argument('--lift-cut-three', type=Path, help='lift fixed-third image proofs to projection families')
    parser.add_argument('--filter-output', type=Path,
                        help='save the cover remaining after the symmetry-closed families')
    parser.add_argument('--perfect-census', action='store_true',
                        help='count the union of saved families on the full perfect-third cover')
    parser.add_argument('--second-slots', action='store_true',
                        help='absorb effective comparisons into spare slots of the narrow second preparation')
    args = parser.parse_args()
    if args.budget != -1 and args.budget < 1:
        parser.error('--budget must be positive or -1')
    if (args.output or args.targeted or (args.families and not args.perfect_census)) and args.cover is None:
        parser.error('The requested option requires --cover')
    if args.lift_cut_three is not None and (args.families or not args.family_output):
        parser.error('--lift-cut-three requires --family-output and excludes --families')
    if args.filter_output and (not args.families or not args.cover or args.output or args.family_output):
        parser.error('--filter-output requires --families and --cover, with no other output option')
    if args.perfect_census and (not args.families or args.cover or args.family_output):
        parser.error('--perfect-census requires a family archive instead of a cover')
    if args.second_slots and not (args.perfect_census or args.filter_output):
        parser.error('--second-slots requires --perfect-census or --filter-output')
    if args.family_output and args.cover is None and len(args.case or ()) != 1:
        parser.error('Saving families without a cover requires one --case')
    rows = list(map(json.loads, COVER.read_bytes().splitlines()))
    cover = None if args.cover is None else json.loads(args.cover.read_bytes())
    saved = None if args.families is None else merge_families(args.families, keep_slot_profiles=args.second_slots)
    if saved is not None and cover is not None and saved['start'] != cover['start']:
        parser.error('The saved families belong to a different two-layer start')
    start = cover['start'] if cover is not None else saved['start'] if saved is not None else None
    names = set(args.case or ([start] if start is not None else ()))
    if cover is not None and names != {cover['start']}:
        parser.error('The requested case must match the cover')
    if names:
        rows = [row for row in rows if row['case_id'] in names]
        if len(rows) != len(names):
            parser.error('An unknown case was requested')
    totals = Counter()
    starts = fibers = 0
    archive = []
    used = {}
    thirds = None if cover is None else [layers_key((entry['third'],))[0] for entry in cover['coverage']]
    observed = tuple(sum(BITS[edge] for edge in third) for third in thirds) if args.targeted else None
    if args.filter_output is not None:
        print(json.dumps(filter_cover(cover, layers_key(rows[0]['layers']), saved,
                                     use_second_slots=args.second_slots)), flush=True)
        previous = cover.pop('filtered_family_sha256', None)
        if previous is not None:
            cover.setdefault('filtered_families', []).append([previous])
        history = 'filtered_second_slot_families' if args.second_slots else 'filtered_families'
        cover.setdefault(history, []).append([sha256(path.read_bytes()).hexdigest() for path in args.families])
        args.filter_output.write_text(json.dumps(cover) + '\n')
        return
    with TemporaryDirectory(prefix='d18-sparse-third-projections-') as directory:
        if args.perfect_census:
            if names != {start}:
                parser.error('The requested case must match the saved family start')
            prefix = layers_key(rows[0]['layers'])
            print(json.dumps(perfect_family_counts(prefix, start, saved['rules'], directory,
                                                   use_second_slots=args.second_slots)), flush=True)
            return
        if saved is None and args.lift_cut_three is None:
            visitor = compile_visitor(directory)
            search = opened_search(compile_search(directory))
            refs = sparse_two_layer_images(args.width, D17_CAPS[args.width])
            bank = SignedImageBank(search, refs, args.width, None, min(map(len, refs.values())), budget=args.budget)
            lookup = projection_lookup(bank, args.maximum, strict=args.strict)
        for index, row in enumerate(rows, 1):
            prefix = layers_key(row['layers'])
            image = prefix_image(prefix)
            if args.lift_cut_three is not None:
                rules, eligible = lift_cut_three_families(args.lift_cut_three, prefix, image), 0
            elif saved is None:
                rules, eligible = find_projections(
                    visitor, image, bank, lookup, observed=observed, maximum=args.maximum,
                )
            else:
                rules = tuple(checked_families(saved['rules'], image))
                eligible = 0
            counts = Counter(rule.required.bit_count() for rule in rules)
            starts += bool(rules)
            fibers += eligible
            totals.update(counts)
            if names:
                print(row['case_id'], eligible, dict(sorted(counts.items())), flush=True)
            elif index % 50 == 0:
                print(f'Checked {index:,} of {len(rows):,} starts.', flush=True)
            if thirds is not None:
                matched = Counter()
                for index, mask, rule in covered_thirds(thirds, rules):
                    third = thirds[index]
                    matched[len(third)] += 1
                    used[rule.scope, rule.required] = rule
                    if args.output is not None:
                        archive.append(rule.proof(prefix, third, mask))
                print('Excluded source rows by size', dict(sorted(matched.items())), flush=True)
            elif args.family_output is not None:
                used.update(((rule.scope, rule.required), rule) for rule in rules)
        if saved is None and args.lift_cut_three is None:
            print(f'{starts:,} starts, {fibers:,} eligible signed fibers, '
                  f'{lookup[1].cache_info().misses:,} distinct narrow images.')
        print('Verified rules by number of effective comparisons', dict(sorted(totals.items())))
    if args.output is not None:
        write_records(args.output, archive)
    if args.family_output is not None:
        print(f'{len(used):,} distinct families saved.')
        write_records(args.family_output, dict(start=rows[0]['case_id'], rules=[q.family_record() for q in used.values()]))


if __name__ == '__main__':
    main()
