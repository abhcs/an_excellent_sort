"""Use tight routing bounds to force order statistics at a sorting cut."""

from functools import cache
from itertools import combinations
import json
from pathlib import Path

from early_fanin_descent import essential_inputs, support_trace
from late_pair_acceptance import evaluate
from nine_wire_prefix_cover import COVER
from paired_routing import interface_matchings, next_matching_possible, supports_after
from prefix_compression import variable_tables
from two_layer_topology import normal_last_two


RESULTS = Path(__file__).with_name('results')
WITNESSES = RESULTS / 'saturated-cut-capacity-witnesses.json'


def ranks_can_coincide(left, right, left_rank, right_rank):
    """Can these zero-based ranks in two input sets select the same value?"""
    common = (left & right).bit_count()
    lower = max(0, left_rank - (left & ~right).bit_count(), right_rank - (right & ~left).bit_count())
    upper = min(common - 1, left_rank, right_rank)
    return lower <= upper


def tight_rank_conflict(inputs, outputs):
    """Find an impossible rank domain or co-occurring pair of forced statistics."""
    width = len(inputs)
    tight = []
    for wire, (sources, ranks) in enumerate(zip(inputs, outputs, strict=True)):
        count = ranks.bit_count()
        if sources.bit_count() + count != width + 1:
            continue
        first = (ranks & -ranks).bit_length() - 1
        if ranks != ((1 << count) - 1) << first:
            return (wire,)
        tight.append((wire, sources, first))
    for (a, left, low), (b, right, high) in combinations(tight, 2):
        if ranks_can_coincide(left, right, low, high):
            return a, b
    return None


def next_eighteen_matching(supports, layers_left, **options):
    """Use the larger-support quotas for a width-18 sorter with a perfect first layer."""
    if len(supports) != 18:
        raise ValueError('Expected eighteen wires')
    large = {4: 14, 3: 18}.get(layers_left)
    return next_matching_possible(supports, layers_left, two_outputs_at_least=large, **options)


def normal_eighteen_ending(supports, *, columns=None, variables=None, saturation=True):
    """Test the local cut-eight conditions for both normalized ending matchings."""
    width = len(supports)
    if width != 18:
        raise ValueError('Expected eighteen wires')
    full = (1 << width) - 1
    complete = [mask == full for mask in supports]
    if any(mask.bit_count() < 16 for mask in supports):
        return False

    @cache
    def allowed(a, b):
        if (supports[a] | supports[b]) != full:
            return False
        if columns is None:
            return True
        x, y = columns[a], columns[b]
        return min(essential_inputs(x & y, variables), essential_inputs(x | y, variables)) == width

    @cache
    def scan(start, size, incoming):
        end = start + size
        block = tuple(range(start, end))
        free = tuple(v for v in block if not incoming >> v & 1)
        if end == width:
            return all(complete[v] for v in free)
        for next_size in (1, 2):
            if end + next_size > width:
                continue
            following = tuple(range(end, end + next_size))
            for edges in interface_matchings(free, following):
                used = {a for a, _ in edges}
                if any(not complete[v] for v in free if v not in used):
                    continue
                if any(not allowed(a, b) for a, b in edges):
                    continue
                if size + next_size == 2 and any(not (complete[a] and complete[b]) for a, b in edges):
                    continue
                if saturation:
                    if size + next_size == 3 and any(not (complete[a] or complete[b]) for a, b in edges):
                        continue
                    if len(edges) == 2 and sum(complete[v] for v in (*block, *following)) < 2:
                        continue
                if scan(end, next_size, sum(1 << b for _, b in edges)):
                    return True
        return False

    return any(scan(0, first_size, 0) for first_size in (1, 2))


def replay():
    data = json.loads(WITNESSES.read_text())
    prefix = tuple(tuple(map(tuple, layer)) for layer in data['cut_eight']['layers'])
    ending = tuple(tuple(map(tuple, layer)) for layer in data['cut_eight']['cone_ending'])
    width = 18
    if len(prefix) != 8 or not normal_last_two(width, *ending):
        raise ValueError('Expected a cut-eight example with a normal candidate ending')
    inputs = support_trace(width, prefix)
    outputs = tuple(1 << rank for rank in range(width))
    for layer in reversed(ending):
        outputs = supports_after(outputs, layer)
    if {row.bit_count() for row in inputs} != {16} or any(
        a.bit_count() + b.bit_count() <= width for a, b in zip(inputs, outputs, strict=True)
    ):
        raise ValueError('The witness no longer meets the single-wire extent bounds')
    if tight_rank_conflict(inputs, outputs) != (0, 1):
        raise ValueError('The two tight statistics no longer conflict')
    if not normal_eighteen_ending(inputs, saturation=False) or normal_eighteen_ending(inputs):
        raise ValueError('The ending check no longer separates the old and new support bounds')
    print('Cut eight. Every support has sixteen inputs and the old bounds admit a normal ending.')
    print('The ending would require wires 0 and 1 to carry the same order statistic on some input.')

    prefix = tuple(tuple(map(tuple, layer)) for layer in data['cut_seven'])
    inputs = support_trace(width, prefix)
    if len(prefix) != 7 or not next_matching_possible(inputs, 3) or next_eighteen_matching(inputs, 3):
        raise ValueError('The cut-seven example no longer separates the matching tests')
    print('Cut seven. A next matching meets the old support bounds, and none creates two full supports.')

    variables = variable_tables(width)
    case = data['archived_cut_eight']
    starts = {record['case_id']: record['layers'] for record in map(json.loads, COVER.read_bytes().splitlines())}
    if case['layers'][:2] != starts[case['case']] or len(case['layers']) != 8:
        raise ValueError('The archived prefix belongs to a different start')
    columns = evaluate(variables, case['layers'])
    supports = tuple(
        sum(1 << i for i, mask in enumerate(variables)
            if ((col & mask) >> (1 << i)) != (col & ~mask))
        for col in columns
    )
    if not normal_eighteen_ending(supports, columns=columns, variables=variables, saturation=False):
        raise ValueError('The earlier ending test already rejects the archived prefix')
    if normal_eighteen_ending(supports, columns=columns, variables=variables):
        raise ValueError('A full ending remains in the saturated relaxation')
    print(f'The saturation conditions exclude both ending matchings for an eight-layer {case["case"]} prefix.')

    for name in ('dobbelaere18-78-11.json', 'e18_4_d11.json'):
        network = json.loads((RESULTS / name).read_text())['layers']
        columns = evaluate(variables, network[:-3])
        if sum(essential_inputs(col, variables) >= 14 for col in columns) < 2:
            raise ValueError('A known sorter violates the three-layer quota')
        columns = evaluate(variables, network[:-2])
        if sum(essential_inputs(col, variables) == width for col in columns) < 2:
            raise ValueError('A known sorter violates the two-layer quota')
        supports = tuple(
            sum(1 << i for i, mask in enumerate(variables)
                if ((col & mask) >> (1 << i)) != (col & ~mask))
            for col in columns
        )
        if not normal_eighteen_ending(supports, columns=columns, variables=variables):
            raise ValueError('The ending check excludes a known sorter')


if __name__ == '__main__':
    replay()
