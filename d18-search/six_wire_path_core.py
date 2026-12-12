"""Replay a common poset and three signed restrictions for the six-wire path descent."""

from argparse import ArgumentParser
from collections import defaultdict
from itertools import combinations, permutations
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from diamond_classes import mapped_image
from early_fanin_descent import CONTROL_NETWORKS, SIX_WIRE_CORE, audit, check_six_wire_core, fastcore
from netsat import apply_layers, sorted_mask, verify_all
from signed_ten_wire_budget import View
from sparse_third_projections import read_records, write_records
from two_layer_cover import network


WITNESS = Path(__file__).with_name('results') / 'six-wire-path-poset-cover.json'
FOUR_PAIR_SORTER = WITNESS.with_name('ten-wire-four-pairs-depth-seven.json')
ORDINARY_WIDTH = 11
WIDTH = 17


def submasks(mask):
    value = mask
    while value:
        yield value
        value = (value - 1) & mask
    yield 0


def product_rows(six, ordinary):
    return frozenset(left | (right << 6) for left in six for right in ordinary)


def preparation_views(real, high, ordinary):
    def types(mask, ones):
        return tuple(0 if mask >> wire & 1 else 1 if ones >> wire & 1 else -1
                     for wire in range(WIDTH))

    pair = (2, 4)
    base = View(types(30 | (real << 6), 32 | (high << 6)), pair)
    released = []
    for wire in range(ORDINARY_WIDTH):
        new = 1 << wire
        if real & new:
            continue
        mask = real | new
        fixed = high & ~new
        # Releasing one spectator leaves a fork when exactly two
        # of the old six real inputs must compare to that spectator.
        above = bool(high & new)
        face = {value & mask for value in ordinary if value & ~mask == fixed}
        if above:
            leaves = tuple(v for v in range(ORDINARY_WIDTH) if real >> v & 1 and 1 << v not in face)
            wanted = {value for value in submasks(mask)
                      if value & new or all(not (value >> v & 1) for v in leaves)}
        else:
            leaves = tuple(v for v in range(ORDINARY_WIDTH) if real >> v & 1 and mask ^ (1 << v) not in face)
            wanted = {value for value in submasks(mask)
                      if not value & new or all(value >> v & 1 for v in leaves)}
        if len(leaves) == 2 and wanted <= face:
            fork = (wire + 6, *(v + 6 for v in leaves))
            released.append(View(types(30 | (mask << 6), 32 | (fixed << 6)), pair, fork))
    if not released:
        raise ValueError('The ten-wire view has no checked eleven-wire fork extension')
    return base, *released


def check_poset(width, rows):
    """Confirm that the pairwise comparisons recover the entire row family."""
    relations = tuple((a, b) for a, b in permutations(range(width), 2)
                      if all(not (row >> a & 1) or (row >> b & 1) for row in rows))
    order_image = {row for row in range(1 << width)
                   if all(not (row >> a & 1) or (row >> b & 1) for a, b in relations)}
    if order_image != rows:
        raise ValueError('The shared row family is not the full image of its poset')
    return relations


def twelve_real_views(rows, relations):
    """Check faces that can be prepared with six comparisons."""
    for free in combinations(range(WIDTH), 12):
        renumber = {wire: i for i, wire in enumerate(free)}
        edges = [(a, b) for a, b in relations if a in renumber and b in renumber]
        if len(edges) != 6:
            continue
        if any(a >= b for a, b in edges):
            raise ValueError('The signed face is missing its sorted chain')
        # Insert each upper port after its predecessors. In their order, the
        # comparisons leave earlier inequalities intact.
        preparation = tuple(sorted(edges, key=lambda edge: (edge[1], edge[0])))
        gates = [((renumber[a], renumber[b]),) for a, b in preparation]
        prepared = frozenset(sum(1 << wire for i, wire in enumerate(free) if word >> i & 1)
                             for word in fastcore.outputs(12, gates))
        mask = sum(1 << wire for wire in free)
        for fixed in sorted(rows):
            if fixed & mask or (fixed | mask) not in rows:
                continue
            if any((fixed | word) not in rows for word in prepared):
                raise ValueError('The six-comparison preparation leaves the signed face')
            yield View(tuple(0 if mask >> wire & 1 else 1 if fixed >> wire & 1 else -1
                             for wire in range(WIDTH)), (), preparation=preparation)


def replay():
    check_six_wire_core()
    cases = defaultdict(set)
    for row in audit()['cases']:
        for _, _, shape in row['six_wire_paths']:
            cases[shape].add(row['case'])
    shapes = tuple(sorted(cases))
    images = tuple(fastcore.outputs(ORDINARY_WIDTH, network(shape)) for shape in shapes)

    def check_placements(required, placements):
        starts = set()
        for index, perm, dual in placements:
            if sorted(perm) != list(range(ORDINARY_WIDTH)):
                raise ValueError('The image relabeling is not a permutation')
            if not required <= mapped_image(images[index], perm, dual):
                raise ValueError('A complete projected image omits a required row')
            starts.update(cases[shapes[index]])
        return starts

    data = json.loads(WITNESS.read_text())
    baseline = data['baseline']
    baseline_ordinary = frozenset(baseline['ordinary'])
    ordinary = frozenset(data['ordinary'])
    six_relations = check_poset(6, SIX_WIRE_CORE)
    check_poset(ORDINARY_WIDTH, baseline_ordinary)
    check_poset(ORDINARY_WIDTH, ordinary)
    if not baseline_ordinary < ordinary:
        raise ValueError('The new poset does not strictly extend the baseline')
    baseline_starts = check_placements(baseline_ordinary, baseline['placements'])
    baseline_rows = product_rows(SIX_WIRE_CORE, baseline_ordinary)
    baseline_merger = baseline['merger']
    if len(baseline_merger) != 8 or any(
        any(not 0 <= a < b < WIDTH for a, b in layer)
        or len({v for pair in layer for v in pair}) != 2 * len(layer)
        for layer in baseline_merger
    ):
        raise ValueError('The baseline sorter is not eight standard matchings')
    if any(apply_layers(baseline_merger, row) != sorted_mask(WIDTH, row.bit_count())
           for row in baseline_rows):
        raise ValueError('The baseline merger fails the baseline rows')

    # Fix wire 0 low and wire 5 high. The four real wires have
    # only the constraint that wire 2 is at most wire 4.
    face = frozenset(word for word in SIX_WIRE_CORE if word & 33 == 32)
    expected = {32 | word for word in submasks(30) if not (word & 4) or (word & 16)}
    if face != expected:
        raise ValueError('The six-wire factor lacks the stated four-real view')

    common = product_rows(SIX_WIRE_CORE, ordinary)
    sorted_chain = {sorted_mask(WIDTH, weight) for weight in range(WIDTH + 1)}
    if not sorted_chain <= common:
        raise ValueError('The shared product does not contain the sorted chain')
    if all(apply_layers(baseline_merger, row) == sorted_mask(WIDTH, row.bit_count())
           for row in common):
        raise ValueError('The new product does not exclude the baseline merger')

    covered = set()
    reach = []
    bank = []
    views = []
    for record in data['cylinders']:
        real, high = record['real'], record['high']
        limit = (1 << ORDINARY_WIDTH) - 1
        if real.bit_count() != 6 or real & high or (real | high) & ~limit:
            raise ValueError('The eleven-wire view is not a signed six-real cube')
        cube = {high | value for value in submasks(real)}
        extended = frozenset(record['ordinary'])
        relations = check_poset(ORDINARY_WIDTH, extended)
        if not (ordinary | cube) <= extended:
            raise ValueError('A strengthened view omits its shared rows or its cube')
        starts = check_placements(extended, record['placements'])
        covered.update(starts)
        reach.append(len(starts))
        rows = product_rows(SIX_WIRE_CORE, extended)
        bank.append(dict(rows=rows, real=real, high=high))
        product_relations = (*six_relations, *((a + 6, b + 6) for a, b in relations))
        wide = tuple(twelve_real_views(rows, product_relations))
        views.append((*preparation_views(real, high, extended), *wide))

    if (len(baseline_starts), len(covered), len(bank)) != (210, 207, 3):
        raise ValueError('The whole-start coverage changed')
    if [sum(view.kinds.count(0) == 12 for view in group) for group in views] != [8, 5, 15]:
        raise ValueError('The twelve-real signed cover changed')
    return dict(baseline_rows=baseline_rows, baseline_merger=baseline_merger,
                common=common, bank=bank, starts=covered, reaches=reach, views=views)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--seconds', type=float, default=0)
    parser.add_argument('--without-preparation-bounds', action='store_true')
    parser.add_argument('--exact-neighbors', action='store_true',
                        help='Encode the full obligation using shared traces for neighboring rows')
    parser.add_argument('--prefix-flow', action='store_true',
                        help='Refine failing rows by mandatory-prefix flow cuts')
    parser.add_argument('--prefix-cuts', type=Path,
                        help='Replay a cut checkpoint, updating it in prefix-flow mode')
    parser.add_argument('--lift-checker', type=Path)
    args = parser.parse_args()
    result = replay()
    print(f"The baseline sorter accepts all {len(result['baseline_rows']):,} baseline rows.")
    print(f"The stronger product shares {len(result['common']):,} rows and three signed "
          f"ten-real views across {len(result['starts'])} starts.")
    print(f"Individual view coverage {result['reaches']}")
    for width in (11, 12):
        print(f"Checked {width}-wire restrictions "
              f"{[sum(view.kinds.count(0) == width for view in group) for group in result['views']]}")
    print(f"Strengthened target sizes {[len(host['rows']) for host in result['bank']]}")
    ten_layers = json.loads(FOUR_PAIR_SORTER.read_text())['layers']
    if len(ten_layers) != 7 or len(ten_layers[0]) != 4 or not verify_all(10, ten_layers):
        raise ValueError('The four-pair witness does not give a six-layer completion')
    print('The ten-wire four-pair witness verifies C_6(10) = 4.')
    if args.lift_checker:
        from check_tight_ten_lift import check_tight_lift

        check_tight_lift(args.lift_checker)
    if args.seconds:
        from common_merger_host_search import search

        root = WITNESS.parents[2]
        seeds = [result['baseline_merger']]
        for name in CONTROL_NETWORKS:
            seeds.append(json.loads((root / name).read_text())['layers'][2:])
        prefix_cuts = ()
        if args.prefix_cuts and args.prefix_cuts.exists():
            prefix_cuts = read_records(args.prefix_cuts)['cuts']
        terminal = search(result['bank'], seeds, seconds=args.seconds, solver='cadical195',
                          endgame=True, rank_paths=True, paired_rank_paths=True,
                          first_rank_paths=True, interval_cuts=True, host_first_intervals=True,
                          rank_hall=True, rank_flow=True, prefix_flow=args.prefix_flow,
                          prefix_cuts=prefix_cuts, exact_neighbors=args.exact_neighbors,
                          preparation_views=() if args.without_preparation_bounds else result['views'],
                          checked_tight_lift=bool(args.lift_checker))
        print(f"{len(terminal.get('enforced_rank_cuts', ()))} simultaneous rank capacity cuts.")
        print(f"{len(terminal.get('enforced_flow_cuts', ()))} rank flow cuts across layers.")
        if 'enforced_prefix_cuts' in terminal and (args.prefix_flow or args.prefix_cuts):
            records = terminal['enforced_prefix_cuts']
            print(f'{len(records)} mandatory-prefix flow cuts.')
            if args.prefix_cuts and args.prefix_flow:
                cuts = {'cuts': [(row, depth, cut['region']) for row, depth, cut in records]}
                with NamedTemporaryFile(dir=args.prefix_cuts.parent, suffix=args.prefix_cuts.suffix,
                                        delete=False) as stream:
                    checkpoint = Path(stream.name)
                try:
                    write_records(checkpoint, cuts)
                    checkpoint.replace(args.prefix_cuts)
                finally:
                    checkpoint.unlink(missing_ok=True)
        print(terminal['outcome'], terminal.get('closest_failures', ''))
        if args.exact_neighbors and 'network' in terminal:
            print(json.dumps(dict(host=terminal['host'], layers=terminal['network'])))


if __name__ == '__main__':
    main()
