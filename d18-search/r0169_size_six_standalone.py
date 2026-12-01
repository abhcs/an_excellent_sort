"""Exclude the size-six third frontier of n18-r0169 by signed catalogues."""

from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from augmentation_cover import maximum_idle_size
from dense_third_census import six_frontier
from r0381_block_merger import compile_fiber_counter, compile_token, replay_catalogues
from r0381_obligation_cover import layers_key
from r0381_sparse_thirds import CERTIFICATE, COVER, HERE, WIDTH, fastcore
from r0381_third_cover import augmentable_pairs
from signed_branch_replay import r0169_six_basis, screen_third
from signed_fourth_cover import projection_input


CASE = 'n18-r0169'
EXPANDED_BASES = {
    14: (93, 75_072), 17: (63, 416_943), 18: (75, 504_560), 19: (100, 204_809),
    22: (112, 17_609), 24: (104, 46_553), 26: (96, 184_054), 27: (92, 227_323),
    29: (92, 47_987), 31: (58, 162_719),
}


def expanded_basis(third, *, prefix, counter, mate_screen, header):
    _, states, count, _, opened = screen_third(
        third, prefix=prefix, counter=counter, mate_screen=mate_screen, header=header,
        catalogue_join=True, path_shift=True, six_wire_paths=True, retain_fourth=True,
        fourth_rewrite_order='mask', fourth_symmetries=True,
    )
    if opened:
        raise ValueError(f'{CASE} third {third} admits a projected fourth matching')
    return len(states), count


def verify(root, directory, templates, *, jobs, replay_cache):
    prefix = layers_key(root['layers'])
    image = fastcore.outputs(WIDTH, prefix)
    edges = fastcore.nonredundant(WIDTH, image)
    if maximum_idle_size(augmentable_pairs(image, edges)) != 6:
        raise ValueError(f'The {CASE} static idle bound changed')
    _, labelled, orbits, maximal, thirds = six_frontier(root)
    if (labelled, orbits, maximal, len(thirds)) != (71_232, 33, 32, 32):
        raise ValueError(f'The {CASE} size-six census changed')

    counter = compile_fiber_counter(directory)
    token = compile_token(directory, replay_cache=replay_cache)
    mate, occupancy = (directory / name for name in ('signed_mate_screen', 'signed_mate_occupancy_screen'))
    for binary in (mate, occupancy):
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / f'{binary.name}.cpp'),
                        '-o', str(binary)], check=True)
    prefixes, atlas = replay_catalogues(token, templates, 2, jobs)
    header = projection_input(prefixes, atlas, require_complete=True)
    compact = [(i, third) for i, third in enumerate(thirds) if i not in EXPANDED_BASES]
    total = 0
    basis_sizes = Counter()
    checked = set()
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        small = partial(r0169_six_basis, prefix=prefix, counter=counter, mate_screen=mate, header=header)
        for index, (views, count) in zip((i for i, _ in compact), pool.map(small, (t for _, t in compact)),
                                        strict=True):
            checked.add(index)
            total += count
            basis_sizes[views] += 1
            print(f'{CASE} representative {index}. {views} views exclude {count:,} canonical fourths.', flush=True)
        if total != 3_337_234 or basis_sizes != {16: 19, 17: 2, 18: 1}:
            raise ValueError(f'The {CASE} compact fourth census changed')
        wide = partial(expanded_basis, prefix=prefix, counter=counter, mate_screen=occupancy, header=header)
        for index, observed in zip(EXPANDED_BASES, pool.map(wide, (thirds[i] for i in EXPANDED_BASES)), strict=True):
            if observed != EXPANDED_BASES[index]:
                raise ValueError(f'The {CASE} expanded fourth census changed for representative {index}')
            checked.add(index)
            views, count = observed
            total += count
            print(f'{CASE} representative {index}. {views} views exclude {count:,} canonical fourths.', flush=True)
    if checked != set(range(len(thirds))):
        raise ValueError(f'The {CASE} replay missed a normalized representative')
    print(f'{CASE}. All {len(checked)} size-six thirds excluded across {total:,} canonical fourths.', flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=1)
    parser.add_argument('--narrow-replay-cache', type=Path)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    proof = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    raw = COVER.read_bytes()
    if sha256(raw).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    root = next(row for row in map(json.loads, raw.splitlines()) if row['case_id'] == CASE)
    with TemporaryDirectory(prefix='d18-r0169-standalone-') as scratch:
        verify(root, Path(scratch), proof['templates'], jobs=args.jobs, replay_cache=args.narrow_replay_cache)


if __name__ == '__main__':
    main()
