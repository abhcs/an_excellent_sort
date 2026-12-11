"""Recognize four signed nine-wire views that force a repeated middle comparator."""

from collections import Counter
from itertools import combinations

from consecutive_budget_guards import tight_placements
from consecutive_matching_budgets import budgets, pair_budget_check
from crown_alternative_continuations import read_receipts
from nine_wire_prefix_cover import WIDTH, budget_prefixes
from prefix_compression import restriction_state
from preparation_comparisons import effective_edges
from preparation_image_cover import fastcore
from preparation_omissions import family_counts, proof_family
from signed_fourth_cover import BITS
from ten_wire_peak_scopes import PeakView


def membership_profile(distinguished):
    """Return the required populations of the four support-membership bits."""
    return {0: 7, 1 << distinguished: 1, 15: 5,
            **{15 ^ (1 << i): 1 + (i == distinguished) for i in range(4)}}


PROFILES = tuple(membership_profile(i) for i in range(4))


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


def fourth_family(prefix, placements):
    """Count fourths preserving the four comparison counts and membership profile."""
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
    return family_counts(active, *proof_family(views, required))


def audit():
    """Check the saved prefixes and transfer the proof to their fourth families."""
    verify_profile()
    rows = tuple(budget_prefixes())
    starts = {case: start for case, start, _, _ in rows}
    saved = [(case, middle, 'count witness') for case, _, middle, _ in rows]
    for case, (third, fourth, _, _), _ in read_receipts()['witnesses']:
        middle = tuple(tuple(map(tuple, layer)) for layer in (third, fourth))
        saved.append((case, middle, 'crown witness'))

    tally = Counter()
    covered_thirds = set()
    for case, middle, source in saved:
        prefix = (*starts[case], *middle)
        tally[source, 'tested'] += 1
        supports = {}
        for types, signs in tight_placements(prefix).items():
            support = sum(1 << wire for wire, sign in enumerate(types) if sign == 0)
            supports.setdefault(support, signs)
        witness = repeated_pair(supports)
        if witness is None:
            continue
        tally[source, 'closed'] += 1
        core, pair = witness
        third = case, frozenset(middle[0])
        if third in covered_thirds:
            raise ValueError('Overlapping fourth families require a joint count')
        covered_thirds.add(third)
        counts = fourth_family(prefix, (supports[support] for support in core))
        tally['fourths', 'size 8'] += counts[8]
        tally['fourths', 'size 9'] += counts[9]
        print(f'{case} {source}: forced pair {pair}, fourths of sizes 8 and 9: {counts[8:10]}')
    return tally


if __name__ == '__main__':
    for (source, outcome), count in audit().items():
        print(f'{source} {outcome}: {count}')
