"""Lower-bound the layers needed to separate two consecutive rank blocks."""

from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from isolated_pair_descent import COVER
from nine_wire_prefix_cover import WIDTH
from tail_certificate_profiles import CertificateProfileJoin, certificate_depth


POTENTIALS = Path(__file__).with_name('results') / 'rank-boundary-potentials.json'


@lru_cache(maxsize=150_000)
def next_small_capacities(small, threshold):
    """Possible multisets after a maximum-size matching on the uncapped entries."""
    if len(small) < 2:
        return (small,)
    results = set()
    if len(small) % 2:
        for index, idle in enumerate(small):
            if index and idle == small[index - 1]:
                continue
            rest = small[:index] + small[index + 1:]
            for later in next_small_capacities(rest, threshold):
                results.add(tuple(sorted((idle, *later))))
    else:
        first, *others = small
        for index, mate in enumerate(others):
            if index and mate == others[index - 1]:
                continue
            placed = (first, first + mate) if first + mate < threshold else (first,)
            rest = (*others[:index], *others[index + 1:])
            for later in next_small_capacities(rest, threshold):
                results.add(tuple(sorted((*placed, *later))))
    return tuple(results)


def one_layer_minimum(small, threshold):
    """Maximize the number of pairs reaching the threshold in one layer."""
    first, last = 0, len(small) - 1
    passed = 0
    while first < last:
        if small[first] + small[last] >= threshold:
            passed += 1
            last -= 1
        first += 1
    return len(small) - passed


def halving_bound(count, layers):
    return (count + (1 << layers) - 1) >> layers


@lru_cache(maxsize=100_000)
def minimum_small(small, threshold, layers):
    if not layers or not small:
        return len(small)
    if layers == 1:
        return one_layer_minimum(small, threshold)
    best = len(small)
    lower = halving_bound(best, layers)
    for later in sorted(next_small_capacities(small, threshold), key=lambda values: (len(values), -sum(values))):
        if halving_bound(len(later), layers - 1) < best:
            best = min(best, minimum_small(later, threshold, layers - 1))
        if best == lower:
            break
    return best


def validate_potentials(slots, records):
    """Check integer potential tables and group their rows by layers remaining."""
    bounds = {}
    for record in records:
        scale = record['scale']
        rows = record['weights']
        if (type(scale) is not int or scale <= 0 or not rows or rows[0] != [scale] * slots
                or any(len(row) != slots or any(type(value) is not int for value in row) for row in rows)):
            raise ValueError('Malformed scalar potential table')
        for remaining, (next_row, row) in enumerate(zip(rows, rows[1:]), 1):
            if any(value > next_value for value, next_value in zip(row, next_row, strict=True)):
                raise ValueError('An idle entry violates a scalar potential bound')
            for a in range(1, slots + 1):
                for b in range(a, slots + 1):
                    produced = next_row[a - 1]
                    if a + b <= slots:
                        produced += next_row[a + b - 1]
                    if row[a - 1] + row[b - 1] > produced:
                        raise ValueError('A comparison violates a scalar potential bound')
            bounds.setdefault(remaining, set()).add((scale * slots, (0, *row)))
    return bounds


def reduction_search(slots, bounds):
    """Return a cached exact decision search, using only checked lower bounds."""
    @lru_cache(maxsize=100_000)
    def decide(small, layers):
        if len(small) <= slots:
            return True
        if halving_bound(len(small), layers) > slots:
            return False
        if layers == 1:
            return one_layer_minimum(small, slots + 1) <= slots
        if any(sum(weights[x] for x in small) > target for target, weights in bounds.get(layers, ())):
            return False
        candidates = next_small_capacities(small, slots + 1)
        return any(decide(later, layers - 1)
                   for later in sorted(candidates, key=lambda values: (len(values), -sum(values))))

    return decide


def clear_tables():
    next_small_capacities.cache_clear()
    minimum_small.cache_clear()


def check_width_bound(width, smallest_block):
    # A maximum-size first matching gives the dominating first-layer multiset.
    first = (1,) * ((width + 1) // 2) + (2,) * (width // 2)
    for slots in range(smallest_block, width // 2 + 1):
        small = tuple(size for size in first if size <= slots)
        best = minimum_small(small, slots + 1, 4)
        if best <= slots:
            raise ValueError(f'The layer-five bound at width {width} did not exclude a block of size {slots}')
        print(f'Width {width}, after five layers: at least {best} wires can have zero on inputs with {slots} zeros.')
        clear_tables()


def read_cover():
    raw = COVER.read_bytes()
    manifest = json.loads(COVER.with_suffix('.summary.json').read_text())
    records = tuple(map(json.loads, raw.splitlines()))
    if len(records) != 411 or sha256(raw).hexdigest() != manifest['sha256']:
        raise ValueError('The complete eighteen-wire cover changed')
    join = CertificateProfileJoin(WIDTH)
    return tuple(join.two_layer_profile(record['layers']) for record in records)


def cover_bounds(profiles, slots, layers, bounds):
    one = tuple(tuple(sorted(a for a, _ in p if a <= slots)) for p in profiles)
    zero = tuple(tuple(sorted(b for _, b in p if b <= slots)) for p in profiles)
    decide = reduction_search(slots, bounds)
    cannot = {state for state in set(one) | set(zero) if not decide(state, layers)}
    decide.cache_clear()
    left = {i for i, state in enumerate(zero) if state in cannot}
    right = {i for i, state in enumerate(one) if state in cannot}
    return left, right


def forbidden_rank_intervals(width, layers):
    """Maximal rank intervals in which no wire can be confined at this cut."""
    forbidden = [(lo, hi) for lo, hi in combinations(range(width + 1), 2)
                 if certificate_depth(width - hi + 1, lo + 1) > layers]
    return tuple((lo, hi) for lo, hi in forbidden
                 if not any(a <= lo and hi <= b and (a, b) != (lo, hi) for a, b in forbidden))


def check_cover_layer(profiles, layers, potentials):
    crossings = {}
    for slots in range(1, WIDTH // 2 + 1):
        bounds = validate_potentials(slots, potentials[str(slots)])
        left, right = cover_bounds(profiles, slots, layers - 2, bounds)
        crossings.setdefault(slots, set()).update(left)
        crossings.setdefault(WIDTH - slots, set()).update(right)
        clear_tables()
    for boundary, forced in sorted(crossings.items()):
        print(f'Layer {layers}: boundary {boundary} is crossed later in {len(forced)} starts.')
    extra = Counter(index for forced in crossings.values() for index in forced)
    print(f'Layer {layers}: {len(extra)} starts have at least one later boundary to cross.'
          f' {sum(count >= 2 for count in extra.values())} have at least two.', flush=True)
    if layers == 6:
        common = crossings[4] & crossings[6] & crossings[12] & crossings[14]
        print(f'Layer 6: {len(common)} starts must cross every boundary in (4, 6, 12, 14) later.')
    for lo, hi in forbidden_rank_intervals(WIDTH, layers):
        print(f'Layer {layers}: every wire in [{lo}, {hi}) needs a path out of this rank interval.')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--layer-six', action='store_true',
                        help='also check the full cover with four open matchings')
    parser.add_argument('--layer-seven', action='store_true',
                        help='also test the scalar relaxation with five open matchings')
    args = parser.parse_args()
    for width, smallest_block in ((16, 4), (17, 2), (WIDTH, 2)):
        check_width_bound(width, smallest_block)
    profiles = read_cover()
    left, right = cover_bounds(profiles, 1, 3, {})
    forced = tuple((i in left, i in right) for i in range(len(profiles)))
    totals = Counter(int(low) + int(high) for low, high in forced)
    print(f'Layer five: every interior boundary is crossed later for all {len(profiles)} starts.')
    print(f'The left extreme is crossed later in {sum(low for low, _ in forced)} starts.'
          f' The right extreme is crossed later in {sum(high for _, high in forced)} starts.')
    print(f'Additional extreme boundaries forced in the cover: {dict(sorted(totals.items()))}.')
    if args.layer_six or args.layer_seven:
        potentials = json.loads(POTENTIALS.read_text())
        if args.layer_six:
            check_cover_layer(profiles, 6, potentials)
        if args.layer_seven:
            check_cover_layer(profiles, 7, potentials)


if __name__ == '__main__':
    main()
