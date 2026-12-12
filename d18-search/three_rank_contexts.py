"""Check two-layer alignment and preparation of three isolated-pair views."""

from collections import defaultdict
from functools import cache
from itertools import combinations, permutations

from isolated_pair_descent import HERE
from isolated_pair_rank_windows import REAL_WIDTH, prepared_prefixes
from late_pair_acceptance import weight_masks
from netsat import apply_layers, sorted_mask, verify_all
from paired_rank_contexts import alignment_matching, apply_roles, context_options, role
from paired_rank_paths import pack_rows
from r0381_obligation_cover import fastcore
from rank_activity import bit_positions
from sparse_third_projections import read_records
from two_layer_cover import network


# Two fully specified source families whose union of start sets clears 206.
CONTROLS = (
    (0, 0, 8, 392, 887, 1847, 1907, 1911, 1911, 2072, 2176, 2177, 2184, 2184, 2184),
    (0, 1, 16, 256, 904, 1911, 1911, 1911, 1912, 2104, 2179, 2183, 2184, 2184, 2184),
)


def productive_pairs(records):
    """Comparisons of disagreeing wires that can create a common real wire."""
    real = (1,) * len(records[0])
    mixed = tuple(i for i, record in enumerate(records) if len(set(record)) > 1)
    gains = [0] * len(records)
    for a, b in combinations(mixed, 2):
        pairs = tuple(zip(records[a], records[b], strict=True))
        if real in (tuple(map(min, pairs)), tuple(map(max, pairs))):
            gains[a] |= 1 << b
            gains[b] |= 1 << a
    return mixed, tuple(gains)


def matching_count(edges):
    """Return a memoized matching bound for all subsets of these wires."""
    @cache
    def optimum(mask):
        if not mask:
            return 0
        a = (mask & -mask).bit_length() - 1
        rest = mask ^ (1 << a)
        return max((optimum(rest), *(1 + optimum(rest ^ (1 << b))
                                     for b in bit_positions(edges[a] & rest))))
    return optimum


def prepare_alignment(records):
    """Make eight common real ports in one layer, then align the rest."""
    mixed, gains = productive_pairs(records)
    possible = matching_count(gains)
    needed = max(0, 8 - records.count((1,) * len(records[0])))

    def visit(mask, remaining, layer):
        if remaining > possible(mask):
            return None
        if not mask:
            after = apply_roles(records, layer)
            second = alignment_matching(after)
            if second is not None:
                return layer, second
            return None
        a = (mask & -mask).bit_length() - 1
        rest = mask ^ (1 << a)
        result = visit(rest, remaining, layer)
        if result is not None:
            return result
        for b in bit_positions(rest):
            result = visit(rest ^ (1 << b), remaining - (gains[a] >> b & 1), (*layer, (a, b)))
            if result is not None:
                return result
        return None

    return visit(sum(1 << v for v in mixed), needed, ())


def normalized(records):
    return min(tuple(sorted(tuple(record[i] for i in order) for record in records))
               for order in permutations(range(len(records[0]))))


def joint_profiles():
    cover, _ = prepared_prefixes()
    weights = weight_masks()
    profiles = defaultdict(set)
    for shape, starts in cover.items():
        image = pack_rows(REAL_WIDTH, fastcore.outputs(REAL_WIDTH, network(shape)))
        views = set()
        for _, choices in context_options(image, weights):
            for columns in choices:
                if all(column in (0, 1, 3, 7, 8) for column in columns):
                    views.add(tuple(map(role, columns)))
        supported = set()
        for triple in combinations(sorted(views), 3):
            records = (*zip(*triple, strict=True), (1, 1, 1), (1, 1, 1))
            if records.count((0, 0, 0)) + records.count((2, 2, 2)) > 4:
                continue
            if alignment_matching(records) is None:
                supported.add(normalized(records))
        for records in supported:
            profiles[records].update(starts)
    return profiles


def check_example(key, sorter):
    history = (0x888, 0x888, *(value for value in key if value not in (0, 0x777)))
    records = tuple(tuple(role(value >> shift & 15) for shift in (0, 4, 8)) for value in history)
    layers = prepare_alignment(records)
    if layers is None:
        raise ValueError('No alignment for the control')
    first, aligning = layers
    after_first = apply_roles(records, first)
    ready = tuple(v for v, record in enumerate(after_first[2:], start=2) if record == (1, 1, 1))[:6]
    if len(ready) != 6:
        raise ValueError('The first layer did not free enough common wires')
    pairs = ((0, 1), *zip(ready[::2], ready[1::2], strict=True))
    after = apply_roles(after_first, aligning)
    low = tuple(v for v, record in enumerate(after) if record == (0, 0, 0))
    high = tuple(v for v, record in enumerate(after) if record == (2, 2, 2))
    used = {v for pair in pairs for v in pair}
    other = tuple(v for v, record in enumerate(after) if record == (1, 1, 1) and v not in used)
    order = (*low, *(v for pair in pairs for v in pair), *other, *high)
    layout = {wire: pos for pos, wire in enumerate(order)}
    prefix = tuple(tuple((layout[a], layout[b]) for a, b in layer) for layer in (first, (*aligning, *pairs[1:])))
    tail = tuple(tuple((a + len(low), b + len(low)) for a, b in layer) for layer in sorter[1:])
    for shift in (0, 4, 8):
        columns = tuple(value >> shift & 15 for value in history[2:])
        axes = tuple(layout[i + 2] for i, column in enumerate(columns) if column & 8)
        for condition in range(3):
            base = sum(1 << layout[i + 2] for i, column in enumerate(columns) if column >> condition & 1)
            for mask in range(1 << len(axes)):
                word = base | sum(1 << v for i, v in enumerate(axes) if mask >> i & 1)
                for pair in (0, 1 << layout[1], (1 << layout[0]) | (1 << layout[1])):
                    incoming = word | pair
                    if apply_layers((*prefix, *tail), incoming) != sorted_mask(len(history), incoming.bit_count()):
                        raise ValueError('A control failed the explicitly aligned eight-layer sorter')


def replay():
    profiles = joint_profiles()
    remaining = [starts for records, starts in profiles.items() if prepare_alignment(records) is None]
    if len(profiles) != 388 or len(remaining) != 27 or len(set.union(*remaining)) != 134:
        raise ValueError('The three-view alignment census changed')
    sorter = read_records(HERE / 'results/ten-wire-four-pairs-depth-seven.json')['layers']
    if (len(sorter) != 7 or sorter[0] != [[0, 1], [2, 3], [4, 5], [6, 7]]
            or not verify_all(10, sorter)):
        raise ValueError('The six-layer tail for four prepared pairs failed')
    for key in CONTROLS:
        check_example(key, sorter)
    print(f'{len(profiles)} joint role profiles beyond one-layer alignment on at least thirteen active wires.')
    print(f'{len(profiles) - len(remaining)} profiles have a two-layer alignment and six-layer completion.')
    print(f'{len(set.union(*remaining))} starts have a profile outside this construction.')
    print('Both concrete three-view families sort in eight layers.')


if __name__ == '__main__':
    replay()
