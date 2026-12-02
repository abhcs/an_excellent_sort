"""Count rank-gap exclusions and generate endings for the three-layer envelope."""

from argparse import ArgumentParser
from functools import cache
from itertools import combinations, permutations, product
from math import factorial, perm, prod

from rank_activity import bit_positions
from two_layer_topology import adjacent_matchings, matching_blocks


def rank_intervals(width, suffix):
    """Return the first and last reachable output ranks at each suffix input."""
    spans = [(wire, wire) for wire in range(width)]
    for layer in reversed(suffix):
        for a, b in layer:
            lo = min(spans[a][0], spans[b][0])
            hi = max(spans[a][1], spans[b][1])
            spans[a] = spans[b] = (lo, hi)
    return spans


def allows_edge(spans, a, b):
    """Can a standard nonredundant comparison precede these rank intervals?"""
    return spans[a][1] + 1 >= spans[b][0]


def next_layer_requirements(width, image):
    """Return the inversion-crossing quotas for the first of four layers."""
    full = (1 << width) - 1
    requirements = set()
    for row in image:
        for cut in range(1, width):
            left = (1 << cut) - 1
            ones, zeros = row & left, (~row) & (full ^ left)
            a, b = ones.bit_count(), zeros.bit_count()
            need = min(a, b, (a + b - 7) // 2)
            if need > 0:
                requirements.add((ones, zeros, need))
    return tuple(sorted(
        rule for rule in requirements
        if not any(other != rule and other[0] & ~rule[0] == other[1] & ~rule[1] == 0
                   and other[2] >= rule[2] for other in requirements)
    ))


def count_next_layer_matchings(width, edges, requirements):
    """Count labelled matchings on an allowed graph, subject to the given quotas."""
    graph = [0] * width
    covers = {}
    for a, b in edges:
        graph[a] |= 1 << b
        covers[a, b] = frozenset(i for i, (ones, zeros, _) in enumerate(requirements)
                                 if (ones >> a & 1) and (zeros >> b & 1))

    @cache
    def count(free, remaining):
        for i, need in remaining:
            ones, zeros, _ = requirements[i]
            if min((ones & free).bit_count(), (zeros & free).bit_count()) < need:
                return 0
        if not free:
            return 1
        a = (free & -free).bit_length() - 1
        rest = free ^ (1 << a)
        total = count(rest, remaining)
        for b in bit_positions(graph[a] & rest):
            hit = covers[a, b]
            reduced = tuple((i, need - (i in hit)) for i, need in remaining
                            if need > 1 or i not in hit)
            total += count(rest ^ (1 << b), reduced)
        return total

    initial = tuple((i, need) for i, (_, _, need) in enumerate(requirements))
    full = (1 << width) - 1
    return count(full, ()), count(full, initial)


@cache
def crossing_counts(sizes, isolated_pair_rule):
    def extend(index, left_count, left_free):
        size = sizes[index]
        last = index + 1 == len(sizes)
        cap = 0 if last else min(size - left_count, sizes[index + 1])
        neighbors_single = ((index > 0 and sizes[index - 1] == 1)
                            or (not last and sizes[index + 1] == 1))
        for right_count in range(cap + 1):
            free = left_count + right_count < size
            if free and left_free:
                continue
            if isolated_pair_rule and size == 2 and neighbors_single and not (left_count or right_count):
                continue
            if last:
                yield ()
            else:
                for tail in extend(index + 1, right_count, free):
                    yield (right_count, *tail)

    return tuple(extend(0, 0, False))


def ending_patterns(width, *, isolated_pair_rule):
    for final in adjacent_matchings(width):
        blocks, _ = matching_blocks(width, final)
        sizes = tuple(map(len, blocks))
        if any(a == b == 1 for a, b in zip(sizes, sizes[1:])):
            continue
        for crossings in crossing_counts(sizes, isolated_pair_rule):
            yield final, blocks, crossings


def penultimate_layers(blocks, crossings):
    allocations = []
    for block, left, right in zip(blocks, (0, *crossings), (*crossings, 0), strict=True):
        # Fix the order at the left end of a double crossing. Permuting its
        # two matched ports at the right end still gives both pairings.
        allocations.append(tuple((p[:left], p[left:]) for p in permutations(block, left + right)
                                 if right < 2 or p[-2] < p[-1]))
    for allocation in product(*allocations):
        yield tuple((a, b) for (_, right), (left, _) in zip(allocation, allocation[1:])
                    for a, b in zip(right, left, strict=True))


def census(width):
    endings = candidates = removed = affected = internal = 0
    for final, blocks, crossings in ending_patterns(width, isolated_pair_rule=True):
        multiplicity = prod(perm(len(block), left + right)
                            for block, left, right in zip(blocks, (0, *crossings), (*crossings, 0), strict=True))
        multiplicity //= prod(map(factorial, crossings))
        penultimate = next(penultimate_layers(blocks, crossings))
        spans = rank_intervals(width, (penultimate, final))
        component = []
        number = 0
        for block, crossing in zip(blocks, (0, *crossings), strict=True):
            number += crossing == 0
            component.extend([number] * len(block))
        endings += multiplicity
        reduced = False
        for a, b in combinations(range(width), 2):
            if component[b] > component[a] + 1:
                continue
            candidates += multiplicity
            if not allows_edge(spans, a, b):
                reduced = True
                removed += multiplicity
                if component[a] == component[b]:
                    internal += multiplicity
        if reduced:
            affected += multiplicity
    return dict(width=width, endings=endings, candidates=candidates, removed=removed,
                affected=affected, removed_inside_one_block=internal)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('width', type=int)
    parser.add_argument('--emit-endings', action='store_true',
                        help='emit endings for the envelope, omitting the isolated-pair condition')
    args = parser.parse_args()
    if args.width < 1:
        parser.error('width must be positive')
    if args.emit_endings:
        for final, blocks, crossings in ending_patterns(args.width, isolated_pair_rule=False):
            for penultimate in penultimate_layers(blocks, crossings):
                print(len(penultimate), len(final), *(v for edge in (*penultimate, *final) for v in edge))
    else:
        print(census(args.width))


if __name__ == '__main__':
    main()
