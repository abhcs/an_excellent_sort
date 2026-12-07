"""Reuse two-matching obstructions keyed only by three real supports."""

from argparse import ArgumentParser
from collections import Counter
from itertools import combinations, combinations_with_replacement, product
from pathlib import Path

from consecutive_matching_budgets import View, pair_budget_check
from nine_wire_prefix_cover import WIDTH, budget_prefixes, normalized_placements
from prefix_compression import restriction_state
from preparation_comparisons import effective_edges
from replay_fourth_frontier import check_archive_coverage
from signed_fourth_cover import BITS
from sparse_third_projections import read_records
from two_layer_cover import type_step
from wide_fourth_catalogue import save_results


TIGHT = {9: (3, 4, 8), 10: (4, 5, 9)}


def three_support_key(supports):
    """Record the common intersection and each opposite exclusive pair count."""
    a, b, c = supports
    common = (a & b & c).bit_count()
    rows = ((a.bit_count(), (b & c).bit_count() - common),
            (b.bit_count(), (a & c).bit_count() - common),
            (c.bit_count(), (a & b).bit_count() - common))
    return common, tuple(sorted(rows))


def populations(width, key):
    common, rows = key
    double = sum(count for _, count in rows)
    result = [0] * 8
    result[7] = common
    for i, (reals, opposite) in enumerate(rows):
        result[1 << i] = reals - common - double + opposite
        result[7 ^ (1 << i)] = opposite
    result[0] = width - sum(result)
    return tuple(result)


def catalogue(width):
    """Exhaust the unlabelled triple-support patterns at the tight quotas."""
    checked = set()
    blocked = {}
    tally = Counter()
    for reals in combinations_with_replacement(TIGHT, 3):
        for common in range(min(reals) + 1):
            pairs = [range(min(reals[j] for j in range(3) if i != j) - common + 1) for i in range(3)]
            for opposite in product(*pairs):
                key = common, tuple(sorted(zip(reals, opposite, strict=True)))
                if key in checked:
                    continue
                sizes = populations(width, key)
                if min(sizes) < 0:
                    continue
                checked.add(key)
                columns = tuple(code for code, size in enumerate(sizes) for _ in range(size))
                views = [View(tuple(int(not (code >> i & 1)) for code in columns), *TIGHT[r][1:])
                         for i, (r, _) in enumerate(key[1])]
                outcome = pair_budget_check(views, free_routing=True)['outcome']
                tally[reals, outcome] += 1
                if outcome in ('first matching', 'both matchings'):
                    blocked[key] = outcome
    return blocked, tally


def cut_three(prefix, *, release_one):
    """Prepare the signed restrictions once for a whole fourth frontier."""
    placements = set(normalized_placements(prefix[0], WIDTH))
    if release_one:
        placements |= {(*signs[:v], 0, *signs[v + 1:]) for signs in placements
                       for v, sign in enumerate(signs) if sign}
    rows = set()
    for signs in placements:
        gates, tracks, values = restriction_state(prefix, signs)
        required = TIGHT[len(values)][0]
        if len(gates) <= required:
            types = tuple(signs[track] for track in tracks)
            edges = effective_edges(tuple(values.get(track) for track in tracks))
            rows.add((types, required - len(gates), sum(BITS[edge] for edge in edges)))
    return tuple(sorted(rows))


def fourth_supports(rows, fourth):
    mask = sum(BITS[edge] for edge in fourth)
    supports = set()
    earlier = False
    for types, needed, effective in rows:
        used = (mask & effective).bit_count()
        if used < needed:
            earlier = True
        elif used == needed:
            routed = type_step(types, fourth)
            supports.add(sum(1 << v for v, sign in enumerate(routed) if not sign))
    return earlier, tuple(sorted(supports))


def obstruction(blocked, supports):
    for triple in combinations(supports, 3):
        key = three_support_key(triple)
        verdict = blocked.get(key)
        if verdict == 'both matchings':
            return key, triple
    return None


def inspect_fourths(blocked, prefix, fourths, release_one):
    rows = cut_three(prefix, release_one=release_one)
    counts = Counter()
    hits = []
    for fourth in fourths:
        earlier, supports = fourth_supports(rows, fourth)
        proof = obstruction(blocked, supports)
        counts['fourths'] += 1
        counts['earlier comparison count'] += earlier
        if proof is not None:
            counts['triple obstruction'] += 1
            if not earlier:
                counts['triple obstruction after count'] += 1
            key, triple = proof
            hits.append(dict(fourth=fourth, key=key, supports=triple, earlier_count=earlier))
    return dict(counts=counts, hits=hits)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path)
    parser.add_argument('--release-one', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    blocked, tally = catalogue(WIDTH)
    for reals, verdict in sorted(tally):
        print(reals, verdict, tally[reals, verdict], flush=True)
    cases = {name: (start, middle) for name, start, middle, _ in budget_prefixes()}
    report = dict(catalogue=sorted((key, verdict) for key, verdict in blocked.items()),
                  tally=[[reals, verdict, number] for (reals, verdict), number in sorted(tally.items())])
    if args.archive:
        manifest = read_records(args.archive)
        start, _ = cases[manifest['case']]
        third = tuple(map(tuple, manifest['third']))
        fourths = check_archive_coverage(manifest, args.archive.parent)
        result = inspect_fourths(blocked, (*start, third), sorted(fourths), args.release_one)
        print(manifest['case'], dict(result['counts']), flush=True)
        report['archive'] = dict(case=manifest['case'], third=third, **result)
    else:
        report['saved_pairs'] = {}
        for case, (start, (third, fourth)) in cases.items():
            result = inspect_fourths(blocked, (*start, third), (fourth,), args.release_one)
            report['saved_pairs'][case] = result
        counts = Counter()
        for result in report['saved_pairs'].values():
            counts.update(result['counts'])
        print(dict(counts), flush=True)
    if args.output:
        save_results(args.output, report)


if __name__ == '__main__':
    main()
