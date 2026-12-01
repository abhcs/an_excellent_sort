"""Check rank constraints across three layers using only the first layer's mate domains."""

from argparse import ArgumentParser
import gzip
from io import StringIO
from itertools import combinations, islice
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from diamond_block_replay import compile_token
from fifth_reference_deficits import ADAPTIVE_PREFIX, PREFIX
from fifth_slice_families import checked_layers
from r0381_sparse_thirds import HERE, WIDTH, image_lookup, write_atlas
from rank_activity import bit_positions, covers_required_wires, final_support, rank_columns, shared_final_activity
from signed_branch_replay import (
    CERTIFICATE, VIEW_COUNTS, compile_fiber_counter, merge_catalogue,
    prepare_fifth_problems, read_fixed_third, replay_catalogues, view_priority, write_bounded_views,
)


PROOF = HERE / 'results' / 'r0169-4047-early-rank-fourths.json'
FRONTIER_PROOF = HERE / 'results' / 'r0169-4047-rank-mate-frontier.json.gz'


def matching_layer_mask(finals, idle, edges):
    """Keep final matchings whose activity graphs cover all required wires."""
    retained = 0
    for i in bit_positions(finals):
        bit = 1 << i
        required = sum(1 << wire for wire, mask in enumerate(idle) if not mask & bit)
        if not required:
            retained |= bit
            continue
        partners = [0] * len(idle)
        for (a, b), mask in edges.items():
            if mask & bit:
                partners[a] |= 1 << b
                partners[b] |= 1 << a
        if covers_required_wires(partners, required):
            retained |= bit
    return retained


def rank_mate_finals(width, image, mates, depth, *, maximal=False):
    """Return final matchings consistent with relaxed local activities in the first three layers."""
    if depth < 4:
        raise ValueError('The rank projection needs three layers before the final matching')
    remaining = depth - 3
    active = [(a, b) for a, options in enumerate(mates) for b in options if b is not None and a < b]
    required = [wire for wire, options in enumerate(mates) if None not in options]
    finals, activities = shared_final_activity(
        width, image, active, remaining=remaining + 1, required=required,
        maximal_first=maximal, matching_check=True,
    )
    if not finals:
        return 0
    columns, interval, pair_support = rank_columns(width, image)
    after_first = []
    for wire, options in enumerate(activities):
        column = columns[wire]
        values = [(mate, column & columns[mate] if wire < mate else column | columns[mate], mask)
                  for mate, mask in options.items() if mate is not None]
        if None in options:
            values.append((None, column, options[None]))
        after_first.append(values)

    # A comparison contributes one event shared by both of its endpoints.
    events = {}
    for wire, options in enumerate(after_first):
        for _, column, prior in options:
            if mask := prior & final_support(width, remaining + 1, *interval(column)):
                event = (wire, None, column, 0)
                events[event] = events.get(event, 0) | mask
    for a, b in combinations(range(width), 2):
        for mate, left, prior in after_first[a]:
            for partner, right, other_prior in after_first[b]:
                if (mate == b) != (partner == a) or (mate is not None and mate == partner):
                    continue
                if maximal and mate is None and partner is None:
                    continue
                if left & ~right and (mask := prior & other_prior & pair_support(left, right, remaining + 1)):
                    event = (a, b, left & right, left | right)
                    events[event] = events.get(event, 0) | mask

    def span(column):
        lo, hi = interval(column)
        return hi - lo

    def compatible(mate, partner, wire, other):
        return (mate != other and partner != wire
                and (mate != partner or (mate is None and not maximal)))

    def next_support(wire, mate, column, needed, domains, order):
        found = needed & final_support(width, remaining, *interval(column))
        if found == needed:
            return found
        for other in order:
            if other == wire or other == mate:
                continue
            for partner, second, other_mask in domains[other]:
                common = needed & other_mask & ~found
                if common and compatible(mate, partner, wire, other):
                    left, right = (column, second) if wire < other else (second, column)
                    if left & ~right:
                        found |= common & pair_support(left, right, remaining)
                        if found == needed:
                            return found
        return found

    def whole_matching_support(current, domains):
        idle_second = [0] * width
        edges_second = {}
        idle_third = [0] * width
        for wire, options in enumerate(domains):
            for mate, column, mask in options:
                if mate is None:
                    idle_second[wire] |= mask
                elif wire < mate:
                    pair = (wire, mate)
                    edges_second[pair] = edges_second.get(pair, 0) | mask
                idle_third[wire] |= mask & final_support(width, remaining, *interval(column))
        current = projected = matching_layer_mask(current, idle_second, edges_second)
        for idle in idle_third:
            projected &= idle
        needing = current & ~projected
        if not needing:
            return current
        edges_third = {}
        for a, b in combinations(range(width), 2):
            needed = needing & ~(idle_third[a] & idle_third[b])
            if not needed:
                continue
            found = 0
            for mate, left, first in domains[a]:
                if mate == b or not first & needed & ~found:
                    continue
                for partner, right, second in domains[b]:
                    common = first & second & needed & ~found
                    if common and left & ~right and compatible(mate, partner, a, b):
                        found |= common & pair_support(left, right, remaining)
                        if found == needed:
                            break
                if found == needed:
                    break
            if found:
                edges_third[a, b] = found
        return projected | matching_layer_mask(needing, idle_third, edges_third)

    while finals:
        domains = [[] for _ in range(width)]
        for (a, b, lo, hi), mask in events.items():
            domains[a].append((b, lo, mask))
            if b is not None:
                domains[b].append((a, hi, mask))
        for options in domains:
            options.sort(key=lambda row: (span(row[1]), -row[2].bit_count()))
        order = sorted(range(width), key=lambda wire: (len(domains[wire]),
                       -span(domains[wire][0][1]) if domains[wire] else 0))
        for wire in order:
            supported = 0
            for mate, column, mask in domains[wire]:
                needed = mask & finals & ~supported
                if needed:
                    supported |= next_support(wire, mate, column, needed, domains, order)
                    if supported == finals:
                        break
            finals &= supported
            if not finals:
                return 0
        revised = {}
        for event, mask in events.items():
            a, b, lo, hi = event
            mask = next_support(a, b, lo, mask & finals, domains, order)
            if mask and b is not None:
                mask = next_support(b, a, hi, mask, domains, order)
            if mask:
                revised[event] = mask
        if revised == events:
            narrowed = whole_matching_support(finals, domains)
            if narrowed == finals:
                break
            finals = narrowed
            revised = {event: mask & finals for event, mask in revised.items() if mask & finals}
        events = revised
    return finals


def projected_mates(screen, atlas, problems, *, max_options=None):
    """Get each permitted edge and idle wire from feasibility queries on the fifth catalogue."""
    problems = iter(problems)
    command = [str(screen)] if max_options is None else [str(screen), str(max_options)]
    while batch := list(islice(problems, 64)):
        request = StringIO()
        write_atlas(request, atlas)
        for index, (_, _, _, _, _, views, active) in enumerate(batch):
            # Dropping surplus views only adds possible mates.
            views = sorted(views, key=lambda view: view_priority(atlas, view))[:VIEW_COUNTS[-1]]
            write_bounded_views(request, index, views, atlas, active)
        result = subprocess.run(command, input=request.getvalue(), text=True, capture_output=True, check=True)
        lines = result.stdout.splitlines()
        for index, (problem, line) in enumerate(zip(batch, lines, strict=True)):
            recorded, *masks = map(int, line.split())
            if recorded == index and not masks and max_options is not None:
                yield problem, None
                continue
            if recorded != index or len(masks) != WIDTH or any(not 0 <= mask < 1 << (WIDTH + 1) for mask in masks):
                raise ValueError('Invalid mate domain from the catalogue join')
            legal = [1 << WIDTH for _ in range(WIDTH)]
            for a, b in problem[-1]:
                legal[a] |= 1 << b
                legal[b] |= 1 << a
            if any(mask & ~allowed for mask, allowed in zip(masks, legal, strict=True)):
                raise ValueError('The mate domain contains an unavailable comparison')
            domains = [{None if v == WIDTH else v for v in bit_positions(mask)} for mask in masks]
            yield problem, domains


def replay(directory, checkpoints, *, frontier=False):
    prefix, _ = read_fixed_third(PREFIX)
    third, = checked_layers(WIDTH, (json.loads(ADAPTIVE_PREFIX.read_bytes())['third'],), 1)
    archived = (json.loads(gzip.decompress(FRONTIER_PROOF.read_bytes())) if frontier
                else json.loads(PROOF.read_bytes()))
    expected = {}
    for row in archived:
        fourth, = checked_layers(WIDTH, (row['fourth'],), 1)
        if fourth in expected:
            raise ValueError('Repeated fourth in the rank projection proof')
        expected[fourth] = row['options']
    proof = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    token = compile_token(directory, replay_cache=None if checkpoints is None else checkpoints / 'narrow-replays')
    screen = directory / 'matching_atlas_mates'
    subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / f'{screen.name}.cpp'), '-o', str(screen)], check=True)
    counter = compile_fiber_counter(directory)
    templates, atlas = replay_catalogues(token, proof['templates'], 2, 1)
    mergers = {shape: merge_catalogue(token, shape, 1)[:2] for shape in (3, 4)}
    refs = {shape: len(atlas) + i for i, shape in enumerate(mergers)}
    problems = prepare_fifth_problems(
        prefix, [(third, fourth) for fourth in expected], counter, image_lookup(templates, allow_missing=True), refs,
        rich_slices=True, fixed_sixth_products=None, saved_fibers=None,
    )
    joined = projected_mates(screen, [*atlas, *mergers.values()], problems)
    for checked, ((_, fourth, image, *_), domains) in enumerate(joined, 1):
        if not all(domains) or sum(map(len, domains)) != expected.pop(fourth):
            raise ValueError('The projected mate domains changed')
        if rank_mate_finals(WIDTH, image, domains, 6, maximal=True):
            raise ValueError('The rank projection still permits a final layer')
        if frontier and checked % 256 == 0:
            print(f'Checked {checked:,} of {len(archived):,} fourths.', flush=True)
        elif not frontier:
            print(f'Closed normalized fourth {fourth} before choosing its fifth.', flush=True)
    if expected:
        raise ValueError('Some recorded fourths were absent from the mate query')
    print(f'Checked {len(archived):,} normalized fourths without enumerating fifths.', flush=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--fourth-checkpoints', type=Path, help='reuse checked narrow catalogues')
    parser.add_argument('--frontier', action='store_true', help='replay the larger fourth-frontier certificate')
    args = parser.parse_args()
    with TemporaryDirectory(prefix='d18-rank-layer-projection-') as temp:
        replay(Path(temp), args.fourth_checkpoints, frontier=args.frontier)


if __name__ == '__main__':
    main()
