"""Replay signed prefix images that resist shortening at cuts two through five."""

from collections import Counter
from hashlib import sha256
import json

from early_fanin_descent import support_trace
from nine_wire_prefix_cover import COVER, WIDTH
from prefix_compression import restriction_state
from sparse_third_projections import read_records
from two_layer_cover import half_blind_family, type_step


DIRECTORY = COVER.parent.parent / 'results'
ARCHIVE = DIRECTORY / 'extreme-image-barrier.json.gz'
LIMITS = (8, 4, 2, 1)


def has_both_merges(first, second):
    """Can each extreme have fewer than nine destinations after layer two?"""
    lows = {a for a, _ in first}
    roles = tuple((a in lows, b in lows) for a, b in second)
    return (True, True) in roles and (False, False) in roles


def extreme_destinations(layers, deleted, sign):
    """Route all one-extreme inputs with a sentinel of the opposite sign."""
    destinations = [set() for _ in LIMITS]
    for marked in range(WIDTH):
        if marked == deleted:
            continue
        row = [0] * WIDTH
        row[deleted], row[marked] = 2 * sign, -sign
        for depth, layer in enumerate(layers, 1):
            row = type_step(row, layer)
            if depth >= 2:
                destinations[depth - 2].add(row.index(-sign))
    return tuple(map(len, destinations))


def check_prefix(prefix, tail):
    if (len(tail) != 3 or any(any(not 0 <= a < b < WIDTH for a, b in layer)
                              or sorted(wire for edge in layer for wire in edge) != list(range(WIDTH))
                              for layer in tail)):
        raise ValueError('The witness does not have three perfect matchings')
    layers = (*prefix, *tail)
    for deleted in range(WIDTH):
        for sign in (-1, 1):
            counts = extreme_destinations(layers, deleted, sign)
            if any(count > limit for count, limit in zip(counts, LIMITS, strict=True)):
                raise ValueError('An extreme landing count does not prevent shortening')

    omissions = {mask for mask in support_trace(WIDTH, layers[:4]) if mask.bit_count() == 16}
    if len(omissions) >= 4:
        raise ValueError('The witness satisfies the proposed four-omission condition')

    views = half_blind_family(WIDTH, prefix)
    for signs in views.values():
        four, _, _ = restriction_state(layers[:4], signs)
        five, _, _ = restriction_state(layers, signs)
        if len(four) < 3 or len(five) < 7:
            raise ValueError('A witness fails a nine-real preparation count')
    return len(omissions), len(views)


def audit():
    source = COVER.read_bytes()
    digest = sha256(source).hexdigest()
    cases = tuple(map(json.loads, source.splitlines()))
    data = read_records(ARCHIVE)
    joint = read_records(DIRECTORY / 'joint-fanin-coverage-census.json.gz')
    if (len(cases) != 411 or digest != read_records(COVER.with_suffix('.summary.json'))['sha256']
            or data['cover_sha256'] != digest or joint['cover_sha256'] != digest):
        raise ValueError('The certificates describe a different two-layer cover')
    weak = {row['case'] for row in joint['cases'] if len(row['omitted']) < 4}
    eligible = set()
    tallies = Counter()
    total_views = 0
    for row in cases:
        case, prefix = row['case_id'], row['layers']
        if has_both_merges(*prefix):
            eligible.add(case)
            omitted, views = check_prefix(prefix, data['witnesses'][case])
            tallies[case in weak, omitted] += 1
            total_views += views
    if eligible != data['witnesses'].keys():
        raise ValueError('The witness set differs from the eligible starts')
    return eligible, weak, tallies, total_views


if __name__ == '__main__':
    eligible, weak, tallies, views = audit()
    print(f'{len(eligible)} starts checked on {36 * len(eligible):,} signed singleton placements.')
    print(f'{len(eligible & weak)} of the {len(weak)} starts with joint fan-in capacity below four.')
    print(f'{views:,} half-blind nine-real views meet both comparison budgets.')
    print('Joint bound below four, witness omissions, starts')
    for (low_capacity, omitted), count in sorted(tallies.items()):
        print(low_capacity, omitted, count)
