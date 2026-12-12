"""Replay cross-weight cancellation deadlines from the complete D(18) cover."""

from collections import Counter
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from netsat import apply_layers, sorted_mask
from nine_wire_prefix_cover import COVER, WIDTH
from rank_activity import bit_positions
from r0381_obligation_cover import fastcore
from signed_landing_subsumption import has_matching
from sparse_third_projections import read_records
from suffix_rank_gaps import allows_edge, rank_intervals
from two_layer_profiles import accepted_inputs


DEPTH = 10
CONTROL = Path(__file__).with_name('results') / 'dobbelaere18-78-11.json'


def cancellation_limit(remaining, gap):
    """Maximum number of opposite discrepancies that can meet this late."""
    if not remaining or gap + 2 > 1 << remaining:
        return 0
    return ((1 << remaining) - int(gap > 0)) // 2


def cancellation_routes(width, reach, light, heavy):
    """Test whether the two rows have enough origins for the common rank band."""
    low_zeros = width - heavy.bit_count()
    high_zeros = width - light.bit_count()
    wrong = light & ~heavy
    if not wrong:
        return True
    if not 0 < low_zeros <= high_zeros < width:
        raise ValueError('The rows must be ordered by weight')
    band = ((1 << (high_zeros + 1)) - 1) ^ ((1 << (low_zeros - 1)) - 1)
    common = sum(1 << wire for wire, outputs in enumerate(reach) if outputs & band == band)
    forward = heavy & ~light
    if wrong & ~common:
        return False
    cancelled = tuple(bit_positions(forward & common))
    origins = tuple(bit_positions(forward))
    domains = [cancelled] * wrong.bit_count()
    domains.extend(tuple(v for v in origins if reach[v] >> rank & 1)
                   for rank in range(low_zeros, high_zeros))
    return has_matching(domains)


def ending_reach(width, suffix):
    reach = [1 << wire for wire in range(width)]
    for layer in reversed(suffix):
        for a, b in layer:
            merged = reach[a] | reach[b]
            span = ((1 << merged.bit_length()) - 1) ^ ((merged & -merged) - 1)
            if merged != span:
                raise ValueError('The suffix does not have the required consecutive reach sets')
            reach[a] = reach[b] = merged
    return tuple(reach)


def check_controls():
    # Both rows pass the individual rank-interval tests. The only common
    # origins are wires 2 and 3, while both forward changes start on 0 or 1.
    suffix = (((0, 1), (2, 3)), ((1, 2),))
    light, heavy = 8, 3
    reach = ending_reach(4, suffix)
    intervals = rank_intervals(4, suffix)
    for word in (light, heavy):
        boundary = 4 - word.bit_count()
        if any((hi < boundary if word >> wire & 1 else lo >= boundary)
               for wire, (lo, hi) in enumerate(intervals)):
            raise ValueError('The separating example fails a single-row rank interval')
    if (any(not allows_edge(rank_intervals(4, suffix[1:]), a, b) for a, b in suffix[0])
            or cancellation_routes(4, reach, light, heavy)):
        raise ValueError('The paired-origin obstruction did not separate the control')

    network = read_records(CONTROL)['layers']
    if fastcore.outputs(WIDTH, network) != {sorted_mask(WIDTH, weight) for weight in range(WIDTH + 1)}:
        raise ValueError('The eleven-layer control is not a sorter')
    checked = 0
    for remaining in (1, 2, 3):
        tail = network[-remaining:]
        reach = ending_reach(WIDTH, tail)
        rows = sorted(accepted_inputs(WIDTH, tail), key=int.bit_count)
        if any(apply_layers(tail, row) != sorted_mask(WIDTH, row.bit_count()) for row in rows):
            raise ValueError('The accepted row replay failed')
        for light, heavy in combinations(rows, 2):
            gap = heavy.bit_count() - light.bit_count()
            if ((light & ~heavy).bit_count() > cancellation_limit(remaining, gap)
                    or not cancellation_routes(WIDTH, reach, light, heavy)):
                raise ValueError('The new rule rejected a real pair of accepted rows')
            checked += 1
    return checked


def cover_deadlines():
    raw = COVER.read_bytes()
    records = tuple(map(json.loads, raw.splitlines()))
    if len(records) != 411 or sha256(raw).hexdigest() != read_records(COVER.with_suffix('.summary.json'))['sha256']:
        raise ValueError('The complete eighteen-wire cover changed')
    by_deadline = {DEPTH - remaining: Counter() for remaining in (3, 2, 1)}
    for record in records:
        prefix = record['layers']
        first = prefix[0]
        if len(first) != WIDTH // 2 or len({v for edge in first for v in edge}) != WIDTH:
            raise ValueError('The first matching is not perfect')
        reference = apply_layers(prefix, sum(1 << b for _, b in first))
        image = fastcore.outputs(WIDTH, prefix)
        if reference not in image:
            raise ValueError('The reference row is outside its two-layer image')
        worst = dict.fromkeys(by_deadline, 0)
        for row in image:
            gap = abs(row.bit_count() - WIDTH // 2)
            if not gap:
                continue
            wrong = min((row & ~reference).bit_count(), (reference & ~row).bit_count())
            for layer in by_deadline:
                quota = wrong - cancellation_limit(DEPTH - layer, gap)
                worst[layer] = max(worst[layer], quota)
        for layer, quota in worst.items():
            by_deadline[layer][quota] += 1
    return by_deadline


if __name__ == '__main__':
    print(f'Checked {check_controls():,} accepting row pairs and one separating control.', flush=True)
    print('Largest mandatory cancellation count against the weight-nine reference:', flush=True)
    for layer, counts in cover_deadlines().items():
        print(f'By layer {layer}: {dict(sorted(counts.items()))}', flush=True)
