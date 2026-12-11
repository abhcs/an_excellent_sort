"""Place two six-port crowns and a sorted pair at D(18) cut two."""

from collections import Counter
from functools import cache
from itertools import combinations

from green_crown_descent import CROWNS, PAIR, PORTS, SIGNS
from nine_wire_prefix_cover import WIDTH, budget_prefixes, normalized_placements
from prefix_compression import restriction_state


REAL = PORTS | set(PAIR)
RELATIONS = CROWNS | {PAIR}
ROLES = {**SIGNS, PAIR[0]: -1, PAIR[1]: 1}
OUTER = frozenset(range(WIDTH)) - REAL
DELETIONS = tuple(pins for size in (1, 2, 3) for pins in combinations(sorted(PORTS), size)
                  if all(edge not in CROWNS for edge in combinations(pins, 2)))


@cache
def path_embeddings(roles, cycle):
    """Embed a source path or cycle in the two crowns and the pair."""
    orders = []

    def extend(placed, free):
        if len(placed) == len(roles):
            if not cycle or tuple(sorted((placed[0], placed[-1]))) in RELATIONS:
                orders.append(placed)
            return
        role = roles[len(placed)]
        for v in sorted(free):
            if role and ROLES[v] != role:
                continue
            if placed and tuple(sorted((v, placed[-1]))) not in RELATIONS:
                continue
            extend((*placed, v), free - {v})

    if len(roles) <= 6:
        extend((), REAL)
    return tuple(orders)


def comparison_components(first, second, real):
    graph = {v: [] for v in real}
    roles = {v: sign for a, b in first if a in real and b in real for v, sign in ((a, -1), (b, 1))}
    for a, b in (*first, *second):
        if a in real and b in real:
            graph[a].append(b)
            graph[b].append(a)
    todo = set(graph)
    parts = []
    while todo:
        start = min(todo, key=lambda v: (len(graph[v]), v))
        path = [start]
        cycle = len(graph[start]) == 2
        options = graph[start]
        while options:
            path.append(options[0])
            if len(path) > 6:
                return None
            options = [v for v in graph[path[-1]] if v not in path]
        shape = tuple(roles.get(v, 0) for v in path), cycle
        if not path_embeddings(*shape):
            return None
        parts.append((shape, tuple(path)))
        todo.difference_update(path)
    return tuple(sorted(parts))


@cache
def packing(shapes, free):
    if not shapes:
        return ()
    for placement in path_embeddings(*shapes[0]):
        if free.issuperset(placement):
            rest = packing(shapes[1:], free.difference(placement))
            if rest is not None:
                return placement, *rest
    return None


def unordered(left, right, signs):
    return left not in signs and right not in signs and tuple(sorted((left, right))) not in RELATIONS


def stationary_step(labels, signs, layer):
    """Transport the labels when the matching is ordered on the support."""
    routed = list(labels)
    for a, b in layer:
        left, right = labels[a], labels[b]
        if unordered(left, right, signs):
            return None
        if left in signs or right in signs:
            swap = signs.get(left, 0) > signs.get(right, 0)
        else:
            swap = left > right
        if swap:
            routed[a], routed[b] = right, left
    return tuple(routed)


def placed_support(start, pins, parts, placements):
    """Verify a permutation of the signed support through both matchings."""
    mapped = dict(zip(pins, sorted(OUTER), strict=True))
    lower = {a for a, _ in start[0]}
    signs = {mapped[v]: -2 if v in lower else 2 for v in pins}
    for (_, path), placed in zip(parts, placements, strict=True):
        mapped.update(zip(path, placed, strict=True))
    labels = tuple(mapped[v] for v in range(WIDTH))
    for layer in start:
        labels = stationary_step(labels, signs, layer)
        if labels is None:
            raise ValueError('A start comparison changes the support')
    return labels, signs


def cut_two_supports(start):
    """Yield one checked support for each usable set of outer pins."""
    for pins in combinations(range(WIDTH), 4):
        parts = comparison_components(*start, set(range(WIDTH)) - set(pins))
        if parts is None:
            continue
        placements = packing(tuple(shape for shape, _ in parts), REAL)
        if placements is not None:
            yield placed_support(start, pins, parts, placements)


def unordered_comparisons(labels, signs, layer):
    return tuple((labels[a], labels[b]) for a, b in layer if unordered(labels[a], labels[b], signs))


def stationary_deletions(labels, signs, third, fourth, scopes, candidates):
    """Route the signed children that blind both matchings."""
    for pins in candidates:
        if any(a not in pins and b not in pins for a, b in scopes):
            continue
        narrowed = signs | {v: SIGNS[v] for v in pins}
        routed = stationary_step(labels, narrowed, third)
        if routed is None:
            raise ValueError('The selected pins do not blind layer three')
        routed = stationary_step(routed, narrowed, fourth)
        if routed is not None:
            yield pins, routed, narrowed


def blind_deletion(labels, signs, third, fourth, scopes):
    """Find a narrower support preserved by both middle matchings."""
    if len(scopes) > 3:
        return None
    witness = next(stationary_deletions(labels, signs, third, fourth, scopes, DELETIONS), None)
    return None if witness is None else witness[0]


def audit():
    totals = Counter()
    for _, start, middle, _ in budget_prefixes():
        flags = set()
        for labels, signs in cut_two_supports(start):
            third, fourth = middle
            scopes = unordered_comparisons(labels, signs, third)
            flags.add('starts with a cut-two placement')
            totals['cut-two pin sets'] += 1
            if not scopes:
                flags.add('saved thirds preserving a placement')
                totals['pin sets surviving the saved third'] += 1
            deletion = blind_deletion(labels, signs, third, fourth, scopes)
            if deletion is not None:
                flags.add('saved continuations excluded')
                totals['pin sets excluding the saved continuation', len(deletion)] += 1
        if 'saved continuations excluded' in flags:
            prefix = (*start, *middle)
            if all(len(restriction_state(prefix, signs)[0]) >= 3
                   for signs in normalized_placements(start[0], WIDTH)):
                flags.add('exclusions passing all normalized nine-wire cut-four counts')
        totals.update(flags)
    return totals


if __name__ == '__main__':
    print(dict(audit()))
