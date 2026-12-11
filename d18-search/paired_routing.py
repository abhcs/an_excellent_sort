"""Check cut capacity and simultaneous rank routes for a sorting network."""

from functools import cache
from itertools import combinations, permutations
import json
from pathlib import Path

from early_fanin_descent import essential_inputs, support_trace
from isolated_pair_descent import CONTROL_NETWORKS
from late_pair_acceptance import evaluate, has_required_contacts
from netsat import verify_all
from opposite_sentinel_cones import first_shortfall, opposite_histories
from prefix_compression import variable_tables
from rank_activity import bit_positions, required_cover_search
from two_layer_topology import adjacent_matchings, matching_blocks, normal_last_two


RESULTS = Path(__file__).with_name('results')
WITNESSES = RESULTS / 'paired-routing-witnesses.json'
TWO_LAYER_WITNESSES = RESULTS / 'paired-two-layer-witnesses.json'
PAIR = (0, 16)


def supports_after(supports, matching):
    updated = list(supports)
    for a, b in matching:
        updated[a] = updated[b] = supports[a] | supports[b]
    return tuple(updated)


def minimum_input_support(width, remaining):
    """Each cut wire needs input support plus output support greater than width."""
    return max(1, width + 1 - (1 << remaining))


def two_output_activities(full, cover, one, two):
    """Find a cover that uses one weight-two or two disjoint weight-one activities."""
    return any(cover(full ^ activity) for activity in two) or any(
        not left & right and cover(full ^ left ^ right)
        for i, left in enumerate(one) for right in one[i + 1:]
    )


def next_matching_possible(supports, remaining, *, columns=None, variables=None, normalized=True,
                           two_outputs_at_least=None):
    """Test a next matching, with an optional quota of two larger output supports."""
    if remaining < 1:
        raise ValueError('A next matching is required')
    width = len(supports)
    needed = minimum_input_support(width, remaining - 1)
    required = sum(1 << wire for wire, inputs in enumerate(supports) if inputs.bit_count() < needed)
    if not required and two_outputs_at_least is None:
        return True

    span = (1 << remaining) - 1 if normalized else width - 1
    mates = [0] * width
    one = []
    two = []
    if two_outputs_at_least is not None:
        one.extend(1 << wire for wire, inputs in enumerate(supports)
                   if inputs.bit_count() >= max(needed, two_outputs_at_least))
    for a in range(width):
        for b in range(a + 1, min(width, a + span + 1)):
            activity = (1 << a) | (1 << b)
            if not required & activity and two_outputs_at_least is None:
                continue
            capacity = (supports[a] | supports[b]).bit_count()
            if capacity < needed:
                continue
            sizes = (capacity, capacity)
            if columns is not None:
                left, right = columns[a], columns[b]
                sizes = (essential_inputs(left & right, variables), essential_inputs(left | right, variables))
                if min(sizes) < needed:
                    continue
            mates[a] |= 1 << b
            mates[b] |= 1 << a
            if two_outputs_at_least is not None:
                good = sum(size >= two_outputs_at_least for size in sizes)
                if good == 1:
                    one.append(activity)
                elif good == 2:
                    two.append(activity)

    cover = required_cover_search(mates, required)
    full = (1 << width) - 1
    if two_outputs_at_least is None:
        return cover(full)
    return two_output_activities(full, cover, one, two)


def pair_routes(width, pair, layers):
    """Propagate ordered positions of two values whose relative order is fixed."""
    positions = [0] * width
    low, high = pair
    positions[low] = 1 << high
    for layer in layers:
        mates = list(range(width))
        for a, b in layer:
            mates[a], mates[b] = b, a
        after = [0] * width
        for a, row in enumerate(positions):
            for b in bit_positions(row):
                left, right = mates[a], mates[b]
                if left == b:
                    low, high = sorted((a, b))
                    after[low] |= 1 << high
                else:
                    targets = (1 << b) | (1 << right)
                    after[a] |= targets
                    after[left] |= targets
        positions = after
    return tuple(positions)


def minimum_pair_positions(width, remaining):
    """A final comparator block needs an internal placement and a placement with each other block."""
    pairs = width // 2
    blocks = width - pairs
    need = blocks * (blocks - 1) // 2 + pairs
    growth = 1 << (2 * (remaining - 1))
    return (need + growth - 1) // growth


def pair_marginals(positions):
    lower = sum(1 << wire for wire, row in enumerate(positions) if row)
    upper = 0
    for row in positions:
        upper |= row
    return lower, upper


def compatible_final(positions, low_view, high_view, *, joint=True, penultimate=None):
    """Find a final adjacent matching serving the two signed views and the ordered pair."""
    width = len(positions)
    low_footprint, low_sentinel = low_view
    high_footprint, high_sentinel = high_view
    low_wire, = low_sentinel
    high_wire, = high_sentinel
    low_mask = sum(1 << v for v in low_footprint)
    high_mask = sum(1 << v for v in high_footprint)
    lower_positions, upper_positions = pair_marginals(positions)

    @cache
    def can_link(left, right):
        return any(positions[v] & right for v in bit_positions(left))

    def visit(at, previous):
        if at == width:
            final = tuple(tuple(bit_positions(block)) for block in previous if block.bit_count() == 2)
            return () if penultimate is None or normal_last_two(width, penultimate, final) else None
        for size in (1, 2):
            end = at + size
            if end > width:
                continue
            block = ((1 << size) - 1) << at
            if (at < width - 1 and not block & lower_positions) or (end > 1 and not block & upper_positions):
                continue
            if at <= low_wire < end and at != 0:
                continue
            if at <= high_wire < end and end != width:
                continue
            if block != 1 << low_wire and not block & low_mask:
                continue
            if block != 1 << high_wire and not block & high_mask:
                continue
            if joint:
                if size == 2 and not (positions[at] >> (at + 1) & 1 or positions[at + 1] >> at & 1):
                    continue
                if not all(can_link(earlier, block) for earlier in previous):
                    continue
            result = visit(end, (*previous, block))
            if result is not None:
                return (block, *result)
        return None

    return visit(0, ())


@cache
def interface_matchings(left, right):
    """Match any still free ports across one boundary of final blocks."""
    return tuple(tuple(zip(a, b, strict=True))
                 for size in range(min(len(left), len(right)) + 1)
                 for a in combinations(left, size) for b in permutations(right, size))


def compatible_last_two(positions, low_view, high_view, *, joint=True):
    """Find two normal ending matchings in the pair routing relaxation."""
    width = len(positions)
    low, low_sentinel = low_view
    high, high_sentinel = high_view
    if low_sentinel != {0} or high_sentinel != {width - 1}:
        raise ValueError('The opposite sentinels must be at the endpoints')
    masked_views = ((0, sum(1 << v for v in low)), (width - 1, sum(1 << v for v in high)))
    lower, upper = pair_marginals(positions)

    @cache
    def can_link(left, right):
        return any(positions[v] & right for v in bit_positions(left))

    for final in adjacent_matchings(width):
        blocks, _ = matching_blocks(width, final)
        # Before the penultimate layer only these three blocks can supply a block.
        maximum = tuple(sum(1 << v for block in blocks[max(0, i - 1):i + 2] for v in block)
                        for i in range(len(blocks)))
        if joint and (any(not can_link(a, b) for a, b in combinations(maximum, 2))
                      or any(len(block) == 2 and not can_link(pool, pool)
                             for block, pool in zip(blocks, maximum, strict=True))):
            continue

        def visit(index, incoming, previous):
            if index == len(blocks):
                return ()
            here = blocks[index]
            next_block = blocks[index + 1] if index + 1 < len(blocks) else ()
            free = tuple(v for v in here if v not in incoming)
            for outgoing in interface_matchings(free, next_block):
                mates = incoming | dict(outgoing)
                pullbacks = tuple((1 << v) | (1 << mates.get(v, v)) for v in here)
                block = 0
                for available in pullbacks:
                    block |= available
                if (here != (width - 1,) and not block & lower) or (here != (0,) and not block & upper):
                    continue
                if joint and not all(can_link(earlier, block) for earlier in previous):
                    continue
                if joint and len(here) == 2 and not (can_link(*pullbacks) or can_link(*reversed(pullbacks))):
                    continue
                if any(not any(v != sentinel and available & footprint
                               for v, available in zip(here, pullbacks, strict=True))
                       for sentinel, footprint in masked_views if here != (sentinel,)):
                    continue
                result = visit(index + 1, {b: a for a, b in outgoing}, (*previous, block))
                if result is not None:
                    return (*outgoing, *result)
            return None

        penultimate = visit(0, {}, ())
        if penultimate is not None:
            return (tuple(sorted(penultimate)), tuple(final))
    return None


def check_controls():
    root = RESULTS.parent.parent
    sources = (*CONTROL_NETWORKS, 'd18-search/results/dobbelaere18-78-11.json', 'd18-search/results/e18_4_d11.json')
    for source in sources:
        spec = json.loads((root / source).read_text())
        width = spec['n']
        network = tuple(tuple(map(tuple, layer)) for layer in spec['layers'])
        if not verify_all(width, network):
            raise ValueError(f'The control {source} is not a sorter')
        cuts = [tuple(1 << wire for wire in range(width))]
        for layer in network:
            cuts.append(supports_after(cuts[-1], layer))
        backward = tuple(1 << wire for wire in range(width))
        for i in reversed(range(len(network) + 1)):
            if any(left.bit_count() + right.bit_count() <= width
                   for left, right in zip(cuts[i], backward, strict=True)):
                raise ValueError(f'Cut capacity fails on the control {source}')
            if i:
                backward = supports_after(backward, network[i - 1])

        remaining = 3
        variables = variable_tables(width)
        columns = evaluate(variables, network[:-remaining])
        semantic_supports = tuple(
            sum(1 << i for i, column in enumerate(variables)
                if ((value & column) >> (1 << i)) != (value & ~column))
            for value in columns
        )
        if not next_matching_possible(semantic_supports, remaining, columns=columns, variables=variables):
            raise ValueError(f'The next-matching capacity test excludes the control {source}')

        for low, high in network[0]:
            footprints = opposite_histories(width, network[:-1], (low,), (high,))
            for cut in range(1, len(network)):
                positions = pair_routes(width, (low, high), network[1:cut])
                if sum(row.bit_count() for row in positions) < minimum_pair_positions(width, len(network) - cut):
                    raise ValueError(f'The pair position count fails on the control {source}')
            if compatible_final(positions, *(view[-1] for view in footprints)) is None:
                raise ValueError(f'The final-pair test excludes the control {source}')
    print(f'Cut capacity and joint pair routes hold on all {len(sources)} known sorters.')


def check_witnesses():
    data = json.loads(WITNESSES.read_text())
    if {record['first'] for record in data} != {3, 4, 5, 6}:
        raise ValueError('Expected a witness for every first contact layer')
    width = 17
    for record in data:
        layers = tuple(tuple(map(tuple, layer)) for layer in record['layers'])
        first = next(i for i, layer in enumerate(layers, 1) if any(set(edge) & set(PAIR) for edge in layer))
        if len(layers) != 9 or first != record['first']:
            raise ValueError('The prefix changed its contact timing')
        if first == 6 and not has_required_contacts(layers[5:], PAIR):
            raise ValueError('The late witness does not satisfy the new-contact rule')
        if first_shortfall(width, layers, (0,), (16,), 10) is not None:
            raise ValueError('A witness fails the older opposite-sentinel bounds')

        low, high = (view[-1] for view in opposite_histories(width, layers, (0,), (16,)))
        positions = pair_routes(width, PAIR, layers[2:])
        reached = 0
        for wire, row in enumerate(positions):
            if row:
                reached |= row | (1 << wire)
        if reached.bit_count() != width:
            raise ValueError('A witness fails the single-wire cut bound')
        independent = compatible_final(positions, low, high, joint=False, penultimate=layers[-1])
        if independent is None or not normal_last_two(width, layers[-1], record['final']):
            raise ValueError('The independent views lack a normal ending')
        if compatible_final(positions, low, high, penultimate=layers[-1]) is not None:
            raise ValueError('The ordered pair still admits a normal final matching')
        count = sum(row.bit_count() for row in positions)
        if count < minimum_pair_positions(width, 1):
            raise ValueError('A witness already fails the pair count')
        print(f'First contact at layer {first}. All {width} wires are reached. '
              f'{count} pair positions admit no common final matching.')


def check_two_layer_witnesses():
    data = json.loads(TWO_LAYER_WITNESSES.read_text())
    if {record['first'] for record in data} != {4, 5, 6}:
        raise ValueError('Expected three witnesses at cut eight')
    width = 17
    for record in data:
        layers = tuple(tuple(map(tuple, layer)) for layer in record['layers'])
        first = next(i for i, layer in enumerate(layers, 1) if any(set(edge) & set(PAIR) for edge in layer))
        if len(layers) != 8 or first != record['first']:
            raise ValueError('The two-layer witness changed its contact timing')
        if first == 6 and not has_required_contacts(layers[5:], PAIR):
            raise ValueError('The late witness lacks the new-contact conditions')
        if first_shortfall(width, layers, (0,), (16,), 10) is not None:
            raise ValueError('An earlier cone bound already excludes a two-layer witness')
        low, high = (view[-1] for view in opposite_histories(width, layers, (0,), (16,)))
        positions = pair_routes(width, PAIR, layers[2:])
        lower, upper = pair_marginals(positions)
        if (lower | upper).bit_count() < 9 or sum(p.bit_count() for p in positions) < minimum_pair_positions(width, 2):
            raise ValueError('A count bound already excludes a two-layer witness')
        if compatible_last_two(positions, low, high, joint=False) is None:
            raise ValueError('An independent view already excludes the two-layer witness')
        if compatible_last_two(positions, low, high) is not None:
            raise ValueError('A normalized two-layer ending survives')
        print(f'First contact at layer {first}. The cut-eight prefix admits no joint two-layer ending.')


if __name__ == '__main__':
    check_controls()
    check_witnesses()
    check_two_layer_witnesses()
