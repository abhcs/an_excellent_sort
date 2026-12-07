"""Cover both-layer images by products of smaller signed restrictions."""

from argparse import ArgumentParser
from collections import Counter
from functools import cache
import gzip
from hashlib import sha256
from itertools import product
import json
from math import prod
from pathlib import Path
from typing import NamedTuple

from diamond_classes import fastcore
from prefix_compression import restriction_state
from two_layer_cover import half_blind_family, network, type_step


WIDTH = 18
COVER = Path(__file__).with_name('prefixes') / 'complete18.jsonl'
BUDGET_WITNESSES = Path(__file__).with_name('results') / 'half-blind-preparation-budget.json.gz'


class SignedView(NamedTuple):
    pairs: tuple
    singletons: tuple
    low_count: int
    highs: int

    @property
    def destinations(self):
        return tuple(wire for edge in self.pairs for wire in edge) + self.singletons


def signed_view(second, placement):
    """Map the sorted pairs followed by the singleton template wires."""
    after = type_step(placement, second)
    pairs = tuple((a, b) for a, b in second if placement[a] == placement[b] == 0)
    occupied = {wire for edge in pairs for wire in edge}
    singles = tuple(wire for wire, value in enumerate(after) if value == 0 and wire not in occupied)
    highs = sum(1 << wire for wire, value in enumerate(after) if value > 0)
    return SignedView(pairs, singles, after.count(-1), highs)


def cube(placement):
    """The binary image of free real tracks with fixed low and high tracks."""
    rows = [sum(1 << wire for wire, value in enumerate(placement) if value > 0)]
    for wire, value in enumerate(placement):
        if value == 0:
            rows += [row | (1 << wire) for row in rows]
    return rows


def normalized_placements(first, width):
    """Use one sentinel per first pair, at its prescribed output port."""
    for signs in product((-1, 1), repeat=len(first)):
        placement = [0] * width
        for edge, sign in zip(first, signs, strict=True):
            placement[edge[sign > 0]] = sign
        yield tuple(placement)


def has_private_row(first, second, placement):
    """Decide whether the corner for this placement has a unique preimage."""
    corner = [False] * len(placement)
    for a, b in first:
        corner[a] = corner[b] = placement[b] > 0
    port = {}
    predecessors = []
    for a, b in second:
        if corner[a] != corner[b]:
            port[a] = port[b] = len(predecessors)
            predecessors.append([])
    forced_zero = []
    for a, b in first:
        if corner[a]:
            a, b = b, a
        if a in port:
            if b in port:
                predecessors[port[b]].append(port[a])
            else:
                forced_zero.append(port[a])
    reached = set(forced_zero)
    while forced_zero:
        for other in predecessors[forced_zero.pop()]:
            if other not in reached:
                reached.add(other)
                forced_zero.append(other)
    return len(reached) == len(predecessors)


@cache
def component_cover(component):
    """Cover a component using mandatory placements and greedy additions."""
    width = len(component[1])
    first, second = network((component,))
    target = fastcore.outputs(width, (first, second))
    placements = tuple(normalized_placements(first, width))
    images = tuple(fastcore.apply_layer(width, cube(placement), second) for placement in placements)
    if set().union(*images) != target:
        raise ValueError('The component placements do not cover its image')

    mandatory = [index for index, placement in enumerate(placements)
                 if has_private_row(first, second, placement)]
    selected = mandatory.copy()
    uncovered = set(target)
    for index in mandatory:
        uncovered.difference_update(images[index])
    while uncovered:
        index = max(range(len(images)), key=lambda i: len(images[i] & uncovered))
        selected.append(index)
        uncovered.difference_update(images[index])
    return tuple(placements[index] for index in selected), len(mandatory)


def signed_cover(sentence):
    """Return complete nine-real placements and a lower bound on their count."""
    components = tuple(component_cover(component) for component in sentence)
    placements = tuple(sum(parts, ()) for parts in product(*(rows for rows, _ in components)))
    mandatory = prod(count for _, count in components)
    return placements, mandatory


def verify_cover(prefix, placements):
    """Independently compare the assembled image with the original wide one."""
    target = fastcore.outputs(WIDTH, prefix)
    covered = set()
    for signs in placements:
        if signs.count(0) != 9:
            raise ValueError('A placement does not have nine reals')
        first_restricted = fastcore.apply_layer(WIDTH, cube(signs), prefix[0])
        if first_restricted != frozenset(cube(signs)):
            raise ValueError('A placement is not normalized at the first layer')
        actual = fastcore.apply_layer(WIDTH, first_restricted, prefix[1])
        view = signed_view(prefix[1], signs)
        words = [view.highs]
        for a, b in view.pairs:
            words += [word | mask for word in words for mask in (1 << b, (1 << a) | (1 << b))]
        for wire in view.singletons:
            words += [word | (1 << wire) for word in words]
        if len(view.destinations) != 9 or frozenset(words) != actual:
            raise ValueError('A transported nine-wire template differs from its signed image')
        covered.update(actual)
    if covered != target:
        raise ValueError('The assembled cover differs from the full wide image')


def budget_extensions(cases, source):
    """Read the checked three-matching continuations of the two-layer cover."""
    witnesses = json.loads(gzip.decompress(BUDGET_WITNESSES.read_bytes()))
    if witnesses['cover_sha256'] != sha256(source).hexdigest():
        raise ValueError('The budget witnesses belong to a different cover')
    by_case = dict(witnesses['extensions'])
    if len(by_case) != len(witnesses['extensions']) or by_case.keys() != {row['case_id'] for row in cases}:
        raise ValueError('The budget witnesses must cover every start once')
    for layers in by_case.values():
        if len(layers) != 3:
            raise ValueError('Expected three further matchings')
        for layer in layers:
            if (any(not 0 <= a < b < WIDTH for a, b in layer)
                    or len({wire for edge in layer for wire in edge}) != 2 * len(layer)):
                raise ValueError('Invalid continuation matching')
    return by_case


def budget_prefixes():
    """Return each start and the saved third, fourth and fifth matchings."""
    source = COVER.read_bytes()
    cases = list(map(json.loads, source.splitlines()))
    by_case = budget_extensions(cases, source)
    for row in cases:
        case = row['case_id']
        start = tuple(tuple(map(tuple, layer)) for layer in row['layers'])
        layers = tuple(tuple(map(tuple, layer)) for layer in by_case[case])
        yield case, start, layers[:2], layers[2]


def verify_budgets(cases, source):
    """Replay witnesses to the simultaneous nine-real preparation counts."""
    by_case = budget_extensions(cases, source)
    checked = 0
    for case in cases:
        prefix = case['layers']
        layers = by_case[case['case_id']]
        for signs in half_blind_family(WIDTH, prefix).values():
            four, _, _ = restriction_state((*prefix, *layers[:2]), signs)
            five, _, _ = restriction_state((*prefix, *layers), signs)
            if len(four) < 3 or len(five) < 7:
                raise ValueError('A continuation fails the preparation counts')
            checked += 1
    print(f'All {len(cases)} starts have simultaneous preparation-count witnesses '
          f'for their {checked:,} half-blind placements.')


def audit(*, verify=False, budgets=False):
    source = COVER.read_bytes()
    manifest = json.loads(COVER.with_suffix('.summary.json').read_text())
    cases = tuple(map(json.loads, source.splitlines()))
    if sha256(source).hexdigest() != manifest['sha256'] or len(cases) != 411:
        raise ValueError('The complete D(18) cover changed')
    if budgets:
        verify_budgets(cases, source)
        return
    counts = Counter()
    reports = {}
    for case in cases:
        sentence = tuple(map(tuple, case['sentence']))
        prefix = [list(map(tuple, layer)) for layer in case['layers']]
        if network(sentence) != prefix:
            raise ValueError('The component ordering differs from the wide prefix')
        placements, mandatory = signed_cover(sentence)
        if verify:
            verify_cover(prefix, placements)
        views = (signed_view(prefix[1], signs) for signs in placements)
        profiles = Counter((len(view.pairs), view.low_count) for view in views)
        blind = sum(total for (size, _), total in profiles.items() if size == 0)
        if blind != case['half_blind_sets']:
            raise ValueError('A selected cover lost a half-blind state')
        counts.update(profiles)
        reports[case['case_id']] = (len(placements), mandatory)

    intervals = sorted(size for size, _ in reports.values())
    print(f'{sum(intervals):,} selected placements over {len(cases)} starts.')
    print(f'Start sizes range from {intervals[0]} to {intervals[-1]}, '
          f'with median {intervals[len(intervals) // 2]}.')
    print(f'{sum(mandatory for _, mandatory in reports.values()):,} private-row placements.')
    print(f'{sum(size == mandatory for size, mandatory in reports.values())} minimum covers '
          'certified by the private rows.')
    by_comparisons = Counter()
    for (size, _), total in counts.items():
        by_comparisons[size] += total
    print(f'Projected second-layer counts {dict(sorted(by_comparisons.items()))}.')
    print(f'{len(counts)} pairs of projected second-layer size and low-sentinel count.')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--verify', action='store_true', help='also replay each complete wide cover')
    modes.add_argument('--verify-budgets', action='store_true', help='replay the simultaneous count witnesses')
    args = parser.parse_args()
    audit(verify=args.verify, budgets=args.verify_budgets)
