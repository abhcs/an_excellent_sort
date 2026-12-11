"""Recognize four signed nine-wire views that force a repeated middle comparator."""

from collections import Counter
from itertools import combinations

from consecutive_matching_budgets import budgets, pair_budget_check, placed_counts
from crown_alternative_continuations import read_receipts
from nine_wire_prefix_cover import WIDTH, budget_prefixes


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


def audit():
    """Check the two saved sets of four-layer prefixes over the complete cover."""
    verify_profile()
    starts = {}
    tally = Counter()
    for case, start, middle, _ in budget_prefixes():
        starts[case] = start
        check(case, (*start, *middle), 'count witness', tally)
    for case, (third, fourth, _, _), _ in read_receipts()['witnesses']:
        middle = tuple(tuple(map(tuple, layer)) for layer in (third, fourth))
        check(case, (*starts[case], *middle), 'crown witness', tally)
    return tally


def check(case, prefix, source, tally):
    _, views = placed_counts(prefix[:2], prefix)
    supports = (sum(1 << wire for wire, sign in enumerate(types) if sign == 0)
                for types, count in views.items() if count == 3)
    tally[source, 'tested'] += 1
    if (witness := repeated_pair(supports)) is not None:
        _, pair = witness
        tally[source, 'closed'] += 1
        print(f'{case} {source}: forced pair {pair}')


if __name__ == '__main__':
    for (source, outcome), count in audit().items():
        print(f'{source} {outcome}: {count}')
