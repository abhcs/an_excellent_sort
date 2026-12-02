"""Replay transported fifth catalogues before constructing cut-four images."""

from argparse import ArgumentParser
from collections import defaultdict
from dataclasses import dataclass
import gzip
from io import StringIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from d17_cut_four import D17CutBank
from diamond_block_replay import compile_token
from fastcore import apply_layer, automorphisms, nonredundant, outputs
from fifth_fiber_rank_replay import PROOF as SEEDS, checked_archive_start, local_catalogues
from fifth_slice_families import checked_layers
from r0381_obligation_cover import map_image
from r0381_sparse_thirds import CERTIFICATE, HERE, WIDTH, image_lookup, signed_views
from rank_activity import bit_positions, rank_columns
from signed_branch_replay import (
    VIEW_COUNTS, atlas_header, atlas_key, bounded_join_flags, compile_fiber_counter, cut_three,
    replay_catalogues, view_priority, write_bounded_views,
)
from signed_fourth_cover import BITS


PROOF = HERE / 'results' / 'r0169-4047-transported-fourths.json.gz'


@dataclass(frozen=True)
class CatalogueTransport:
    scope: int
    projection: int
    swaps: int
    tracks: tuple
    ordered: int

    def destination(self, fourth, mask):
        if mask & self.scope != self.projection:
            return None
        route = dict(moved_tracks(fourth, self.swaps))
        return tuple(route.get(wire, wire) for wire in self.tracks)


def checked_symmetries(parent):
    """Check the signed wire maps before reusing any support along them."""
    found, _ = automorphisms(parent, WIDTH, maxg=512, budget=400_000)
    identity = tuple(range(WIDTH))
    actions = []
    for order, dual in sorted(set(found) - {(identity, False)}):
        if tuple(sorted(order)) != identity or map_image(parent, order, dual) != parent:
            raise ValueError('A cut-three symmetry does not preserve its checked image')
        bits = tuple(BITS[tuple(sorted((order[a], order[b])))] for a, b in BITS)
        flips = sum(BITS[a, b] for a, b in BITS if (order[a] > order[b]) != dual)
        actions.append((order, bits, flips))
    return actions


def relabel_transport(transport, order, bits, flips):
    """Relabel a support and route the outputs of reoriented seed comparisons."""
    def relabel(mask):
        return sum(bits[i] for i in bit_positions(mask))

    edges = tuple(BITS)
    route = list(order)
    for i in bit_positions(transport.projection & flips):
        a, b = edges[i]
        route[a], route[b] = route[b], route[a]
    swaps = transport.swaps ^ (transport.ordered & flips)
    return CatalogueTransport(relabel(transport.scope), relabel(transport.projection), relabel(swaps),
                              tuple(route[v] for v in transport.tracks), relabel(transport.ordered))


def moved_tracks(fourth, swaps):
    for a, b in fourth:
        if BITS[a, b] & swaps:
            yield a, b
            yield b, a


def fourth_preimages(parent, fourth):
    """Index each row by its image under this seed fourth, once per seed layer."""
    gates = [(1 << a, (1 << a) | (1 << b)) for a, b in fourth]
    preimages = defaultdict(list)
    for word in parent:
        output = word
        for low, pair in gates:
            if word & pair == low:
                output ^= pair
        preimages[output].append(word)
    return preimages


def catalogue_seed(fourth, preimages, checked_view, place, *, receiving=None):
    """Check a whole nine-wire catalogue and a support at the preceding cut."""
    real, fixed = place['real'], place['fixed']
    fibre = frozenset(output for output in preimages if output & ~real == fixed)
    # Use the nearest preimage of each row to keep seed comparators ordered
    # whenever their outputs were already present at the preceding cut.
    source = frozenset(min(preimages[output], key=lambda word: ((word ^ output).bit_count(), word))
                       for output in fibre)
    if not source or apply_layer(WIDTH, source, fourth) != fibre:
        raise ValueError('The cut-three support does not produce the seed fibre')
    if receiving is not None and not source <= receiving:
        return None
    forward = set(nonredundant(WIDTH, source))
    inverted = {((1 << WIDTH) - 1) ^ word for word in source}
    backward = set(nonredundant(WIDTH, inverted))
    unordered = forward & backward
    scope = sum(BITS[edge] for edge in unordered)
    selected = sum(BITS[edge] for edge in fourth if edge in unordered)
    swaps = sum(BITS[edge] for edge in forward - backward)
    ordered = sum(BITS[edge] for edge in forward ^ backward)
    seed_route = dict(moved_tracks(fourth, swaps))

    # Build the full table. Another fourth can allow fifth edges that this seed
    # would omit under the left-shift normalization.
    wires, catalogue = checked_view(fibre, (1 << len(BITS)) - 1, real, fixed)
    transport = CatalogueTransport(scope, selected, swaps, tuple(seed_route.get(wire, wire) for wire in wires), ordered)
    return transport, catalogue


def transport_atlas(parent, atlas, branches, checked_view, *, receiving=None, symmetries=()):
    """Reconstruct the seed tables once and index their fourth projections."""
    atlas = list(atlas_key(atlas))
    references = {table: i for i, table in enumerate(atlas)}
    projections = defaultdict(lambda: defaultdict(set))
    for branch in branches:
        fourth, = checked_layers(WIDTH, (branch['fourth'],), 1)
        preimages = fourth_preimages(parent, fourth)
        for place in branch['slices']:
            seed = catalogue_seed(fourth, preimages, checked_view, place, receiving=receiving)
            if seed is None:
                continue
            transport, table = seed
            if not table[1]:
                raise ValueError('An archived transport seed has an empty uncapped catalogue')
            if table not in references:
                references[table] = len(atlas)
                atlas.append(table)
            ref = references[table]
            projections[transport.scope][transport.projection].add((transport, ref))
            for action in symmetries:
                mapped = relabel_transport(transport, *action)
                projections[mapped.scope][mapped.projection].add((mapped, ref))
    return atlas, projections


def transported_views(fourth, projections):
    mask = sum(BITS[edge] for edge in fourth)
    for scope, patterns in projections.items():
        for transport, ref in patterns.get(mask & scope, ()):
            yield ref, transport.destination(fourth, mask)


def fifth_edges_from_columns(columns, fourth):
    """Find the shifted fifth edges without constructing the cut-four image."""
    output = list(columns)
    used = 0
    for a, b in fourth:
        output[a], output[b] = columns[a] & columns[b], columns[a] | columns[b]
        used |= (1 << a) | (1 << b)
    return [edge for edge in BITS if (used >> edge[0] & 1 or used >> edge[1] & 1)
            and output[edge[0]] & ~output[edge[1]]]


def joined_views(fourth, columns, states, locate, atlas, projections):
    """Include the transported and ordinary views known from the preceding cut."""
    ordinary = set(signed_views(fourth, states, locate))
    transported = set(transported_views(fourth, projections))
    ranked = sorted(ordinary | transported, key=lambda view: view_priority(atlas, view))
    return ordinary, transported, ranked[:VIEW_COUNTS[-1]], fifth_edges_from_columns(columns, fourth)


def replay(directory, checkpoints, certificate, seeds):
    stock = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    seed_prefix, seed_third = checked_archive_start(seeds, stock)
    source = outputs(WIDTH, (*seed_prefix, seed_third))
    branches = [*seeds['branches'], *certificate.get('additional_seeds', ())]

    token = compile_token(directory, replay_cache=None if checkpoints is None else checkpoints / 'narrow-replays')
    counter = compile_fiber_counter(directory)
    screen = directory / 'matching_atlas_screen'
    subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / f'{screen.name}.cpp'), '-o', str(screen)], check=True)
    templates, base = replay_catalogues(token, stock['templates'], 2, 1)
    locate = image_lookup(templates, allow_missing=True)
    checked_view = local_catalogues(D17CutBank(directory).five_layer_bank(9))
    for frontier in certificate.get('frontiers', (certificate,)):
        prefix, third = checked_archive_start(frontier, stock)
        fourths = [checked_layers(WIDTH, (raw,), 1)[0] for raw in frontier['fourths']]
        if not fourths or len(set(fourths)) != len(fourths):
            raise ValueError('Expected distinct fourths in the transport certificate')
        parent, _, _, states = cut_three(prefix, third, counter, rich_slices=True)
        symmetries = checked_symmetries(source) if frontier.get('symmetries') and parent == source else ()
        atlas, projections = transport_atlas(source, base, branches, checked_view, receiving=parent,
                                             symmetries=symmetries)
        columns, _, _ = rank_columns(WIDTH, parent)
        print(f'{frontier["case"]} with third {third}. '
              f'Rebuilt {len(atlas) - len(base):,} distinct transported catalogues.', flush=True)
        replay_fourths(screen, atlas, projections, fourths, columns, states, locate)


def replay_fourths(screen, atlas, projections, fourths, columns, states, locate):
    header = atlas_header(atlas_key(atlas))
    batch_size = 512
    for start in range(0, len(fourths), batch_size):
        batch = fourths[start:start + batch_size]
        request = StringIO()
        request.write(header)
        for index, fourth in enumerate(batch):
            _, transported, views, active = joined_views(fourth, columns, states, locate, atlas, projections)
            if not transported:
                raise ValueError(f'No checked catalogue transports to {fourth}')
            write_bounded_views(request, index, views, atlas, active)
        for fourth, live in zip(batch, bounded_join_flags(screen, request, len(batch)), strict=True):
            if live:
                raise ValueError(f'The replay still permits a fifth after {fourth}')
        print(f'Excluded {start + len(batch):,} of {len(fourths):,} fourth branches.', flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--proof', type=Path, default=PROOF, help='replay a transported fourth certificate')
    parser.add_argument('--fourth-checkpoints', type=Path, help='reuse checked narrow catalogues')
    args = parser.parse_args()
    with TemporaryDirectory(prefix='d18-fifth-transport-') as temp:
        replay(Path(temp), args.fourth_checkpoints, json.loads(gzip.decompress(args.proof.read_bytes())),
               json.loads(SEEDS.read_bytes()))


if __name__ == '__main__':
    main()
