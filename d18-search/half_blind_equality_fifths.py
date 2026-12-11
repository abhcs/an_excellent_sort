"""Reuse nine-wire five-layer proofs at the seven-comparison floor."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from component_clauses import fourth_clauses
from d17_residual_replay import normalized_residual
from diamond_block_replay import compile_token, matching_number, run_prefix
from diamond_classes import fastcore, mapped_image
from four_layer_preparation import minimum_four_layer_comparisons
from nine_wire_prefix_cover import WIDTH, budget_prefixes, cube
from prefix_compression import restriction_state
from preparation_image_cover import image_signature, preparation_images
from two_layer_cover import half_blind_family
from wide_fourth_catalogue import save_results


NARROW = 9


class EqualityCatalogue:
    """Decide five-layer completion and reuse the verdict by signed equivalence."""

    def __init__(self, token):
        self.token = token
        self.buckets = defaultdict(list)
        self.counts = Counter()
        self.proofs = []

    def has_tail(self, image, prefix):
        bucket = self.buckets[image_signature(NARROW, image)]
        for reference, allowed in bucket:
            relation = fastcore.equivalent(reference, image, NARROW, budget=1_000_000)
            if relation is None:
                continue
            if mapped_image(reference, *relation) != image:
                raise ValueError('The five-layer catalogue has an invalid signed equivalence')
            return allowed
        legal = frozenset(fastcore.nonredundant(NARROW, image))
        needed = minimum_four_layer_comparisons(NARROW) - sum(map(len, prefix))
        if matching_number(legal) < needed:
            allowed = False
            self.counts['first matching comparison requirement'] += 1
        else:
            clauses = fourth_clauses(NARROW, prefix[:-1], prefix[-1])
            verdict = run_prefix(self.token, prefix, channels=NARROW, depth=len(prefix) + 5,
                                 block_mode=5, idle=True, component_clauses=clauses, projected=True)
            if len(verdict) < 7 or verdict[6] not in ('FOUND', 'none'):
                raise ValueError('The five-layer replay did not reach a verdict')
            allowed = verdict[6] == 'FOUND'
            self.counts['completable' if allowed else 'direct replay'] += 1
        bucket.append((image, allowed))
        self.proofs.append(dict(preparation=prefix, completable=allowed))
        return allowed


def checked_view(prefix, signs, tracks, *, blind_layers=2):
    layers, positions = normalized_residual(prefix, signs)
    if any(layers[:blind_layers]):
        raise ValueError('The restriction leaves an effective comparison in a blind layer')
    narrow = tuple(tuple(map(tuple, layer)) for layer in layers[blind_layers:])
    image = fastcore.outputs(NARROW, narrow)
    real_tracks = tuple(wire for wire, sign in enumerate(signs) if sign == 0)
    physical = {track: wire for wire, track in enumerate(tracks)}
    destinations = [None] * NARROW
    for track, index in zip(real_tracks, positions, strict=True):
        destinations[index] = physical[track]
    high = sum(1 << wire for wire, track in enumerate(tracks) if signs[track] > 0)
    direct = frozenset(cube(signs))
    for layer in prefix:
        direct = fastcore.apply_layer(WIDTH, direct, layer)
    if {word | high for word in mapped_image(image, destinations, False)} != direct:
        raise ValueError('The normalized image disagrees with the full-width restriction')
    return image, narrow


def equality_census(bank):
    rows = []
    for case, start, middle, fifth in budget_prefixes():
        prefix = (*start, *middle, fifth)
        equality = excluded = 0
        for signs in half_blind_family(WIDTH, start).values():
            gates, tracks, _ = restriction_state(prefix, signs)
            if len(gates) < 7:
                raise ValueError('A saved preparation is below its verified comparison floor')
            if len(gates) == 7:
                image, narrow = checked_view(prefix, signs, tracks)
                excluded += not bank.has_tail(image, narrow)
                equality += 1
        rows.append(dict(case=case, equality=equality, refuted=excluded))
        if len(rows) % 50 == 0:
            print(f'{len(rows)} parents, {bank.counts.total()} distinct narrow images.', flush=True)
    return rows


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--replay-cache', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--full', action='store_true', help='complete the unrestricted equality catalogue')
    args = parser.parse_args()
    with TemporaryDirectory(prefix='d18-half-blind-equality-') as temporary:
        bank = EqualityCatalogue(compile_token(Path(temporary), replay_cache=args.replay_cache))
        rows = equality_census(bank)
        control_counts = dict(bank.counts)
        print(f"{sum(row['refuted'] > 0 for row in rows)} saved continuations fail. "
              f'{control_counts}', flush=True)
        if args.full:
            complete = preparation_images(NARROW, 7)
            for image, gates in complete:
                prefix = tuple((edge,) for edge in gates)
                if fastcore.outputs(NARROW, prefix) != image:
                    raise ValueError('A catalogue representative does not produce the recorded image')
                bank.has_tail(image, prefix)
            print(f'{len(complete)} representatives cover the unrestricted equality. {dict(bank.counts)}', flush=True)
    if args.output:
        save_results(args.output, dict(census=rows, control_counts=control_counts,
                                       totals=bank.counts, proofs=bank.proofs))


if __name__ == '__main__':
    main()
