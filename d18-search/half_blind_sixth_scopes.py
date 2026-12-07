"""Join sixth-matching requirements from the four-layer preparation bound."""

from argparse import ArgumentParser
from collections import Counter
from functools import cache
from itertools import combinations
from pathlib import Path
from tempfile import TemporaryDirectory

from component_clauses import crossing_clauses
from d17_cut_four import unordered_pairs
from diamond_block_replay import compile_token
from four_layer_preparation import minimum_four_layer_comparisons, replay_bounds
from nine_wire_prefix_cover import WIDTH, budget_prefixes, normalized_placements
from prefix_compression import restriction_state
from preparation_comparisons import effective_edges, minimal_scopes
from r0381_obligation_cover import fastcore
from signed_fourth_cover import BITS, edges_in
from two_layer_cover import half_blind_family
from wide_fourth_catalogue import save_results


EDGE_PAIRS = tuple(BITS)


@cache
def matching_graph(width):
    pairs = EDGE_PAIRS if width == WIDTH else tuple(combinations(range(width), 2))
    incident = [0] * width
    for i, (a, b) in enumerate(pairs):
        incident[a] |= 1 << i
        incident[b] |= 1 << i
    return pairs, tuple(incident[a] | incident[b] for a, b in pairs)


def scoped_matching(legal, requirements, *, width=WIDTH):
    """Find one matching satisfying every scope quota, or exhaust the choices."""
    pairs, conflicts = matching_graph(width)
    requirements = minimal_scopes(requirements)
    patterns = tuple(scope for scope, _ in requirements)
    covering = tuple(tuple(i for i, scope in enumerate(patterns) if scope >> edge & 1)
                     for edge in range(len(pairs)))

    @cache
    def search(available, needs):
        selected = None
        best = float('inf')
        for scope, need in zip(patterns, needs, strict=True):
            if not need:
                continue
            viable = scope & available
            count = viable.bit_count()
            if count < need:
                return None
            if count / need < best:
                selected, best = viable, count / need
        if selected is None:
            return 0
        choices = sorted(edges_in(selected), key=lambda edge: -sum(needs[i] > 0 for i in covering[edge]))
        for edge in choices:
            # Partition completions by their first chosen edge from this scope.
            available ^= 1 << edge
            child = list(needs)
            for i in covering[edge]:
                child[i] = max(0, child[i] - 1)
            found = search(available & ~conflicts[edge], tuple(child))
            if found is not None:
                return found | (1 << edge)
        return None

    found = search(legal, tuple(need for _, need in requirements))
    search.cache_clear()
    if found is not None:
        used = {wire for e in edges_in(found) for wire in pairs[e]}
        if (found & ~legal or len(used) != 2 * found.bit_count()
                or any((scope & found).bit_count() < need for scope, need in requirements)):
            raise ValueError('The shared matching does not meet the scoped requirements')
    return found


def component_scopes(gates, tracks, reals, active):
    """Use the two-component bound after discarding fixed routes."""
    blocks = [{track} for track in reals]
    for a, b in gates:
        first = next(block for block in blocks if a in block)
        second = next(block for block in blocks if b in block)
        if first is not second:
            first.update(second)
            blocks.remove(second)
    if len(blocks) < 3:
        return ()
    physical = {track: i for i, track in enumerate(tracks)}
    masks = tuple(sorted(sum(1 << physical[track] for track in block) for block in blocks))
    return tuple((sum(BITS[edge] for edge in clause if edge in active), 1)
                 for clause in crossing_clauses(WIDTH, masks))


def comparison_scope(prefix, signs, active):
    gates, tracks, values = restriction_state(prefix, signs)
    need = minimum_four_layer_comparisons(len(values)) - len(gates)
    if need <= 0:
        return gates, tracks, values, None
    columns = tuple(values.get(track) for track in tracks)
    scope = sum(BITS[edge] for edge in effective_edges(columns) if edge in active)
    return gates, tracks, values, (scope, need)


def sixth_scopes(start, prefix, *, release_one=False, full_nine=False):
    active = unordered_pairs(WIDTH, fastcore.outputs(WIDTH, prefix))
    legal = sum(BITS[edge] for edge in active)
    old = set()
    new = set()
    wider = set()
    placements = (normalized_placements(start[0], WIDTH) if full_nine
                  else half_blind_family(WIDTH, start).values())
    for signs in placements:
        gates, tracks, values, requirement = comparison_scope(prefix, signs, active)
        if requirement is not None:
            scope, need = requirement
            new.add(requirement)
            if need > 1:
                old.add((scope, need - 1))
        old.update(component_scopes(gates, tracks, values, active))
        if full_nine:
            continue
        for wire in values:
            for sign in (-1, 1):
                current = (*signs[:wire], sign, *signs[wire + 1:])
                _, _, _, requirement = comparison_scope(prefix, current, active)
                if requirement is not None:
                    old.add(requirement)
        if release_one:
            wider.update((*signs[:wire], 0, *signs[wire + 1:])
                         for wire, sign in enumerate(signs) if sign)
    for signs in wider:
        _, _, _, requirement = comparison_scope(prefix, signs, active)
        if requirement is None:
            continue
        scope, need = requirement
        new.add(requirement)
        if need > 1:
            old.add((scope, need - 1))
    return legal, old, old | new


def earlier_count_failure(start, prefix):
    for signs in normalized_placements(start[0], WIDTH):
        gates, _, _ = restriction_state(prefix, signs)
        if len(gates) < 7:
            return dict(signs=signs, retained=len(gates))
    return None


def census(*, release_one=False, full_nine=False):
    rows = []
    for case, start, middle, fifth in budget_prefixes():
        prefix = (*start, *middle, fifth)
        if full_nine:
            failure = earlier_count_failure(start, prefix)
            if failure is not None:
                rows.append(dict(case=case, before=False, after=False, matching=None, fifth_count=failure))
                continue
        legal, old, new = sixth_scopes(start, prefix, release_one=release_one, full_nine=full_nine)
        after = scoped_matching(legal, new)
        before = scoped_matching(legal, old) if after is None else after
        row = dict(case=case, before=before is not None, after=after is not None,
                   matching=None if after is None else tuple(EDGE_PAIRS[e] for e in edges_in(after)))
        if full_nine:
            row.update(fifth_count=None, previous_matching=None if before is None else
                       tuple(EDGE_PAIRS[e] for e in edges_in(before)))
        rows.append(row)
        if len(rows) % 30 == 0:
            print(len(rows), dict(Counter((row['before'], row['after']) for row in rows)), flush=True)
    print(dict(Counter((row['before'], row['after']) for row in rows)), flush=True)
    return rows


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--replay-cache', type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--release-one', action='store_true', help='also use ten-real restrictions')
    mode.add_argument('--full-nine', action='store_true', help='check every one-sentinel-per-first-pair view')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix='d18-half-blind-sixth-') as temporary:
        proof = replay_bounds(compile_token(Path(temporary), replay_cache=args.replay_cache))
    rows = census(release_one=args.release_one, full_nine=args.full_nine)
    if args.output:
        save_results(args.output, dict(proof=proof, census=rows))


if __name__ == '__main__':
    main()
