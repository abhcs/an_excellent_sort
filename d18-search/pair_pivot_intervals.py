"""Replay the rank gaps required after a cut without deferred-pair meetings."""

from collections import Counter
from functools import cache
from itertools import combinations


WEIGHTS = 16
DEPTH = 10
ALL_GAPS = (1 << WEIGHTS) - 1


def pivot_depth(low, high):
    """Depth lower bound for an ordinary threshold in [low, high]."""
    return 7 if low == high == 8 else (low - 1).bit_length() + (15 - high).bit_length()


PIVOT_BANDS = {
    elapsed: tuple((a, b) for a in range(1, WEIGHTS) for b in range(a, WEIGHTS)
                   if pivot_depth(a, b) <= elapsed)
    for elapsed in range(2, DEPTH)
}


def consecutive_mask(start, stop):
    return (1 << stop) - (1 << start)


def tag_can_route(gaps, tag, cut):
    """Test a relaxation using intervals guaranteed to travel on one wire."""
    pivot_weights = gaps << (tag == 1)
    output_offset = int(tag == 1)

    @cache
    def visit(elapsed, lo, hi):
        size = hi - lo
        if size <= 1:
            return True
        if size > 1 << (DEPTH - elapsed):
            return False
        if elapsed == cut:
            boundaries = consecutive_mask(lo + output_offset, hi - 1 + output_offset)
            return not boundaries & ~gaps
        if visit(elapsed + 1, lo, hi):
            return True
        for low, high in PIVOT_BANDS[elapsed]:
            if low >= hi or high <= lo:
                continue
            inside = consecutive_mask(max(lo + 1, low), min(hi, high + 1))
            if (not inside & ~pivot_weights
                    and visit(elapsed + 1, lo, min(hi, low))
                    and visit(elapsed + 1, max(lo, high), hi)):
                return True
        return False

    return visit(2, 0, WEIGHTS)


def minimal_gap_covers(cut):
    """Return the inclusion-minimal gap masks that pass the relaxation."""
    minimal = []
    for missing_count in range(WEIGHTS // 2, -1, -1):
        for missing in combinations(range(WEIGHTS), missing_count):
            omitted = sum(1 << weight for weight in missing)
            if omitted & (omitted >> 1):
                continue
            gaps = ALL_GAPS ^ omitted
            if (not any(mask & gaps == mask for mask in minimal)
                    and all(tag_can_route(gaps, tag, cut) for tag in (1, 2))):
                minimal.append(gaps)
    return tuple(minimal)


def check_gap_covers():
    expected = (
        {16: 1}, {14: 1}, {14: 1}, {14: 14, 15: 2}, {12: 1, 13: 14, 14: 18},
        {12: 60, 13: 20}, {10: 38, 11: 118, 12: 41}, {8: 1, 9: 20, 10: 96, 11: 20},
    )
    for cut, counts in enumerate(expected, 2):
        covers = minimal_gap_covers(cut)
        if Counter(mask.bit_count() for mask in covers) != counts:
            raise ValueError(f'The minimal covers at cut {cut} changed')
        if cut in (3, 4) and covers != (consecutive_mask(1, 15),):
            raise ValueError('The early central gaps changed')
        if cut == 8 and any(mask.bit_count() == 10 and (mask >> 7) & 3 != 3 for mask in covers):
            raise ValueError('A ten-gap cover lost a central gap')
        if cut == 9 and any(not mask & (mask >> 1) for mask in covers):
            raise ValueError('A final-layer-only cover is a matching')
        print(f'Cut {cut}: minimum {min(counts)} gaps across {len(covers)} minimal covers.')


if __name__ == '__main__':
    check_gap_covers()
