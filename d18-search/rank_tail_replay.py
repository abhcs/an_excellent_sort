"""Replay five-layer suffix exclusions with rank constraints at successive cuts."""

from argparse import ArgumentParser
from dataclasses import dataclass
from functools import lru_cache
import json

from backward_rank import joint_quota_finals
from fastcore import apply_layer, nonredundant, outputs
from fifth_slice_families import DEFAULT_PROOFS, checked_layers
from r0381_sparse_thirds import COVER, WIDTH
from rank_activity import (
    bit_positions, rank_activity_filter, rank_columns, rank_next_layer, shared_final_activity,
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
    if depth < 4:
        raise ValueError('The repeated rank test needs at least four suffix layers')
    image = frozenset(image)
    remaining = depth - 2
    active, required, _, isolated = rank_activity_filter(
        width, image, nonredundant(width, image), remaining=remaining, maximal_first=True,
    )
    if isolated is not None:
        return RankTailResult(0, 0, None)
    last, activities = shared_final_activity(
        width, image, active, remaining=remaining, required=required,
        maximal_first=True, matching_check=True,
    )
    if not last:
        return RankTailResult(0, 0, None)
    columns = rank_columns(width, image)

    @lru_cache(maxsize=2048)
    def child_activities(child):
        return shared_final_activity(
            width, child, nonredundant(width, child), remaining=remaining - 1, matching_check=True,
        )

    checked = survivors = 0
    for matching, finals in matchings_with_common_final(activities, last):
        checked += 1
        if rank_next_layer(*columns, remaining=remaining, previous=matching,
                           maximal_previous=True, final_candidates=finals) is None:
            continue
        survivors += 1
        child = apply_layer(width, image, matching)
        candidates, choices = child_activities(child)
        common = candidates & finals
        if common and joint_quota_finals(width, child, depth - 1, candidates=common, activities=choices)[1]:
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
