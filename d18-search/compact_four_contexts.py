"""Replay one compact four-view obligation covering a D(18) majority."""

from itertools import permutations
from pathlib import Path

from four_rank_contexts import common_real_limit, ordinary_words, padded_pairs_possible
from isolated_pair_rank_windows import REAL_WIDTH, prepared_prefixes
from netsat import apply_layers, sorted_mask
from paired_rank_contexts import role
from r0381_obligation_cover import fastcore
from sparse_third_projections import read_records
from two_layer_cover import network


ARCHIVE = Path(__file__).with_name('results') / 'compact-four-contexts.json'
CONTROL = ARCHIVE.with_name('compact-four-sortable-control.json')
REFLECT = {0: 7, 1: 3, 3: 1, 7: 0, 8: 8}
PERMUTATIONS = tuple(permutations(range(4)))


def compact_key(views):
    """Keep signed context types, removing wires constant across all views."""
    active = tuple(bits for bits in zip(*views, strict=True) if bits not in ((0,) * 4, (7,) * 4))
    dual = tuple(tuple(REFLECT[bits] for bits in wire) for wire in active)
    return min(tuple(sorted(w[a] | w[b] << 4 | w[c] << 8 | w[d] << 12 for w in records))
               for a, b, c, d in PERMUTATIONS for records in (active, dual))


def reference_order(columns):
    def anchor_order(v):
        nibble = columns[v] & 15
        position = 0 if nibble == 1 else 2 if nibble == 3 else 1
        return role(nibble), position, v

    return sorted(range(len(columns)), key=anchor_order)


def canonical_rows(key, width=17):
    """Place a reference chain in sorted order and pad with fixed maxima."""
    columns = (0x8888, 0x8888, *key)
    if width < len(columns):
        raise ValueError('The reference layout does not fit the requested width')
    order = reference_order(columns)
    history = tuple(columns[v] for v in order)
    low_pair, high_pair = order.index(0), order.index(1)
    pair_states = (0, 1 << high_pair, (1 << low_pair) | (1 << high_pair))
    padding = ((1 << width) - 1) ^ ((1 << len(history)) - 1)
    rows = set()
    for shift in (0, 4, 8, 12):
        context = tuple(value >> shift & 15 for value in history)
        axes = tuple(v for v, col in enumerate(context) if col & 8 and v not in (low_pair, high_pair))
        if len(axes) != 6:
            raise ValueError('The four-view family no longer has six ordinary axes in each view')
        free = tuple(sum(1 << v for i, v in enumerate(axes) if mask >> i & 1) for mask in range(64))
        for state in range(3):
            base = padding | sum(1 << v for v, col in enumerate(context) if col >> state & 1)
            rows.update(base | pair | assignment for pair in pair_states for assignment in free)
    if any(sorted_mask(width, row.bit_count()) not in rows for row in rows):
        raise ValueError('The family lost its sorted reference chain')
    return frozenset(rows)


def certified_starts(entry, shapes, images):
    key = tuple(entry['signature'])
    expected = set(entry['starts'])
    seen = set()
    for shape_raw, views_raw in entry['placements']:
        shape = tuple(map(tuple, shape_raw))
        views = tuple(map(tuple, views_raw))
        if len(views) != 4 or any(len(view) != REAL_WIDTH or set(view) - REFLECT.keys()
                                  or tuple(view.count(nibble) for nibble in (0, 1, 3, 7, 8)) != (3, 1, 1, 4, 6)
                                  for view in views):
            raise ValueError('Invalid four-view placement')
        if shape not in images:
            images[shape] = fastcore.outputs(REAL_WIDTH, network(shape))
        image = images[shape]
        roles = tuple(tuple(map(role, view)) for view in views)
        typed = tuple(zip(*roles, strict=True))
        ordinary = sum(1 << i for i, wire in enumerate(typed) if wire not in ((0,) * 4, (2,) * 4))
        if len(set(roles)) != 4:
            raise ValueError('The four views do not have distinct role assignments')
        if any(row not in image for view in views for row in ordinary_words(view)):
            raise ValueError('A required row is missing in its original prefix')
        if compact_key(views) != key:
            raise ValueError('The chosen layout does not produce the recorded row family')
        if (ordinary.bit_count() <= 10
                or common_real_limit(tuple(sorted((*typed, (1,) * 4, (1,) * 4)))) > 7
                or padded_pairs_possible(views, ordinary)):
            raise ValueError('A four-view placement no longer meets the two exclusions')
        seen.update(shapes[shape])
    if not expected <= seen:
        raise ValueError('A counted start has no verified placement')
    return expected


def check_sortable_control(shapes):
    record = read_records(CONTROL)
    certified_starts(record, shapes, {})
    key = tuple(record['signature'])
    order = reference_order((0x8888, 0x8888, *key))
    width = len(order)
    if sorted(record['order']) != list(range(width)):
        raise ValueError('The control input layout is not a permutation')
    permutation = tuple(order.index(v) for v in record['order'])
    tail = record['network']
    if len(tail) != 8 or any(len({v for edge in layer for v in edge}) != 2 * len(layer)
                             or any(not (0 <= a < width and 0 <= b < width) for a, b in layer)
                             for layer in tail):
        raise ValueError('The control is not eight generalized matchings')
    rows = canonical_rows(key, width)
    for row in rows:
        placed = sum(1 << i for i, wire in enumerate(permutation) if row >> wire & 1)
        if apply_layers(tail, placed) != sorted_mask(width, row.bit_count()):
            raise ValueError('The control fails to sort its four-view family')
    return len(rows)


def replay(path=ARCHIVE):
    archive = read_records(path)
    shapes, _ = prepared_prefixes()
    images = {}
    union = set()
    bank = {}
    for entry in archive['families']:
        key = tuple(entry['signature'])
        if key in bank:
            raise ValueError('The compact cover repeats a family')
        union.update(certified_starts(entry, shapes, images))
        bank[key] = canonical_rows(key)
    if (len(union), len(bank)) != (206, 26):
        raise ValueError('The compact majority cover changed')
    return union, bank


if __name__ == '__main__':
    starts, bank = replay()
    shapes, _ = prepared_prefixes()
    control = check_sortable_control(shapes)
    print(f'{len(bank)} compact four-view families cover {len(starts)} starts.')
    print(f'Their normalized row sets have {len(frozenset().union(*bank.values())):,} distinct words.')
    print(f'The positive control sorts its {control:,} rows in eight layers.')
