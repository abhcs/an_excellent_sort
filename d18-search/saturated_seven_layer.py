"""Replay the thirteen-wire preparation bound and apply it at cut two."""

from argparse import ArgumentParser
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from augmentation_cover import adjacency
from catalogue_single_effect_census import count_increase, open_six
from catalogue_single_effects import SevenLayerScreen
from catalogue_third_transfers import has_matching
from merger_rank_capacity import normalized_placements
from preparation_comparisons import effective_edges
from prefix_compression import restriction_state
from r0381_obligation_cover import COVER, WIDTH, fastcore, layers_key, prefix_image
from seven_layer_preparation import minimum_seven_layer_comparisons
from signed_fourth_cover import BITS
from sparse_third_descent import compile_counter
from sparse_third_projections import SecondSlots, read_records
from two_layer_cover import type_step
from wide_fourth_catalogue import save_results


SATURATED_THIRTEEN = (
    (((0, 1), (3, 4), (5, 6), (7, 8), (9, 10)), ((0, 2),)),
    (((0, 1), (2, 3), (4, 5), (6, 7), (8, 9)), ((0, 2),)),
)


def replay_thirteen(directory, replay_cache, *, screen=None):
    if screen is None:
        screen = SevenLayerScreen(directory, replay_cache)
    for first, second in SATURATED_THIRTEEN:
        image = fastcore.outputs(13, (first, second))
        counts = screen.screen_image(13, image, tail_limit=0)
        if counts['nine'] != 0:
            raise ValueError('A saturated thirteen-wire preparation survives the initial fourth screen')
        yield dict(layers=(first, second), states=len(image), scoped_fourths=counts['fourths'])


def add_third_profile(profiles, active, columns, capacity):
    charged = active.intersection(effective_edges(columns))
    missing = columns.count(None)
    # Every edge avoiding charges uses a sentinel or compares ordered reals.
    ordered = adjacency((a, b) for a, b in active - charged
                        if columns[a] is not None and columns[b] is not None)
    profile = SecondSlots(0, 0, sum(BITS[edge] for edge in charged), capacity)
    for size, rows in profiles.items():
        need_ordered = size - missing - capacity
        if need_ordered <= 0 or has_matching(ordered, need_ordered):
            rows.add(profile)


def third_count_profiles(prefix, active, sizes, *, minimum_for_width=minimum_seven_layer_comparisons):
    """Group signed restrictions by their chargeable edges and matching cap."""
    first, second = prefix
    if (len(first) != WIDTH // 2 or len({wire for edge in first for wire in edge}) != WIDTH
            or set(first) & set(second)):
        raise ValueError('The preparation count requires a perfect first layer with no repeated gate')
    profiles = {size: set() for size in sizes}
    for width in range(13, WIDTH + 1):
        missing = WIDTH - width
        minimum = minimum_for_width(width)
        second_floor = max(0, len(second) - missing)
        if len(first) - missing + second_floor >= minimum:
            continue
        for signs in normalized_placements(first, WIDTH, (width,)):
            first_count = sum(signs[a] == signs[b] == 0 for a, b in first)
            if first_count + second_floor >= minimum:
                continue
            at_one = type_step(signs, first)
            retained = first_count + sum(at_one[a] == at_one[b] == 0 for a, b in second)
            if retained >= minimum:
                continue
            gates, tracks, functions = restriction_state(prefix, signs)
            if len(gates) != retained:
                raise ValueError('The signed cut-two comparison counts disagree')
            columns = tuple(functions.get(track) for track in tracks)
            add_third_profile(profiles, active, columns, minimum - retained - 1)
    return profiles


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--size', action='append', type=int, choices=(7, 8, 9))
    parser.add_argument('--case', action='append')
    parser.add_argument('--frontier', type=Path, help='also screen this checked size-six residual')
    parser.add_argument('--output', type=Path)
    parser.add_argument('--replay-cache', type=Path)
    args = parser.parse_args()
    if args.output and args.frontier and args.output.resolve() == args.frontier.resolve():
        parser.error('The input and output must be different files')
    cases = {row['case_id']: layers_key(row['layers']) for row in map(json.loads, COVER.read_bytes().splitlines())}
    sizes = set(args.size or ())
    frontier_case = None
    if args.frontier:
        frontier, = read_records(args.frontier)
        frontier_case = frontier['case']
    selected = set(args.case or cases)
    if frontier_case is not None:
        selected.add(frontier_case)
    if not selected <= cases.keys():
        parser.error('Unknown two-layer start')
    with TemporaryDirectory(prefix='d18-saturated-seven-') as temporary:
        directory = Path(temporary)
        proofs = tuple(replay_thirteen(directory, args.replay_cache))
        for proof in proofs:
            print(proof, flush=True)
        counter = compile_counter(directory) if sizes else None
        report = dict(proofs=proofs, census=[], residual=None)
        for name in sorted(selected):
            prefix = cases[name]
            own_sizes = sizes | ({6} if name == frontier_case else set())
            if not own_sizes or (len(prefix[1]) >= 8 and name != frontier_case):
                continue
            parent = prefix_image(prefix)
            active = set(fastcore.nonredundant(WIDTH, parent))
            profiles = third_count_profiles(prefix, active, own_sizes)
            if name == frontier_case:
                residual = open_six(args.frontier, name, parent, profiles[6])
                report['residual'] = residual
                print({key: value for key, value in residual.items() if key != 'open_thirds'}, flush=True)
            for size in sorted(sizes):
                _, excluded = count_increase(prefix, (), profiles[size], counter, size) if profiles[size] else (0, 0)
                row = dict(case=name, size=size, profiles=len(profiles[size]), excluded=excluded)
                report['census'].append(row)
                print(row, flush=True)
            if args.output:
                save_results(args.output, report)
        if args.output:
            save_results(args.output, report)


if __name__ == '__main__':
    main()
