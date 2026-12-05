"""Apply the singleton preparation-count bound before the fourth matching."""

from argparse import ArgumentParser
from pathlib import Path

from fifth_slice_families import checked_layers
from merger_rank_capacity import normalized_placements
from preparation_comparisons import add_scope, minimum_comparisons
from preparation_landings import matching_mask, prepare
from prefix_compression import restriction_state
from signed_fourth_cover import INCIDENT, WIDTH
from sparse_third_projections import read_records, write_records
from two_layer_cover import type_step


def fourth_landing_requirements(layers, width):
    """Map a scope and its optional extra-hit edges to the required count."""
    bound = minimum_comparisons(width)
    narrower = minimum_comparisons(width - 1)
    first, second, _ = layers
    # A nonrepeated second-layer edge joins two independent first-layer components.
    fresh = set(second).difference(first)
    second_floor = max(0, len(fresh) - (WIDTH - width))
    limit = max(bound, narrower + len(layers)) - 1
    ordinary = {}
    strengthened = {}
    for signs in normalized_placements(first, WIDTH, (width,)):
        first_count = sum(signs[a] == signs[b] == 0 for a, b in first)
        if first_count + second_floor > limit:
            continue
        at_one = type_step(signs, first)
        if first_count + sum(at_one[a] == at_one[b] == 0 for a, b in fresh) > limit:
            continue
        state = prepare(layers, signs)
        if state.comparisons > limit:
            continue
        scope = state.effective
        need = bound - state.comparisons
        add_scope(ordinary, scope, need)
        visits = tuple(map(max, state.lows, state.highs))
        longest = max(visits)
        if narrower + longest < bound:
            continue
        need = narrower + longest - state.comparisons
        if need <= 0:
            continue
        marked = 0
        for wire, length in enumerate(visits):
            if length == longest:
                marked |= INCIDENT[wire]
        add_scope(strengthened, (scope, scope & marked), need)
    return ordinary, strengthened


def screen_fourths(fourths, ordinary, strengthened):
    """Return the baseline count and the fourths passing the landing rule."""
    ordered = {matching_mask(fourth): fourth for fourth in fourths}
    masks = set(ordered)
    for scope, need in sorted(ordinary.items(), key=lambda row: (row[0].bit_count(), -row[1])):
        masks = {mask for mask in masks if (mask & scope).bit_count() >= need}
    baseline = len(masks)
    for (scope, guarded), need in sorted(strengthened.items(), key=lambda row: (row[0][0].bit_count(), -row[1])):
        masks = {mask for mask in masks if (mask & scope).bit_count() >= need + bool(mask & guarded)}
    return baseline, [fourth for mask, fourth in ordered.items() if mask in masks]


def replay_exclusions(records):
    """Verify the saved exclusions directly on their narrower restrictions."""
    checked = set()
    for record in records:
        prefix = checked_layers(WIDTH, record['layers'], 3)
        for entry in record['exclusions']:
            fourth, = checked_layers(WIDTH, (entry['fourth'],), 1)
            layers = (*prefix, fourth)
            signs = tuple(entry['signs'])
            width = signs.count(0)
            if (len(signs) != WIDTH or any(type(sign) is not int or sign not in (-1, 0, 1) for sign in signs)
                    or minimum_comparisons(width) <= 0):
                raise ValueError('Invalid signed restriction in a fourth exclusion')
            comparisons, _, _ = restriction_state(layers, signs)
            if len(comparisons) >= minimum_comparisons(width) or layers in checked:
                raise ValueError('The signed restriction fails to prove a distinct fourth exclusion')
            checked.add(layers)
    if not checked:
        raise ValueError('The proof has no fourth exclusions')
    return len(checked)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('residuals', type=Path)
    parser.add_argument('--width', type=int, action='append', choices=range(10, WIDTH + 1))
    parser.add_argument('--output', type=Path, help='save the remaining fourth matchings')
    parser.add_argument('--proof', action='store_true', help='check a saved signed exclusion archive')
    args = parser.parse_args()
    if args.proof:
        if args.output or args.width:
            parser.error('A proof already supplies its signed restrictions')
        checked = replay_exclusions(read_records(args.residuals))
        print(f'{checked:,} fourth exclusions verified by signed restrictions.')
        return
    if args.output and args.output.resolve() == args.residuals.resolve():
        parser.error('The input and output archives need separate paths')
    widths = tuple(dict.fromkeys(args.width or (12, 13, 14)))
    remaining = []
    for record in read_records(args.residuals):
        layers = checked_layers(WIDTH, record['layers'], 3)
        fourths = tuple(checked_layers(WIDTH, (fourth,), 1)[0] for fourth in record['fourths'])
        if len(set(fourths)) != len(fourths):
            raise ValueError('The residual archive repeats a fourth')
        ordinary = {}
        strengthened = {}
        for width in widths:
            counts, landings = fourth_landing_requirements(layers, width)
            for scope, minimum in counts.items():
                add_scope(ordinary, scope, minimum)
            for key, minimum in landings.items():
                add_scope(strengthened, key, minimum)
        baseline, survivors = screen_fourths(fourths, ordinary, strengthened)
        print(layers[2], f'{len(fourths):,} fourths, {baseline:,} after ordinary counts, '
              f'{len(survivors):,} after the singleton landing bound.', flush=True)
        if args.output:
            remaining.append(dict(layers=layers, fourths=survivors))
    if args.output:
        write_records(args.output, remaining)


if __name__ == '__main__':
    main()
