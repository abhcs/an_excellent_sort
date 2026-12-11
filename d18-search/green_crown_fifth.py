"""Join reusable nine-wire fifth matchings from signed crown restrictions."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import cache
from itertools import combinations, pairwise, permutations, product
from pathlib import Path
from tempfile import TemporaryDirectory

from d17_fourth_compatibility import join, lift
from diamond_block_replay import compile_token
from green_crown_descent import BLOCKS, CROWNS, PAIR, PORTS, SIGNS, green18_legal_edges, green_block_image
from green_crown_placements import (OUTER, REAL, RELATIONS, blind_deletion, cut_two_supports,
                                    stationary_deletions, stationary_step, unordered, unordered_comparisons)
from half_blind_equality_fifths import EqualityCatalogue
from nine_wire_merge_atlas import merge_catalogue
from nine_wire_prefix_cover import WIDTH, budget_prefixes, normalized_placements
from nine_wire_two_layer import orbits, permutation
from prefix_compression import restriction_state
from preparation_image_cover import fastcore
from signed_fourth_cover import BITS


THREE_PAIRS = 0
FORK_AND_PAIR = 1
REFERENCE_PREFIXES = ((((0, 1), (2, 3), (4, 5)),), (((0, 1), (3, 4)), ((0, 2),)))
DELETIONS = tuple(pins for pins in combinations(sorted(PORTS), 5)
                  if all(edge not in CROWNS for edge in combinations(pins, 2)))
DELETION_SET = frozenset(DELETIONS)
ALL_AMBIENT = (1 << len(BITS)) - 1
ALL_NINE = (1 << len(tuple(combinations(range(9), 2)))) - 1


def fork_patterns():
    """Describe the fork catalogue using its prepared ports and singletons."""
    singletons = (5, 6, 7, 8)
    internal = tuple(((5, partner), tuple(v for v in singletons[1:] if v != partner))
                     for partner in singletons[1:])
    for order in ((3, 4), (4, 3)):
        for pairs in internal:
            yield ((1, order[0]), (2, order[1]), *pairs)
            yield ((0, order[0]), (1, 2), *pairs)
        for a, b in permutations(singletons, 2):
            leftover = tuple(v for v in singletons if v not in (a, b))
            yield ((0, order[0]), (1, a), (2, b), leftover)


def fork_catalogue(token):
    """Check each next matching orbit for a fork and an independent pair."""
    prefix = REFERENCE_PREFIXES[FORK_AND_PAIR]
    image = fastcore.outputs(9, prefix)
    legal = set(fastcore.nonredundant(9, image))
    generators = [permutation(((1, 2),))]
    generators.extend(permutation((edge,)) for edge in pairwise(range(5, 9)))
    orbit_of = {layer: rep for layer, rep in orbits(legal, generators).items() if len(layer) == 4}
    bank = EqualityCatalogue(token)
    allowed = {rep for rep in sorted(set(orbit_of.values()))
               if bank.has_tail(fastcore.apply_layer(9, image, rep), (*prefix, rep))}
    bits = {edge: 1 << i for i, edge in enumerate(combinations(range(9), 2))}
    replayed = tuple(sorted(sum(bits[edge] for edge in layer) for layer, rep in orbit_of.items() if rep in allowed))
    described = tuple(sorted(sum(bits[edge] for edge in layer) for layer in fork_patterns()))
    if replayed != described:
        raise ValueError('The three fork matching shapes differ from the replayed catalogue')
    return replayed


def template(real_map):
    """Map the three remaining preparation comparisons to a catalogue."""
    edges = tuple(sorted((a, b) for a, b in RELATIONS if a in real_map and b in real_map))
    degree = Counter(v for edge in edges for v in edge)
    if len(real_map) != 9 or len(edges) != 3:
        raise ValueError('An independent five-port deletion has the wrong preparation size')
    center = next((v for v, n in degree.items() if n == 2), None)
    if center is None:
        order = tuple(v for edge in edges for v in edge)
        reference = THREE_PAIRS
    else:
        leaves = tuple(v for edge in edges if center in edge for v in edge if v != center)
        pair, = (edge for edge in edges if center not in edge)
        # Complement the whole image when the fork center is its maximum.
        order = (center, *leaves, *(pair if leaves[0] > center else pair[::-1]))
        reference = FORK_AND_PAIR
    order += tuple(sorted(set(real_map).difference(order)))
    return reference, tuple(real_map[v] for v in order)


def common_fifth(views, catalogues):
    if not views:
        return True
    lifted = [lift(ALL_NINE, catalogues[reference], order, ambient=WIDTH) for reference, order in views]
    lifted.sort(key=lambda view: len(view[1]))
    _, choices = join(lifted, ALL_AMBIENT)
    return bool(choices)


def odd_fork_overlap(views):
    """Reject an odd overlap of singleton sets by checking the shared fork leaves."""
    orders = tuple(order for reference, order in views if reference == FORK_AND_PAIR)
    for left, right in combinations(orders, 2):
        if set(left[:5]) != set(right[:5]) or len(set(left[5:]).intersection(right[5:])) % 2 == 0:
            continue
        leaves, other_leaves = set(left[1:3]), set(right[1:3])
        if not any(leaves - {v} <= set(right[3:5]) and other_leaves - {v} <= set(left[3:5])
                   for v in leaves & other_leaves):
            return True
    return False


def check_fork_overlap(catalogues):
    left = tuple(range(9))
    for center in range(5):
        for leaves in combinations(sorted(set(range(5)) - {center}), 2):
            pair = tuple(sorted(set(range(5)).difference((center, *leaves))))
            for overlap in (1, 3):
                right = (center, *leaves, *pair, *range(5, 5 + overlap), *range(9, 13 - overlap))
                views = ((FORK_AND_PAIR, left), (FORK_AND_PAIR, right))
                if odd_fork_overlap(views) == common_fifth(views, catalogues):
                    raise ValueError('The shared-leaf rule disagrees with the exact two-view join')


def direction(labels, signs, a, b):
    """Return the forced swap direction, or None for an effective comparison."""
    left, right = labels[a], labels[b]
    if unordered(left, right, signs):
        return None
    a, b = (signs.get(left, 0), signs.get(right, 0)) if left in signs or right in signs else (left, right)
    return (a > b) - (a < b)


def fourth_scope(left, right):
    """Find comparisons that can break a paired fork obstruction."""
    left_order, right_order = left[0], right[0]
    prepared = set(left_order[:5])
    leaves = set(left_order[1:3])
    same_leaves = leaves == set(right_order[1:3])
    first_singles, second_singles = set(left_order[5:]), set(right_order[5:])
    first_signs, second_signs = dict(left[2]), dict(right[2])
    required = set()
    for a, b in BITS:
        x = direction(left[1], first_signs, a, b)
        y = direction(right[1], second_signs, a, b)
        if x is None or y is None:
            required.add((a, b))
            continue
        if not same_leaves:
            if x * y < 0:
                required.add((a, b))
            continue
        if (x > 0) == (y > 0):
            continue
        changes_prepared = (a in prepared) != (b in prepared) or (a in leaves) != (b in leaves)
        changes_parity = ((a in first_singles) != (b in first_singles)
                          and (a in second_singles) != (b in second_singles))
        if changes_prepared or changes_parity:
            required.add((a, b))
    return frozenset(required)


def saved_fourth_scopes():
    """Audit scopes derived at a fixed third, before choosing the fourth."""
    counted = Counter()
    for _, start, (third, fourth), _ in budget_prefixes():
        forks = defaultdict(set)
        for labels, signs in cut_two_supports(start):
            scopes = unordered_comparisons(labels, signs, third)
            if len(scopes) > 5:
                continue
            for _, routed, narrowed in stationary_deletions(labels, signs, third, (), scopes, DELETIONS):
                reference, order = template({v: i for i, v in enumerate(routed) if v not in narrowed})
                if reference == FORK_AND_PAIR:
                    forks[frozenset(order[:5])].add((order, routed, tuple(sorted(narrowed.items()))))
        scopes = set()
        missed = set()
        for group in forks.values():
            for left, right in combinations(group, 2):
                if not odd_fork_overlap(((FORK_AND_PAIR, left[0]), (FORK_AND_PAIR, right[0]))):
                    continue
                scope = fourth_scope(left, right)
                if scope.isdisjoint(fourth) and scope not in missed:
                    transported = []
                    for _, labels, signed in (left, right):
                        signs = dict(signed)
                        routed = stationary_step(labels, signs, fourth)
                        if routed is None:
                            raise ValueError('A fourth outside the scope changes a fork')
                        transported.append(template({v: i for i, v in enumerate(routed) if v not in signs}))
                    if not odd_fork_overlap(transported):
                        raise ValueError('A fourth outside the scope repairs the fork overlap')
                    missed.add(scope)
                scopes.add(scope)
        counted['saved thirds with scopes'] += bool(scopes)
        counted['scopes'] += len(scopes)
        counted['saved fourths excluded'] += bool(missed)
    return counted


def saved_continuations(catalogues):
    counted = Counter()
    for _, start, middle, saved in budget_prefixes():
        third, fourth = middle
        views = set()
        supports = tuple(cut_two_supports(start))
        for labels, signs in supports:
            scopes = unordered_comparisons(labels, signs, third)
            if len(scopes) > 5:
                continue
            narrower = {template({v: i for i, v in enumerate(routed) if v not in fixed})
                        for _, routed, fixed in stationary_deletions(labels, signs, third, fourth, scopes, DELETIONS)}
            if narrower:
                counted['outer pin sets'] += 1
                views.update(narrower)
        if not views:
            continue
        counted['starts with saved cut-four views'] += 1
        counted['distinct placed views'] += len(views)
        mask = sum(BITS[edge] for edge in saved)
        for reference, order in views:
            scope, choices = lift(ALL_NINE, catalogues[reference], order, ambient=WIDTH)
            if all(mask & scope != pattern for pattern, _ in choices):
                counted['saved fifth excluded'] += 1
                break
        if not common_fifth(views, catalogues):
            counted['cut-four continuations excluded'] += 1
            if odd_fork_overlap(views):
                counted['excluded by odd fork overlap'] += 1
            wide_prefix = (*start, *middle)
            count_passes = all(len(restriction_state(wide_prefix, signs)[0]) >= 3
                               for signs in normalized_placements(start[0], WIDTH))
            if count_passes:
                counted['passing the earlier normalized nine-wire cut-four counts'] += 1
            shorter_excludes = any(blind_deletion(labels, signs, third, fourth,
                                                  unordered_comparisons(labels, signs, third))
                                   for labels, signs in supports)
            if shorter_excludes:
                counted['also excluded by the eleven- to thirteen-wire crown rule'] += 1
            elif count_passes:
                counted['passing both earlier tests'] += 1
    return counted


def reference_symmetries():
    """Permute the axes in both crowns, exchange crowns, and take the dual."""
    axes = (1, 2, 4)
    for left, right, exchange, dual in product(permutations(axes), permutations(axes), (0, 1), (False, True)):
        order = dict(zip(PAIR, PAIR[::-1] if dual else PAIR, strict=True))
        for i, permutation_ in enumerate((left, right)):
            target = BLOCKS[i ^ exchange]
            for v in range(1, 7):
                mapped = sum(w for bit, w in zip(axes, permutation_, strict=True) if bit & v)
                order[BLOCKS[i] + v] = target + (7 - mapped if dual else mapped)
        if {(order[b], order[a]) if dual else (order[a], order[b]) for a, b in RELATIONS} != RELATIONS:
            raise ValueError('An orbit map does not preserve the ordered support up to duality')
        yield order


def matchings(free, size, neighbors):
    if size == 0:
        yield ()
        return
    if len(free) < 2 * size:
        return
    a, *rest = free
    yield from matchings(rest, size, neighbors)
    for b in rest:
        if b in neighbors[a]:
            for tail in matchings(tuple(v for v in rest if v != b), size - 1, neighbors):
                yield ((a, b), *tail)


def projected_views(fourth, unused):
    """Use virtual slots for reals paired with outer sentinels."""
    choices = (tuple(v for v in edge if v in PORTS) for edge in fourth)
    for pins in product(*choices):
        if tuple(sorted(pins)) not in DELETION_SET:
            continue
        real_map = dict(zip(unused, unused, strict=True))
        for (a, b), pin in zip(fourth, pins, strict=True):
            real_map[b if pin == a else a] = b if SIGNS[pin] < 0 else a
        yield template(real_map)


def green_perfect_fourths(catalogues):
    """Test every perfect fourth with five effective comparisons on the crowns and pair."""
    legal = green18_legal_edges(green_block_image())
    neighbors = {v: {b for a, b in legal if a == v and b in REAL} for v in REAL}
    symmetries = tuple(reference_symmetries())
    counted = Counter()
    verdicts = {}

    @cache
    def lifts(unused):
        return sum(all(tuple(sorted((p, v))) in legal for p, v in zip(sorted(OUTER), order, strict=True))
                   for order in permutations(unused))

    for fourth in matchings(tuple(sorted(REAL)), 5, neighbors):
        occupied = {v for edge in fourth for v in edge}
        unused = tuple(sorted(REAL - occupied))
        wide = lifts(unused)
        if not wide:
            continue
        verdict = verdicts.get(fourth)
        if verdict is None:
            views = set(projected_views(fourth, unused))
            if not views:
                result = 'no nine-wire views'
            elif common_fifth(views, catalogues):
                result = 'joint fifth exists'
            else:
                result = 'excluded'
            overlap = odd_fork_overlap(views)
            if overlap and result != 'excluded':
                raise ValueError('The odd-overlap rule permits no common matching')
            verdict = result, overlap
            counted[result, 'orbits'] += 1
            for order in symmetries:
                mapped = tuple(sorted(tuple(sorted((order[a], order[b]))) for a, b in fourth))
                verdicts[mapped] = verdict
        result, overlap = verdict
        counted[result, 'projections'] += 1
        counted[result, 'perfect fourths'] += wide
        if overlap:
            counted['odd fork overlap', 'perfect fourths'] += wide
    return counted


def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--saved', action='store_true', help='audit the saved continuations of the two-layer starts')
    mode.add_argument('--scopes', action='store_true', help='audit requirements on the fourth matching')
    args = parser.parse_args()
    with TemporaryDirectory(prefix='green-crown-fifth-') as directory:
        token = compile_token(Path(directory))
        _, pairs, *_ = merge_catalogue(token, 3, jobs=1)
        catalogues = (tuple(pairs), fork_catalogue(token))
    check_fork_overlap(catalogues)
    print('Exact nine-wire catalogue sizes', tuple(map(len, catalogues)))
    if args.saved:
        print(dict(saved_continuations(catalogues)))
    elif args.scopes:
        print(dict(saved_fourth_scopes()))
    else:
        print(dict(green_perfect_fourths(catalogues)))


if __name__ == '__main__':
    main()
