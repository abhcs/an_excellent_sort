"""Share row circuits between complete projected images of sorting starts."""

from collections import defaultdict
from itertools import combinations

from rank_activity import bit_positions


def covering_bundles(hosts):
    """Group the rows participating in a two-row disjunction by host membership."""
    membership = defaultdict(int)
    for i, rows in enumerate(hosts):
        for row in rows:
            membership[row] |= 1 << i
    grouped = defaultdict(list)
    for row, mask in sorted(membership.items()):
        grouped[mask].append(row)
    full = (1 << len(hosts)) - 1
    common = frozenset(grouped.pop(full, ()))
    pairs = tuple((a, b) for a, b in combinations(sorted(grouped), 2) if a | b == full)
    used = {mask for pair in pairs for mask in pair}
    groups = {mask: tuple(grouped[mask]) for mask in sorted(used)}
    return common, groups, pairs


def bundle_profiles(groups, host_count):
    """Keep the inclusion-minimal host profiles on the chosen groups."""
    profiles = tuple(sum(1 << j for j, mask in enumerate(groups) if mask >> i & 1)
                     for i in range(host_count))
    unique = sorted(set(profiles), key=lambda profile: (profile.bit_count(), profile))
    minimal = []
    for profile in unique:
        if not any(profile & subset == subset for subset in minimal):
            minimal.append(profile)
    return profiles, tuple(minimal)


def require_bundle_profile(model, group_count, profiles):
    """Choose one feasible projected host profile and activate its bundle flags."""
    flags = tuple(model.new_var() for _ in range(group_count))
    selectors = tuple(model.new_var() for _ in profiles)
    model.add(selectors)
    for a, b in combinations(selectors, 2):
        model.add([-a, -b])
    for profile, select in zip(profiles, selectors, strict=True):
        for index in bit_positions(profile):
            model.add([-select, flags[index]])
    for index, flag in enumerate(flags):
        model.add([-flag, *(select for profile, select in zip(profiles, selectors, strict=True)
                            if profile >> index & 1)])
    return flags
