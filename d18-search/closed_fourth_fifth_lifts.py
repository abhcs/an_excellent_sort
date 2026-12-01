"""Reuse a closed fourth image when a later partial matching makes it embed."""

from argparse import ArgumentParser
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from diamond_block_replay import compile_token
from fifth_slice_families import (
    DEFAULT_PROOFS, checked_family, checked_layers, counted_extensions, replay_closed_fourth,
)
from r0381_sparse_thirds import HERE, WIDTH, fastcore
from signed_branch_replay import shifted_edges
from signed_fourth_cover import BITS


PROOF = HERE / 'results' / 'r0169-4667-closed-fourth-fifth-lifts.json'


def lift_rules(parent, closed_fourth, records):
    """Check that a targeted fifth containing each trigger has no completion."""
    if len(closed_fourth) * 2 != WIDTH:
        raise ValueError('An unconditional seed exclusion requires a perfect fourth')
    source = fastcore.apply_layer(WIDTH, parent, closed_fourth)
    for record in records:
        fourth, = checked_layers(WIDTH, (record['fourth'],), 1)
        trigger, = checked_layers(WIDTH, (record['trigger'],), 1)
        if not trigger:
            raise ValueError('Expected at least one triggering fifth comparison')
        target = fastcore.apply_layer(WIDTH, parent, fourth)
        if not fastcore.apply_layer(WIDTH, source, trigger) <= fastcore.apply_layer(WIDTH, target, trigger):
            raise ValueError('The partial fifth fails the cut-image inclusion')
        mask = sum(BITS[edge] for edge in trigger)
        # A fifth containing all trigger edges acts the same way on the two
        # images outside the trigger. Its other comparisons preserve inclusion.
        yield fourth, (target, mask, mask)


def main():
    records = json.loads(PROOF.read_bytes())
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--narrow-replay-cache', type=Path)
    parser.add_argument('--closed-fourth-cache', type=Path)
    parser.add_argument('--replay-target', type=int, action='append', default=[], choices=range(len(records)),
                        help='index of a fourth to replay, repeatable')
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        directory = Path(directory)
        token = compile_token(directory, replay_cache=args.narrow_replay_cache)
        seed, parent, supports = checked_family(token, json.loads(DEFAULT_PROOFS[0].read_bytes()))
        for path in DEFAULT_PROOFS[1:]:
            _, _, additional = checked_family(token, json.loads(path.read_bytes()))
            supports.update(additional)
        replay_closed_fourth(directory, token, seed, supports, args.closed_fourth_cache)

        targets = tuple(lift_rules(parent, seed[3], records))
        by_fourth = set()
        total = 0
        for index, (fourth, rule) in enumerate(targets):
            image, scope, pattern = rule
            active = sum(BITS[edge] for edge in shifted_edges(image, fourth))
            excluded = counted_extensions(active, scope, pattern)
            if fourth in by_fourth:
                raise ValueError('Multiple transfers to a fourth require an overlap count')
            by_fourth.add(fourth)
            total += excluded
            print(f'Target {index}. The trigger excludes {excluded:,} active fifth matchings.', flush=True)
            supports.add(rule)
        print(f'{total:,} active fifth matchings are excluded before the projected join.', flush=True)
        for index in dict.fromkeys(args.replay_target):
            fourth, _ = targets[index]
            replay_closed_fourth(directory, token, (*seed[:3], fourth, ()), supports, args.closed_fourth_cache)
            if len(fourth) * 2 == WIDTH:
                print(f'All six-layer completions of target {index} are excluded.', flush=True)
            else:
                print(f'All normalized suffixes of target {index} are excluded.', flush=True)


if __name__ == '__main__':
    main()
