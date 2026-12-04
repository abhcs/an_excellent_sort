"""Prove that an eleven-wire preparation before five sorting layers needs twelve gates."""

from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from d17_cut_four import D17CutBank, SignedImageBank
from diamond_block_replay import compile_token, run_prefix
from prefix_compression import restriction_state, restrictions
from preparation_image_cover import preparation_images
from r0381_sparse_thirds import fastcore
from six_layer_preparation import narrow_exclusion, sparse_eleven_sorter


WIDTH = 11
BUDGET = 11
TAIL = 5


def main():
    with TemporaryDirectory(prefix='d18-five-layer-preparation-') as temporary:
        directory = Path(temporary)
        # A singleton seeing three gates would leave fewer than nine at width ten.
        preparations = preparation_images(WIDTH, BUDGET, singleton_limit=2)
        print(f'{len(preparations):,} images in the singleton-limited cover.', flush=True)
        bank = D17CutBank(directory)
        primary = {width: bank.five_layer_bank(width) for width in (9, 10, WIDTH)}
        counts = Counter()
        residual = []
        for image, comparisons in preparations:
            prefix = tuple((edge,) for edge in comparisons)
            if fastcore.outputs(WIDTH, prefix) != image:
                raise ValueError('The recorded preparation produces the wrong image')
            if (width := narrow_exclusion(image, primary)) is not None:
                counts['original D(17)', width] += 1
            elif any(len(restriction_state(prefix, signs)[0]) < 9 for signs in restrictions(WIDTH, 10)):
                counts['one sentinel'] += 1
            elif any(len(restriction_state(prefix, signs)[0]) < 7 for signs in restrictions(WIDTH, 9)):
                counts['two sentinels'] += 1
            else:
                residual.append((image, prefix))
        print(dict(counts), flush=True)

        supplemental = {}
        for width in (9, 10, WIDTH):
            images = {ref: fastcore.outputs(width, layers)
                      for ref, layers in bank.supplemental_templates[width].items()}
            supplemental[width] = SignedImageBank(bank.search, images, width, None,
                                                   min(map(len, images.values())), budget=-1)
        token = compile_token(directory)
        for image, prefix in residual:
            if (width := narrow_exclusion(image, supplemental)) is not None:
                counts['supplemental D(17)', width] += 1
                continue
            result = run_prefix(token, prefix, channels=WIDTH, depth=len(prefix) + TAIL,
                                block_mode=5, idle=True, projected=True)
            if result[TAIL + 1] != 'none':
                raise ValueError(f'Five-layer completion remains for {prefix}')
            counts['direct tail'] += 1
        print(f'All {len(preparations):,} images close. {dict(counts)}.')
    if sum(map(len, sparse_eleven_sorter()[:3])) != 13:
        raise ValueError('The thirteen-comparison upper bound changed')
    print('Verified 12 <= C_5(11) <= 13.')


if __name__ == '__main__':
    main()
