"""Join signed first-matching catalogues conditioned on one shared last layer."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import cache
import gzip
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from d17_fifth_intersection import edge_bits, nonredundant_mask, suffix_matchings
from d17_fourth_compatibility import checked_slice, edge_geometry, edges_in, extensions, join, lift
from diamond_block_replay import compile_token
from sixth_matching_compatibility import (
    AMBIENT, CERTIFICATE, NARROW, PREFIXES, fastcore, fifth_preimage, verify_parents,
)


SUBSETS = (
    (3, (0, 2, 3), 1),
    (39, (0, 2, 3), 1),
    (39, (0, 1, 3), 2),
    (41, (0, 2), 2),
    (41, (0, 1, 2), 1),
    (41, (0, 1, 3), 1),
    (41, (0, 2, 3), 3),
    (42, (0, 1, 3), 1),
    (46, (0, 1, 4), 3),
)


def maximal_final_masks(width):
    """Generate adjacent matchings with no two consecutive idle wires."""
    def extend(rank, idle):
        if rank == width:
            yield 0
            return
        if not idle:
            yield from extend(rank + 1, True)
        if rank + 1 < width:
            for rest in extend(rank + 2, False):
                yield (1 << rank) | rest

    return tuple(extend(0, False))


def project_final(mask, shift, width, *, dual=False):
    """Keep the last comparisons with both outputs in the real rank interval."""
    local = (mask >> shift) & ((1 << (width - 1)) - 1)
    if dual:
        return sum(1 << (width - 2 - i) for i in edges_in(local))
    return local


def matching_families(prefixes, templates, catalogues, parents, ordinary, fixed_ending):
    edge_map = edge_bits(AMBIENT)
    geometry = edge_geometry(AMBIENT)
    all_edges = (1 << len(edge_map)) - 1
    endings = maximal_final_masks(AMBIENT)
    if len(endings) != 114 or len(set(endings)) != 114:
        raise ValueError('The maximal last-layer cover changed')

    @cache
    def unconditional(ref):
        width, prefix = templates[ref]
        rows = suffix_matchings(ordinary, width, prefix)
        if rows != catalogues[ref][1]:
            raise ValueError('The unconditional catalogue changed')
        return rows

    @cache
    def conditioned(ref, mask):
        width, prefix = templates[ref]
        rows = suffix_matchings(fixed_ending, width, prefix, final_mask=mask)
        if set(rows) - set(unconditional(ref)):
            raise ValueError('Fixing a last layer added a first matching')
        return rows

    families = defaultdict(set)
    for case, subset, expected in SUBSETS:
        four = prefixes[case][:4]
        fifth = prefixes[case][4]
        selected = sum(edge_map[edge] for edge in fifth)
        witnesses = parents[case]
        views = []
        sensitive = 0
        for index in subset:
            ref, real, fixed, permutation, input_real, input_fixed = witnesses[index]
            if fixed.bit_count() != input_fixed.bit_count():
                raise ValueError('A signed restriction changed the number of high sentinels')
            restricted, scope = fifth_preimage(four, input_real, input_fixed)
            sensitive |= scope
            after = fastcore.apply_layer(AMBIENT, restricted, fifth)
            checked_slice(after, templates, ref, real, fixed, False, permutation, NARROW, ambient=AMBIENT)
            physical = tuple(edges_in(real))
            destinations = tuple(physical[i] for i in permutation)
            views.append((ref, AMBIENT - NARROW - fixed.bit_count(), destinations))

        _, old = join([lift(catalogues[ref][0], unconditional(ref), destinations, ambient=AMBIENT)
                       for ref, _, destinations in views], all_edges)
        if len(old) != expected:
            raise ValueError('The first-matching-only join changed')
        patterns = {tuple(project_final(last, shift, NARROW) for _, shift, _ in views) for last in endings}
        for pattern in sorted(patterns):
            lifted = [lift(catalogues[ref][0], conditioned(ref, mask), destinations, ambient=AMBIENT)
                      for (ref, _, destinations), mask in zip(views, pattern, strict=True)]
            if join(lifted, all_edges)[1]:
                raise ValueError('A common first and last layer survived')

        active = nonredundant_mask(AMBIENT, fastcore.outputs(AMBIENT, four))
        required = selected & sensitive
        occupied = sum(geometry[i][1] for i in edges_in(required))
        family = set(extensions(sensitive, {(required, occupied)}, active, ambient=AMBIENT))
        families[four].update(family)
        print(f'Case {case}, views {subset}. Checked {len(patterns)} last-layer projections. '
              f'The proof excludes {len(family):,} fifth matchings.', flush=True)
    print(f'{conditioned.cache_info().currsize:,} distinct first-layer catalogues with a fixed last layer.')
    return families


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--narrow-replay-cache', type=Path)
    args = parser.parse_args()
    archive = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    source = PREFIXES.read_bytes()
    if sha256(source).hexdigest() != archive['prefix_sha256']:
        raise ValueError('The saved five-layer prefixes changed')
    raw = list(map(json.loads, source.splitlines()))
    prefixes = tuple(tuple(tuple(map(tuple, layer)) for layer in row['layers']) for row in raw)
    templates = tuple((NARROW, tuple(tuple(map(tuple, layer)) for layer in layers))
                      for layers, _ in archive['templates'])
    catalogues = tuple((nonredundant_mask(NARROW, fastcore.outputs(NARROW, prefix)), tuple(rows))
                       for (_, prefix), (_, rows) in zip(templates, archive['templates'], strict=True))
    _, earlier = verify_parents(raw, templates, catalogues, archive['parents'])
    if sorted(map(len, earlier.values())) != archive['fifth_counts']:
        raise ValueError('The earlier sixth-matching proof families changed')
    with TemporaryDirectory(prefix='d18-terminal-matching-') as temporary:
        directory = Path(temporary)
        ordinary = compile_token(directory, replay_cache=args.narrow_replay_cache)
        fixed_ending = compile_token(directory, replay_cache=args.narrow_replay_cache, fixed_ending=True)
        families = matching_families(prefixes, templates, catalogues, dict(archive['parents']),
                                     ordinary, fixed_ending)
    counts = Counter(len(rows - earlier[prefix]) for prefix, rows in families.items())
    covered = sum(map(len, families.values()))
    extra = sum(n * multiplicity for n, multiplicity in counts.items())
    if (covered, extra) != (303, 139):
        raise ValueError('The terminal-family coverage changed')
    print(f'{covered:,} distinct fifth matchings excluded across {len(families)} four-layer prefixes. '
          f'{extra:,} are outside the earlier sixth-matching families.')


if __name__ == '__main__':
    main()
