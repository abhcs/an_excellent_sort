"""Rank intervals required by each possible first-layer activity."""

from argparse import ArgumentParser
from itertools import combinations
import json

from common_endpoint_merger import MAJORITY_ROWS, SYMMETRIC_ROWS, WIDTH, full_words
from common_merger_host_cover import SORTERS, align, census, select
from rank_activity import bit_positions, covers_required_wires, rank_columns
from two_layer_profiles import accepted_inputs


def activity_intervals(width, rows):
    """Find the attainable ranks at either output of an edge or at an idle wire."""
    columns, interval, _ = rank_columns(width, rows)
    bounds = {(a, a): interval(column) for a, column in enumerate(columns)}
    for a, b in combinations(range(width), 2):
        bounds[a, b] = interval(columns[a] & columns[b])
        bounds[b, a] = interval(columns[a] | columns[b])
    return bounds


def common_activity_intervals(width, hosts):
    """Intersect the intervals for each activity separately."""
    images = iter(hosts)
    bounds = activity_intervals(width, next(images))
    for rows in images:
        for activity, (lo, hi) in activity_intervals(width, rows).items():
            old_lo, old_hi = bounds[activity]
            bounds[activity] = max(old_lo, lo), min(old_hi, hi)
    return bounds


def rank_masks(width, suffix):
    reachable = [1 << wire for wire in range(width)]
    for layer in reversed(suffix):
        for a, b in layer:
            reachable[a] = reachable[b] = reachable[a] | reachable[b]
    return tuple(reachable)


def accepted_rank_masks(width, suffix):
    """Exact ranks attainable on real inputs that the suffix sorts."""
    accepted = accepted_inputs(width, suffix)
    full = (1 << width) - 1
    rising = [{0}]
    falling = [{full}]
    for _ in range(width):
        rising.append({row | (1 << bit) for row in rising[-1]
                       for bit in bit_positions(full ^ row) if row | (1 << bit) in accepted})
        falling.append({row ^ (1 << bit) for row in falling[-1]
                        for bit in bit_positions(row) if row ^ (1 << bit) in accepted})
    ranks = [0] * width
    for weight in range(width):
        rank = width - 1 - weight
        for row in rising[weight]:
            for wire in bit_positions(full ^ row):
                if row | (1 << wire) in falling[rank]:
                    ranks[wire] |= 1 << rank
    return tuple(ranks)


def first_matching_feasible(width, bounds, reachable):
    """Check whether a matching can meet the rank requirements of a fixed tail."""
    def fits(wire, mate):
        lo, hi = bounds[wire, mate]
        required = (1 << (hi + 1)) - (1 << lo)
        return required & ~reachable[wire] == 0

    mandatory = sum(1 << wire for wire in range(width) if not fits(wire, wire))
    neighbors = [0] * width
    for a, b in combinations(range(width), 2):
        if fits(a, b) and fits(b, a):
            neighbors[a] |= 1 << b
            neighbors[b] |= 1 << a
    return covers_required_wires(neighbors, mandatory)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--core', choices=('945', '1122'), default='945')
    args = parser.parse_args()
    required = SYMMETRIC_ROWS if args.core == '945' else MAJORITY_ROWS
    data = census()
    covered, bank, _ = select(data, align(data, required))
    hosts = tuple(full_words(host['ordinary']) for host in bank)
    bounds = common_activity_intervals(WIDTH, hosts)
    print(f'{len(hosts)} projected images covering {covered} starts.')
    for name, layers in json.loads(SORTERS.read_text()).items():
        reachable = rank_masks(WIDTH, layers[1:])
        accepted = accepted_rank_masks(WIDTH, layers[1:])
        print(f'{name} tail permits {sum(ranks.bit_count() for ranks in accepted)} wire/rank incidences'
              f' on real inputs, out of {sum(ranks.bit_count() for ranks in reachable)} reachable incidences.')
        if not first_matching_feasible(WIDTH, bounds, reachable):
            print(f'{name} tail excludes every first matching under the structural rank test.')
        elif not first_matching_feasible(WIDTH, bounds, accepted):
            print(f'{name} tail excludes every first matching under the exact rank test.')
        else:
            print(f'{name} tail retains a first matching under the rank test.')
        for wire, mask in enumerate(reachable):
            lo = max(bounds[wire, mate][0] for mate in range(WIDTH))
            hi = min(bounds[wire, mate][1] for mate in range(WIDTH))
            missing = ((1 << (hi + 1)) - (1 << lo)) & ~mask
            if missing:
                print(f'Wire {wire} lacks required ranks {tuple(bit_positions(missing))}'
                      ' after every first activity.')


if __name__ == '__main__':
    main()
