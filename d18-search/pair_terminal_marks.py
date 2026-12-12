"""Check coupled tag intervals against the last two matching layers."""

from collections import Counter
from functools import cache
from itertools import combinations, product

from pair_pivot_intervals import ALL_GAPS, PIVOT_BANDS, consecutive_mask, minimal_gap_covers
from rank_activity import bit_positions


ALL_KEYS = (1 << 17) - 1


@cache
def final_blocks(final):
    """Index the final blocks in order of increasing middle threshold."""
    owners = [0]
    for weight in range(16):
        owners.append(owners[-1] + int(not final >> weight & 1))
    return tuple(owners)


def bridge_uses(final, bridges):
    owners = final_blocks(final)
    sizes = Counter(owners)
    links = tuple((owners[k], owners[k + 1]) for k in bit_positions(bridges))
    uses = Counter(owner for link in links for owner in link)
    return sizes, links, uses


def terminal_profiles(gaps):
    """Choose final edges and bridge interfaces, with no physical port choices."""
    final = gaps
    while True:
        if not final & (final >> 1):
            bridges = gaps ^ final
            sizes, _, uses = bridge_uses(final, bridges)
            if all(uses[owner] <= size for owner, size in sizes.items()):
                yield final, bridges
        if not final:
            return
        final = (final - 1) & gaps


def co_saturation_possible(final, bridges):
    if (final | (final << 1) | (final >> 1)) & ALL_GAPS != ALL_GAPS:
        return False
    sizes, links, uses = bridge_uses(final, bridges)
    doubled = tuple((a, b) for a, b in links if uses[a] == uses[b] == 1 and sizes[a] == sizes[b] == 2)
    for a, b in doubled:
        uses[a] += 1
        uses[b] += 1
    return all(uses[a] == sizes[a] or uses[a + 1] == sizes[a + 1] for a in range(len(sizes) - 1))


def pure_marks(gaps):
    """Enumerate the two interval partitions of a chain at cut eight."""
    missing = ALL_GAPS ^ gaps
    left = (missing & ~1) | (1 << 16)
    right = ((missing & ~(1 << 15)) << 1) | 1
    if left & right:
        return
    free = tuple(bit_positions(ALL_KEYS & ~(left | right)))
    for choices in product(range(3), repeat=len(free)):
        lower = left | sum(1 << key for key, choice in zip(free, choices, strict=True) if choice == 1)
        upper = right | sum(1 << key for key, choice in zip(free, choices, strict=True) if choice == 2)
        yield lower, upper


@cache
def marked_route(gaps, marks, tag):
    """Route guaranteed intervals compatibly with one chain's final marks."""
    allowed = gaps << (tag == 1)

    def inside(lo, hi):
        return marks & consecutive_mask(lo + 1, hi) if hi > lo + 1 else 0

    @cache
    def visit(elapsed, lo, hi):
        if hi - lo <= 1:
            return True
        splits = inside(lo, hi)
        groups = 1 + splits.bit_count()
        if groups > 1 << (8 - elapsed) or hi - lo > 1 << (10 - elapsed):
            return False
        if elapsed == 8:
            return not splits
        if visit(elapsed + 1, lo, hi):
            return True
        capacity = 1 << (7 - elapsed)
        for low, high in PIVOT_BANDS[elapsed]:
            if low >= hi or high <= lo:
                continue
            if consecutive_mask(max(lo + 1, low), min(hi, high + 1)) & ~allowed:
                continue
            # A split on the reference chain survives as a mark. Its two
            # children have separate wire budgets through cut eight.
            unsplit = (low <= lo or high >= hi) and groups <= capacity
            split = any(1 + inside(lo, p).bit_count() <= capacity
                        and 1 + inside(p, hi).bit_count() <= capacity
                        for p in bit_positions(splits & consecutive_mask(low, high + 1)))
            if ((unsplit or split) and visit(elapsed + 1, lo, min(hi, low))
                    and visit(elapsed + 1, max(lo, high), hi)):
                return True
        return False

    return visit(2, 0, 16)


def terminal_preserves_marks(final, bridges, left, right):
    """Check that any required mark gains fit one shared penultimate matching."""
    need_left = (ALL_KEYS ^ 1) & ~final & ~left
    need_right = ALL_GAPS & ~(final << 1) & ~right
    if need_left & need_right:
        return False
    owners = final_blocks(final)
    interface = {(owners[k], owners[k + 1]): k for k in bit_positions(bridges)}
    mate = {}
    used_interfaces = set()
    for key in bit_positions(need_left | need_right):
        if need_left >> key & 1:
            later = left & ~((1 << (key + 1)) - 1)
            other = (later & -later).bit_length() - 1
        else:
            other = (right & ((1 << key) - 1)).bit_length() - 1
        if other < 0 or mate.get(key, other) != other or mate.get(other, key) != key:
            return False
        link = tuple(sorted((owners[key], owners[other])))
        if link not in interface:
            return False
        mate[key], mate[other] = other, key
        used_interfaces.add(interface[link])
    sizes, unused, _ = bridge_uses(final, bridges & ~sum(1 << k for k in used_interfaces))
    used = Counter(owners[key] for key in mate)
    used.update(owner for link in unused for owner in link)
    return all(used[owner] <= size for owner, size in sizes.items())


def survivors(size, *, co_saturated=False):
    covers = tuple(mask for mask in minimal_gap_covers(8) if mask.bit_count() <= size)
    for omitted in combinations(range(16), 16 - size):
        gaps = ALL_GAPS ^ sum(1 << k for k in omitted)
        if not any(cover & gaps == cover for cover in covers):
            continue
        terminals = tuple((final, bridges) for final, bridges in terminal_profiles(gaps)
                          if not co_saturated or co_saturation_possible(final, bridges))
        if not terminals:
            continue
        markings = tuple((left, right) for left, right in pure_marks(gaps)
                         if marked_route(gaps, left, 1) and marked_route(gaps, right, 2))
        for final, bridges in terminals:
            if any(terminal_preserves_marks(final, bridges, left, right) for left, right in markings):
                yield gaps, final, bridges


def check_merger_control():
    """Verify the terminal mark test on a successful sorted-run merger."""
    from late_pair_acceptance import PAIR, RUN, TWO_RUN_MERGER

    tracks = [[] for _ in range(17)]
    for weight in range(16):
        row = [0] * 17
        for wire in RUN[15 - weight:]:
            row[wire] = 3
        for wire, tag in zip(PAIR, (1, 2), strict=True):
            row[wire] = tag
        for layer in TWO_RUN_MERGER[:3]:
            for a, b in layer:
                row[a], row[b] = sorted((row[a], row[b]))
        for track, value in zip(tracks, row, strict=True):
            track.append(value)
    keys = {sum(value < 2 for value in track): track for track in tracks}
    if set(keys) != set(range(17)):
        raise ValueError('The merger control has an invalid middle rank')
    left = sum(1 << key for key, track in keys.items() if 1 in track)
    right = sum(1 << key for key, track in keys.items() if 2 in track)
    final = sum(1 << (15 - a) for a, _ in TWO_RUN_MERGER[-1])
    bridges = 0
    for a, b in TWO_RUN_MERGER[-2]:
        crossed = consecutive_mask(16 - b, 16 - a) & ~final
        if crossed.bit_count() != 1:
            raise ValueError('The merger control has an invalid penultimate bridge')
        bridges |= crossed
    if left & right or not terminal_preserves_marks(final, bridges, left, right):
        raise ValueError('The terminal mark test rejected the merger control')


def main():
    check_merger_control()
    sparse = tuple(survivors(10))
    masks = {gaps for gaps, _, _ in sparse}
    common = ALL_GAPS
    union = 0
    for mask in masks:
        common &= mask
        union |= mask
    if (len(sparse), len(masks), tuple(bit_positions(common)), union) != (
            112, 6, (1, 7, 8, 14), consecutive_mask(1, 15)):
        raise ValueError('The ten-gap coupled terminal census changed')
    tight = tuple(survivors(11, co_saturated=True))
    if tuple(survivors(10, co_saturated=True)) or (len(tight), len({g for g, _, _ in tight})) != (8, 6):
        raise ValueError('The co-saturated terminal census changed')
    print('Ten gaps: six masks and 112 profiles; neither extreme gap is present.')
    print('Co-saturated: at least eleven gaps, with eight profiles at equality.')


if __name__ == '__main__':
    main()
