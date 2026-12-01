"""Reuse a closed fourth image when a later partial matching makes it embed."""

from argparse import ArgumentParser
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from d17_cut_four import D17CutBank, fourth_family_screen
from diamond_block_replay import compile_token
from fifth_slice_families import (
    DEFAULT_PROOFS, FixedFourthReplay, checked_family, checked_layers, counted_extensions, read_journal_fourths,
)
from fourth_preimage_families import checked_families, cut_three_image
from local_fourth_switches import switch_rules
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


def direct_image_transfers(parent, fourths, closed):
    images = tuple(fastcore.apply_layer(WIDTH, parent, fourth) for fourth in closed)
    if not images:
        return set()
    transferred = set()
    for fourth in fourths - closed:
        image = fastcore.apply_layer(WIDTH, parent, fourth)
        if any(source <= image for source in images):
            transferred.add(fourth)
    return transferred


def replay_two_edge_neighbors(journal, replay, seed, parent, closed, supports):
    """Replay every recorded perfect fourth differing by two edges from a closed one."""
    fourths = read_journal_fourths(journal)
    root_edges = tuple(set(fourth) for fourth in closed)
    neighbors = [fourth for fourth in fourths - closed
                 if len(fourth) * 2 == WIDTH and any(len(root.difference(fourth)) == 2 for root in root_edges)]
    roots = [fastcore.apply_layer(WIDTH, parent, fourth) for fourth in closed]

    def missing_words(fourth):
        image = fastcore.apply_layer(WIDTH, parent, fourth)
        return min(len(root - image) for root in roots), fourth

    neighbors.sort(key=missing_words)
    unresolved = []
    for index, fourth in enumerate(neighbors, 1):
        print(f'Neighbor {index} of {len(neighbors)}. {json.dumps(fourth)}', flush=True)
        try:
            replay((*seed[:3], fourth, ()), supports)
        except ValueError as error:
            if not str(error).startswith('Retained fourth and fifth'):
                raise
            unresolved.append(fourth)
            print(str(error), flush=True)
    print(f'{len(neighbors) - len(unresolved)} of {len(neighbors)} neighboring fourths excluded.', flush=True)
    proved = closed | (set(neighbors) - set(unresolved))
    transferred = direct_image_transfers(parent, fourths, proved)
    print(f'{len(transferred)} other journal fourths are excluded by direct image inclusion.', flush=True)
    for fourth in sorted(transferred):
        print(json.dumps(fourth))
    still_open = set(unresolved) - transferred
    if still_open:
        raise SystemExit(f'{len(still_open)} neighboring fourths still have unexcluded suffix candidates.')
    return fourths, proved, transferred


def replay_switch_frontier(fourths, replay, seed, parent, closed, supports, limit):
    count, direct, scoped = switch_rules(parent, fourths, closed)
    total_rules = sum(map(len, scoped.values()))
    print(f'{len(direct)} of {count} signed switch neighbors excluded outright, '
          f'{total_rules} conditional fifth rules on {len(scoped)} others.', flush=True)
    ranked = []
    for fourth, rules in scoped.items():
        supports.update(rules)
        image = rules[0][0]
        active = sum(BITS[edge] for edge in shifted_edges(image, fourth))
        # Different trigger families may overlap. Count the largest one.
        coverage = max(counted_extensions(active, scope, pattern) for _, scope, pattern in rules)
        ranked.append((-coverage, fourth))
    print(f'At least {-sum(count for count, _ in ranked):,} active fifth matchings excluded '
          'before the projected join.', flush=True)

    proved = set()
    tried = 0
    for tried, (_, fourth) in enumerate(sorted(ranked)[:limit], 1):
        print(f'Switch target {tried} of {min(limit, len(ranked))}. {json.dumps(fourth)}', flush=True)
        try:
            replay((*seed[:3], fourth, ()), supports)
        except ValueError as error:
            if not str(error).startswith('Retained fourth and fifth'):
                raise
            print(str(error), flush=True)
        else:
            proved.add(fourth)
            print('All six-layer completions of the switch target are excluded.', flush=True)
    print(f'{len(proved)} of {tried} replayed switch neighbors excluded.', flush=True)

    transferred = direct_image_transfers(parent, fourths, proved | direct)
    print(f'{len(transferred)} other journal fourths are excluded by direct image inclusion '
          'from the switch targets.', flush=True)
    for fourth in sorted(transferred):
        print(json.dumps(fourth))
    return direct | proved | transferred


def main():
    records = json.loads(PROOF.read_bytes())
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--narrow-replay-cache', type=Path)
    parser.add_argument('--closed-fourth-cache', type=Path)
    parser.add_argument('--replay-target', type=int, action='append', default=[], choices=range(len(records)),
                        help='index of a fourth to replay, repeatable')
    parser.add_argument('--neighbor-journal', type=Path,
                        help='replay recorded perfect fourths two edges from a proved perfect fourth')
    parser.add_argument('--fourth-projection-proof', type=Path,
                        help='reuse checked fourth projections before the signed switch rounds')
    parser.add_argument('--switch-replays', type=int,
                        help='check signed switch transfers and replay up to this many target fourths per round')
    parser.add_argument('--switch-rounds', type=int, default=1,
                        help='use newly closed perfect fourths as sources for the next round')
    args = parser.parse_args()
    if args.switch_replays is not None and (args.switch_replays < 0 or args.neighbor_journal is None):
        parser.error('--switch-replays requires a nonnegative count and --neighbor-journal')
    if args.fourth_projection_proof is not None and args.neighbor_journal is None:
        parser.error('--fourth-projection-proof requires --neighbor-journal')
    if args.switch_rounds < 1 or (args.switch_rounds > 1 and args.switch_replays is None):
        parser.error('Multiple positive switch rounds require --switch-replays')
    with TemporaryDirectory() as directory:
        directory = Path(directory)
        token = compile_token(directory, replay_cache=args.narrow_replay_cache)
        replay = FixedFourthReplay(directory, token, args.closed_fourth_cache).check
        seed, parent, supports = checked_family(token, json.loads(DEFAULT_PROOFS[0].read_bytes()))
        for path in DEFAULT_PROOFS[1:]:
            _, _, additional = checked_family(token, json.loads(path.read_bytes()))
            supports.update(additional)
        replay(seed, supports)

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
        closed = {seed[3]}
        for index in dict.fromkeys(args.replay_target):
            fourth, _ = targets[index]
            replay((*seed[:3], fourth, ()), supports)
            if len(fourth) * 2 == WIDTH:
                closed.add(fourth)
                print(f'All six-layer completions of target {index} are excluded.', flush=True)
            else:
                print(f'All normalized suffixes of target {index} are excluded.', flush=True)
        if args.neighbor_journal is not None:
            fourths, closed, transferred = replay_two_edge_neighbors(
                args.neighbor_journal, replay, seed, parent, closed, supports,
            )
            remaining = fourths - closed - transferred
            if args.fourth_projection_proof is not None:
                proof = json.loads(args.fourth_projection_proof.read_bytes())
                if cut_three_image(proof) != parent:
                    raise ValueError('The fourth projection proof describes another cut-three image')
                projection_directory = directory / 'fourth_projection'
                projection_directory.mkdir()
                references = D17CutBank(projection_directory).images
                families = checked_families(parent, proof['sources'], references)
                excludes = fourth_family_screen(families)
                projected = {fourth for fourth in remaining if excludes(fourth)}
                remaining.difference_update(projected)
                new_perfect = {fourth for fourth in projected if len(fourth) * 2 == WIDTH}
                closed.update(new_perfect)
                print(f'{len(projected):,} additional fourths excluded by checked projections. '
                      f'{len(new_perfect):,} are perfect and can seed the switch replay.', flush=True)
            if args.switch_replays is not None:
                for round_index in range(args.switch_rounds):
                    print(f'Signed switch round {round_index + 1} of {args.switch_rounds}.', flush=True)
                    proved = replay_switch_frontier(remaining, replay, seed, parent, closed, supports,
                                                    args.switch_replays)
                    remaining.difference_update(proved)
                    closed = {fourth for fourth in proved if len(fourth) * 2 == WIDTH}
                    if not closed:
                        break


if __name__ == '__main__':
    main()
