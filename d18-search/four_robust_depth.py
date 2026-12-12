"""Check a counterexample to the structural four-view depth conditions."""

from pathlib import Path

from convex_prefix_rewrite import track_heights
from four_rank_contexts import common_real_limit, ordinary_words, padded_pairs_possible
from isolated_pair_rank_windows import REAL_WIDTH, prepared_prefixes
from netsat import apply_layers, sorted_mask
from paired_rank_contexts import role
from prefix_compression import restriction_state, structural_trace
from r0381_obligation_cover import fastcore
from sparse_third_projections import read_records
from two_layer_cover import network, type_step


WIDTH = REAL_WIDTH + 2
CONTROL = Path(__file__).with_name('results') / 'four-robust-depth-control.json'
BOUNDS = {10: ((2, 4), (3, 9), (4, 13), (8, 29)), 9: ((2, 3), (3, 7), (4, 11), (8, 25))}


def restrictions(columns):
    kinds = (0, 0, *(role(nibble) - 1 for nibble in columns))
    pairs = ((0, 1), (2 + columns.index(1), 2 + columns.index(3)))
    fixed = {port: sign for pair in pairs for port, sign in zip(pair, (-1, 1), strict=True)}
    yield kinds, pairs, 2
    for port, kind in enumerate(kinds):
        if kind == 0:
            for sign in (fixed[port],) if port in fixed else (-1, 1):
                signed = kinds[:port] + (sign,) + kinds[port + 1:]
                yield signed, pairs, 1 if port in fixed else 2


def passes(tail, kinds, pairs, prepared, *, effective):
    end = kinds
    for layer in tail:
        end = type_step(end, layer)
    if end != tuple(sorted(kinds)):
        return False

    for cut, bound in BOUNDS[kinds.count(0)]:
        if effective:
            gates, _, _ = restriction_state((pairs, *tail[:cut]), kinds)
            gates = gates[prepared:]
        else:
            gates, _ = structural_trace(tail[:cut], kinds)
        if len(gates) + prepared < bound:
            return False
    return max(track_heights(gates, WIDTH)) >= 7


def replay():
    record = read_records(CONTROL)
    shape = tuple(map(tuple, record['shape']))
    views = tuple(map(tuple, record['columns']))
    tail = tuple(tuple(map(tuple, layer)) for layer in record['tail'])
    shapes, _ = prepared_prefixes()
    if set(record['cases']) != shapes[shape]:
        raise ValueError('The starts associated with the control changed')
    if len(tail) != 8 or any(len(set(v for edge in layer for v in edge)) != 2 * len(layer)
                             or any(not 0 <= a < b < WIDTH for a, b in layer) for layer in tail):
        raise ValueError('The control is not eight standard matchings')
    image = fastcore.outputs(REAL_WIDTH, network(shape))
    if len(views) != 4 or any(row not in image for view in views for row in ordinary_words(view)):
        raise ValueError('The control lost its four-view placement')
    roles = tuple(tuple(map(role, view)) for view in views)
    typed = tuple(zip(*roles, strict=True))
    ordinary = sum(1 << i for i, wire in enumerate(typed) if wire not in ((0,) * 4, (2,) * 4))
    if (len(set(roles)) != 4 or ordinary.bit_count() <= 10
            or common_real_limit(tuple(sorted((*typed, (1,) * 4, (1,) * 4)))) > 7
            or padded_pairs_possible(views, ordinary)):
        raise ValueError('The control fails the original four-view conditions')

    profiles = tuple(data for view in views for data in restrictions(view))
    structural = sum(passes(tail, *data, effective=False) for data in profiles)
    effective = sum(passes(tail, *data, effective=True) for data in profiles)
    failed = 0
    for view in views:
        for ordinary_row in ordinary_words(view):
            for pair in (0, 2, 3):
                row = ordinary_row << 2 | pair
                failed += apply_layers(tail, row) != sorted_mask(WIDTH, row.bit_count())
    if (len(profiles), structural, effective, failed) != (68, 68, 17, 517):
        raise ValueError('The structural counterexample changed')
    return structural, effective, failed


if __name__ == '__main__':
    structural, effective, failed = replay()
    print(f'The control passes {structural} structural checks and {effective} effective checks.')
    print(f'It fails to sort {failed} rows, counted separately in each view.')
