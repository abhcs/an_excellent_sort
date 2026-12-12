"""Check the signed scalar and unconditional-row limits on the shared D(18) target."""

from argparse import ArgumentParser
from pathlib import Path

from common_isolated_prefix import ADDITIONAL_ABSENCES, FIRST, FORBIDDEN, REQUIRED, WIDTH
from convex_prefix_rewrite import track_heights
from diamond_classes import fastcore
from eight_layer_preparation import order_graph, retained_costs
from exchange_contact_capacity import (
    ContactGroupConflict, ContactOverload, adjacent_last_contacts, exchange_constraints,
    forced_group_conflict, matching_can_meet, neighborhoods,
)
from fanin_preparation_limits import known_sorter_budgets
from late_layer_rules import matchings
from late_pair_acceptance import evaluate
from merger_rank_capacity import normalized_placements
from netsat import apply_layers, is_sorted, sorted_mask, verify_all
from prefix_compression import restriction_state, variable_tables
from sparse_third_projections import read_records


CUT_FOUR_CONTROL = (
    FIRST,
    ((0, 2), (1, 7), (3, 5), (4, 6), (8, 9), (10, 13), (12, 14), (15, 16)),
    ((0, 12), (2, 8), (3, 7), (4, 13), (5, 14), (6, 16), (9, 11), (10, 15)),
    ((0, 15), (1, 8), (2, 10), (3, 11), (4, 9), (5, 6), (7, 13), (12, 14)),
)
COMMON_ROW_SORTER = (
    ((1, 4), (2, 15), (3, 8), (6, 9), (7, 10), (11, 16), (12, 13)),
    ((0, 1), (2, 3), (4, 11), (5, 8), (6, 7), (9, 12), (10, 16), (13, 15)),
    ((3, 7), (4, 5), (6, 13), (8, 11), (9, 10), (12, 16)),
    ((0, 4), (3, 8), (5, 6), (7, 9), (10, 12), (11, 13), (14, 16)),
    ((0, 2), (1, 3), (4, 5), (7, 8), (9, 13), (10, 11), (12, 14)),
    ((1, 4), (3, 5), (6, 7), (8, 10), (9, 11), (12, 13), (14, 15)),
    ((1, 2), (3, 4), (5, 6), (7, 8), (9, 10), (11, 12), (13, 14), (15, 16)),
)
SINGLE_EDGE_SORTER = (
    ((0, 3), (1, 4), (2, 5), (6, 12), (7, 15), (8, 11), (10, 14), (13, 16)),
    ((0, 4), (1, 2), (5, 8), (6, 11), (7, 9), (10, 13), (12, 16), (14, 15)),
    ((1, 3), (2, 4), (5, 6), (7, 8), (9, 13), (10, 14), (11, 12), (15, 16)),
    ((1, 16), (2, 5), (3, 15), (4, 10), (6, 7), (8, 9), (11, 14), (12, 13)),
    ((0, 2), (1, 4), (5, 6), (7, 10), (8, 11), (9, 14), (12, 15), (13, 16)),
    ((0, 1), (2, 5), (3, 4), (6, 7), (8, 13), (9, 11), (10, 12), (14, 15)),
    ((1, 2), (3, 5), (4, 6), (7, 8), (9, 10), (11, 12), (13, 14), (15, 16)),
    ((0, 1), (2, 3), (4, 5), (6, 7), (8, 9), (10, 11), (12, 13), (14, 15)),
)
ONE_PORT_MATCHING = ((1, 7), (4, 6), (5, 10), (11, 13))
ONE_PORT_SORTER = (
    ((0, 6), (1, 10), (2, 5), (3, 16), (4, 11), (7, 9), (8, 15), (12, 13)),
    ((0, 4), (1, 3), (2, 12), (5, 7), (6, 9), (8, 11), (10, 16), (13, 15)),
    ((0, 8), (2, 3), (5, 11), (6, 14), (7, 12), (9, 16), (10, 13)),
    ((0, 1), (2, 8), (3, 4), (5, 10), (6, 13), (7, 11), (9, 14), (12, 15)),
    ((1, 8), (3, 5), (4, 10), (6, 7), (9, 12), (11, 13), (14, 16)),
    ((0, 2), (1, 3), (4, 8), (5, 6), (7, 11), (9, 10), (12, 14), (13, 15)),
    ((2, 3), (4, 5), (6, 8), (7, 9), (10, 11), (12, 13), (14, 15)),
    ((1, 2), (3, 4), (5, 6), (7, 8), (9, 10), (11, 12), (13, 14), (15, 16)),
)
CONTACT_CONTROL_TAIL = (
    ((0, 6), (1, 10), (2, 5), (7, 9), (8, 15), (12, 13), (11, 16), (3, 4)),
    ((0, 4), (1, 3), (2, 12), (5, 7), (6, 9), (8, 11), (10, 16), (13, 15)),
    ((0, 8), (2, 3), (5, 11), (7, 12), (6, 15), (13, 16), (9, 10)),
    ((0, 1), (2, 8), (3, 4), (5, 10), (6, 13), (7, 11), (9, 14), (12, 15)),
    ((1, 8), (3, 5), (4, 10), (6, 7), (9, 12), (11, 13), (14, 16)),
    ((0, 2), (1, 3), (4, 8), (5, 6), (7, 11), (9, 10), (12, 14), (13, 15)),
)
EARLIER_CONTACT_MATCHING = ((1, 6), (3, 10), (4, 5), (11, 13))
EARLIER_CONTACT_TAIL = (
    ((0, 4), (1, 8), (2, 5), (3, 12), (7, 11), (9, 14), (10, 15), (13, 16)),
    ((0, 3), (1, 10), (2, 16), (4, 7), (5, 12), (6, 8), (9, 13), (11, 15)),
    ((0, 16), (1, 13), (2, 6), (3, 8), (5, 7), (9, 15), (10, 11), (12, 14)),
    ((0, 10), (1, 12), (2, 8), (3, 4), (5, 14), (6, 11), (7, 13), (9, 16)),
    ((0, 11), (1, 4), (2, 5), (3, 13), (6, 7), (8, 10), (9, 12), (14, 15)),
)
BOUNDARY_CONTACT_MATCHING = ((1, 7), (4, 6), (5, 10), (11, 13))
BOUNDARY_CONTACT_TAIL = (
    ((0, 6), (1, 10), (2, 5), (3, 16), (4, 11), (7, 9), (8, 15), (12, 13)),
    ((0, 4), (1, 3), (2, 12), (5, 7), (6, 9), (8, 11), (10, 16), (13, 15)),
    ((0, 8), (2, 3), (5, 11), (6, 14), (7, 12), (9, 16), (10, 13)),
    ((0, 1), (2, 8), (3, 4), (5, 10), (6, 13), (7, 11), (9, 14), (12, 15)),
    ((1, 8), (3, 5), (4, 10), (6, 7), (9, 12), (11, 13), (14, 16)),
)
ROW_WITHOUT_EDGE = (1 << 6) | (1 << 9)
ROW_WITH_EDGE = (1 << 2) | (1 << 13)
ROW_BEFORE_EDGE = (1 << 2) | (1 << 6)
GUARD = (6, 13)


def second_matchings():
    free = sorted(set(range(WIDTH)) - {v for edge in REQUIRED for v in edge})
    forbidden = ADDITIONAL_ABSENCES | {FORBIDDEN} | set(FIRST)
    return tuple(layer for layer in matchings(free) if len(layer) == 4 and forbidden.isdisjoint(layer))


def guarded_bundles(fixed, edges, guard):
    ordered_edges = edges - {guard}
    unchanged = {row for row in fixed if all(not row >> a & 1 or row >> b & 1 for a, b in ordered_edges)}
    compared = fastcore.apply_layer(WIDTH, unchanged, (guard,))
    return unchanged, compared


def common_rows():
    """Check the exact unconditional image and the limits of a single-edge guard."""
    options = second_matchings()
    fixed = fastcore.outputs(WIDTH, (FIRST, tuple(sorted(REQUIRED))))
    if not {ROW_WITHOUT_EDGE, ROW_BEFORE_EDGE} <= fixed:
        raise ValueError('A guarded row has no preimage through the fixed prefix')
    edges = frozenset().union(*options)
    base_bundle, swapped_bundle = guarded_bundles(fixed, edges, GUARD)
    if tuple(map(len, (base_bundle, swapped_bundle))) != (378, 354):
        raise ValueError('The guarded row bundles changed')
    common = None
    for matching in options:
        image = fastcore.apply_layer(WIDTH, fixed, matching)
        common = image if common is None else common & image
        if GUARD in matching:
            required, bundle = ROW_WITH_EDGE, swapped_bundle
        else:
            required, bundle = ROW_WITHOUT_EDGE, base_bundle
        if required not in bundle or not bundle <= image:
            raise ValueError('The guarded bundle failed to transfer')
    if (len(options), len(common)) != (212, 342):
        raise ValueError('The exact common image changed')
    if any(not is_sorted(apply_layers(COMMON_ROW_SORTER, row), WIDTH) for row in common):
        raise ValueError('The common-row control fails on the common image')
    if any(is_sorted(apply_layers(COMMON_ROW_SORTER, row), WIDTH)
           for row in (ROW_WITHOUT_EDGE, ROW_WITH_EDGE)):
        raise ValueError('The common-row control must fail both guarded rows')
    print('The 342 shared rows sort in seven layers. The same network fails both guarded rows.')

    union = set().union(*(bundle for guard in edges for bundle in guarded_bundles(fixed, edges, guard)))
    if (len(edges), len(union)) != (24, 660):
        raise ValueError('The single-edge bundle union changed')
    if any(not is_sorted(apply_layers(SINGLE_EDGE_SORTER, row), WIDTH) for row in union):
        raise ValueError('The single-edge control fails on its input')
    print('One eight-layer suffix sorts all 660 rows in all single-edge bundles.')



def check_one_port():
    """Keep all rows whose possible inversions share one endpoint."""
    options = second_matchings()
    if ONE_PORT_MATCHING not in options:
        raise ValueError('The one-port control uses an inadmissible second matching')
    edges = frozenset().union(*options)
    fixed = fastcore.outputs(WIDTH, (FIRST, tuple(sorted(REQUIRED))))
    covered = set()
    for row in fixed:
        common_ports = (1 << WIDTH) - 1
        for a, b in edges:
            if row >> a & 1 and not row >> b & 1:
                common_ports &= (1 << a) | (1 << b)
        if common_ports:
            covered.add(row)
    image = fastcore.apply_layer(WIDTH, covered, ONE_PORT_MATCHING)
    if (len(covered), len(image)) != (2058, 1299):
        raise ValueError('The one-port image changed')
    if any(not is_sorted(apply_layers(ONE_PORT_SORTER, row), WIDTH) for row in image):
        raise ValueError('The one-port control fails on its input')
    full = fastcore.apply_layer(WIDTH, fixed, ONE_PORT_MATCHING)
    if all(is_sorted(apply_layers(ONE_PORT_SORTER, row), WIDTH) for row in full):
        raise ValueError('The one-port control unexpectedly sorts the entire image')
    print('A single legal second matching and eight-layer suffix satisfy all one-port guards.')


def check_joint_contacts():
    """Separate the joint capacity rule from every individual degree bound."""
    second = tuple(sorted(REQUIRED | set(ONE_PORT_MATCHING)))
    layers = (FIRST, second, *CONTACT_CONTROL_TAIL)
    image = fastcore.outputs(WIDTH, layers)
    for row in image:
        if any(mask.bit_count() > 3 for mask in neighborhoods(WIDTH, image, row)):
            raise ValueError('The contact control fails an individual degree bound')
    failure, _ = exchange_constraints(WIDTH, image, 2)
    if len(image) != 150 or failure != (115712, 0, ContactOverload(1, 5, 4)):
        raise ValueError('The contact control no longer separates the joint rule')
    print('An admissible layer-eight prefix passes individual degree bounds and fails joint capacity.')


def check_earlier_contacts():
    """Exclude three layers beyond a legal preparation that passes the earlier rules."""
    if EARLIER_CONTACT_MATCHING not in second_matchings():
        raise ValueError('The earlier contact control uses an inadmissible second matching')
    second = tuple(sorted(REQUIRED | set(EARLIER_CONTACT_MATCHING)))
    image = fastcore.outputs(WIDTH, (FIRST, second, *EARLIER_CONTACT_TAIL))
    failure, mates = exchange_constraints(WIDTH, image, 3)
    if failure or not matching_can_meet(WIDTH, mates):
        raise ValueError('The earlier contact tests should pass')
    expected = (130080, 0, ContactGroupConflict(144, 97312))
    if len(image) != 275 or forced_group_conflict(WIDTH, image, 3) != expected:
        raise ValueError('The layer-seven contact conflict changed')
    failure, edges = adjacent_last_contacts(WIDTH, image, 3)
    if failure is None and len({v for edge in edges for v in edge}) == 2 * len(edges):
        raise ValueError('The layer-seven control should also fail the adjacent last rule')
    print('A legal layer-seven preparation has no three-layer ending by the forced-group rule.')


def check_adjacent_endings():
    """Compulsory last-layer boundaries give another layer-seven obstruction."""
    if BOUNDARY_CONTACT_MATCHING not in second_matchings():
        raise ValueError('The boundary contact control uses an inadmissible second matching')
    second = tuple(sorted(REQUIRED | set(BOUNDARY_CONTACT_MATCHING)))
    image = fastcore.outputs(WIDTH, (FIRST, second, *BOUNDARY_CONTACT_TAIL))
    failure, mates = exchange_constraints(WIDTH, image, 3)
    if failure or not matching_can_meet(WIDTH, mates) or forced_group_conflict(WIDTH, image, 3):
        raise ValueError('The boundary example should pass the earlier contact bounds')
    failure, edges = adjacent_last_contacts(WIDTH, image, 3)
    if (len(image) != 147 or failure or not {(4, 5), (5, 6)} <= edges):
        raise ValueError('The boundary contact control changed')
    print('A second legal layer-seven preparation forces incompatible final comparisons.')


def check_root_contact_profile():
    """Count the rank boundaries that cannot all retain their exchange stars."""
    fixed = fastcore.outputs(WIDTH, (FIRST, tuple(sorted(REQUIRED))))
    least_losses = WIDTH
    for matching in second_matchings():
        image = fastcore.apply_layer(WIDTH, fixed, matching)
        weights = set()
        for row in image:
            weight = row.bit_count()
            if weight not in weights and any(mask.bit_count() >= 8 for mask in neighborhoods(WIDTH, image, row)):
                weights.add(weight)
        skip = take = 0
        for weight in range(1, WIDTH):
            skip, take = max(skip, take), skip + (weight in weights)
        least_losses = min(least_losses, len(weights) - max(skip, take))
    if least_losses != 2:
        raise ValueError('The root exchange-boundary census changed')
    print('Every permitted second matching needs early exchange losses at at least two weights.')


def check_slice_floors():
    """Bound every signed output slice using only its inherited wire orders."""
    columns = variable_tables(WIDTH)
    floors = [WIDTH] * 5
    ceilings = [0] * 5
    for matching in second_matchings():
        second = tuple(sorted(REQUIRED | set(matching)))
        costs = retained_costs(order_graph(evaluate(columns, (FIRST, second))))[:len(floors)]
        floors = [min(a, b) for a, b in zip(floors, costs, strict=True)]
        ceilings = [max(a, b) for a, b in zip(ceilings, costs, strict=True)]
    if floors != [13, 10, 8, 6, 4] or ceilings != [15, 12, 10, 8, 6]:
        raise ValueError('The shared slice preparation bounds changed')
    print(f'Shared slice preparation floors for widths 17 through 13: {floors}.')
    return dict(zip(range(WIDTH, 12, -1), floors, strict=True))


def check_slice_scalar_controls(floors):
    """Certify upper bounds on the eight-layer budgets from smaller sorters."""
    path = Path(__file__).with_name('results') / 'common-isolated-slice-scalar-controls.json'
    controls = read_records(path)
    if set(controls) != {'13', '14', '15', '16'}:
        raise ValueError('The smaller scalar controls have the wrong widths')
    for label, control in controls.items():
        width, layers = int(label), control['layers']
        for layer in layers:
            if (any(not 0 <= a < b < width for a, b in layer)
                    or len({wire for edge in layer for wire in edge}) != 2 * len(layer)):
                raise ValueError(f'The {width}-wire scalar control has an invalid layer')
        size = sum(map(len, layers[:-8]))
        if size != control['preparation_comparisons'] or size > floors[width] or not verify_all(width, layers):
            raise ValueError(f'The {width}-wire scalar control fails its bound')
    print('Verified eight-layer preparation counts at widths 13 through 16: [4, 5, 7, 8].')


def check_upper_pair_capture():
    """Separate correct solitary erasures from the required paired erasure."""
    prefix = (((0, 1),), ((1, 2), (3, 4)), ((0, 1),))
    tail = (((1, 2),), ((0, 1), (2, 4)), ((3, 4),))
    ordinary_tail = (((1, 2),), ((0, 1),))
    for upper_mate, expected_failure in ((0, ()), (1, (7,))):
        contacts = ((2, 3), (upper_mate, 4))
        layers = (*prefix, contacts, *tail)
        for pair in (0, 2, 3):
            failures = tuple(row for row in range(8)
                             if apply_layers(layers, row | pair << 3)
                             != sorted_mask(5, row.bit_count() + pair.bit_count()))
            if failures != (expected_failure if pair == 0 else ()):
                raise ValueError('An upper-pair capture control changed')
        all_ones = 7
        for mate in (2, upper_mate):
            if apply_layers(ordinary_tail, all_ones ^ (1 << mate)) != 0b110:
                raise ValueError('The solitary erasures must both remove ordinary rank zero')
        both_erased = all_ones ^ (1 << 2) ^ (1 << upper_mate)
        if apply_layers(ordinary_tail, both_erased) != (0b010 if expected_failure else 0b100):
            raise ValueError('The joint erasures have the wrong ordinary ranks')
    print('Two upper-pair controls have the same solitary erasure ranks and different joint outcomes.')


def scalar_limits():
    first, second, *_ = CUT_FOUR_CONTROL
    optional = tuple(edge for edge in second if edge not in REQUIRED)
    if first != FIRST or not REQUIRED <= set(second) or optional not in second_matchings():
        raise ValueError('The scalar control falls outside the common prefix condition')
    for layer in CUT_FOUR_CONTROL:
        if (any(not 0 <= a < b < WIDTH for a, b in layer)
                or len({wire for edge in layer for wire in edge}) != 2 * len(layer)):
            raise ValueError('The scalar control contains an invalid matching')
    budgets = known_sorter_budgets()
    checked = 0
    for signs in normalized_placements(first, WIDTH, sorted(budgets)):
        gates, _, _ = restriction_state(CUT_FOUR_CONTROL, signs)
        width = signs.count(0)
        count, height = budgets[width]
        if len(gates) < count or max(track_heights(gates, WIDTH)) < height:
            raise ValueError(f'The scalar control fails on restriction {signs}')
        checked += 1
    if checked != 727_467:
        raise ValueError('The signed restriction census changed')
    print('One legal four-layer prefix meets the known scalar budgets in all 727,467 signed restrictions.')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--scalar', action='store_true', help='also check every normalized signed restriction')
    parser.add_argument('--root', action='store_true', help='also check the cut-two profiles and controls')
    args = parser.parse_args()
    common_rows()
    check_one_port()
    check_joint_contacts()
    check_earlier_contacts()
    check_adjacent_endings()
    if args.root:
        check_root_contact_profile()
        check_slice_scalar_controls(check_slice_floors())
        check_upper_pair_capture()
    if args.scalar:
        scalar_limits()


if __name__ == '__main__':
    main()
