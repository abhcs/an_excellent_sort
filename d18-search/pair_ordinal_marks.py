"""Replay tagged rank chains using one permutation and two persistent mark sets."""

from random import Random

from pair_pivot_intervals import consecutive_mask


def lower_threshold(key, left):
    if not left >> key & 1:
        return key
    return max(0, (left & ((1 << key) - 1)).bit_length() - 1)


def upper_threshold(key, right, limit):
    if not right >> key & 1:
        return key
    following = right & ~((1 << (key + 1)) - 1)
    return (following & -following).bit_length() - 1 if following else limit


def threshold_columns(keys, left, right):
    return tuple((lower_threshold(key, left), key, upper_threshold(key, right, len(keys) - 1))
                 for key in keys)


def mark_step(keys, left, right, layer):
    """Apply one matching and return the weights where the two tags meet."""
    updated = list(keys)
    next_left, next_right = left, right
    meetings = 0
    for a, b in layer:
        low, high = sorted((keys[a], keys[b]))
        updated[a], updated[b] = high, low
        lower = lower_threshold(high, left)
        upper = upper_threshold(low, right, len(keys) - 1)
        if lower < low:
            next_left |= 1 << low
        if high < upper:
            next_right |= 1 << high
        start, stop = max(low, lower), min(high, upper)
        if start < stop:
            meetings |= consecutive_mask(start, stop)
    return tuple(updated), next_left, next_right, meetings


def verify_trace(keys, layers):
    limit = len(keys) - 1
    left, right = 1 << limit, 1
    direct = [(0, limit, limit) if key == limit else (0, 0, limit) if key == 0 else (key,) * 3
              for key in keys]
    meetings_seen = 0
    for layer in layers:
        if tuple(direct) != threshold_columns(keys, left, right):
            raise ValueError('The ordinal state lost a threshold column')
        expected = 0
        for a, b in layer:
            one, mid, high = direct[a]
            other, other_mid, other_high = direct[b]
            for start, stop in ((max(one, other_mid), min(mid, other_high)),
                                (max(other, mid), min(other_mid, high))):
                if start < stop:
                    expected |= consecutive_mask(start, stop)
            pairs = tuple(zip(direct[a], direct[b], strict=True))
            direct[a], direct[b] = tuple(map(max, pairs)), tuple(map(min, pairs))
        keys, left, right, meetings = mark_step(keys, left, right, layer)
        if expected != meetings:
            raise ValueError('The ordinal state lost a tag meeting')
        meetings_seen += meetings.bit_count()
    if tuple(direct) != threshold_columns(keys, left, right):
        raise ValueError('The final ordinal state differs from direct comparison')
    return meetings_seen


def main():
    from common_isolated_prefix import FIRST, REQUIRED
    from common_isolated_prefix_limits import second_matchings
    from late_pair_acceptance import PAIR, RUN, TWO_RUN_MERGER

    rng = Random(2003)
    order = [0] * 17
    for key, wire in zip(range(15, 0, -1), RUN, strict=True):
        order[wire] = key
    order[PAIR[0]] = 16
    if verify_trace(tuple(order), TWO_RUN_MERGER) != 8:
        raise ValueError('The merger control lost one of its eight meetings')

    traces = 0
    with_meetings = 0
    for free in second_matchings():
        prefix = (FIRST, tuple(sorted(REQUIRED | set(free))))
        tail = []
        for _ in range(8):
            wires = rng.sample(range(17), 17)
            tail.append(tuple(sorted(tuple(sorted((a, b))) for a, b in zip(wires[::2], wires[1::2]))))
        for order in (tuple(range(15, 0, -1)), tuple(rng.sample(range(1, 16), 15))):
            with_meetings += bool(verify_trace((*order, 16, 0), (*prefix, *tail)))
            traces += 1
    if traces != 424 or with_meetings == 0:
        raise ValueError('The shared-prefix trace coverage changed')
    print(f'Ordinal marks reproduce all three columns and all meetings on {traces} shared-prefix traces.')
    print('The independent five-layer merger retains its eight meeting weights.')


if __name__ == '__main__':
    main()
