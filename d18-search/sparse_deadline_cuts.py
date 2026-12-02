"""Apply D(17) sparse-start deadlines to fourths with six layers left."""

from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path

from diamond_classes import mapped_image
from diamond_slice_discover import check_signed
from diamond_slice_replay import check_layers
from late_layer_rules import FourthMatchings, restrict_deadlines
from merger_rank_capacity import normalized_placements
from r0381_obligation_cover import layers_key
from r0381_sparse_thirds import CERTIFICATE, COVER, HERE, WIDTH, fastcore
from rank_activity import bit_positions
from sparse_merger_scopes import D17_CAPS


CONTROLS = HERE / 'results' / 'r0169-4047-sparse-deadlines.json'


def sparse_deadline_survivors(prefix, width, fourths, *, sign_bank=None):
    """Keep fourths for which the tested restrictions have no sparse schedule."""
    if sign_bank is None:
        sign_bank = {reals: normalized_placements(prefix[0], width, (reals,))
                     for reals in D17_CAPS if reals <= width}
    targets = tuple((reals, ((D17_CAPS[reals],) * 3,)) for reals in sign_bank)
    bank = FourthMatchings(width, fourths)
    survivors = restrict_deadlines(prefix, width, bank, bank.all, targets, sign_bank)
    return tuple(fourths[i] for i in bit_positions(survivors))


def verify(prefix, record):
    signs = record['input_signs']
    if len(signs) != WIDTH or any(type(sign) is not int or sign not in (-1, 0, 1) for sign in signs):
        raise ValueError('Invalid input signs for the sparse deadline proof')
    reals = signs.count(0)
    preparation = layers_key(record['preparation'])
    check_layers(preparation, set(range(reals)))
    if reals not in D17_CAPS or any(len(layer) > D17_CAPS[reals] for layer in preparation):
        raise ValueError('The preparation is outside the proved D(17) caps')
    if len(fastcore.outputs(reals, preparation)) != record['image_size']:
        raise ValueError('The prepared image count changed')

    fourths = layers_key([row['fourth'] for row in record['checks']])
    if not fourths or len(set(fourths)) != len(fourths):
        raise ValueError('Expected distinct fourth matchings')
    for layer in (*prefix, *fourths):
        check_layers((layer,), set(range(WIDTH)))
    if any(a >= b for layer in (*prefix, *fourths, *preparation) for a, b in layer):
        raise ValueError('Expected min-first comparisons')
    if sparse_deadline_survivors(prefix, WIDTH, fourths, sign_bank={reals: (signs,)}):
        raise ValueError('The common signed restriction failed the deadline check')

    wires = tuple(i for i, sign in enumerate(signs) if sign == 0)
    high = sum(1 << i for i, sign in enumerate(signs) if sign > 0)
    at_three = {word | high for word in mapped_image(range(1 << reals), wires, False)}
    for layer in prefix:
        at_three = fastcore.apply_layer(WIDTH, at_three, layer)
    for row, fourth in zip(record['checks'], fourths, strict=True):
        real, fixed, permutation = (row[key] for key in ('real', 'fixed', 'permutation'))
        if (not 0 <= real < 1 << WIDTH or real.bit_count() != reals
                or not 0 <= fixed < 1 << WIDTH or real & fixed or sorted(permutation) != list(range(reals))):
            raise ValueError('Invalid signed output placement')
        image = fastcore.apply_layer(WIDTH, at_three, fourth)
        if len(image) != record['image_size']:
            raise ValueError('The restricted cut-four image count changed')
        check_signed(image, ((reals, preparation),), (0, real, fixed, False, permutation))
    print(f"{len(fourths)} fourths transfer to one {reals}-wire image with "
          f"{record['image_size']} states and no six-layer completion.")
    return set(fourths)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('certificate', nargs='?', type=Path, default=CONTROLS)
    args = parser.parse_args()
    cover = COVER.read_bytes()
    certificate = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    if sha256(cover).hexdigest() != certificate['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    record = json.loads(args.certificate.read_bytes())
    root = next(row for row in map(json.loads, cover.splitlines()) if row['case_id'] == record['case'])
    prefix = layers_key([*root['layers'], record['third']])
    verify(prefix, record)


if __name__ == '__main__':
    main()
