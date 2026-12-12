"""Transfer the ten-wire preparation bound through a common sentinel landing."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple

from netsat import apply_layers, verify_all
from nine_wire_prefix_cover import COVER, WIDTH, budget_extensions
from prefix_compression import restriction_state, structural_trace, variable_tables
from two_layer_cover import half_blind_family


class LandingView(NamedTuple):
    edge: tuple
    mates: tuple
    sign: int
    kinds: tuple

    @property
    def landing(self):
        return self.edge[self.sign > 0]

    @property
    def pivot(self):
        return self.edge[self.sign < 0]


def same_role_edges(prefix):
    """Return second-layer comparisons joining two minima or two maxima."""
    first, second = prefix
    lower = {a for a, _ in first}
    upper = {b for _, b in first}
    return {(a, b) for a, b in second if (a in lower and b in lower) or (a in upper and b in upper)}


def same_role_path_edges(prefix):
    """Identify second edges whose alternating component is a path."""
    first, second = prefix
    neighbors = [[] for _ in range(WIDTH)]
    for a, b in (*first, *second):
        neighbors[a].append(b)
        neighbors[b].append(a)
    pending = [wire for wire, links in enumerate(neighbors) if len(links) == 1]
    reached = set(pending)
    for wire in pending:
        for other in neighbors[wire]:
            if other not in reached:
                pending.append(other)
                reached.add(other)
    return {edge for edge in same_role_edges(prefix) if edge[0] in reached}


def landing_views(prefix):
    """Keep a free port of each ordinary pair around a same-sign landing."""
    first, second = prefix
    first_ports = {wire: (index, side, edge[1 - side])
                   for index, edge in enumerate(first) for side, wire in enumerate(edge)}
    for edge in second:
        a, b = edge
        left, role, y = first_ports[a]
        right, other_role, z = first_ports[b]
        if role != other_role:
            continue
        sign = 1 if role else -1
        landing, pivot = edge[role], edge[1 - role]
        ordinary = tuple(ends for i, ends in enumerate(first) if i not in (left, right))
        remainder = tuple(pair for pair in second if pair != edge)
        for free in product(*ordinary):
            reals = {pivot, y, z, *free}
            if any(reals.issuperset(pair) for pair in remainder):
                continue
            fixed = [0] * WIDTH
            fixed[landing] = sign
            for (low, high), live in zip(ordinary, free, strict=True):
                if live == low:
                    fixed[high] = 1
                else:
                    fixed[low] = -1
            yield LandingView(edge, (y, z), sign, tuple(fixed))


def landed_tracks(prefix, view):
    remainder = tuple(other for other in prefix[1] if other != view.edge)
    gates, tracks = structural_trace((remainder,), view.kinds)
    if gates or tracks[view.landing] != view.landing:
        raise ValueError('The residual second comparisons are not fixed routing')
    return tracks


def face_rows(prefix, view):
    """Generate the union and verify both of its signed preimages."""
    tracks = landed_tracks(prefix, view)
    position = {track: port for port, track in enumerate(tracks)}
    corner = sum(1 << port for port, track in enumerate(tracks) if view.kinds[track] > 0)
    reals = tuple(track for track, kind in enumerate(view.kinds) if kind == 0)
    pivot = view.pivot
    pivot_bit = 1 << reals.index(pivot)
    mate_bits = tuple(1 << reals.index(mate) for mate in view.mates)
    triple = (position[pivot], *(position[mate] for mate in view.mates))
    placements = tuple(1 << position[track] for track in reals)
    rows = set()
    fixed = sum(1 << track for track, kind in enumerate(view.kinds) if kind > 0 and track != view.landing)
    for local in range(1 << len(reals)):
        value = bool(local & pivot_bit)
        choices = tuple(bool(local & bit) <= value if view.sign > 0 else value <= bool(local & bit)
                        for bit in mate_bits)
        if not any(choices):
            continue
        expected = corner | sum(bit for i, bit in enumerate(placements) if local >> i & 1)
        rows.add(expected)
        ordinary = fixed | sum(1 << track for i, track in enumerate(reals)
                               if track != pivot and local >> i & 1)
        for live, sentinel, allowed in zip(view.edge, reversed(view.edge), choices, strict=True):
            if not allowed:
                continue
            source = ordinary | (int(value) << live) | (int(view.sign > 0) << sentinel)
            if apply_layers(prefix, source) != expected:
                raise ValueError('A signed origin failed to produce its shared landing row')
    if len(reals) != 10 or len(rows) != 896:
        raise ValueError('The landing union is not the seven-row triple times a seven-cube')
    return triple, rows


def effective_count(prefix, view, layers):
    """Count comparisons that see both orders on the full landing union."""
    full = (1 << 1024) - 1
    tracks = landed_tracks(prefix, view)
    reals = (track for track, kind in enumerate(view.kinds) if kind == 0)
    local = dict(zip(reals, variable_tables(10), strict=True))
    x, y, z = (local[track] for track in (view.pivot, *view.mates))
    invalid = x & ~y & ~z if view.sign < 0 else ~x & y & z
    valid = full ^ invalid
    columns = [local.get(track, full if view.kinds[track] > 0 else 0) & valid for track in tracks]
    count = 0
    for layer in layers:
        for a, b in layer:
            left, right = columns[a], columns[b]
            count += bool(left & ~right and right & ~left)
            columns[a], columns[b] = left & right, left | right
    return count


def check_preparation_control(case, prefix, views, layers):
    """Check a shared witness to the old and new comparison budgets."""
    minimum = min(effective_count(prefix, view, layers) for view in views)
    if case == 'n18-r0232':
        if minimum != 3:
            raise ValueError('The original comparison-budget control changed')
        third, fourth = layers
        replaced = {(0, 1), (4, 13)}
        if not replaced <= set(third):
            raise ValueError('The saved control is missing the comparisons to replace')
        layers = (tuple(sorted(set(third) - replaced | {(0, 4), (1, 13)})), fourth)
        minimum = min(effective_count(prefix, view, layers) for view in views)
    if minimum < 4:
        raise ValueError('The adjusted control fails the landing comparison budget')
    for signs in half_blind_family(WIDTH, prefix).values():
        gates, _, _ = restriction_state((*prefix, *layers), signs)
        if len(gates) < 3:
            raise ValueError('The adjusted control fails the nine-wire comparison budget')


def audit():
    raw = COVER.read_bytes()
    manifest = json.loads(COVER.with_suffix('.summary.json').read_text())
    cases = tuple(map(json.loads, raw.splitlines()))
    if len(cases) != 411 or sha256(raw).hexdigest() != manifest['sha256']:
        raise ValueError('The complete eighteen-wire cover changed')
    controls = budget_extensions(cases, raw)
    tally = Counter()
    for record in cases:
        prefix = tuple(tuple(map(tuple, layer)) for layer in record['layers'])
        views = tuple(landing_views(prefix))
        edges = {view.edge for view in views}
        if edges != same_role_path_edges(prefix):
            raise ValueError('The alternating-path rule disagrees with the signed placements')
        if views:
            tally['starts'] += 1
        tally['placements'] += len(views)
        tally['landings'] += len(edges)
        for view in views:
            face_rows(prefix, view)
        if views:
            case = record['case_id']
            layers = tuple(tuple(map(tuple, layer)) for layer in controls[case][:2])
            check_preparation_control(case, prefix, views, layers)
    if (tally['starts'], tally['landings'], tally['placements']) != (223, 627, 1560):
        raise ValueError('The same-landing placement census changed')
    return tally


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--check-ten-wire', action='store_true',
                        help='Replay the existing four-pair equality classification')
    args = parser.parse_args()
    tally = audit()
    print(f'{tally["starts"]} starts, {tally["landings"]} shared landings, '
          f'{tally["placements"]} ten-wire placements replayed.')
    print('Both comparison budgets have a common preparation at every covered start.')
    path = Path(__file__).with_name('results') / 'ten-wire-four-pairs-depth-seven.json'
    first, *suffix = json.loads(path.read_text())['layers']
    if len(first) != 4 or len(suffix) != 6 or not verify_all(10, (first[:2], first[2:], *suffix)):
        raise ValueError('The four-comparison sharpness witness failed')
    print('Four preparatory comparisons suffice on the full ten-wire cube.')
    if args.check_ten_wire:
        from check_tight_ten_lift import check_four_pair_matching, compile_token

        with TemporaryDirectory(prefix='landing-union-') as directory:
            check_four_pair_matching(compile_token(Path(directory)))
        print('The four-pair equality case forces the two singleton tracks to compare.')


if __name__ == '__main__':
    main()
