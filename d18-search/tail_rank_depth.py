"""Rule out fixed tails with backward rank bounds on narrower sorting problems."""

from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
from typing import NamedTuple

from common_merger_first_ranks import rank_masks
from rank_activity import bit_positions
from tail_certificate_profiles import certificate_depth, rank_demands


class RankDepthWitness(NamedTuple):
    interval: tuple[int, int]
    cut: int
    wire: int
    certificates: tuple[int, int]
    available_depth: int


def permutation_support(domains):
    """Drop rank assignments whose arc belongs to no permutation cycle."""
    reachable = list(domains)
    for wire, destinations in enumerate(reachable):
        for source in range(len(reachable)):
            if reachable[source] >> wire & 1:
                reachable[source] |= destinations
    return [sum(1 << rank for rank in bit_positions(mask) if reachable[rank] >> wire & 1)
            for wire, mask in enumerate(domains)]


@lru_cache(maxsize=16_384)
def backward_rank_domains(width, tail):
    """Return outer bounds on accepted ranks at each cut of a standard tail."""
    if not tail:
        return (tuple(1 << wire for wire in range(width)),)
    later = backward_rank_domains(width, tail[1:])
    domains = list(later[0])
    while True:
        previous = domains.copy()
        # A comparison's lower output has a strictly smaller distinct rank.
        for a, b in tail[0]:
            domains[a] &= (1 << (domains[b].bit_length() - 1)) - 1
            domains[b] &= ~((domains[a] & -domains[a]) * 2 - 1)
        domains = permutation_support(domains)
        if domains == previous:
            break
    for a, b in tail[0]:
        domains[a] = domains[b] = domains[a] | domains[b]
    return (tuple(domains), *later)


def restrict_tail(tail, lo, hi):
    return tuple(tuple((a - lo, b - lo) for a, b in layer if lo <= a < b < hi) for layer in tail)


def rank_depth_witness(width, tail, preparation_depth, lo=0):
    """Check one interval and every cut of the known tail."""
    available = [preparation_depth] * width
    for index, domains in enumerate(backward_rank_domains(width, tail)):
        for wire, ((ones, zeros), depth) in enumerate(zip(rank_demands(domains), available, strict=True)):
            if certificate_depth(ones, zeros) > depth:
                return RankDepthWitness((lo, lo + width), preparation_depth + index, lo + wire, (ones, zeros), depth)
        if index < len(tail):
            for a, b in tail[index]:
                available[a] = available[b] = 1 + max(available[a], available[b])
    return None


def projected_rank_depth_witness(width, tail, preparation_depth):
    """Find a contradiction on a proper contiguous interval."""
    for size in range(width - 1, 1, -1):
        # Even a fixed rank at this width could not violate the depth bound.
        if max(certificate_depth(size - wire, wire + 1) for wire in range(size)) <= preparation_depth:
            continue
        for lo in range(width - size + 1):
            local = restrict_tail(tail, lo, lo + size)
            witness = rank_depth_witness(size, local, preparation_depth, lo)
            if witness:
                return witness
    return None


def check_controls():
    """Replay the known sorters and their nearby tail variants."""
    from check_common_merger_tails import nearby_tails

    directory = Path(__file__).with_name('results')
    width = 18
    for name in ('dobbelaere18-78-11.json', 'e18_4_d11.json'):
        layers = json.loads((directory / name).read_text())['layers']
        network = tuple(tuple(map(tuple, layer)) for layer in layers)
        for count in (3, 4, 5):
            tail = network[-count:]
            actual_depth = len(network) - count
            if (rank_depth_witness(width, tail, actual_depth)
                    or projected_rank_depth_witness(width, tail, actual_depth)):
                raise ValueError(f'The replay excluded the known sorter {name}')
            depth = 10 - count
            totals = Counter()
            for candidate in (tail, *nearby_tails(width, tail)):
                if any(certificate_depth(a, b) > depth
                       for a, b in rank_demands(rank_masks(width, candidate))):
                    totals['structural'] += 1
                elif rank_depth_witness(width, candidate, depth):
                    totals['full width'] += 1
                elif projected_rank_depth_witness(width, candidate, depth):
                    totals['proper interval'] += 1
                else:
                    totals['open'] += 1
            print(f'{name}, {count} tail layers, {sum(totals.values())} candidates. '
                  f'Structural {totals["structural"]}, added at full width {totals["full width"]}, '
                  f'added on proper intervals {totals["proper interval"]}, open {totals["open"]}.',
                  flush=True)


if __name__ == '__main__':
    check_controls()
