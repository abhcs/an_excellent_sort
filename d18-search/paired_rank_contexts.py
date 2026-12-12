"""Check the limit of preserving two overlapping six-wire faces in D(18)."""

from collections import defaultdict
from itertools import combinations, product

from isolated_pair_descent import HERE
from isolated_pair_rank_windows import REAL_WIDTH, face_bases, prepared_prefixes
from late_pair_acceptance import weight_masks
from netsat import apply_layers, sorted_mask, verify_all
from paired_rank_paths import pack_rows
from r0381_obligation_cover import fastcore
from rank_activity import bit_positions
from sparse_third_projections import read_records
from two_layer_cover import network


# In each nibble, bit 3 marks a free wire. Bits 0 through 2 give the
# spectator values for the faces starting at ranks 3, 4 and 5.
FORMER_COVER = (
    (0, 8, 8, 24, 55, 115, 119, 119, 120, 128, 128, 129, 135, 136, 136),
    (0, 1, 8, 24, 56, 119, 119, 119, 120, 128, 128, 131, 135, 136, 136),
    (8, 8, 8, 24, 55, 115, 119, 120, 120, 128, 128, 128, 129, 135, 135),
)
EIGHT_LAYER_CONTROL = (0, 1, 8, 24, 55, 119, 119, 120, 120, 128, 128, 131, 135, 136, 136)
CHECKED = (*FORMER_COVER, EIGHT_LAYER_CONTROL)


def template_rows(key, *, compact=True):
    """Build the two families and the shared sorted pair."""
    history = tuple(value for value in key if not compact or value not in (0, 0x77))
    rows = set()
    for shift in (0, 4):
        columns = tuple((value >> shift) & 15 for value in history)
        axes = tuple(i + 2 for i, column in enumerate(columns) if column & 8)
        if len(axes) != 6:
            raise ValueError('Each face must have six free ordinary wires')
        free = tuple(sum(1 << wire for i, wire in enumerate(axes) if mask >> i & 1)
                     for mask in range(1 << len(axes)))
        for context in range(3):
            base = sum(1 << (i + 2) for i, column in enumerate(columns) if column >> context & 1)
            rows.update(base | active | pair for active in free for pair in (0, 2, 3))
    return len(history) + 2, frozenset(rows)


def context_options(image, weights):
    groups = tuple(weights[REAL_WIDTH - 6 - rank] for rank in (3, 4, 5))
    for axes, bases in face_bases(image, 6).items():
        if not all(bases & group for group in groups):
            continue
        free = sum(1 << wire for wire in axes)
        choices = []
        for contexts in product(*(tuple(bit_positions(bases & group)) for group in groups)):
            columns = tuple(sum(((word >> i) & 1) << bit for bit, word in enumerate((*contexts, free)))
                            for i in range(REAL_WIDTH))
            choices.append(columns)
        yield free, choices


def replay_cover():
    ordinary, _ = prepared_prefixes()
    weights = weight_masks()
    covered = defaultdict(set)
    for shape, starts in sorted(ordinary.items()):
        words = fastcore.outputs(REAL_WIDTH, network(shape))
        image = pack_rows(REAL_WIDTH, words)
        found = set()
        for (a, options_a), (b, options_b) in combinations(context_options(image, weights), 2):
            if (a & b).bit_count() > 2:
                continue
            for left, right in product(options_a, options_b):
                columns = tuple(x | (y << 4) for x, y in zip(left, right, strict=True))
                reflected = tuple((value >> 4) | ((value & 15) << 4) for value in columns)
                layout = min(columns, reflected, key=lambda candidate: tuple(sorted(candidate)))
                key = tuple(sorted(layout))
                if key in found or len(key) + 2 - key.count(0) - key.count(0x77) <= 12:
                    continue
                if key not in covered or key in CHECKED:
                    _, rows = template_rows(key, compact=False)
                    order = tuple(sorted(range(REAL_WIDTH), key=layout.__getitem__))
                    for word in {row >> 2 for row in rows}:
                        lifted = sum(1 << wire for i, wire in enumerate(order) if word >> i & 1)
                        if lifted not in words:
                            raise ValueError('A shared row was lost in the original ordinary prefix')
                found.add(key)
                covered[key].update(starts)
    sizes = tuple(len(covered[key]) for key in CHECKED)
    union = set.union(*(covered[key] for key in FORMER_COVER))
    if len(covered) != 280 or sizes != (161, 144, 42, 190) or len(union) != 213:
        raise ValueError('The shared-context cover changed')
    return covered, sizes


def role(history):
    """Classify one wire as fixed low, variable, or fixed high."""
    return 0 if history == 0 else 2 if history == 7 else 1


def alignment_matching(records):
    """Find one matching making each wire have the same role in every view."""
    types = defaultdict(list)
    for wire, record in enumerate(records):
        types[record].append(wire)
    crossing = []
    for record, wires in sorted(types.items()):
        distinct = sorted(set(record))
        if len(distinct) == 1:
            continue
        if len(distinct) != 2:
            return None
        lo, hi = distinct
        complement = tuple(hi if value == lo else lo for value in record)
        mates = types.get(complement, ())
        if len(mates) != len(wires):
            return None
        if record < complement:
            crossing.extend(zip(wires, mates, strict=True))
    return tuple(crossing)


def apply_roles(records, matching):
    after = list(records)
    for lo, hi in matching:
        before = tuple(zip(records[lo], records[hi], strict=True))
        after[lo] = tuple(map(min, before))
        after[hi] = tuple(map(max, before))
    return tuple(after)


def aligned_layout(key):
    """Align the two views in one matching and return the real-wire range."""
    history = (0x88, 0x88, *(value for value in key if value not in (0, 0x77)))
    records = tuple((role(value & 15), role(value >> 4)) for value in history)
    matching = alignment_matching(records)
    if matching is None:
        return None
    after = apply_roles(records, matching)
    offset, movable = after.count((0, 0)), after.count((1, 1))
    if movable != 10:
        return None
    order = sorted(range(len(after)), key=after.__getitem__)
    placement = {wire: port for port, wire in enumerate(order)}
    return placement, tuple((placement[a], placement[b]) for a, b in matching), offset


def check_aligned_sorter(key, layout, sorter):
    placement, first, offset = layout
    width, domain = template_rows(key)
    suffix = tuple(tuple((a + offset, b + offset) for a, b in layer) for layer in sorter)
    for row in domain:
        incoming = sum(1 << port for wire, port in placement.items() if row >> wire & 1)
        outgoing = apply_layers((first, *suffix), incoming)
        if outgoing != sorted_mask(width, incoming.bit_count()):
            raise ValueError('The aligned eight-layer sorter failed a shared row')


def replay():
    covered, sizes = replay_cover()
    witness = read_records(HERE / 'results/ten-wire-four-pairs-depth-seven.json')
    sorter = witness['layers']
    if len(sorter) != 7 or not verify_all(10, sorter):
        raise ValueError('The seven-layer ten-wire sorter failed')
    aligned = {}
    for key in covered:
        layout = aligned_layout(key)
        if layout is not None:
            check_aligned_sorter(key, layout, sorter)
            aligned[key] = covered[key]
    remaining = set.union(*(starts for key, starts in covered.items() if key not in aligned))
    if set(CHECKED) - aligned.keys() or len(aligned) != 132 or len(remaining) != 151:
        raise ValueError('The one-layer alignment cover changed')
    print(f'{len(covered)} distinct two-face families on at least thirteen active wires.')
    print(f'Explicit eight-layer sorters for {len(aligned)} families.')
    print(f'{len(remaining)} starts have a family outside this construction.')
    for key, starts in zip(FORMER_COVER, sizes[:len(FORMER_COVER)], strict=True):
        width, rows = template_rows(key)
        print(f'{width} active wires, {len(rows):,} rows, {starts} starts, verified eight-layer sorter.')


if __name__ == '__main__':
    replay()
