"""Replay transported fifth catalogues before constructing cut-four images."""

from argparse import ArgumentParser
from collections import defaultdict
from dataclasses import dataclass
from functools import cache, lru_cache
import gzip
from io import StringIO
from itertools import combinations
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
from rank_family_isolation import (
    compile_rank_isolation, fifths_needing_replay, live_rank_families, split_matching_domains,
)
from rank_tail_replay import rank_tail_list
from shared_track_join import (
    shared_track_fifths, shared_track_header, shared_track_join_flags, shared_track_mates, write_track_problem,
)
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


@cache
def orientation_bits(size):
    """Bit sets of reversal assignments, indexed by the seed comparisons."""
    return tuple(sum(1 << pattern for pattern in range(1 << size) if pattern >> i & 1) for i in range(size))


@cache
def compatible_orientations(size, unequal, reversed_edges):
    allowed = (1 << (1 << size)) - 1
    bits = orientation_bits(size)
    for i in bit_positions(unequal):
        allowed &= bits[i] if reversed_edges >> i & 1 else ~bits[i]
    return allowed


def preimage_routes(fourth, preimages, max_unfixed):
    """Choose preimages that fix the directions of as many seed comparisons as possible."""
    size = len(fourth)
    bits = orientation_bits(size)
    gates = tuple(((1 << a) | (1 << b), 1 << a, 1 << b) for a, b in fourth)
    rows = {}
    for output, words in preimages.items():
        unequal = sum(1 << i for i, (edge, _, high) in enumerate(gates) if output & edge == high)
        options = []
        allowed = 0
        for word in sorted(words, key=lambda word: ((word ^ output).bit_count(), word)):
            reversed_edges = sum(1 << i for i, (edge, low, _) in enumerate(gates) if word & edge == low)
            allowed |= compatible_orientations(size, unequal, reversed_edges)
            options.append((word, reversed_edges))
        rows[output] = unequal, allowed, tuple(options)

    def supports(fibre):
        selected = tuple(rows[word] for word in sorted(fibre))
        used = 0
        for unequal, _, _ in selected:
            used |= unequal
        for count in range(min(max_unfixed, size) + 1):
            known = set()
            for free in combinations(bit_positions(used), count):
                unfixed = sum(1 << i for i in free)
                fixed = used & ~unfixed
                # Give each assignment one representative by zeroing its free and unused bits.
                candidates = compatible_orientations(size, ((1 << size) - 1) ^ fixed, 0)
                for _, allowed, _ in selected:
                    for i in free:
                        step = 1 << i
                        # Each allowed assignment supplies its partner with this bit toggled.
                        allowed |= ((allowed & bits[i]) >> step) | ((allowed & ~bits[i]) << step)
                    candidates &= allowed
                    if not candidates:
                        break
                for orientation in bit_positions(candidates):
                    source = frozenset(next(word for word, reversed_edges in options
                                            if not (reversed_edges ^ orientation) & unequal & fixed)
                                       for unequal, _, options in selected)
                    if source not in known:
                        known.add(source)
                        yield source
            if known:
                break

    return supports


def support_transport(fourth, source, wires):
    """Describe the effective fourth projection and the deterministic output routes."""
    forward = set(nonredundant(WIDTH, source))
    inverted = {((1 << WIDTH) - 1) ^ word for word in source}
    backward = set(nonredundant(WIDTH, inverted))
    unordered = forward & backward
    scope = sum(BITS[edge] for edge in unordered)
    selected = sum(BITS[edge] for edge in fourth if edge in unordered)
    swaps = sum(BITS[edge] for edge in forward - backward)
    ordered = sum(BITS[edge] for edge in forward ^ backward)
    seed_route = dict(moved_tracks(fourth, swaps))
    return CatalogueTransport(scope, selected, swaps, tuple(seed_route.get(wire, wire) for wire in wires), ordered)


def catalogue_seed(fourth, preimages, checked_view, place, *, receiving=None):
    """Check a whole nine-wire catalogue and a support at the preceding cut."""
    real, fixed = place['real'], place['fixed']
    fibre = frozenset(output for output in preimages if output & ~real == fixed)
    # Use the nearest preimage of each row to keep seed comparators ordered
    # whenever their outputs were already present at the preceding cut.
    source = set()
    for output in fibre:
        choices = (word for word in preimages[output] if receiving is None or word in receiving)
        chosen = min(choices, key=lambda word: ((word ^ output).bit_count(), word), default=None)
        if chosen is None:
            return None
        source.add(chosen)
    source = frozenset(source)
    if not source or apply_layer(WIDTH, source, fourth) != fibre:
        raise ValueError('The cut-three support does not produce the seed fibre')
    # Build the full table. Another fourth can allow fifth edges that this seed
    # would omit under the left-shift normalization.
    wires, catalogue = checked_view(fibre, (1 << len(BITS)) - 1, real, fixed)
    return support_transport(fourth, source, wires), catalogue


def transport_atlas(parent, atlas, branches, checked_view, *, receiving=None, symmetries=(), max_unfixed=None):
    """Reconstruct the seed tables once and index their fourth projections."""
    atlas = list(atlas_key(atlas))
    references = {table: i for i, table in enumerate(atlas)}
    projections = defaultdict(lambda: defaultdict(set))
    if receiving == parent:
        receiving = None

    def add(transport, ref):
        projections[transport.scope][transport.projection].add((transport, ref))
        for action in symmetries:
            mapped = relabel_transport(transport, *action)
            projections[mapped.scope][mapped.projection].add((mapped, ref))

    for branch in branches:
        fourth, = checked_layers(WIDTH, (branch['fourth'],), 1)
        preimages = fourth_preimages(parent, fourth)
        routes = None
        if max_unfixed is not None:
            shared = preimages if receiving is None else {
                row: tuple(word for word in words if word in receiving) for row, words in preimages.items()
            }
            routes = preimage_routes(fourth, shared, max_unfixed)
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
            add(transport, ref)
            if routes is not None:
                real, fixed = place['real'], place['fixed']
                fibre = frozenset(output for output in preimages if output & ~real == fixed)
                seed_route = dict(moved_tracks(fourth, transport.swaps))
                wires = tuple(seed_route.get(wire, wire) for wire in transport.tracks)
                for source in routes(fibre):
                    if apply_layer(WIDTH, source, fourth) != fibre:
                        raise ValueError('The oriented preimages do not produce the seed fibre')
                    add(support_transport(fourth, source, wires), ref)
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
    return replay_transports(directory, checkpoints, (certificate,), seeds)


def replay_transports(directory, checkpoints, certificates, seeds):
    """Replay several archives, sharing the checked narrow views and their transports."""
    stock = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    seed_prefix, seed_third = checked_archive_start(seeds, stock)
    source = outputs(WIDTH, (*seed_prefix, seed_third))

    token = compile_token(directory, replay_cache=None if checkpoints is None else checkpoints / 'narrow-replays')
    counter = compile_fiber_counter(directory)
    templates, base = replay_catalogues(token, stock['templates'], 2, 1)
    locate = image_lookup(templates, allow_missing=True)
    bank = D17CutBank(directory)
    checked_view = local_catalogues(bank.five_layer_bank(9))
    symmetries = cache(checked_symmetries)

    @lru_cache(maxsize=2)
    def catalogue_atlas(parent, extra, symmetric, max_unfixed):
        branches = [*seeds['branches'], *json.loads(extra)]
        return transport_atlas(source, base, branches, checked_view, receiving=parent,
                               symmetries=symmetries(source) if symmetric else (), max_unfixed=max_unfixed)

    @lru_cache(maxsize=2)
    def track_header(parent):
        return shared_track_header(bank, counter, parent)

    proved = defaultdict(set)
    isolation = None
    frontiers = ((frontier, json.dumps(certificate.get('additional_seeds', ()), sort_keys=True))
                 for certificate in certificates for frontier in certificate.get('frontiers', (certificate,)))
    for frontier, extra in frontiers:
        prefix, third = checked_archive_start(frontier, stock)
        fourths = [checked_layers(WIDTH, (raw,), 1)[0] for raw in frontier.get('fourths', ())]
        direct = [checked_layers(WIDTH, (raw,), 1)[0] for raw in frontier.get('direct_fourths', ())]
        families = [(checked_layers(WIDTH, (raw,), 1)[0], wire) for raw, wire in frontier.get('mate_fourths', ())]
        if any(wire is not None and (type(wire) is not int or not 0 <= wire < WIDTH) for _, wire in families):
            raise ValueError('Invalid wire in a mate-family split')
        combined = fourths + direct + [fourth for fourth, _ in families]
        if not combined or len(set(combined)) != len(combined):
            raise ValueError('Expected distinct fourths in the transport certificate')
        parent, _, _, states = cut_three(prefix, third, counter, rich_slices=True)
        if direct:
            replay_direct_fourths(counter, bank, parent, direct)
            proved[(*prefix, third)].update(direct)
        if not (fourths or families):
            continue
        symmetric = bool(frontier.get('symmetries') and parent == source)
        hits = catalogue_atlas.cache_info().hits
        atlas, projections = catalogue_atlas(parent, extra, symmetric, frontier.get('max_unfixed'))
        action = 'Reused' if catalogue_atlas.cache_info().hits > hits else 'Rebuilt'
        columns, _, _ = rank_columns(WIDTH, parent)
        tracks = track_header(parent) if frontier.get('shared_tracks') else None
        screen = directory / ('matching_atlas_mates' if tracks is not None else 'matching_atlas_screen')
        if not screen.exists():
            subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / f'{screen.name}.cpp'), '-o', str(screen)], check=True)
        print(f'{frontier["case"]} with third {third}. '
              f'{action} {len(atlas) - len(base):,} distinct transported catalogues.', flush=True)
        fifth_limit = frontier.get('rank_fifth_limit')
        isolate_fifths = frontier.get('isolate_fifths', False)
        if fifth_limit is not None and (tracks is None or type(fifth_limit) is not int or fifth_limit < 0):
            raise ValueError('Rank replay requires shared tracks and a nonnegative fifth limit')
        if (families and tracks is None) or (isolate_fifths and fifth_limit is None):
            raise ValueError('Rank isolation requires shared-track mate domains or complete fifth lists')
        if (families or isolate_fifths) and isolation is None:
            isolation = compile_rank_isolation(directory)
        header = atlas_header(atlas_key(atlas)) + (tracks or '')
        if families:
            replay_mate_families(screen, isolation, header, atlas, projections, families, columns, states, locate,
                                 tracks, parent)
        count, rechecked, reused = replay_fourths(
            screen, header, atlas, projections, fourths, columns, states, locate, tracks=tracks,
            parent=parent, fifth_limit=fifth_limit, isolation=isolation if isolate_fifths else None,
        )
        if fifth_limit is not None:
            if count != frontier['rank_fifths']:
                raise ValueError(f'Expected {frontier["rank_fifths"]} rank replays, got {count}')
            print(f'Excluded all {count:,} fifth matchings by rank checks.', flush=True)
        if isolate_fifths:
            if rechecked != frontier['rank_fifths_rechecked']:
                raise ValueError(f'Expected {frontier["rank_fifths_rechecked"]} fifth rechecks, got {rechecked}')
            print(f'Rank activity isolation left {rechecked:,} fifths for the remaining checks.', flush=True)
        if reused:
            print(f'Reused {reused:,} rank exclusions by exact image equivalence.', flush=True)
        proved[(*prefix, third)].update(fourths)
        proved[(*prefix, third)].update(fourth for fourth, _ in families)
    return proved


def replay_direct_fourths(counter, bank, parent, fourths):
    """Check that every fourth leaves a hard eleven-wire slice up to fixed routes."""
    scopes = bank.fourth_scopes(counter, parent, BITS)
    for fourth in fourths:
        matching = sum(BITS[edge] for edge in fourth)
        if not any(not (scope & matching) for scope in scopes):
            raise ValueError(f'No hard slice survives the fourth {fourth}')
    print(f'Excluded {len(fourths):,} fourth branches directly by their eleven-wire slices.', flush=True)


def transport_request(header, atlas, projections, fourths, columns, states, locate, tracks):
    request = StringIO()
    request.write(header)
    for index, fourth in enumerate(fourths):
        _, transported, views, active = joined_views(fourth, columns, states, locate, atlas, projections)
        if tracks is None:
            if not transported:
                raise ValueError(f'No checked catalogue transports to {fourth}')
            write_bounded_views(request, index, views, atlas, active)
        else:
            write_track_problem(request, index, views, atlas, active, fourth)
    return request


def replay_mate_families(screen, isolation, header, atlas, projections, families, columns, states, locate, tracks, parent):
    for start in range(0, len(families), 128):
        batch = families[start:start + 128]
        fourths = [fourth for fourth, _ in batch]
        request = transport_request(header, atlas, projections, fourths, columns, states, locate, tracks)
        domains = shared_track_mates(screen, request, len(batch))
        problems, checked = [], []
        for (fourth, wire), mates in zip(batch, domains, strict=True):
            grouped = [mates] if wire is None else split_matching_domains(mates, wire)
            if grouped:
                checked.append(fourth)
                problems.append((apply_layer(WIDTH, parent, fourth), grouped))
        for fourth, live in zip(checked, live_rank_families(isolation, WIDTH, problems), strict=True):
            if live:
                raise ValueError(f'A joined mate family survives after {fourth}')
        print(f'Excluded {start + len(batch):,} of {len(families):,} fourths before listing fifths.', flush=True)


def replay_fourths(screen, header, atlas, projections, fourths, columns, states, locate, *,
                   tracks=None, parent=None, fifth_limit=None, isolation=None):
    batch_size = 128 if isolation is not None else 512
    count = rechecked = reused = 0
    for start in range(0, len(fourths), batch_size):
        batch = fourths[start:start + batch_size]
        request = transport_request(header, atlas, projections, batch, columns, states, locate, tracks)
        if fifth_limit is None:
            check = bounded_join_flags if tracks is None else shared_track_join_flags
            for fourth, live in zip(batch, check(screen, request, len(batch)), strict=True):
                if live:
                    raise ValueError(f'The replay still permits a fifth after {fourth}')
        else:
            fifths = shared_track_fifths(screen, request, len(batch), fifth_limit)
            if any(matchings is None for matchings in fifths):
                raise ValueError('A fifth enumeration is incomplete')
            count += sum(map(len, fifths))
            images = [apply_layer(WIDTH, parent, fourth) for fourth in batch]
            if isolation is not None:
                fifths = fifths_needing_replay(isolation, WIDTH, images, fifths)
            for fourth, image, matchings in zip(batch, images, fifths, strict=True):
                repeated, survivor = rank_tail_list(WIDTH, image, matchings, 5)
                if survivor is not None:
                    raise ValueError(f'The rank checks retain {fourth} followed by {survivor}')
                reused += repeated
                rechecked += len(matchings)
        print(f'Excluded {start + len(batch):,} of {len(fourths):,} fourth branches.', flush=True)
    return count, rechecked, reused


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--proof', type=Path, action='append', help='replay a transported fourth certificate')
    parser.add_argument('--fourth-checkpoints', type=Path, help='reuse checked narrow catalogues')
    args = parser.parse_args()
    with TemporaryDirectory(prefix='d18-fifth-transport-') as temp:
        certificates = [json.loads(gzip.decompress(path.read_bytes())) for path in args.proof or (PROOF,)]
        replay_transports(Path(temp), args.fourth_checkpoints, certificates, json.loads(SEEDS.read_bytes()))


if __name__ == '__main__':
    main()
