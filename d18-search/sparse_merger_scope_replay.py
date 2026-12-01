"""Check additional fourth-matching exclusions from sparse merger scopes."""

from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from d17_cut_four import D17CutBank
from d17_cut_two_transport import additional_fourth_scopes
from merger_rank_capacity import normalized_placements
from r0381_block_merger import compile_fiber_counter, compile_token, replay_catalogues
from r0381_obligation_cover import layers_key
from r0381_sparse_thirds import CERTIFICATE, COVER, HERE, WIDTH, cut_three_symmetry_orders
from signed_branch_replay import cut_three
from signed_fourth_cover import fourth_scopes, projection_input, screen_fourths
from sparse_merger_scopes import D17_CAPS, sparse_crossing_scopes, sparse_partition_bank, transported_crossing_scopes


CONTROLS = HERE / 'results' / 'r0169-sparse-merger-scopes.json'


def verify(prefix, controls, counter, mate, cut_bank, header):
    placements = normalized_placements(prefix[0], WIDTH, tuple(D17_CAPS))
    partitions = sparse_partition_bank(WIDTH, prefix, placements)
    if len(partitions[0]) != controls['partition_placements']:
        raise ValueError('The cut-two partition bank changed')
    for row in controls['checks']:
        representative = row['representative']
        third, = layers_key((row['third'],))
        image, ordinary, fibers, states = cut_three(prefix, third, counter, rich_slices=True)
        legal, counts = fourth_scopes(prefix, third, image, ordinary, fibers, fixed_third=True)
        existing = cut_bank.fourth_scopes(counter, image, legal)
        direct = sparse_crossing_scopes((*prefix, third), legal, row['placements'])
        sample = sparse_partition_bank(WIDTH, prefix, row['placements'])
        proposed = transported_crossing_scopes(WIDTH, partitions, third, legal)
        if transported_crossing_scopes(WIDTH, sample, third, legal) != direct or not direct <= proposed:
            raise ValueError(f'The transported scopes changed for representative {representative}')
        extra = additional_fourth_scopes([*existing, *(mask for mask, _ in counts)], proposed)
        if len(extra) != row['additional_scopes']:
            raise ValueError(f'The number of additional scopes changed for representative {representative}')
        symmetries = cut_three_symmetry_orders(image)

        def count(scopes):
            return screen_fourths(mate, header, states, legal, counts, count_only=True, fixed_views=True,
                                  symmetries=symmetries, one_hit_scopes=scopes)[0]

        before, after = count(existing), count([*existing, *extra])
        if [before, after] != row['canonical_fourths']:
            raise ValueError(f'The fourth census changed for representative {representative}')
        print(f'Representative {representative}. {len(extra)} additional scopes exclude '
              f'{before - after:,} of {before:,} canonical fourths.', flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--narrow-replay-cache', type=Path)
    args = parser.parse_args()
    proof = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    cover = COVER.read_bytes()
    if sha256(cover).hexdigest() != proof['cover_sha256']:
        raise ValueError('The two-layer cover changed')
    controls = json.loads(CONTROLS.read_bytes())
    root = next(row for row in map(json.loads, cover.splitlines()) if row['case_id'] == controls['case'])
    with TemporaryDirectory(prefix='d18-sparse-merger-') as scratch:
        directory = Path(scratch)
        counter = compile_fiber_counter(directory)
        bank = D17CutBank(directory)
        mate = directory / 'signed_mate_occupancy_screen'
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / f'{mate.name}.cpp'), '-o', str(mate)], check=True)
        token = compile_token(directory, replay_cache=args.narrow_replay_cache)
        templates, atlas = replay_catalogues(token, proof['templates'], 2, 1)
        header = projection_input(templates, atlas, require_complete=True)
        verify(layers_key(root['layers']), controls, counter, mate, bank, header)


if __name__ == '__main__':
    main()
