"""Count earlier-start transfers for families of perfect third matchings."""

from argparse import ArgumentParser
from itertools import combinations
import json
from tempfile import TemporaryDirectory

from augmentation_cover import third_symmetries
from block_merger_transfer import components
from dense_third_switches import (
    COVER, EDGE_NUMBER, FULL, PAIRINGS, WIDTH, checked_switches, compile_switch_counter,
    count_line, fastcore, native_counts, perfect_orbit_counts, permute_edge,
)
from rank_activity import required_matchings
from two_layer_path_shift import (
    EIGHT_LAYERS, LAYERS, SIX_LAYERS, SIX_PERFECT, earlier_cover_targets, local_input_fibers,
    relabeled_local_replacement, replacement, verified_third_transfer,
)


PERFECT_OPTIONS = {4: PAIRINGS, 6: SIX_PERFECT, 8: tuple(layer for layer in EIGHT_LAYERS if len(layer) == 4)}


def closed_transfers(prefix, case, image, active, *, width=4):
    """Certify a local transfer for every extension of a third-layer pattern."""
    first, second = prefix
    at_one = fastcore.outputs(WIDTH, (first,))
    fibers = local_input_fibers((first,), at_one)
    earlier_case, target = earlier_cover_targets(first, at_one, case)
    third_options = PERFECT_OPTIONS[width]
    second_options = LAYERS if width == 4 else third_options
    for inside in combinations(second, width // 2):
        wires = tuple(sorted(wire for edge in inside for wire in edge))
        position = {wire: index for index, wire in enumerate(wires)}
        old_second = tuple((position[a], position[b]) for a, b in inside)
        exterior = set(second).difference(inside)
        options = []
        for local_second in second_options:
            local_second = tuple(sorted(local_second))
            if local_second == old_second:
                continue
            new_second = tuple(sorted(exterior | {(wires[a], wires[b]) for a, b in local_second}))
            if (earlier := earlier_case(new_second)) is not None:
                options.append((earlier['case_id'], local_second, new_second))
        if not options:
            continue
        if width != 4:
            options.sort()
        for local_third in third_options:
            if set(local_third).intersection(old_second):
                continue
            if width == 8 and max(map(len, components((old_second, local_third)))) != width:
                continue
            old_third = tuple((wires[a], wires[b]) for a, b in local_third)
            if not active.issuperset(old_third):
                continue
            for _, local_second, new_second in options:
                if width == 4:
                    proof = replacement(fibers(wires), (local_second,), old_second, local_third)
                else:
                    proof = relabeled_local_replacement(width, fibers(wires), local_second,
                                                         old_second, local_third)
                if proof is None or (earlier := target(new_second)) is None:
                    continue
                _, local_following, order = proof
                new_third = tuple((wires[a], wires[b]) for a, b in local_following)
                witness = verified_third_transfer(image, old_third, earlier, new_second, new_third,
                                                  wires, order)
                yield old_third, witness
                break


def open_transfers(prefix, case, image, active):
    """Transfer a six-wire pattern with two third comparisons and two open ports."""
    first, second = prefix
    at_one = fastcore.outputs(WIDTH, (first,))
    fibers = local_input_fibers((first,), at_one)
    earlier_case, target = earlier_cover_targets(first, at_one, case)
    found = set()
    seconds = tuple(layer for layer in SIX_LAYERS if len(layer) >= 2)
    thirds = tuple(layer for layer in seconds if len(layer) == 2)
    for inside in combinations(second, 3):
        wires = tuple(sorted(wire for edge in inside for wire in edge))
        position = {wire: index for index, wire in enumerate(wires)}
        old_second = tuple((position[a], position[b]) for a, b in inside)
        exterior = set(second).difference(inside)
        options = []
        for local_second in seconds:
            if local_second == old_second:
                continue
            new_second = tuple(sorted(exterior | {(wires[a], wires[b]) for a, b in local_second}))
            if (earlier := earlier_case(new_second)) is not None:
                options.append((earlier['case_id'], local_second, new_second))
        if not options:
            continue
        options.sort()
        for local_third in thirds:
            old_third = tuple((wires[a], wires[b]) for a, b in local_third)
            if old_third in found or not active.issuperset(old_third):
                continue
            for _, local_second, new_second in options:
                proof = relabeled_local_replacement(
                    6, fibers(wires), local_second, old_second, local_third, preserve_ports=True,
                )
                if proof is None or (earlier := target(new_second)) is None:
                    continue
                _, local_following, order = proof
                new_third = tuple((wires[a], wires[b]) for a, b in local_following)
                free = set(range(WIDTH)).difference(wire for edge in old_third for wire in edge)
                available = tuple(sorted(edge for edge in active if free.issuperset(edge)))
                remainder = next(required_matchings(WIDTH, available, free), None)
                if remainder is None:
                    break
                verified_third_transfer(image, old_third, earlier, new_second, new_third,
                                        wires, order, remainder=remainder)
                witness = verified_third_transfer(image, old_third, earlier, new_second, new_third,
                                                  wires, order)
                found.add(old_third)
                yield old_third, witness
                break


def symmetry_patterns(patterns, group):
    return {tuple(sorted(permute_edge(edge, order) for edge in pattern))
            for order, _ in group for pattern in patterns}


def audit_open_paths(binary, cases):
    requests = []
    inputs = []
    for case in cases:
        name = case['case_id']
        prefix = tuple(tuple(map(tuple, layer)) for layer in case['layers'])
        if len(prefix[1]) != WIDTH // 2:
            continue
        image = fastcore.outputs(WIDTH, prefix)
        active = set(fastcore.nonredundant(WIDTH, image))
        direct = dict(open_transfers(prefix, name, image, active))
        if not direct:
            continue
        group = third_symmetries(image)
        closed = dict(closed_transfers(prefix, name, image, active))
        baseline = symmetry_patterns(closed, group)
        combined = baseline | symmetry_patterns(direct, group)
        cycles = tuple(cycle for cycle, _ in closed_transfers(prefix, name, image, active, width=6))
        if not (closed or cycles):
            cycles = tuple(cycle for cycle, _ in closed_transfers(prefix, name, image, active, width=8))
        inputs.append((name, prefix, active, group, len(direct), baseline, combined, cycles))
        for bans in (baseline, combined):
            requests.append(count_line(len(requests), active, sorted(bans), (FULL,)))

    counts = native_counts(binary, requests)
    cycle_requests = []
    for _, prefix, active, _, _, baseline, combined, cycles in inputs:
        for bans in (baseline, combined):
            cycle_requests.append(cycle_line(len(cycle_requests), active, sorted(bans), prefix[1], cycles))
    cycle_counts = native_counts(binary, cycle_requests, mode='--cycle-count')
    for i, (name, prefix, active, group, direct, baseline, combined, _) in enumerate(inputs):
        before, after = counts[2 * i:2 * i + 2]
        (check_before, cycle_before), (check_after, cycle_after) = cycle_counts[2 * i:2 * i + 2]
        if before[1] != check_before or after[1] != check_after or cycle_after > cycle_before:
            raise ValueError('The closed-cycle and open-path matching counts disagree')
        _, orbit_before = perfect_orbit_counts(prefix, active, sorted(baseline), before, group=group)
        _, orbit_after = perfect_orbit_counts(prefix, active, sorted(combined), after, group=group)
        yield dict(case=name, direct=direct, extra_patterns=len(combined - baseline),
                   removed=before[1] - after[1], orbit_removed=orbit_before - orbit_after,
                   removed_after_cycles=cycle_before - cycle_after)


def cycle_line(index, active, pair_bans, second, cycles):
    unique = set(cycles)
    for cycle in unique:
        size = len(cycle)
        occupied = {wire for edge in cycle for wire in edge}
        inside = tuple(edge for edge in second if set(edge) & occupied)
        if (size not in (3, 4) or len(occupied) != 2 * size or len(inside) != size
                or any(not set(edge) <= occupied for edge in inside)
                or max(map(len, components((inside, cycle)))) != len(occupied)):
            raise ValueError('Cycle bans must be alternating components of the same second matching')
    return (count_line(index, active, pair_bans, (FULL,)) + f'{len(unique)}\n'
            + ''.join(str(len(cycle)) + ' ' + ' '.join(str(EDGE_NUMBER[edge]) for edge in cycle) + '\n'
                      for cycle in sorted(unique)))


def audit(binary, cases, *, six_perfect_seconds=False, eight_unreached=False):
    inputs = []
    requests = []
    cycle_indices = {}
    cycle_requests = []
    for case in cases:
        name = case['case_id']
        prefix = tuple(tuple(map(tuple, layer)) for layer in case['layers'])
        image = fastcore.outputs(WIDTH, prefix)
        active = set(fastcore.nonredundant(WIDTH, image))
        strict, _ = checked_switches(binary, prefix, image, active, (), after_replacements=False)
        transfers = dict(closed_transfers(prefix, name, image, active))
        group = third_symmetries(image)
        transferred = {
            tuple(sorted(permute_edge(edge, order) for edge in pattern))
            for order, _ in group for pattern in transfers
        }
        combined = tuple(sorted(set(strict) | transferred))
        requests.append(count_line(len(requests), active, strict, (FULL,)))
        requests.append(count_line(len(requests), active, combined, (FULL,)))
        inputs.append((name, prefix, active, group, strict, combined, len(transfers), len(transferred)))
        if (six_perfect_seconds or eight_unreached) and len(prefix[1]) == WIDTH // 2:
            cycles = tuple(cycle for cycle, _ in closed_transfers(prefix, name, image, active, width=6))
            width = 6
            if eight_unreached and not (transfers or cycles):
                width = 8
                cycles = tuple(cycle for cycle, _ in closed_transfers(prefix, name, image, active, width=8))
            cycle_indices[name] = len(cycle_requests), width, len(cycles)
            cycle_requests.append(cycle_line(len(cycle_requests), active, combined, prefix[1], cycles))

    counts = native_counts(binary, requests)
    cycle_counts = native_counts(binary, cycle_requests, mode='--cycle-count') if cycle_requests else ()
    for i, (name, prefix, active, group, strict, combined, direct, saturated) in enumerate(inputs):
        initial, after_switches = counts[2 * i]
        repeated, remaining = counts[2 * i + 1]
        if repeated != initial or remaining > after_switches:
            raise ValueError('The two matching counts disagree')
        first_orbits, switch_orbits = perfect_orbit_counts(prefix, active, strict,
                                                           (initial, after_switches), group=group)
        remaining_orbits = switch_orbits
        if combined != strict:
            check, remaining_orbits = perfect_orbit_counts(prefix, active, combined,
                                                           (initial, remaining), group=group)
            if check != first_orbits or remaining_orbits > switch_orbits:
                raise ValueError('The two symmetry counts disagree')
        record = dict(case=name, second_size=len(prefix[1]), direct=direct, saturated=saturated,
                      labelled=(initial, after_switches, remaining),
                      orbits=(first_orbits, switch_orbits, remaining_orbits))
        if name in cycle_indices:
            index, width, rules = cycle_indices[name]
            check, after_cycles = cycle_counts[index]
            if check != remaining:
                raise ValueError('The cycle count disagrees with the earlier pair bans')
            removed = remaining - after_cycles
            record.update(cycle_width=width, cycle_rules=rules, cycle_labelled=removed,
                          cycle_orbit_lower=(removed + len(group) - 1) // len(group))
        yield record


def print_census(records, description):
    reduced = sum(row['orbits'][2] < row['orbits'][1] for row in records)
    print(f'{description}. {reduced:,} of {len(records):,} starts reduced by the transfers.')
    for key in ('labelled', 'orbits'):
        initial, after_switches, remaining = (sum(column) for column in
                                              zip(*(row[key] for row in records), strict=True))
        print(f'  {key.capitalize()}. {initial:,} to {after_switches:,} after switches, '
              f'then {remaining:,} after transfers.')


def print_cycle_census(records, width):
    checked = [row for row in records if row.get('cycle_width') == width]
    if not checked:
        return
    reduced = sum(row['cycle_labelled'] > 0 for row in checked)
    rules = sum(row['cycle_rules'] for row in checked)
    labelled = sum(row['cycle_labelled'] for row in checked)
    orbits = sum(row['cycle_orbit_lower'] for row in checked)
    new = sum(row['cycle_labelled'] > 0 and row['orbits'][1] == row['orbits'][2] for row in checked)
    all_checked = sum('cycle_width' in row for row in records) if width == 6 else len(checked)
    print(f'{width}-wire transfers. {rules:,} patterns across {all_checked:,} perfect second layers. '
          f'{reduced:,} starts reduced, including {new:,} first reached by these rules.')
    print(f'  {labelled:,} further labelled perfect thirds and at least {orbits:,} further symmetry classes.')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--case', action='append')
    parser.add_argument('--six-perfect-seconds', action='store_true',
                        help='also count six-wire alternating components on perfect second layers')
    parser.add_argument('--eight-unreached', action='store_true',
                        help='also count eight-wire components when four and six find no transfers')
    parser.add_argument('--open-paths', action='store_true',
                        help='count open-port transfers on starts with a perfect second layer')
    args = parser.parse_args()
    cases = list(map(json.loads, COVER.read_bytes().splitlines()))
    if args.case:
        wanted = set(args.case)
        cases = [case for case in cases if case['case_id'] in wanted]
        if len(cases) != len(wanted):
            parser.error('An unknown case was requested')
        if args.open_paths and any(len(case['layers'][1]) != WIDTH // 2 for case in cases):
            parser.error('--open-paths counts starts with a perfect second layer')
    with TemporaryDirectory(prefix='d18-perfect-transfers-') as temporary:
        binary = compile_switch_counter(temporary)
        if args.open_paths:
            records = list(audit_open_paths(binary, cases))
            fields = ('direct', 'extra_patterns', 'removed', 'orbit_removed', 'removed_after_cycles')
            if args.case:
                for row in records:
                    print(json.dumps(row))
            print(json.dumps({'starts_with_rules': len(records),
                              'starts_reduced': sum(row['removed_after_cycles'] > 0 for row in records),
                              **{field: sum(row[field] for row in records) for field in fields}}))
            return
        records = list(audit(binary, cases,
                             six_perfect_seconds=args.six_perfect_seconds,
                             eight_unreached=args.eight_unreached))
    direct = sum(row['direct'] for row in records)
    saturated = sum(row['saturated'] for row in records)
    print(f'{direct:,} verified transfers give {saturated:,} patterns under cut-two symmetry.')
    if args.case:
        for row in records:
            print_census([row], row['case'])
    else:
        print_census(records, 'Full cover')
        print_census([row for row in records if row['second_size'] == 9], 'Perfect second layer')
    print_cycle_census(records, 6)
    print_cycle_census(records, 8)


if __name__ == '__main__':
    main()
