"""Replay four joint isolated-pair views outside two known constructions."""

from collections import defaultdict
from functools import cache
from itertools import combinations, product

from isolated_pair_descent import HERE
from isolated_pair_rank_windows import REAL_WIDTH, prepared_prefixes
from late_pair_acceptance import weight_masks
from netsat import apply_layers, sorted_mask, verify_all
from paired_rank_contexts import context_options, role
from paired_rank_paths import pack_rows
from r0381_obligation_cover import fastcore
from rank_activity import bit_positions
from sparse_third_projections import read_records
from three_rank_contexts import matching_count, productive_pairs
from two_layer_cover import network


@cache
def common_real_limit(records):
    """Maximum number of all-real wires after an arbitrary first matching."""
    mixed, gains = productive_pairs(records)
    return records.count((1,) * len(records[0])) + matching_count(gains)(sum(1 << v for v in mixed))


@cache
def ordered_ports(columns):
    signs = tuple(map(role, columns))
    return tuple(sum(1 << b for b in range(REAL_WIDTH) if a != b and
                     (signs[a] == 0 or signs[b] == 2 or (columns[a], columns[b]) == (1, 3)))
                 for a in range(REAL_WIDTH))


def padded_pairs_possible(views, ordinary):
    """Can the active domain fit an eight-pair preparation on sixteen wires?"""
    ports = tuple(bit_positions(ordinary))
    if len(ports) > 14:
        return False
    directed = tuple(a & b & c & d for a, b, c, d in zip(*(ordered_ports(view) for view in views), strict=True))
    edges = tuple(sum(1 << b for b in ports if directed[a] >> b & 1 or directed[b] >> a & 1)
                  if a in ports else 0 for a in range(REAL_WIDTH))
    # One additional pair is the isolated first-layer pair. That leaves
    # fourteen slots of the padded preparation for the ordinary wires.
    return matching_count(edges)(ordinary) >= len(ports) - 7


def ordinary_words(columns):
    axes = tuple(i for i, column in enumerate(columns) if column & 8)
    for state in range(3):
        base = sum(1 << wire for wire, column in enumerate(columns) if column >> state & 1)
        for mask in range(1 << len(axes)):
            yield base | sum(1 << v for i, v in enumerate(axes) if mask >> i & 1)


def four_view_cover():
    shapes, _ = prepared_prefixes()
    weights = weight_masks()
    covered = set()
    for shape, starts in sorted(shapes.items()):
        if starts <= covered:
            continue
        words = fastcore.outputs(REAL_WIDTH, network(shape))
        image = pack_rows(REAL_WIDTH, words)
        options = defaultdict(set)
        for _, choices in context_options(image, weights):
            for columns in choices:
                if all(column in (0, 1, 3, 7, 8) for column in columns):
                    options[tuple(map(role, columns))].add(columns)
        for group in combinations(sorted(options), 4):
            records = tuple(zip(*group, strict=True))
            ordinary = sum(1 << i for i, record in enumerate(records) if record not in ((0,) * 4, (2,) * 4))
            if ordinary.bit_count() <= 10:
                continue
            typed = tuple(sorted((*records, (1,) * 4, (1,) * 4)))
            if common_real_limit(typed) > 7:
                continue
            witness = next((views for views in product(*(options[view] for view in group))
                            if not padded_pairs_possible(views, ordinary)), None)
            if witness is not None:
                if any(row not in words for columns in witness for row in ordinary_words(columns)):
                    raise ValueError('A four-view witness is outside its ordinary image')
                covered.update(starts)
                break
    if len(covered) != 208:
        raise ValueError('The four-view starting cover changed')
    return covered


def check_padding_control():
    """The seven-wire limit alone still permits a known eight-layer sorter."""
    choices = ((2, (1, 3, 5)), (2, (4, 5, 6)), (4, (1, 3, 6)), (6, (1, 3, 4)))
    controls = tuple(
        tuple(column for pair in range(7)
              for column in ((1, 3) if pair == omitted else (0, 8) if pair in free_high else (8, 7))) + (7,)
        for omitted, free_high in choices
    )
    records = tuple(zip(*(tuple(map(role, columns)) for columns in controls), strict=True))
    typed = tuple(sorted((*records, (1,) * 4, (1,) * 4)))
    ordinary = sum(1 << i for i, record in enumerate(records) if record not in ((0,) * 4, (2,) * 4))
    if common_real_limit(typed) != 7 or not padded_pairs_possible(controls, ordinary):
        raise ValueError('The padded four-view control changed')
    sorter = read_records(HERE.parent / 'thin-layers/hand/g16_d9_network.json')
    if len(sorter) != 9 or sorter[0] != [[v, v + 1] for v in range(0, 16, 2)] or not verify_all(16, sorter):
        raise ValueError('The nine-layer sixteen-wire sorter failed')
    for view in controls:
        for word in ordinary_words(view):
            for pair in (0, 2, 3):
                incoming = word << 2 | pair
                if apply_layers(sorter[1:], incoming) != sorted_mask(17, incoming.bit_count()):
                    raise ValueError('The padded four-view control failed in eight layers')


if __name__ == '__main__':
    check_padding_control()
    print(f'{len(four_view_cover())} starts have four views outside both known constructions.')
