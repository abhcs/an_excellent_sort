"""Screen shorter middle intervals with a freely chosen output permutation."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import cache
from itertools import combinations, product
import json
from pathlib import Path

from component_depth_bound import structural_trace
from convex_prefix_rewrite import apply_gates
from merger_rank_capacity import normalized_placements
from prefix_compression import variable_tables
from rank_activity import bit_positions, required_matchings
from two_real_graph import components


@cache
def rank_masks(width):
    buckets = [bytearray(((1 << width) + 7) // 8) for _ in range(width + 1)]
    for row in range(1 << width):
        buckets[row.bit_count()][row >> 3] |= 1 << (row & 7)
    return tuple(int.from_bytes(bucket, 'little') for bucket in buckets)


@cache
def activities(width):
    columns = variable_tables(width)
    idle = tuple((1 << wire, col) for wire, col in enumerate(columns))
    paired = tuple(((1 << a) | (1 << b), columns[a] & columns[b], columns[a] | columns[b])
                   for a, b in combinations(range(width), 2))
    return idle, paired


def rank_data(width, source, target):
    buckets = tuple((source & rank, target & rank) for rank in rank_masks(width) if source & rank)
    if any(not accepted for _, accepted in buckets):
        return None
    columns = variable_tables(width)
    requirements = []
    for col in columns:
        ones = zeros = 0
        for incoming, accepted in buckets:
            if not accepted & col:
                zeros |= incoming
            if not accepted & ~col:
                ones |= incoming
        requirements.append((ones, zeros))
    return buckets, requirements


def fits(column, requirements):
    ones, zeros = requirements
    return not (column & zeros or ~column & ones)


def one_layer_excludes(width, data):
    """Check whether some input or target port has no permitted activity."""
    buckets, requirements = data
    idle, paired = activities(width)
    columns = variable_tables(width)
    all_wires = (1 << width) - 1
    used_inputs = used_targets = 0

    def destinations(column):
        return tuple(i for i, required in enumerate(requirements) if fits(column, required))

    @cache
    def pair_marks(low, high):
        x, y = columns[low], columns[high]
        neither = both = ordered = 0
        for incoming, accepted in buckets:
            if not accepted & ~(x | y):
                neither |= incoming
            if not accepted & x & y:
                both |= incoming
            if not accepted & ~x & y:
                ordered |= incoming
        return neither, both, ordered

    for inputs, column in idle:
        choices = destinations(column)
        if choices:
            used_inputs |= inputs
            for wire in choices:
                used_targets |= 1 << wire
    for inputs, lo, hi in paired:
        highs = destinations(hi)
        for a in destinations(lo):
            for b in highs:
                if a == b:
                    continue
                neither, both, ordered = pair_marks(a, b)
                if neither & ~hi or both & lo or ordered & ~lo & hi:
                    continue
                used_inputs |= inputs
                used_targets |= (1 << a) | (1 << b)
        if used_inputs == used_targets == all_wires:
            return False
    return used_inputs != all_wires or used_targets != all_wires


def can_supply(columns, required):
    if any(fits(column, required) for _, column in columns):
        return True
    ones, zeros = required
    for values, on, off in ((columns, ones, zeros),
                            (tuple((inputs, ~column) for inputs, column in columns), zeros, ones)):
        options = [(inputs, column & off) for inputs, column in values if not on & ~column]
        if any(not (a & b or left & right)
               for (a, left), (b, right) in combinations(options, 2)):
            return True
    return False


def two_layer_excludes(width, data):
    """Check whether some target port has no depth-two expression."""
    _, requirements = data
    idle, paired = activities(width)
    columns = (*idle, *((inputs, col) for inputs, lo, hi in paired for col in (lo, hi)))
    return any(not can_supply(columns, required) for required in requirements)


def preimage(states, gates, columns):
    for a, b in reversed(gates):
        ordered = states & ~columns[a] & columns[b]
        reversed_input = states & columns[a] & ~columns[b]
        distance = (1 << a) - (1 << b)
        moved = ordered << distance if distance > 0 else ordered >> -distance
        states = (states ^ reversed_input) | moved
    return states


def signed_layers(network, signs):
    order = {wire: i for i, wire in enumerate(w for w, sign in enumerate(signs) if not sign)}
    layers = []
    previous = 0
    for end in range(1, len(network) + 1):
        gates, tracks = structural_trace(network[:end], signs)
        layers.append(tuple((order[a], order[b]) for a, b in gates[previous:]))
        previous = len(gates)
    return layers, tuple(order[track] for track in tracks if not signs[track])


def suffix_images(layers, order, columns):
    sorted_rows, word = 1, 0
    for wire in reversed(order):
        word |= 1 << wire
        sorted_rows |= 1 << word
    result = [sorted_rows]
    for layer in reversed(layers):
        result.append(preimage(result[-1], layer, columns))
    return result[::-1]


def component_fibres(states, wires, exterior):
    """Project rows onto one component, grouped by the other component weights."""
    result = defaultdict(int)
    for row in bit_positions(states):
        weights = tuple((row & block).bit_count() for block in exterior)
        local = sum((row >> wire & 1) << i for i, wire in enumerate(wires))
        result[weights] |= 1 << local
    return result


@cache
def exact_small_exclusion(width, depth, fibres, requirements):
    """Decide the projected inclusion, with one output assignment for every fibre."""
    matchings = tuple(required_matchings(width, combinations(range(width), 2), set()))
    source_rows = tuple((tuple(bit_positions(source)), target) for source, target in fibres)
    for layers in product(matchings, repeat=depth):
        columns = variable_tables(width).copy()
        for layer in layers:
            for a, b in layer:
                left, right = columns[a], columns[b]
                columns[a], columns[b] = left & right, left | right
        domains = [tuple(i for i, col in enumerate(columns) if fits(col, need)) for need in requirements]
        order = sorted(range(width), key=lambda wire: len(domains[wire]))
        assignment = [0] * width

        def assign(i, free):
            if i == width:
                return all(
                    target >> sum((col >> row & 1) << wire for wire, col in enumerate(assignment)) & 1
                    for rows, target in source_rows for row in rows
                )
            wire = order[i]
            for source in domains[wire]:
                bit = 1 << source
                if bit & free:
                    assignment[wire] = columns[source]
                    if assign(i + 1, free ^ bit):
                        return True
            return False

        if assign(0, (1 << width) - 1):
            return False
    return True


def component_excludes(width, window, source, target, excludes, *, exact_depth=0):
    """Screen replacements and output relabelings internal to each component."""
    groups = components(width, (edge for layer in window for edge in layer))
    if len(groups) == 1:
        return False
    for wires in sorted(groups, key=len):
        exterior = tuple(sum(1 << wire for wire in group) for group in groups if group != wires)
        local_width = len(wires)
        before = component_fibres(source, wires, exterior)
        after = component_fibres(target, wires, exterior)
        buckets = []
        requirements = [(0, 0)] * local_width
        for weights, rows in before.items():
            data = rank_data(local_width, rows, after.get(weights, 0))
            if data is None:
                return True
            buckets.extend(data[0])
            requirements = [(a | c, b | d) for (a, b), (c, d) in zip(requirements, data[1], strict=True)]
        if excludes(local_width, (buckets, requirements)):
            return True
        if exact_depth and local_width <= 5:
            fibres = tuple(sorted({(rows, after[weights]) for weights, rows in before.items()}))
            if exact_small_exclusion(local_width, exact_depth, fibres, tuple(requirements)):
                return True
    return False


def audit(width, network, *, use_suffix=False, check_components=False, pair_bank=None, replacements=None):
    real = width - 1
    columns = variable_tables(real)
    full = (1 << (1 << real)) - 1
    counts = {1: Counter(), 2: Counter()}
    for signs in normalized_placements(network[0], width, (real,)):
        layers, order = signed_layers(network, signs)
        images = [full]
        for layer in layers:
            images.append(apply_gates(images[-1], layer, columns))
        suffix = suffix_images(layers, order, columns) if use_suffix else None
        for depth, excludes in ((1, one_layer_excludes), (2, two_layer_excludes)):
            for start in range(1, len(layers) - depth):
                end = start + depth + 1
                if suffix is None:
                    source, target = images[start], images[end]
                else:
                    source, target = images[start] & suffix[start], suffix[end]
                data = rank_data(real, source, target)
                if data is None or excludes(real, data):
                    counts[depth]['excluded'] += 1
                    continue
                if pair_bank is not None and depth == 2:
                    source_pairs = layers[0] if start == 1 and suffix is None else ()
                    result = pair_bank.check(real, source, target, source_pairs=source_pairs)
                    if result.status != 'open':
                        counts[depth][result.status] += 1
                        if replacements is not None and result.witness is not None:
                            replacements.append(dict(signs=signs, start_layer=start + 1, witness=result.witness))
                        continue
                if check_components and component_excludes(
                        real, layers[start:end], source, target, excludes, exact_depth=depth):
                    counts[depth]['componentwise excluded'] += 1
                else:
                    counts[depth]['open'] += 1
    return counts


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('networks', nargs='+', type=Path)
    parser.add_argument('--suffix', action='store_true', help='use the preimage of the unchanged suffix')
    parser.add_argument('--components', action='store_true', help='also screen componentwise replacements')
    parser.add_argument('--paired-two-layer', action='store_true', help='join both layers across all components')
    args = parser.parse_args()
    bank = None
    if args.paired_two_layer:
        from middle_pair_cover import PairCoverBank

        bank = PairCoverBank()
    for path in args.networks:
        stored = json.loads(path.read_bytes())
        layers = stored['layers'] if 'layers' in stored else stored['network']
        replacements = []
        results = audit(stored['n'], layers, use_suffix=args.suffix, check_components=args.components,
                        pair_bank=bank, replacements=replacements)
        summary = dict(network=path.name, results=results)
        if replacements:
            summary['replacements'] = replacements
        print(json.dumps(summary), flush=True)


if __name__ == '__main__':
    main()
