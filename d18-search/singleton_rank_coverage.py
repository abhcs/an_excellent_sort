"""Check the pure rank destinations required of each minority singleton."""

from hashlib import sha256
import json

from coupled_nine_sorters import HALF, HALF_MASK, REFERENCE, first_pair_order, grouped_second, heavy_probes
from isolated_pair_descent import COVER, HERE, WIDTH, fastcore
from netsat import apply_layers, sorted_mask, verify_all
from ordinal_window_coupling import relabel_reference


def interval_mask(low, high):
    return (1 << (high + 1)) - (1 << low)


def crossing_ranks(layers):
    """Destinations through one later crossing on each singleton path."""
    full = [1 << v for v in range(WIDTH)]
    pure = full.copy()
    reached = [0] * WIDTH
    for layer in reversed(layers):
        for a, b in layer:
            full[a] = full[b] = full[a] | full[b]
            if a < HALF <= b:
                for r in range(1, HALF):
                    if pure[a] >> r & 1 and full[a] & interval_mask(r, HALF) == interval_mask(r, HALF):
                        reached[b] |= 1 << r
                for r in range(HALF, WIDTH - 1):
                    if pure[b] >> r & 1 and full[b] & interval_mask(HALF - 1, r) == interval_mask(HALF - 1, r):
                        reached[a] |= 1 << r
            else:
                pure[a] = pure[b] = pure[a] | pure[b]
                reached[a] = reached[b] = reached[b if b < HALF else a]
    return tuple(reached)


def coverage_gaps(layers):
    """Compare the later coverage with the ranks demanded at layer two."""
    mates = {u: v for a, b in layers[0] for u, v in ((a, b), (b, a))}
    reached = crossing_ranks(layers[1:])
    demands = {}
    for origin in range(WIDTH):
        other = mates.get(origin, origin)
        crossed = (origin < HALF) != (other < HALF)
        position = origin if crossed else (max(origin, other) if origin < HALF else min(origin, other))
        needed = (interval_mask(HALF, WIDTH - 2 - int(crossed)) if origin < HALF
                  else interval_mask(1 + int(crossed), HALF - 1))
        missing = needed & ~reached[position]
        if missing:
            demands[origin] = missing
    return demands


NINE_EARLY_WINNER = (
    ((0, 8), (1, 2), (3, 5), (4, 7)),
    ((2, 4), (5, 8), (6, 7)),
    ((1, 3), (2, 6), (4, 5), (7, 8)),
    ((0, 3), (1, 2), (4, 7), (5, 8)),
    ((0, 6), (2, 4), (5, 7)),
    ((0, 1), (2, 7), (3, 5), (4, 6)),
    ((1, 2), (3, 4), (5, 6)),
    ((2, 3), (4, 5), (6, 7)),
)


def timing_control():
    if not verify_all(HALF, NINE_EARLY_WINNER):
        raise ValueError('The nine-wire timing control does not sort')
    if any(8 in edge for layer in NINE_EARLY_WINNER[4:] for edge in layer):
        raise ValueError('The extreme output is active in the latter four layers')
    both = [layer + tuple((WIDTH - 1 - b, WIDTH - 1 - a) for a, b in layer)
            for layer in NINE_EARLY_WINNER]
    both[4] += ((HALF - 1, HALF),)
    return tuple(both)


def check_late_geometry():
    last = tuple((a, a + 1) for a in range(0, WIDTH, 2))
    ending = (((2, 9), (8, 15)), ((2, 4), (6, 9), (8, 10), (12, 15)), last)
    for weight, exchange in ((15, (2, 9)), (3, (8, 15))):
        expected = sorted_mask(WIDTH, weight)
        before = expected ^ sum(1 << v for v in exchange)
        if apply_layers(ending[:1], before) != expected or apply_layers(ending, before) != expected:
            raise ValueError('The late crossing control did not clear the correct pair')
    cover = crossing_ranks(ending)
    if not (cover[9] >> 2 & 1 and cover[8] >> 15 & 1):
        raise ValueError('The crossing coverage does not include the late control')


def replay():
    check_late_geometry()
    later = timing_control()
    raw = COVER.read_bytes()
    manifest = json.loads(COVER.with_suffix('.summary.json').read_text())
    starts = list(map(json.loads, raw.splitlines()))
    if len(starts) != 411 or sha256(raw).hexdigest() != manifest['sha256']:
        raise ValueError('The normalized eighteen-wire cover changed')
    for start in starts:
        second = grouped_second(*start['layers'])
        control = (second, *later)
        for port, row, remaining in heavy_probes(second):
            deadline = len(control) - remaining + 1
            moved = apply_layers(control[:deadline], row)
            minority = moved & HALF_MASK if port < HALF else REFERENCE & ~moved
            if minority:
                raise ValueError('The timing control missed a heavy-row deadline')
        if len(coverage_gaps(control)) != WIDTH:
            raise ValueError('The timing control did not separate the new rank requirements')
    for name in ('dobbelaere18-78-11.json', 'e18_4_d11.json'):
        data = json.loads((HERE / 'results' / name).read_text())
        network = data.get('layers', data.get('network'))
        if fastcore.outputs(WIDTH, network) != {sorted_mask(WIDTH, i) for i in range(WIDTH + 1)}:
            raise ValueError(f'The positive control in {name} did not sort')
        grouped = relabel_reference(network, first_pair_order(network[0]))[1:]
        if coverage_gaps(grouped):
            raise ValueError(f'The crossing coverage rejected {name}')
    print('Two known sorters and the exact late-crossing control satisfy rank coverage.')
    print('Across all 411 starts, the timing construction sorts both pure halves and meets the heavy-row deadlines.')
    print('Every one of its eighteen singleton paths fails the stronger destination test.')


if __name__ == '__main__':
    replay()
