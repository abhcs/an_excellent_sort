"""Replay local first-crossing cuts and reference row components."""

from collections import Counter
from dataclasses import dataclass
import gzip
from itertools import combinations
import json
from pathlib import Path

from late_pair_acceptance import VARIABLES, accepted_ordinary, has_required_contacts, maximal_chain_rows, weight_masks
from pair_chain_components import (
    DEPTH, PAIR, TRACE as EARLIER_TRACE, chain_component, has_anchored_square, necessary_swap_boundaries,
)
from pair_merger_projections import cube_ranks, depth_bound, exchange_domains
from rank_activity import bit_positions
from rank_boundary_cuts import forbidden_rank_intervals


TRACE = Path(__file__).with_name('results') / 'rooted-rank-corridors.json.gz'


def reference_rows(width):
    return sum(1 << ((1 << width) - (1 << count)) for count in range(width + 1))


@dataclass(frozen=True)
class FirstCrossing:
    left: frozenset
    right: frozenset
    pairs: tuple
    alternatives: tuple


def first_crossing(image, width, cut):
    """Require the two carriers to be reachable before the first crossing."""
    reference = (1 << width) - (1 << cut)
    if not image >> reference & 1:
        raise ValueError('The sorted reference row is absent')

    def flip(*wires):
        return reference ^ sum(1 << v for v in wires)

    def component(side, root):
        vertices = {v for v in side if image >> flip(v) & 1}
        if root not in vertices:
            raise ValueError('A neighbor of the sorted reference row is absent')
        neighbors = {v: set() for v in vertices}
        for a, b in combinations(vertices, 2):
            if image >> flip(a, b) & 1:
                neighbors[a].add(b)
                neighbors[b].add(a)
        seen = {root}
        todo = [root]
        while todo:
            new = neighbors[todo.pop()] - seen
            seen.update(new)
            todo.extend(new)
        return frozenset(seen)

    left = component(range(cut), cut - 1)
    right = component(range(cut, width), cut)
    pairs = tuple(sorted((a, b) for a in left for b in right if image >> flip(a, b) & 1))
    if pairs:
        return FirstCrossing(left, right, pairs, ())

    attempts = [(a, b) for a in left for b in range(cut) if b not in left]
    attempts += [(a, b) for a in right for b in range(cut, width) if b not in right]
    attempts += [(a, b) for a in left for b in right]
    missing = {frozenset(row for row in (flip(a), flip(b), flip(a, b)) if not image >> row & 1)
               for a, b in attempts}
    minimal = tuple(sorted(tuple(sorted(term)) for term in missing if not any(other < term for other in missing)))
    return FirstCrossing(left, right, (), minimal)


def connected_rows(image, variables):
    """Keep the component of the sorted row at each weight under cube exchanges."""
    width = len(variables)
    seen = active = image & reference_rows(width)
    edges = []
    for i, j in combinations(range(width), 2):
        a, b = 1 << i, 1 << j
        bases = image & (image >> a) & (image >> b) & (image >> (a + b))
        bases &= ~(variables[i] | variables[j])
        if bases:
            edges.append((bases << a, bases << b, b - a))
    while active:
        next_rows = 0
        for left, right, shift in edges:
            next_rows |= ((active & left) << shift) | ((active & right) >> shift)
        active = next_rows & ~seen
        seen |= active
    return seen


def row_closure(image, variables):
    """Alternate weight components and maximal chains until both are stable."""
    while True:
        kept = maximal_chain_rows(connected_rows(image, variables), variables)
        if kept == image:
            return kept
        image = kept


def closure_frontier(image, closed, variables):
    """Find absent rows at a one-exchange step from a chain of the closure."""
    frontier = 0
    for i, j in combinations(range(len(variables)), 2):
        a, b = 1 << i, 1 << j
        base = closed & (closed >> (a + b)) & ~(variables[i] | variables[j])
        frontier |= ((base & (closed >> a)) << b) | ((base & (closed >> b)) << a)
    return frontier & ~image


def cube_depth(image, weights):
    width = len(weights) - 1
    ranks = tuple(cube_ranks(image, (wire,), weights) for wire in range(width))
    squares = {(a, b): cube_ranks(image, (a, b), weights) for a, b in combinations(range(width), 2)}
    return depth_bound(exchange_domains(ranks, squares)), squares


def check_exchange_corridors(width, depth, squares):
    """Check the uncoupled necessary four-real moves from each reference rank."""
    moves = [0] * width
    for (a, b), mask in squares.items():
        moves[a] |= mask
        moves[b] |= mask
    for lo, hi in forbidden_rank_intervals(width, depth):
        for wire in range(lo, hi):
            if not any(all(moves[wire] >> rank & 1 for rank in range(min(wire, end), max(wire, end)))
                       for end in (lo - 1, hi) if 0 <= end < width):
                raise ValueError('An ending lacks an exchange before the rooted test')


def replay():
    with gzip.open(TRACE, 'rt') as stream:
        records = json.load(stream)
    if len(records) != 24:
        raise ValueError('The bounded trace must contain 24 candidate endings')
    with gzip.open(EARLIER_TRACE, 'rt') as stream:
        earlier = [sum(1 << row for row in record['frontier']) for record in json.load(stream)]
    weights = weight_masks()
    width = len(VARIABLES)
    reference = reference_rows(width)
    boundaries = necessary_swap_boundaries(width, DEPTH)
    prior = []
    rows = set()
    depths = Counter()
    saved_cuts = Counter()
    closure_choices = set()
    for step, record in enumerate(records):
        tail = tuple(tuple(map(tuple, layer)) for layer in record['layers'])
        if len(tail) != DEPTH or not has_required_contacts(tail, PAIR):
            raise ValueError('An ending lacks the two late contact conditions')
        image = accepted_ordinary(tail, PAIR)
        if image & reference != reference:
            raise ValueError('The proposed ending does not merge the reference runs')
        if not all(image & cut for cut in earlier):
            raise ValueError('The ending already fails an earlier frontier test')
        if not all(any(image & term == term for term in cut) for cut in prior):
            raise ValueError('An earlier disjunction already excluded a recorded ending')
        if not all(has_anchored_square(image, width, c) for c in boundaries):
            raise ValueError('An ending lacks a global square')
        raw_depth, squares = cube_depth(image, weights)
        check_exchange_corridors(width, DEPTH, squares)

        failures = {}
        for cut in sorted(boundaries):
            crossing = first_crossing(image, width, cut)
            if not crossing.pairs:
                failures[cut] = crossing.alternatives
        if not failures:
            component = chain_component(image, VARIABLES)
            if component.depth_bound <= DEPTH and boundaries <= component.swap_boundaries:
                raise ValueError('The full component no longer excludes an ending')
            failures['component'] = tuple((row,) for row in sorted(component.frontier))
        expected = tuple((cut, tuple(map(tuple, terms))) for cut, terms in record['cuts'])
        if tuple(failures.items()) != expected:
            raise ValueError(f'The recorded alternatives differ at step {step}')
        for cut, alternatives in failures.items():
            if not alternatives:
                raise ValueError('The replay recorded a vacuous refinement')
            saved_cuts[cut] += 1
            rows.update(row for term in alternatives for row in term)
            prior.append(tuple(sum(1 << row for row in term) for term in alternatives))

        closed = row_closure(image, VARIABLES)
        reduced_depth, _ = cube_depth(closed, weights)
        if reduced_depth <= DEPTH:
            raise ValueError('The row closure no longer excludes an ending')
        frontier = closure_frontier(image, closed, VARIABLES)
        if not frontier:
            raise ValueError('No frontier was found for an impossible closure')
        closure_choices.update(bit_positions(frontier))
        depths[raw_depth, reduced_depth] += 1
        if step == 0:
            if (set(failures), image.bit_count(), closed.bit_count()) != ({5, 7}, 408, 45):
                raise ValueError('The first witness no longer separates the tests')
            for c in (5, 7):
                graph = first_crossing(image, width, c)
                print(f'Cut {c} reaches only {sorted(graph.left)} and {sorted(graph.right)} before crossing.')
        if step == 4 and (set(failures), image.bit_count(), closed.bit_count()) != ({'component'}, 572, 73):
            raise ValueError('The first ending passing all rooted tests changed')

    print(f'Checked {len(records)} distinct refinement steps using {len(rows)} rows.')
    print(f'Checked disjunctions by source {dict(saved_cuts)}.')
    print(f'Ordinary preparation depth before and after row closure {dict(sorted(depths.items()))}.')
    print(f'The row closures yield alternative refinements using {len(closure_choices)} rows.')


if __name__ == '__main__':
    replay()
