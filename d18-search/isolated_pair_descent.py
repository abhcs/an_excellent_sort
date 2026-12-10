"""Reduce nonperfect second layers to an isolated-pair question on 17 wires."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import cache
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from nine_wire_prefix_cover import COVER, WIDTH
from prefix_compression import structural_trace
from r0381_obligation_cover import fastcore
from sparse_third_projections import read_records, write_records
from two_layer_cover import reflection, signature
from two_layer_profiles import accepted_inputs


HERE = Path(__file__).resolve().parent
CONTROL_PATH = HERE / 'results' / 'isolated-pair-suffix-controls.json.gz'
CONTROL_NETWORKS = ('thin-layers/results/controls/sorter17_depth10.json',
                    'd18-search/results/dobbelaere17-74-10.json')
TWO_RUN_MERGER = (
    ((6, 14),),
    ((2, 6), (10, 14), (7, 15)),
    ((0, 2), (4, 6), (8, 10), (12, 14), (3, 7), (11, 15)),
    ((14, 16), (1, 3), (5, 7), (9, 11), (13, 15)),
    tuple((a, a + 1) for a in range(1, 16, 2)),
)


def project(prefix, deleted):
    """Delete a sentinel which stays on its port throughout layer one."""
    return tuple(tuple((a - int(a > deleted), b - int(b > deleted))
                       for a, b in layer if deleted not in (a, b)) for layer in prefix)


def isolated_pairs(prefix):
    first, second = prefix
    used = {v for pair in second for v in pair}
    return tuple(edge for edge in first if used.isdisjoint(edge))


def check_projection(prefix, deleted, projected):
    edge, = (edge for edge in prefix[0] if deleted in edge)
    sign = -1 if deleted == edge[0] else 1
    placement = tuple(sign if v == deleted else 0 for v in range(WIDTH))
    retained, tracks = structural_trace(prefix, placement)
    moved = tuple((a - int(a > deleted), b - int(b > deleted)) for a, b in retained)
    if moved != projected[0] + projected[1] or sorted(tracks) != list(range(WIDTH)):
        raise ValueError('The signed restriction does not realize the projected prefix')
    if len(projected[0]) != 8 or not isolated_pairs(projected):
        raise ValueError('A projection lacks the required isolated pair')
    return sign


def census():
    raw = COVER.read_bytes()
    starts = tuple(map(json.loads, raw.splitlines()))
    manifest = read_records(COVER.with_suffix('.summary.json'))
    digest = sha256(raw).hexdigest()
    if len(starts) != 411 or digest != manifest['sha256']:
        raise ValueError('The normalized eighteen-wire cover changed')
    by_start = defaultdict(list)
    by_shape = defaultdict(set)
    stats = defaultdict(Counter)
    for row in starts:
        name = row['case_id']
        prefix = tuple(tuple(map(tuple, layer)) for layer in row['layers'])
        first, second = prefix
        if len(first) != 9 or set(first) & set(second) or any(
            len({v for e in layer for v in e}) != 2 * len(layer)
            or any(not 0 <= a < b < WIDTH for a, b in layer) for layer in prefix
        ):
            raise ValueError('The two-layer matching hypotheses failed')
        stats[len(second)]['starts'] += 1
        for deleted in range(WIDTH):
            projected = project(prefix, deleted)
            if not isolated_pairs(projected):
                continue
            sign = check_projection(prefix, deleted, projected)
            form = signature(WIDTH - 1, *projected)
            shape = min(form, reflection(form))
            by_shape[shape].add(name)
            by_start[name].append((deleted, sign, shape))
            stats[len(second)]['projections'] += 1
        covered = name in by_start
        if covered != (len(second) < len(first)):
            raise ValueError('A start disagrees with the path argument')
        stats[len(second)]['covered'] += covered

    shapes = sorted(by_shape)
    shape_ids = {shape: i for i, shape in enumerate(shapes)}
    witnesses = {name: [(deleted, sign, shape_ids[shape]) for deleted, sign, shape in rows]
                 for name, rows in by_start.items()}
    return dict(cover_sha256=digest, stats=stats, shapes=shapes, witnesses=witnesses)


def acceptance_columns(width, accepted):
    """Index the accepted rows by weight and wire value."""
    weights = defaultdict(list)
    for word in sorted(accepted):
        weights[word.bit_count()].append(word)
    return {k: ((1 << len(words)) - 1,
                tuple(sum(1 << i for i, word in enumerate(words) if word >> v & 1) for v in range(width)))
            for k, words in weights.items()}


def matching_into(width, rows, accepted):
    """Find one matching that sends every row into the accepted set."""
    masks = {(a, b): [] for a in range(width) for b in range(a, width)}
    initial = []
    for row in rows:
        all_rows, ones = accepted.get(row.bit_count(), (0, ()))
        if not all_rows:
            return None
        initial.append(all_rows)
        bits = tuple(row >> v & 1 for v in range(width))
        same = tuple(ones[v] if bit else ones[v] ^ all_rows for v, bit in enumerate(bits))
        for (a, b), options in masks.items():
            if bits[a] > bits[b]:
                options.append((same[a] ^ all_rows) & (same[b] ^ all_rows))
            else:
                options.append(same[a] & same[b])

    @cache
    def visit(free, domains):
        if not free:
            return ()
        wires = tuple(v for v in range(width) if free >> v & 1)
        best = None
        for a in wires:
            options = []
            for b in wires:
                edge = (min(a, b), max(a, b))
                update = tuple(current & mask for current, mask in zip(domains, masks[edge], strict=True))
                if all(update):
                    options.append((a, b, edge, update))
            if not options:
                return None
            if best is None or len(options) < len(best):
                best = options
            if len(best) == 1:
                break
        for a, b, edge, update in best:
            tail = visit(free & ~((1 << a) | (1 << b)), update)
            if tail is not None:
                return tail if a == b else (edge, *tail)
        return None

    answer = visit((1 << width) - 1, tuple(initial))
    visit.cache_clear()
    return answer


def control_variants(width, first, second):
    for pair in first:
        fixed = tuple(edge for edge in second if set(edge).isdisjoint(pair))
        idle = sorted(set(range(width)) - set(pair) - {v for edge in fixed for v in edge})
        if len(idle) != 3:
            raise ValueError('Unexpected control prefix outside the isolated pair')
        yield pair, fixed
        for edge in combinations(idle, 2):
            yield pair, tuple(sorted((*fixed, edge)))


def replay_controls(path):
    saved = read_records(path)
    if set(saved) != set(CONTROL_NETWORKS):
        raise ValueError('The fixed-suffix source set changed')
    for source in CONTROL_NETWORKS:
        data = read_records(HERE.parent / source)
        width = data['n']
        if width != 17 or len(data['layers']) != 10:
            raise ValueError('The source is not a ten-layer seventeen-wire network')
        first, second, third, *suffix = tuple(tuple(map(tuple, layer)) for layer in data['layers'])
        accepted = accepted_inputs(width, suffix)
        if not fastcore.outputs(width, (first, second, third)) <= accepted:
            raise ValueError('The original third fails the fixed suffix')
        columns = acceptance_columns(width, accepted)
        seen = set()
        for row in saved[source]:
            pair, variant = tuple(row['pair']), tuple(map(tuple, row['second']))
            if (pair, variant) in seen or pair not in isolated_pairs((first, variant)):
                raise ValueError('Invalid fixed-suffix control key')
            seen.add((pair, variant))
            witnesses = tuple(row['rows'])
            if not witnesses or not set(witnesses) <= fastcore.outputs(width, (first, variant)):
                raise ValueError('A saved row is absent from the isolated-pair image')
            if matching_into(width, witnesses, columns) is not None:
                raise ValueError('A common third reaches the fixed suffix on those rows')
        if seen != set(control_variants(width, first, second)):
            raise ValueError('The fixed-suffix variants are incomplete')
        print(f'{Path(source).name}. {len(seen)} modified prefixes have no third for this fixed suffix.')


def check_two_run_merger():
    """A fully prepared fifteen-wire run can absorb the pair in five layers."""
    run = (*range(14), 16)
    pair = (14, 15)
    image = {sum(1 << v for v in (*run[i:], *pair[j:])) for i in range(16) for j in range(3)}
    for layer in TWO_RUN_MERGER:
        if len({v for edge in layer for v in edge}) != 2 * len(layer):
            raise ValueError('The explicit merger has a repeated endpoint')
        image = fastcore.apply_layer(17, image, layer)
    if image != {(1 << 17) - (1 << i) for i in range(18)}:
        raise ValueError('The explicit two-run merger failed')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--controls', action='store_true')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = census()
    projections = sum(len(rows) for rows in result['witnesses'].values())
    print(f'{len(result["witnesses"])} of 411 starts have a signed descent to an isolated pair. '
          f'{projections} placements give {len(result["shapes"])} two-layer forms.')
    for size, counts in sorted(result['stats'].items()):
        print(size, dict(counts))
    if args.controls:
        replay_controls(CONTROL_PATH)
        check_two_run_merger()
    if args.output:
        write_records(args.output, result)


if __name__ == '__main__':
    main()
