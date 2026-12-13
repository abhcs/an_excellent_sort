"""Replay a common two-half reduction and its singleton-cancellation test."""

from collections import Counter
from hashlib import sha256
import json

from isolated_pair_descent import COVER, HERE, WIDTH, fastcore
from netsat import apply_layers, sorted_mask, verify_all
from ordinal_window_coupling import relabel_reference


HALF = WIDTH // 2
HALF_MASK = (1 << HALF) - 1
REFERENCE = HALF_MASK << HALF


def first_pair_order(first):
    """Move the two outputs of first pair i to i and HALF + i."""
    return tuple(rank for _, rank in sorted((v, rank) for i, (a, b) in enumerate(first)
                                             for v, rank in ((a, i), (b, HALF + i))))


def grouped_second(first, second):
    order = first_pair_order(first)
    return tuple(sorted(tuple(sorted((order[a], order[b]))) for a, b in second))


def marks(positive, negative):
    return (REFERENCE | positive) & ~(negative << HALF)


def propagate(columns, layer):
    for a, b in layer:
        columns[a], columns[b] = columns[a] & columns[b], columns[a] | columns[b]


def singleton_test(layers, positive_surplus):
    """Check every nonempty majority subset against one opposite mark."""
    # In each local program the larger index is the output that keeps a mark.
    positive = tuple(range(HALF))
    negative = tuple(range(WIDTH - 1, HALF - 1, -1))
    major, minor = (positive, negative) if positive_surplus else (negative, positive)
    a = {v: i for i, v in enumerate(major)}
    b = {v: i for i, v in enumerate(minor)}
    pure = []
    minority = []
    crossing = []
    for layer in layers:
        pure.append(tuple(tuple(sorted((a[u], a[v]))) for u, v in layer if u in a and v in a))
        minority.append(tuple(tuple(sorted((b[u], b[v]))) for u, v in layer if u in b and v in b))
        crossing.append(tuple((a[u], b[v]) if u in a else (a[v], b[u])
                              for u, v in layer if (u in a) != (v in a)))

    subsets = range(1 << HALF)
    columns = [sum(1 << p for p in subsets if p >> i & 1) for i in range(HALF)]
    target = [sum(1 << p for p in subsets if p.bit_count() - 1 >= HALF - i) for i in range(HALF)]
    # The two marks of one original first pair cannot coexist.
    live = [sum(1 << p for p in subsets if p and not p >> a[(v + HALF) % WIDTH] & 1) for v in minor]
    for t, (other, contacts) in enumerate(zip(minority, crossing, strict=True)):
        for i, j in contacts:
            captured = live[j] & columns[i]
            if not captured:
                continue
            erased = columns.copy()
            erased[i] = 0
            for stage in pure[t:]:
                propagate(erased, stage)
            if any((have ^ want) & captured for have, want in zip(erased, target, strict=True)):
                return False
            live[j] ^= captured
        for i, j in other:
            live[i], live[j] = 0, live[i] | live[j]
        propagate(columns, pure[t])
    return not any(live)


def direct_singletons(layers, positive_surplus):
    for j in range(HALF):
        for p in range(1, 1 << HALF):
            if p >> j & 1:
                continue
            row = marks(p, 1 << j) if positive_surplus else marks(1 << j, p)
            if apply_layers(layers, row) != sorted_mask(WIDTH, row.bit_count()):
                return False
    return True


def heavy_probes(second):
    mate = {v: u for a, b in second if a < HALF <= b for v, u in ((a, b), (b, a))}
    for port in range(WIDTH):
        j = port % HALF
        majority = HALF_MASK ^ (1 << j)
        if port in mate:
            majority &= ~(1 << (mate[port] % HALF))
        row = marks(majority, 1 << j) if port >= HALF else marks(1 << j, majority)
        yield port, row, 3 if port in mate else 4


def replay():
    source = HERE / 'results/nine-profile-sharpness-recovery.json'
    nine = json.loads(source.read_text())['records'][0]['result']['network']
    if len(nine) != 7 or not verify_all(HALF, nine):
        raise ValueError('The nine-wire control does not sort in seven layers')
    both = tuple(tuple(map(tuple, layer)) + tuple((a + HALF, b + HALF) for a, b in layer) for layer in nine)
    last = (((HALF - 1, HALF),),)
    pure_inputs = {marks(p, 0) for p in range(1 << HALF)} | {marks(0, p) for p in range(1 << HALF)}
    pairs = {marks(1 << a, 1 << b) for a in range(HALF) for b in range(HALF) if a != b}

    raw = COVER.read_bytes()
    manifest = json.loads(COVER.with_suffix('.summary.json').read_text())
    starts = list(map(json.loads, raw.splitlines()))
    if len(starts) != 411 or sha256(raw).hexdigest() != manifest['sha256']:
        raise ValueError('The normalized eighteen-wire cover changed')
    profiles = Counter()
    for start in starts:
        second = grouped_second(*start['layers'])
        low = sum(b < HALF for a, b in second)
        high = sum(a >= HALF for a, b in second)
        profiles[tuple(sorted((low, high)))] += 1
        for port, row, remaining in heavy_probes(second):
            moved = apply_layers((second,), row)
            minority = moved & HALF_MASK if port < HALF else (REFERENCE & ~moved) >> HALF
            if minority.bit_count() != 1 or abs(row.bit_count() - HALF) != remaining + 3:
                raise ValueError('A deadline probe was discharged in layer two or has the wrong weight')
        control = (second, *both, *last)
        if any(apply_layers(control, row) != sorted_mask(WIDTH, row.bit_count())
               for row in pure_inputs | pairs):
            raise ValueError('The contact control failed one of its required inputs')
        if singleton_test(control, True) or singleton_test(control, False):
            raise ValueError('The contact control passed a singleton-erasure test')

    control = json.loads((HERE / 'results/dobbelaere18-78-11.json').read_text())['layers']
    if fastcore.outputs(WIDTH, control) != {sorted_mask(WIDTH, i) for i in range(WIDTH + 1)}:
        raise ValueError('The eighteen-wire positive control does not sort')
    relabelled = relabel_reference(control, first_pair_order(control[0]))[1:]
    for sign in (False, True):
        if not singleton_test(relabelled, sign) or not direct_singletons(relabelled, sign):
            raise ValueError('The singleton test rejected a sorting network')
    for port, row, remaining in heavy_probes(relabelled[0]):
        deadline = len(relabelled) - remaining + 1
        moved = apply_layers(relabelled[:deadline], row)
        minority = moved & HALF_MASK if port < HALF else (REFERENCE & ~moved) >> HALF
        if minority:
            raise ValueError('The positive control missed a heavy-row deadline')

    majority = sum(count for (_, high), count in profiles.items() if high <= 2)
    if majority != 240:
        raise ValueError('The common sparse-halves cover changed')
    print(f'Both nine-wire halves use at most two comparisons in layer two for {majority} starts.')
    print('All 411 starts impose a later crossing deadline on each of the eighteen singleton paths.')
    print('All 411 starts have grouped eight-layer controls for pure rows and singleton exchanges.')
    print('The singleton-erasure test rejects every control and accepts the known eighteen-wire sorter.')


if __name__ == '__main__':
    replay()
