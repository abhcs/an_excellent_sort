"""Constrain isolated-pair mergers by three- and four-real projections."""

from argparse import ArgumentParser
from collections import Counter
from functools import cache
import gzip
from itertools import combinations
import json
from pathlib import Path

from late_pair_acceptance import VARIABLES, accepted_ordinary, has_required_contacts, weight_masks
from pair_chain_components import DEPTH, PAIR, TRACE, WIDTH, chain_component
from paired_rank_paths import adjacent_pair_meetings
from rank_activity import bit_positions
from tail_certificate_profiles import certificate_depth, rank_demands


RESULTS = Path(__file__).with_name('results')
WITNESS = RESULTS / 'late-pair-projection-witness.json'
CORRIDOR_WITNESS = RESULTS / 'late-pair-corridor-witness.json'


def projected_rank_blocks(width, layers, pair, ordinary_count):
    """Find possible first output ranks of each projected merger.

    A real track meeting a sentinel may use either output. The choice
    is shared by the whole miniature image, as for a fixed sentinel.
    """
    size = ordinary_count + 2
    sorted_rows = sum(1 << ((1 << size) - (1 << zeros)) for zeros in range(size + 1))

    @cache
    def compare(image, comparators):
        result = 0
        for word in bit_positions(image):
            for low, high in comparators:
                endpoints = (1 << low) | (1 << high)
                if (word & endpoints) == 1 << low:
                    word ^= endpoints
            result |= 1 << word
        return result

    @cache
    def relabel(image, positions):
        result = 0
        for word in bit_positions(image):
            result |= 1 << sum(1 << positions[bit] for bit in bit_positions(word))
        return result

    @cache
    def transitions(time, occupied):
        ordered = tuple(bit_positions(occupied))
        index = {wire: i for i, wire in enumerate(ordered)}
        comparators = []
        placements = [ordered]
        for left, right in layers[time]:
            if left in index and right in index:
                comparators.append((index[left], index[right]))
            elif left in index or right in index:
                real, sentinel = (left, right) if left in index else (right, left)
                i = index[real]
                placements += [p[:i] + (sentinel,) + p[i + 1:] for p in placements]

        choices = []
        for placement in placements:
            new_index = {wire: i for i, wire in enumerate(sorted(placement))}
            choices.append((sum(1 << wire for wire in placement),
                            tuple(new_index[wire] for wire in placement)))
        return tuple(comparators), tuple(choices)

    @cache
    def complete(time, occupied, image):
        if time == len(layers):
            first = (occupied & -occupied).bit_length() - 1
            if image & ~sorted_rows or occupied != ((1 << size) - 1) << first:
                return 0
            return 1 << first

        comparators, choices = transitions(time, occupied)
        image = compare(image, comparators)
        ranks = 0
        for placement, positions in choices:
            ranks |= complete(time + 1, placement, relabel(image, positions))
        return ranks

    ordinary = tuple(wire for wire in range(width) if wire not in pair)
    result = {}
    for free in combinations(ordinary, ordinary_count):
        occupied = tuple(sorted((*pair, *free)))
        low, high = (1 << occupied.index(wire) for wire in pair)
        product = sum(1 << word for word in range(1 << size) if not (word & low and not word & high))
        result[free] = complete(0, sum(1 << wire for wire in occupied), product)
    return result


def exchange_domains(ranks, squares):
    """Narrow rank intervals using permissible adjacent exchanges."""
    width = len(ranks)
    rivals = [[0] * (width - 1) for _ in ranks]
    for (left, right), boundaries in squares.items():
        for rank in bit_positions(boundaries):
            rivals[left][rank] |= 1 << right
            rivals[right][rank] |= 1 << left

    rank_demands(ranks)  # Verify that the sorted reference order is permitted.
    ranks = tuple(ranks)
    full = (1 << width) - 1
    while True:
        adjacent = [sum(1 << wire for wire, r in enumerate(ranks) if ((r >> rank) & 3) == 3)
                    for rank in range(width - 1)]
        partners = [tuple(rivals[wire][rank] & mask if mask >> wire & 1 else 0
                          for rank, mask in enumerate(adjacent)) for wire in range(width)]
        later = [0] * width
        for wire in reversed(range(width)):
            swappable = 0
            for choices in partners[wire]:
                swappable |= choices
            higher_wires = full ^ ((1 << (wire + 1)) - 1)
            fixed_later = higher_wires & ~swappable
            later[wire] = fixed_later
            for other in bit_positions(fixed_later):
                later[wire] |= later[other]

        narrowed = []
        for wire in range(width):
            before = sum((mask >> wire) & 1 for mask in later)
            after = later[wire].bit_count()
            low = high = wire
            while low > before and partners[wire][low - 1]:
                low -= 1
            while high < width - 1 - after and partners[wire][high]:
                high += 1
            narrowed.append((1 << (high + 1)) - (1 << low))
        narrowed = tuple(narrowed)
        if narrowed == ranks:
            return ranks
        ranks = narrowed


def meeting_constraints(width, layers, pair):
    """Relax the projections to separate two-real meetings."""
    meetings = adjacent_pair_meetings(width, layers)
    low, high = pair
    ordinary = tuple(wire for wire in range(width) if wire not in pair)
    ranks = tuple(meetings[tuple(sorted((low, wire)))] & (meetings[tuple(sorted((wire, high)))] >> 1)
                  for wire in ordinary)
    squares = {}
    for a, b in combinations(range(len(ordinary)), 2):
        shifts = meetings[ordinary[a], ordinary[b]]
        squares[a, b] = shifts & (shifts >> 1) & (shifts >> 2)
    return ranks, squares


def depth_bound(ranks):
    return max(certificate_depth(ones, zeros) for ones, zeros in rank_demands(ranks))


def cube_ranks(image, free, weights):
    """Read output blocks of genuine ordinary cubes from the accepted image."""
    width = len(VARIABLES)
    bases = image
    for wire in free:
        step = 1 << wire
        bases &= (bases >> step) & ~VARIABLES[wire]
    fixed = width - len(free)
    return sum(1 << rank for rank in range(fixed + 1) if bases & weights[fixed - rank])


def check_cubes(image, projected):
    """Directly verify that the routing relaxation allows every accepted cube."""
    weights = weight_masks()
    for free, ranks in projected.items():
        if cube_ranks(image, tuple(wire - 1 for wire in free), weights) & ~ranks:
            raise ValueError('The projection lost an accepted cube')

def check(tail, *, verify_cubes=False):
    before, separate_squares = meeting_constraints(WIDTH, tail, PAIR)
    triples = projected_rank_blocks(WIDTH, tail, PAIR, 1)
    quads = projected_rank_blocks(WIDTH, tail, PAIR, 2)
    if verify_cubes:
        image = accepted_ordinary(tail, PAIR)
        width = len(VARIABLES)
        reference = sum(1 << ((1 << width) - (1 << zeros)) for zeros in range(width + 1))
        if image & reference != reference:
            raise ValueError('The witness is not a merger of the two sorted runs')
        check_cubes(image, triples)
        check_cubes(image, quads)
    ranks = tuple(triples.values())
    squares = {(a - 1, b - 1): mask for (a, b), mask in quads.items()}
    four_only = exchange_domains(before, squares)
    together = exchange_domains(ranks, squares)
    separate = exchange_domains(before, separate_squares)
    return tuple(map(depth_bound, (separate, ranks, four_only, together))), ranks, four_only


def check_shared_host_square():
    """Replay one four-real constraint for all hosts in the 945-row cover."""
    from common_endpoint_merger import SYMMETRIC_ROWS
    from common_merger_host_cover import SORTERS, align, select
    from isolated_pair_descent import census
    from late_pair_acceptance import PAIR as HOST_PAIR, RUN

    data = census()
    covered, hosts, _ = select(data, align(data, SYMMETRIC_ROWS))
    if (covered, len(hosts)) != (208, 100):
        raise ValueError('The projected host cover changed')
    free = (1, 16)
    rank = 3
    left, right = (1 << RUN.index(wire) for wire in free)
    toggles = (0, left, right, left | right)
    ones = len(RUN) - len(free) - rank
    for host in hosts:
        rows = set(host['ordinary'])
        if not any(not row & (left | right) and row.bit_count() == ones
                   and all((row | toggle) in rows for toggle in toggles) for row in rows):
            raise ValueError('A host lacks the common square')
    for tail in json.loads(SORTERS.read_text()).values():
        meetings = adjacent_pair_meetings(WIDTH, tail)
        projected = projected_rank_blocks(WIDTH, tail, HOST_PAIR, 2)
        if meetings[free] >> rank & 7 != 7 or projected[free] >> rank & 1:
            raise ValueError('The shared square no longer separates the route tests')
    print('A single four-real projection excludes both recorded mergers for all 100 aligned hosts.')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--trace', action='store_true', help='include the 300 earlier candidate endings')
    parser.add_argument('--hosts', action='store_true', help='rebuild the 208-start aligned host cover')
    args = parser.parse_args()
    with WITNESS.open() as stream:
        tail = json.load(stream)
    if len(tail) != DEPTH or not has_required_contacts(tail, PAIR):
        raise ValueError('The witness no longer meets the delayed contact requirements')
    bounds, ranks, four_only = check(tail, verify_cubes=True)
    if (bounds != (5, 6, 6, 6) or rank_demands(ranks)[8] != (7, 5)
            or four_only[6] != sum(1 << rank for rank in range(5, 10))):
        raise ValueError('The delayed merger no longer separates the projection tests')
    print(f'Delayed merger witness depth bounds {bounds}. '
          f'Four-real projection confines ordinary wire 6 to ranks {list(bit_positions(four_only[6]))}.')

    corridor_tail = json.loads(CORRIDOR_WITNESS.read_text())
    bounds, _, _ = check(corridor_tail, verify_cubes=True)
    image = accepted_ordinary(corridor_tail, PAIR)
    weights = weight_masks()
    actual = tuple(cube_ranks(image, (wire,), weights) for wire in range(len(VARIABLES)))
    component = chain_component(image, VARIABLES)
    if (bounds != (5, 5, 6, 6) or depth_bound(actual) != DEPTH or component.size != 4_480
            or not set(range(4, 12)) <= component.swap_boundaries):
        raise ValueError('The corridor witness no longer separates the three- and four-real tests')
    projected = projected_rank_blocks(WIDTH, corridor_tail, PAIR, 2)
    blocked = (1 << 5) | (1 << 7)
    if any(ranks & blocked for pair, ranks in projected.items() if 8 in pair):
        raise ValueError('An exchange escaped the witness rank band')
    print('The corridor witness meets the three-real depth bound with genuine cubes. '
          'The four-real test confines ordinary wire 7 to ranks 6 and 7, requiring six preparation layers.')

    if args.trace:
        with gzip.open(TRACE, 'rt') as stream:
            records = json.load(stream)
        results = Counter(check(record['layers'])[0] for record in records)
        improved = sum(count for (_, three, _, combined), count in results.items() if combined > three)
        if (sum(results.values()) != 300 or improved != 13
                or any(bounds[-1] <= DEPTH for bounds in results)):
            raise ValueError('Unexpected preparation depth on the earlier trace')
        print('Meeting, three-real, four-real, and combined depth bounds', dict(sorted(results.items())))

    if args.hosts:
        check_shared_host_square()


if __name__ == '__main__':
    main()
