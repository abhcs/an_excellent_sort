"""Replay five-layer suffix exclusions with rank constraints at successive cuts."""

from argparse import ArgumentParser
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
import json

from backward_rank import joint_quota_columns
from diamond_classes import mapped_image
from fastcore import apply_layer, child_keys, equivalent, outputs
from fifth_slice_families import DEFAULT_PROOFS, checked_layers
from r0381_sparse_thirds import COVER, WIDTH
from rank_activity import (
    bit_positions, compare_rank_columns, filter_rank_columns, nonredundant_columns,
    rank_columns, rank_next_layer, shared_final_columns,
)


@dataclass(frozen=True)
class RankTailResult:
    matchings: int
    one_step_survivors: int
    survivor: tuple | None

    @property
    def excludes(self):
        return self.survivor is None


def matchings_with_common_final(activities, finals):
    """Enumerate first matchings while retaining their common final layers."""
    def search(free, possible):
        if not free:
            yield (), possible
            return
        choices = []
        for wire in bit_positions(free):
            available = tuple((mate, mask & possible) for mate, mask in activities[wire].items()
                              if (mate is None or free >> mate & 1) and mask & possible)
            if not available:
                return
            choices.append((len(available), wire, available))
        _, wire, available = min(choices)
        free ^= 1 << wire
        for mate, support in available:
            if mate is None:
                yield from search(free, support)
            else:
                edge = tuple(sorted((wire, mate)))
                for tail, common in search(free ^ (1 << mate), support):
                    yield (edge, *tail), common

    yield from search((1 << len(activities)) - 1, finals)


def rank_tail(width, image, depth):
    """Test the repeated rank constraints on a full comparator-prefix image."""
    return rank_tail_columns(rank_columns(width, frozenset(image)), depth)


def rank_tail_list(width, image, matchings, depth):
    """Replay one rank exclusion per verified class of resulting images."""
    if not matchings:
        return 0, None
    if len(matchings) == 1:
        matching, = matchings
        result = rank_tail(width, apply_layer(width, image, matching), depth)
        return 0, None if result.excludes else matching
    groups = defaultdict(list)
    for matching, (size, _, _, invariant) in zip(matchings, child_keys(width, image, matchings), strict=True):
        groups[size, invariant].append(matching)
    identity = tuple(range(width))
    reused = 0
    for group in groups.values():
        closed = []
        for matching in group:
            child = apply_layer(width, image, matching)
            for reference in closed:
                if child == reference:
                    break
                witness = equivalent(reference, child, width, budget=10_000)
                if witness is None:
                    continue
                order, dual = witness
                if tuple(sorted(order)) != identity or mapped_image(reference, order, dual) != child:
                    raise ValueError('A cut-five image equivalence failed direct replay')
                break
            else:
                if not rank_tail(width, child, depth).excludes:
                    return reused, matching
                closed.append(child)
                continue
            reused += 1
    return reused, None


def rank_tail_columns(packed, depth):
    """Replay the rank tail using columns that can be shared across many prefixes."""
    if depth < 4:
        raise ValueError('The repeated rank test needs at least four suffix layers')
    remaining = depth - 2
    active, required, _, isolated = filter_rank_columns(
        packed, nonredundant_columns(packed[0]), remaining=remaining, maximal_first=True,
    )
    if isolated is not None:
        return RankTailResult(0, 0, None)
    last, activities = shared_final_columns(
        packed, active, remaining=remaining, required=required,
        maximal_first=True, matching_check=True,
    )
    if not last:
        return RankTailResult(0, 0, None)
    @lru_cache(maxsize=2048)
    def child_activities(child):
        return shared_final_columns(
            child, nonredundant_columns(child[0]), remaining=remaining - 1, matching_check=True,
        )

    checked = survivors = 0
    for matching, finals in matchings_with_common_final(activities, last):
        checked += 1
        if rank_next_layer(*packed, remaining=remaining, previous=matching,
                           maximal_previous=True, final_candidates=finals) is None:
            continue
        survivors += 1
        child = compare_rank_columns(packed, matching)
        candidates, choices = child_activities(child)
        common = candidates & finals
        if common and joint_quota_columns(child, depth - 1, candidates=common, activities=choices)[1]:
            return RankTailResult(checked, survivors, matching)
    return RankTailResult(checked, survivors, None)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--references', action='store_true',
                        help='replay the smaller images used for the signed inclusions')
    args = parser.parse_args()
    prefixes = {row['case_id']: row['layers'] for row in map(json.loads, COVER.read_bytes().splitlines())}
    expected = (((156, 35254, 30110), (195, 120450, 91916)) if args.references
                else ((385, 1954, 1), (405, 2099, 40)))
    for path, counts in zip(DEFAULT_PROOFS, expected, strict=True):
        record = json.loads(path.read_bytes())
        width = record['width'] if args.references else WIDTH
        raw = record['reference'] if args.references else [*prefixes[record['case']], *record['layers']]
        layers = checked_layers(width, raw, 5)
        image = outputs(width, layers)
        result = rank_tail(width, image, 5)
        if not result.excludes or (len(image), result.matchings, result.one_step_survivors) != counts:
            raise ValueError(f'The rank-tail replay changed for {path.name}')
        print(f'{path.name}. {width} wires, {len(image)} rows, {result.matchings:,} first matchings, '
              f'{result.one_step_survivors} rechecked at the next cut. All are excluded.')


if __name__ == '__main__':
    main()
