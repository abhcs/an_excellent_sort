"""Recognize four signed nine-wire views that force a repeated middle comparator."""

from argparse import ArgumentParser
from collections import Counter
from functools import cache, lru_cache
from itertools import combinations

from consecutive_budget_guards import tight_placements
from consecutive_matching_budgets import budgets, pair_budget_check
from crown_alternative_continuations import read_receipts
from effective_rank_prefix import row_columns
from green_crown_descent import matching_counter
from nine_wire_prefix_cover import WIDTH, budget_prefixes
from prefix_compression import restriction_state
from preparation_comparisons import effective_edges
from preparation_image_cover import fastcore
from preparation_omissions import family_counts, proof_family, transport_scope, transported_thirds
from signed_fourth_cover import BITS, edges_in
from ten_wire_peak_scopes import PeakView


def membership_profile(distinguished):
    """Return the required populations of the four support-membership bits."""
    return {0: 7, 1 << distinguished: 1, 15: 5,
            **{15 ^ (1 << i): 1 + (i == distinguished) for i in range(4)}}


PROFILES = tuple(membership_profile(i) for i in range(4))
EDGES = tuple(BITS)
ENDPOINTS = tuple((1 << a) | (1 << b) for a, b in EDGES)


def repeated_pair(supports):
    """Find four supports with the forced-repetition profile."""
    for core in combinations(sorted(set(supports)), 4):
        membership = tuple(sum(1 << i for i, support in enumerate(core) if support >> wire & 1)
                           for wire in range(WIDTH))
        populations = Counter(membership)
        for i, profile in enumerate(PROFILES):
            if populations == profile:
                pair = tuple(wire for wire, code in enumerate(membership) if code == 15 ^ (1 << i))
                return core, pair
    return None


def verify_profile():
    """Replay the one membership profile, allowing independent sentinel routing."""
    membership = tuple(code for code, count in PROFILES[0].items() for _ in range(count))
    typed = {tuple(0 if code >> i & 1 else -1 for code in membership): 3 for i in range(4)}
    if pair_budget_check(budgets(typed), free_routing=True)['outcome'] != 'both matchings':
        raise ValueError('The four supports did not force a two-matching obstruction')


def fourth_projection(prefix, placements):
    """Fix only the fourth comparisons that can change counts or populations."""
    before, seed = prefix[:3], prefix[3]
    image = fastcore.outputs(WIDTH, before)
    active = frozenset(fastcore.nonredundant(WIDTH, image))
    nonredundant = tuple(edge for edge in seed if edge in active)
    views = []
    for signs in placements:
        if nonredundant != seed:
            full_gates, full_tracks, full_values = restriction_state(prefix, signs)
            kept_gates, kept_tracks, kept_values = restriction_state((*before, nonredundant), signs)
            if (len(full_gates) != len(kept_gates)
                    or tuple(v in full_values for v in full_tracks)
                    != tuple(v in kept_values for v in kept_tracks)):
                raise ValueError('Removing redundant comparisons changed the signed view')
        gates, tracks, values = restriction_state(before, signs)
        columns = tuple(values.get(track) for track in tracks)
        real = sum(1 << wire for wire, column in enumerate(columns) if column is not None)
        crossing_edges = [(a, b) for a, b in active if (real >> a ^ real >> b) & 1]
        crossing = sum(BITS[edge] for edge in crossing_edges)
        swaps = sum(BITS[a, b] for a, b in crossing_edges if signs[tracks[a]] > signs[tracks[b]])
        scope = sum(BITS[edge] for edge in effective_edges(columns) if edge in active)
        views.append(PeakView(real, crossing, swaps, scope, 3 - len(gates)))
    required = sum(BITS[edge] for edge in nonredundant)
    return active, *proof_family(views, required)


def transported_counts(start, seed, placements, scope, pattern):
    """Count legal fourths after transporting the proof to compatible thirds."""
    image = fastcore.outputs(WIDTH, start)
    packed = row_columns(WIDTH, image)
    required = tuple(edges_in(pattern))
    used = sum(ENDPOINTS[index] for index in required)
    free = ((1 << WIDTH) - 1) ^ used
    idle_pairs = tuple(ends for ends in ENDPOINTS if not ends & used)
    optional = tuple(index for index, ends in enumerate(ENDPOINTS)
                     if not (scope >> index & 1 or ends & used))

    @cache
    def column(wire, mate):
        if wire == mate:
            return packed[wire]
        if wire < mate:
            return packed[wire] & packed[mate]
        return packed[wire] | packed[mate]

    @lru_cache(maxsize=150_000)
    def inverted(a, b, mate_a, mate_b):
        return bool(column(a, mate_a) & ~column(b, mate_b))

    @lru_cache(maxsize=8_192)
    def fourths(available):
        perfect = matching_counter((EDGES[index] for index in edges_in(available)), perfect=True)
        # A size-eight fourth has exactly two idle wires in the original graph.
        counts = sum(perfect(free ^ idle) for idle in idle_pairs), perfect(free)
        perfect.cache_clear()
        return counts

    def projected_graph(third, order):
        mates = list(range(WIDTH))
        for a, b in third:
            mates[a], mates[b] = b, a

        def legal(index):
            a, b = EDGES[index]
            left, right = sorted((order[a], order[b]))
            return inverted(left, right, mates[left], mates[right])

        if all(map(legal, required)):
            return sum(1 << index for index in optional if legal(index))
        return None

    totals = Counter()
    for size in (8, 9):
        for third, order in transported_thirds(start, seed, placements, size):
            totals[size] += 1
            available = projected_graph(third, order)
            if available is None:
                continue
            for fourth_size, count in enumerate(fourths(available), start=8):
                totals[size, fourth_size] += count
    return totals


def saved_prefixes():
    """Read the fixed four-layer prefixes from both checked archives."""
    starts = {}
    for case, start, middle, _ in budget_prefixes():
        starts[case] = start
        yield case, (*start, *middle), 'count witness'
    for case, (third, fourth, _, _), _ in read_receipts()['witnesses']:
        middle = tuple(tuple(map(tuple, layer)) for layer in (third, fourth))
        yield case, (*starts[case], *middle), 'crown witness'


def tight_supports(prefix):
    supports = {}
    for types, signs in tight_placements(prefix).items():
        support = sum(1 << wire for wire, sign in enumerate(types) if sign == 0)
        supports.setdefault(support, signs)
    return supports


def audit(*, transport=False):
    """Check the saved prefixes and transfer the proof to their fourth families."""
    verify_profile()
    tally = Counter()
    covered_thirds = set()
    transported_domains = {}
    for case, prefix, source in saved_prefixes():
        middle = prefix[2:]
        tally[source, 'tested'] += 1
        supports = tight_supports(prefix)
        witness = repeated_pair(supports)
        if witness is None:
            continue
        tally[source, 'closed'] += 1
        core, pair = witness
        third = case, frozenset(middle[0])
        if third in covered_thirds:
            raise ValueError('Overlapping fourth families require a joint count')
        covered_thirds.add(third)
        placements = tuple(supports[support] for support in core)
        active, scope, pattern = fourth_projection(prefix, placements)
        counts = family_counts(active, scope, pattern)
        tally['fourths', 'size 8'] += counts[8]
        tally['fourths', 'size 9'] += counts[9]
        print(f'{case} {source}: forced pair {pair}, fourths of sizes 8 and 9: {counts[8:10]}',
              flush=True)
        if transport:
            third_scope, _ = transport_scope(prefix[:2], placements)
            third_pattern = sum(BITS[edge] for edge in middle[0]) & third_scope
            domains = transported_domains.setdefault(case, [])
            if any(not ((previous_pattern ^ third_pattern) & previous_scope & third_scope)
                   for previous_scope, previous_pattern in domains):
                raise ValueError('Overlapping third families require a joint count')
            domains.append((third_scope, third_pattern))
            transported = transported_counts(prefix[:2], middle[0], placements, scope, pattern)
            for size in (8, 9):
                tally['transported thirds', f'size {size}'] += transported[size]
                for fourth_size in (8, 9):
                    tally['transported pairs', f'sizes {size} and {fourth_size}'] += (
                        transported[size, fourth_size])
            print(f'{case} {source} transported: {dict(transported)}', flush=True)
    return tally


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--transport', action='store_true',
                        help='count the fourth families across compatible dense thirds')
    args = parser.parse_args()
    for (source, outcome), count in audit(transport=args.transport).items():
        print(f'{source} {outcome}: {count}')


if __name__ == '__main__':
    main()
