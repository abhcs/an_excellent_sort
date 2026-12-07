"""Replay uniform comparison lower bounds before a four-layer sorting suffix."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from diamond_block_replay import compile_token, run_prefix
from diamond_classes import mapped_image
from prefix_compression import restriction_state, structural_trace
from preparation_image_cover import image_signature, preparation_images, respects_singleton_limit
from r0381_obligation_cover import fastcore
from wide_fourth_catalogue import save_results


def minimum_four_layer_comparisons(width):
    """Comparison lower bounds for a preparation of unrestricted depth."""
    if width >= 9:
        return 2 * width - 7
    return {5: 1, 6: 2, 7: 5, 8: 7}.get(width, 0)


def singletons(width):
    for i in range(width):
        for sign in (-1, 1):
            yield tuple(sign if v == i else 0 for v in range(width))


def compare_image(width, gates):
    return fastcore.outputs(width, tuple((edge,) for edge in gates))


def has_four_layer_tail(token, width, gates):
    prefix = tuple((edge,) for edge in gates)
    result = run_prefix(token, prefix, channels=width, depth=len(prefix) + 4,
                        block_mode=4, idle=True, projected=True)
    if len(result) < 6 or result[5] not in ('FOUND', 'none'):
        raise ValueError('The four-layer replay did not reach a verdict')
    return result[5] == 'FOUND'


def fails_six_equality(gates):
    for signs in singletons(7):
        remaining, _ = structural_trace((gates,), signs)
        used = {wire for edge in remaining for wire in edge}
        if len(remaining) < 2 or (len(remaining) == 2 and len(used) < 4):
            return True
    return False


def seven_catalogue(token, count):
    bank = defaultdict(list)
    counts = Counter()
    for image, gates in preparation_images(7, count, singleton_limit=count - 2):
        if compare_image(7, gates) != image:
            raise ValueError('A seven-wire representative does not produce the recorded image')
        if fails_six_equality(gates):
            reason = 'six-wire restriction'
        elif has_four_layer_tail(token, 7, gates):
            counts['completable'] += 1
            continue
        else:
            reason = 'direct replay'
        bank[image_signature(7, image)].append(image)
        counts[reason] += 1
    return bank, counts


def rejected_image(width, gates, bank):
    child = compare_image(width, gates)
    for refuted in bank.get(image_signature(width, child), ()):
        witness = fastcore.equivalent(refuted, child, width, budget=1_000_000)
        if witness is None:
            continue
        if mapped_image(refuted, *witness) != child:
            raise ValueError('The transported preparation image is different')
        return True
    return False


def smaller_witness(width, gates, bank, checked):
    smaller = width - 1
    floor = minimum_four_layer_comparisons(smaller)
    for signs in singletons(width):
        retained, _ = structural_trace((gates,), signs)
        if len(retained) > floor:
            continue
        effective, _, _ = restriction_state((gates,), signs)
        if len(effective) < floor:
            return f'{smaller}-wire count'
        relabel = {wire: i for i, wire in enumerate(v for v, sign in enumerate(signs) if not sign)}
        compact = tuple((relabel[a], relabel[b]) for a, b in effective)
        if ((smaller == 7 and fails_six_equality(compact))
                or (smaller == 8 and not respects_singleton_limit(smaller, compact, 2))):
            return 'two successive deletions'
        if compact not in checked:
            checked[compact] = rejected_image(smaller, compact, bank)
        if checked[compact]:
            return f'{smaller}-wire catalogue'
    return None


def catalogue(token, width, count, smaller_bank, *, keep_images=False):
    bank = defaultdict(list)
    counts = Counter()
    checked = {}
    limit = count - minimum_four_layer_comparisons(width - 1)
    for image, gates in preparation_images(width, count, singleton_limit=limit):
        if compare_image(width, gates) != image:
            raise ValueError('A representative does not produce the recorded preparation image')
        reason = smaller_witness(width, gates, smaller_bank, checked)
        if reason is None:
            if has_four_layer_tail(token, width, gates):
                counts['completable'] += 1
                continue
            reason = 'direct replay'
        if keep_images:
            bank[image_signature(width, image)].append(image)
        counts[reason] += 1
    return bank, counts


def check_nine_sharpness():
    path = Path(__file__).with_name('results') / 'nine-profile-sharpness-recovery.json'
    network = json.loads(path.read_bytes())['records'][0]['result']['network']
    if (len(network) != 7 or sum(map(len, network[:3])) != 11
            or fastcore.outputs(9, network) != frozenset(512 - (1 << i) for i in range(10))):
        raise ValueError('The nine-wire four-layer sharpness sorter failed')


def replay_bounds(token):
    _, seven = seven_catalogue(token, 4)
    print('Seven-wire four-comparison preparations', dict(seven), flush=True)
    if seven['completable']:
        raise ValueError('A four-comparison seven-wire preparation has a four-layer tail')
    bank, seven_equality = seven_catalogue(token, 5)
    print('Seven-wire equality catalogue', dict(seven_equality), flush=True)
    bank, eight = catalogue(token, 8, 7, bank, keep_images=True)
    print('Eight-wire equality catalogue', dict(eight), flush=True)
    _, nine = catalogue(token, 9, 9, bank)
    print('Nine-wire nine-comparison preparations', dict(nine), flush=True)
    if nine['completable']:
        raise ValueError('A nine-comparison nine-wire preparation has a four-layer tail')
    _, ten = catalogue(token, 9, 10, bank)
    print('Nine-wire ten-comparison preparations', dict(ten), flush=True)
    if ten['completable']:
        raise ValueError('A ten-comparison nine-wire preparation has a four-layer tail')
    if (seven.total(), seven_equality.total(), eight.total(), eight['completable'], nine.total(), ten.total()) != (
            12, 52, 238, 13, 2944, 177155):
        raise ValueError('The four-layer preparation covers changed')
    check_nine_sharpness()
    return dict(seven=seven, seven_equality=seven_equality, eight=eight, nine=nine, ten=ten)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--replay-cache', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix='d18-four-layer-bound-') as temporary:
        report = replay_bounds(compile_token(Path(temporary), replay_cache=args.replay_cache))
    if args.output:
        save_results(args.output, report)


if __name__ == '__main__':
    main()
