"""Check rank constraints across three layers using only the first layer's mate domains."""

from argparse import ArgumentParser
from collections import defaultdict
from contextlib import closing
from functools import lru_cache
import gzip
from io import StringIO
from itertools import combinations, islice
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from d17_fourth_compatibility import lift
from diamond_block_replay import compile_token
from d17_cut_four import (
    D17CutBank, FIFTH_SCOPE_WITNESSES, edges_incident_to, edges_within, shared_track_positions,
)
from fifth_reference_deficits import ADAPTIVE_PREFIX, PREFIX, trigger_view
from fifth_slice_families import checked_layers
from r0381_sparse_thirds import COVER, HERE, WIDTH, edge_bits, fastcore, image_lookup, write_atlas
from rank_activity import (
    bit_positions, covers_required_wires, final_support, matching_supported_finals, rank_columns,
    shared_final_columns,
)
from rank_activity_join import activity_guards, joint_activity_finals
from rank_family_isolation import screen_rank_families
from rank_formula_bound import mate_rank_shape, packed_penultimate_rank_shape
from signed_branch_replay import (
    CERTIFICATE, VIEW_COUNTS, compile_fiber_counter, merge_catalogue,
    prepare_fifth_problems, read_fixed_third, replay_catalogues, view_priority, write_bounded_views,
)
from signed_fourth_cover import BITS
from three_layer_capacity import saturated_final_mask


PROOF = HERE / 'results' / 'r0169-4047-early-rank-fourths.json'
FRONTIER_PROOF = HERE / 'results' / 'r0169-4047-rank-mate-frontier.json.gz'
JOINT_PROOF = HERE / 'results' / 'r0169-4047-joint-rank-fourths.json.gz'
SCOPED_PROOF = HERE / 'results' / 'r0169-4047-scoped-rank-fourths.json.gz'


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


def second_layer_events(width, after_first, remaining, interval, pair_support, *, maximal, first_compatible=None):
    """Yield output columns and their local first-layer histories."""
    for wire, options in enumerate(after_first):
        for first, column, prior in options:
            if mask := prior & final_support(width, remaining + 1, *interval(column)):
                yield (wire, None, column, 0), mask, first, None
    for a, b in combinations(range(width), 2):
        for mate, left, prior in after_first[a]:
            for partner, right, other_prior in after_first[b]:
                if (mate == b) != (partner == a) or (mate is not None and mate == partner):
                    continue
                if maximal and mate is None and partner is None:
                    continue
                if (left & ~right and (mask := prior & other_prior & pair_support(left, right, remaining + 1))
                        and (first_compatible is None or first_compatible(a, mate, b, partner))):
                    yield (a, b, left & right, left | right), mask, mate, partner


def first_history_matching_support(width, finals, events, constructions):
    """Recheck the first two matchings after later rank propagation."""
    first_support = [defaultdict(int) for _ in range(width)]
    second_idle = [defaultdict(int) for _ in range(width)]
    second_partners = [defaultdict(list) for _ in range(width)]
    for event, mask, first, other_first in constructions:
        allowed = mask & events.get(event, 0) & finals
        if not allowed:
            continue
        a, b, _, _ = event
        first_support[a][first] |= allowed
        if b is None:
            second_idle[a][first] |= allowed
        else:
            first_support[b][other_first] |= allowed
            second_partners[a][first].append((b, other_first, allowed))
            second_partners[b][other_first].append((a, first, allowed))
    return matching_supported_finals(finals, first_support, second_idle, second_partners)


def second_formula_finals(width, depth, rows, finals, events, constructions, first_support):
    """Use surviving second-layer output columns as leaves for late rank formulas."""
    column_support = defaultdict(int)
    for event, mask, first, other_first in constructions:
        a, b, low, high = event
        common = mask & events.get(event, 0) & finals & first_support[a].get(first, 0)
        if b is not None:
            common &= first_support[b].get(other_first, 0)
        if common:
            column_support[low] |= common
            if b is not None:
                column_support[high] |= common

    buckets = [0] * (width + 1)
    for i, row in enumerate(rows):
        buckets[row.bit_count()] |= 1 << i
    groups = defaultdict(int)
    for index in bit_positions(finals):
        final = 1 << index
        columns = frozenset(column for column, support in column_support.items() if support & final)
        groups[columns] |= final
    return sum(allowed for columns, allowed in groups.items()
               if packed_penultimate_rank_shape(width, columns, buckets, depth - 2, finals=allowed) is not None)


def rank_mate_finals(width, image, mates, depth, *, maximal=False, joint=False, first_feasible=None,
                     packed=None, joint_limit=None, history_cover=False, second_formulas=False):
    """Return final matchings consistent with relaxed local activities in the first three layers.

    With history_cover, recheck the first two matchings using only the
    activities retained by the third-layer rank propagation.
    With second_formulas, also check penultimate formulas from the
    projected second-layer columns for a saturated final matching.
    """
    if depth < 4:
        raise ValueError('The rank projection needs three layers before the final matching')
    if second_formulas:
        if depth < 5:
            raise ValueError('The second-layer formula test requires five remaining layers')
        # The packed column masks and the formula buckets must share this row order.
        image = tuple(sorted(image, key=int.bit_count, reverse=True))
        packed = rank_columns(width, image)
    remaining = depth - 3
    active = [(a, b) for a, options in enumerate(mates) for b in options if b is not None and a < b]
    required = [wire for wire, options in enumerate(mates) if None not in options]
    first_compatible = None
    if first_feasible is not None:
        guards = activity_guards(width)

        def first_compatible(a, mate, b, partner):
            left, right = guards[a][mate], guards[b][partner]
            return first_feasible(left[0] | right[0], left[1] | right[1])

    if packed is None:
        packed = rank_columns(width, image)
    finals, activities = shared_final_columns(
        packed, active, remaining=remaining + 1, required=required,
        maximal_first=maximal, matching_check=True, first_compatible=first_compatible,
    )
    if second_formulas:
        finals &= saturated_final_mask(width)
    if not finals:
        return 0
    columns, interval, pair_support = packed
    after_first = []
    for wire, options in enumerate(activities):
        column = columns[wire]
        values = [(mate, column & columns[mate] if wire < mate else column | columns[mate], mask & finals)
                  for mate, mask in options.items() if mate is not None and mask & finals]
        if idle := options.get(None, 0) & finals:
            values.append((None, column, idle))
        after_first.append(values)

    # A comparison contributes one event shared by both of its endpoints.
    events = {}
    for event, mask, _, _ in second_layer_events(
        width, after_first, remaining, interval, pair_support, maximal=maximal, first_compatible=first_compatible,
    ):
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
    if finals and (history_cover or second_formulas
                   or joint and (joint_limit is None or finals.bit_count() <= joint_limit)):
        constructions = second_layer_events(
            width, after_first, remaining, interval, pair_support, maximal=maximal, first_compatible=first_compatible,
        )
        if history_cover or second_formulas:
            if second_formulas or joint:
                constructions = tuple(constructions)
            finals, first_support = first_history_matching_support(width, finals, events, constructions)
        if second_formulas and finals:
            finals = second_formula_finals(width, depth, image, finals, events, constructions, first_support)
    if joint and finals and (joint_limit is None or finals.bit_count() <= joint_limit):
        return joint_activity_finals(
            width, finals, events, constructions, remaining, interval, pair_support, maximal=maximal,
            first_feasible=first_feasible,
        )
    return finals


def write_mate_edge_set(request, mask):
    if type(mask) is not int or mask < 0 or mask >> len(BITS):
        raise ValueError('Invalid edge set in the mate query')
    edges = tuple(bit_positions(mask))
    print(len(edges), *edges, file=request)


def write_mate_problem(request, index, atlas, problem, scopes=None, cuts=None):
    views, active = problem[-2:]
    # Dropping surplus views only adds possible mates.
    views = sorted(views, key=lambda view: view_priority(atlas, view))[:VIEW_COUNTS[-1]]
    write_bounded_views(request, index, views, atlas, active)
    if cuts is not None and scopes is None:
        scopes = ()
    if scopes is not None:
        scopes = tuple(scopes)
        print(len(scopes), file=request)
        for scope in scopes:
            write_mate_edge_set(request, scope)
    if cuts is not None:
        print(len(cuts), file=request)
        for scope, pattern in cuts:
            if pattern & ~scope:
                raise ValueError('A forbidden projection is outside its scope')
            write_mate_edge_set(request, pattern)
            write_mate_edge_set(request, scope & ~pattern)


def projected_mates(screen, atlas, problems, *, max_options=None, one_hit_scopes=None, projection_cuts=None):
    """Get each permitted edge and idle wire from feasibility queries on the fifth catalogue."""
    problems = iter(problems)
    command = [str(screen)]
    if projection_cuts is not None:
        command.append('--projection-cuts')
    elif one_hit_scopes is not None:
        command.append('--one-hit')
    if max_options is not None:
        command.append(str(max_options))
    while batch := list(islice(problems, 64)):
        request = StringIO()
        write_atlas(request, atlas)
        for index, problem in enumerate(batch):
            scopes = None if one_hit_scopes is None else one_hit_scopes(problem)
            cuts = None if projection_cuts is None else projection_cuts(problem)
            write_mate_problem(request, index, atlas, problem, scopes, cuts)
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


def screen_projected_fourths(screen, isolation, prefix, third, fourths, counter, templates, atlas, mergers,
                             *, max_options=64, report=False):
    """Replay signed mate projections and rank-family covers for a fourth list."""
    refs = {shape: len(atlas) + i for i, shape in enumerate(mergers)}
    prepared = prepare_fifth_problems(
        prefix, [(third, fourth) for fourth in fourths], counter,
        image_lookup(templates, allow_missing=True), refs, rich_slices=True,
        fixed_sixth_products=None, saved_fibers=None,
    )
    projected = projected_mates(screen, [*atlas, *mergers.values()], prepared, max_options=max_options)
    remaining = []
    prepared_count = 0
    totals = [0] * 4
    while batch := list(islice(projected, 64)):
        bounded = [i for i, (_, domains) in enumerate(batch) if domains is not None]
        families = [
            (image, tuple(tuple(wire if mate is None else mate for mate in options)
                          for wire, options in enumerate(domains)))
            for (_, _, image, *_), domains in (batch[i] for i in bounded)
        ]
        live, counts = screen_rank_families(isolation, WIDTH, families)
        retained = {bounded[index] for index in live}
        remaining.extend(problem[1] for i, (problem, domains) in enumerate(batch)
                         if domains is None or i in retained)
        prepared_count += len(batch)
        totals = [a + b for a, b in zip(totals, counts, strict=True)]
        if report and prepared_count % 512 == 0:
            print(f'Projected {prepared_count:,} fourths and excluded {sum(totals):,} by matching and rank support.',
                  flush=True)
    return remaining, (len(fourths) - prepared_count, *totals)


def fifth_track_scopes(bank, counter, parent):
    """Combine shared-track and cut-five hard-image requirements for each fourth."""
    hard_slices = bank.hard_slices(counter, parent)
    five_layer = bank.five_layer_bank(9)

    @lru_cache(maxsize=16)
    def root_scopes(fourth, image):
        scopes = {edges_within(real) & edges_incident_to(used)
                  for real, used in shared_track_positions(fourth, hard_slices)}
        with closing(five_layer.discover(counter, image, stream=True)) as witnesses:
            scopes.update(five_layer.mapped_scope(witness[0], witness[3])
                          for witness, _ in islice(witnesses, FIFTH_SCOPE_WITNESSES))
        return scopes

    def applicable(problem):
        _, fourth, image, *_ = problem
        active = sum(BITS[edge] for edge in problem[-1])
        minimal = []
        for scope in sorted({scope & active for scope in root_scopes(fourth, image)},
                            key=lambda mask: (mask.bit_count(), mask)):
            if not any(prior & scope == prior for prior in minimal):
                minimal.append(scope)
        return minimal

    return applicable


def partial_catalogue_check(width, atlas, views, active, one_hits, projection_cuts=()):
    """Check whether a partial matching still has a row in every projected view."""
    bits = edge_bits(width)
    legal = sum(bits[edge] for edge in active)
    tables = set()
    for ref, wires in views:
        scope, lifted = lift(*atlas[ref], wires, ambient=width)
        rows = tuple(sorted({mask for mask, _ in lifted if not mask & ~legal}))
        tables.add((scope & legal, rows))
    ordered = sorted(tables, key=lambda table: (len(table[1]), -table[0].bit_count(), table))
    one_hits = tuple(scope & legal for scope in one_hits)
    cut_extensions = defaultdict(set)
    for scope, pattern in projection_cuts:
        if pattern & ~scope:
            raise ValueError('A forbidden projection is outside its scope')
        if not pattern & ~legal:
            cut_extensions[pattern].add(scope & legal & ~pattern)
    guarded_hits = tuple((pattern, tuple(extensions)) for pattern, extensions in cut_extensions.items())

    @lru_cache(maxsize=32768)
    def has_row(index, selected, forbidden):
        return any(row & selected == selected and not row & forbidden for row in ordered[index][1])

    @lru_cache(maxsize=16384)
    def feasible(selected, forbidden):
        if selected & (forbidden | ~legal):
            return False
        forbidden &= legal
        if any(not scope & (selected | ~forbidden) for scope in one_hits):
            return False
        if any(selected & pattern == pattern and any(not edges & ~forbidden for edges in extensions)
               for pattern, extensions in guarded_hits):
            return False
        return all(has_row(index, selected & scope, forbidden & scope)
                   for index, (scope, _) in enumerate(ordered))

    return feasible


def replay_mate_tree(screen, atlas, problem, domains, row, *, scopes=None, projection_cuts=None, check_leaf=None):
    """Check a complete split on one wire's possible mates at each internal node."""
    if sum(map(len, domains)) != row['options']:
        raise ValueError('The projected mate domains changed')
    if 'wire' not in row:
        if all(domains):
            if check_leaf is None:
                excluded = not rank_mate_finals(WIDTH, problem[2], domains, 6, maximal=True, joint=True)
            else:
                excluded = check_leaf(atlas, problem, domains, row)
            if not excluded:
                raise ValueError('The rank case still permits a final layer')
        return 1
    wire = row['wire']
    if type(wire) is not int or not 0 <= wire < WIDTH or not all(domains):
        raise ValueError('Invalid wire in the mate case split')
    children = row['children']
    mates = [child['mate'] for child in children]
    if (any(mate is not None and type(mate) is not int for mate in mates)
            or len(mates) != len(domains[wire]) or set(mates) != domains[wire]):
        raise ValueError('The mate case split does not cover exactly the possible activities')
    views, active = problem[-2:]
    extended = list(atlas)
    restricted = []
    for mate in mates:
        if mate is None:
            restricted.append((*problem[:-2], views, [edge for edge in active if wire not in edge]))
        else:
            edge = tuple(sorted((wire, mate)))
            trigger, catalogue = trigger_view(BITS[edge], len(extended))
            extended.append(catalogue)
            allowed = [pair for pair in active if pair == edge or (wire not in pair and mate not in pair)]
            restricted.append((*problem[:-2], (*views, trigger), allowed))
    projected = projected_mates(screen, extended, restricted, one_hit_scopes=scopes, projection_cuts=projection_cuts)
    return sum(replay_mate_tree(screen, extended, job, narrowed, child, scopes=scopes,
                               projection_cuts=projection_cuts, check_leaf=check_leaf)
               for (job, narrowed), child in zip(projected, children, strict=True))


def prepare_rank_mate_replay(directory, checkpoints, prefix, third, fourths, *, on_sorted_rejection=None):
    proof = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    token = compile_token(directory, replay_cache=None if checkpoints is None else checkpoints / 'narrow-replays')
    screen = directory / 'matching_atlas_mates'
    subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / f'{screen.name}.cpp'), '-o', str(screen)], check=True)
    counter = compile_fiber_counter(directory)
    templates, atlas = replay_catalogues(token, proof['templates'], 2, 1)
    mergers = {shape: merge_catalogue(token, shape, 1)[:2] for shape in (3, 4)}
    refs = {shape: len(atlas) + i for i, shape in enumerate(mergers)}
    problems = prepare_fifth_problems(
        prefix, [(third, fourth) for fourth in fourths], counter, image_lookup(templates, allow_missing=True), refs,
        rich_slices=True, fixed_sixth_products=None, saved_fibers=None, on_sorted_rejection=on_sorted_rejection,
    )
    atlas = [*atlas, *mergers.values()]
    return counter, screen, atlas, problems


def replay(directory, checkpoints, *, frontier=False, joint=False, scoped=False):
    prefix, _ = read_fixed_third(PREFIX)
    third, = checked_layers(WIDTH, (json.loads(ADAPTIVE_PREFIX.read_bytes())['third'],), 1)
    if frontier or joint or scoped:
        proof_path = SCOPED_PROOF if scoped else JOINT_PROOF if joint else FRONTIER_PROOF
        archived = json.loads(gzip.decompress(proof_path.read_bytes()))
    else:
        archived = json.loads(PROOF.read_bytes())
    expected = {}
    for row in archived:
        fourth, = checked_layers(WIDTH, (row['fourth'],), 1)
        if fourth in expected:
            raise ValueError('Repeated fourth in the rank projection proof')
        expected[fourth] = row
    counter, screen, atlas, problems = prepare_rank_mate_replay(directory, checkpoints, prefix, third, expected)
    scopes = fifth_track_scopes(D17CutBank(directory), counter, fastcore.outputs(WIDTH, (*prefix, third))) if scoped else None
    joined = projected_mates(screen, atlas, problems, one_hit_scopes=scopes)
    split_cases = split_leaves = 0
    proved = set()
    for checked, (problem, domains) in enumerate(joined, 1):
        _, fourth, image, *_ = problem
        row = expected.pop(fourth)
        if joint or scoped:
            leaves = replay_mate_tree(screen, atlas, problem, domains, row, scopes=scopes)
            if 'wire' in row:
                split_cases += 1
                split_leaves += leaves
        else:
            if not all(domains) or sum(map(len, domains)) != row['options']:
                raise ValueError('The projected mate domains changed')
            if rank_mate_finals(WIDTH, image, domains, 6, maximal=True):
                raise ValueError('The rank projection still permits a final layer')
        proved.add(fourth)
        if (frontier or joint or scoped) and checked % 256 == 0:
            print(f'Checked {checked:,} of {len(archived):,} fourths.', flush=True)
        elif not (frontier or joint or scoped):
            print(f'Closed normalized fourth {fourth} before choosing its fifth.', flush=True)
    if expected:
        raise ValueError('Some recorded fourths were absent from the mate query')
    print(f'Checked {len(archived):,} normalized fourths without enumerating fifths.', flush=True)
    if split_cases:
        print(f'Checked {split_leaves:,} rank leaves across {split_cases:,} mate case splits.', flush=True)
    return (*prefix, third), proved


def replay_formula_families(directory, checkpoints, archive):
    """Recheck the mate domains and the shared final-mask formula exclusions."""
    start = next(row['layers'] for row in map(json.loads, COVER.read_bytes().splitlines())
                 if row['case_id'] == archive['case'])
    prefix = checked_layers(WIDTH, start, 2)
    third, = checked_layers(WIDTH, (archive['third'],), 1)
    expected = {}
    for row in archive['fourths']:
        fourth, = checked_layers(WIDTH, (row['fourth'],), 1)
        if fourth in expected:
            raise ValueError('Repeated fourth in the formula-family proof')
        expected[fourth] = row
    if not expected:
        raise ValueError('The formula-family proof is empty')
    second_formulas = archive.get('second_layer_formulas', False)
    _, screen, atlas, problems = prepare_rank_mate_replay(directory, checkpoints, prefix, third, expected)
    for problem, domains in projected_mates(screen, atlas, problems):
        _, fourth, image, *_ = problem
        row = expected.pop(fourth)
        if sum(map(len, domains)) != row['options']:
            raise ValueError('The projected formula-family mate domains changed')
        if second_formulas:
            if rank_mate_finals(WIDTH, image, domains, 6, maximal=True, second_formulas=True,
                                joint=row.get('joint', False)):
                raise ValueError('The projected second-layer columns still permit a late shape')
            print(f'Closed normalized fourth {fourth} using the second-layer projection.', flush=True)
            continue
        finals = rank_mate_finals(WIDTH, image, domains, 6, maximal=True)
        if not finals or list(bit_positions(finals)) != row['finals']:
            raise ValueError('The formula-family rank candidates changed')
        if mate_rank_shape(WIDTH, image, 6, domains, finals=finals) is not None:
            raise ValueError('A projected formula family still permits a late shape')
        print(f'Closed normalized fourth {fourth} over {finals.bit_count()} final matchings.', flush=True)
    if expected:
        raise ValueError('Some recorded fourths were absent from the formula-family mate query')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--fourth-checkpoints', type=Path, help='reuse checked narrow catalogues')
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument('--frontier', action='store_true', help='replay the larger fourth-frontier certificate')
    selection.add_argument('--joint', action='store_true', help='replay the joint matching certificate')
    selection.add_argument('--scoped', action='store_true', help='replay the rank certificate using checked one-hit scopes')
    selection.add_argument('--formula-families', type=Path,
                           help='replay projected formula families with common final candidates')
    args = parser.parse_args()
    with TemporaryDirectory(prefix='d18-rank-layer-projection-') as temp:
        if args.formula_families is not None:
            replay_formula_families(Path(temp), args.fourth_checkpoints, json.loads(args.formula_families.read_bytes()))
        else:
            replay(Path(temp), args.fourth_checkpoints, frontier=args.frontier, joint=args.joint, scoped=args.scoped)


if __name__ == '__main__':
    main()
