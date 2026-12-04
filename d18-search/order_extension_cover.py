"""Join refuted poset extensions with the stationary single-exception proof."""

import argparse
import json
from collections import Counter
from itertools import combinations
from pathlib import Path

from effective_rank_prefix import (
    height_extension_scope, effective_trace, matching_totals, maximal_rank_obstruction,
    row_columns, single_exception_counts, stationary_reference, three_cube_fifth_scopes,
    union_matching_count,
)
from netsat import named_prefix, prefix_images
from poset_matching_transport import order_violation, stable_comparisons
from rank_activity import nonredundant_columns
from stationary_rank_prefix import check_starts, stationary_edges, stationary_rows


def join_orders(width, rows, extensions, layers):
    """Count the union, merging equal intersections of comparison graphs."""
    coefficients = Counter()
    for allowed in extensions:
        change = Counter({allowed: 1})
        for prior, coefficient in coefficients.items():
            change[prior & allowed] -= coefficient
        coefficients.update(change)
        coefficients = Counter({graph: value for graph, value in coefficients.items() if value})

    original = single_exception_counts(width, rows, layers)
    extra = [0, 0]
    for graph, coefficient in coefficients.items():
        total, perfect = matching_totals(width, graph)((1 << width) - 1)
        overlap = single_exception_counts(width, rows, layers, allowed=graph)
        extra[0] += coefficient * (total ** layers - overlap['matchings'])
        extra[1] += coefficient * (perfect ** layers - overlap['perfect_matchings'])
    return {
        'intersection_graphs': len(coefficients),
        'new_matchings': extra[0],
        'new_perfect_matchings': extra[1],
        'joint_matchings': original['matchings'] + extra[0],
        'joint_perfect_matchings': original['perfect_matchings'] + extra[1],
    }


def switched_counts(width, rows, extensions):
    _, before = named_prefix('e18_3')
    _, reference = named_prefix('e18_4')
    fourth = tuple(sorted(set(reference[3]) - {(1, 9), (2, 10)} | {(1, 10), (2, 9)}))
    prefix = (*before, fourth)
    trace = effective_trace(row_columns(width, sorted(rows)), prefix, range(width))
    if trace.active:
        raise ValueError('Expected the switched prefix to preserve the original support')
    image = prefix_images(width, prefix)
    real = frozenset(nonredundant_columns(row_columns(width, image)))
    domains = tuple(real - scope for scope in three_cube_fifth_scopes(fourth))
    passive = real - height_extension_scope(trace, 0)
    incoming = tuple(graph for support, graph in extensions if support <= image)
    count = union_matching_count(width, domains, exception_domains=(passive,), allowed=real)
    joined = union_matching_count(width, (*domains, *incoming), exception_domains=(passive,), allowed=real)
    return {'admitted_extensions': len(incoming), 'earlier_excluded': count,
            'joint_excluded': joined, 'new_excluded': joined - count}


def replay(path):
    width, depth = 18, 5
    source = Path(__file__).resolve().parent
    seed = stationary_reference()
    original = frozenset(stationary_edges(width, seed))
    placements = json.loads((source / 'results/stationary-rank-start-placements.json').read_text())
    starts = [json.loads(line) for line in (source / 'prefixes/complete18.jsonl').read_text().splitlines()]
    if len(starts) != 411:
        raise ValueError('Expected all 411 two-layer starts')
    archive = json.loads(path.read_text())
    extensions = []
    for extra in archive['extensions']:
        poset = original | {tuple(edge) for edge in extra}
        rows = stationary_rows(width, poset)
        graph = frozenset(stationary_edges(width, rows))
        if not rows < seed or not maximal_rank_obstruction(width, rows, depth):
            raise ValueError('The extended stationary order failed the rank replay')
        checked = check_starts(width, rows, placements, starts)
        extensions.append((rows, graph))
        print(json.dumps({'rows': len(rows), 'compares': len(graph), 'starts': checked}), flush=True)
    if not extensions:
        raise ValueError('Expected at least one extended order')
    result = join_orders(width, seed, [graph for _, graph in extensions], 3)
    result['switched_fourth'] = switched_counts(width, seed, extensions)

    if cover := archive.get('chain_cover'):
        graph = extensions[cover['extension']][1]
        chains, antichain = cover['chains'], cover['antichain']
        if sorted(wire for chain in chains for wire in chain) != list(range(width)):
            raise ValueError('The chains must partition the full set of labels')
        if any(pair not in graph for chain in chains for pair in combinations(chain, 2)):
            raise ValueError('Two labels in a recorded chain are incomparable')
        if (len(antichain) != len(chains) or sorted(set(antichain)) != antichain
                or not set(antichain) <= set(range(width))
                or any(pair in graph for pair in combinations(antichain, 2))):
            raise ValueError('The antichain must certify the chain count')
        result['chain_sizes'] = sorted(map(len, chains))

    combined = ((0, 11), (10, 15))
    if order_violation(width, original, combined) is not None:
        raise ValueError('The compensating matching must preserve the original order')
    if not any(order_violation(width, original, (edge,)) for edge in combined):
        raise ValueError('At least one comparison must violate the order alone')
    result['stable_comparisons'] = len(stable_comparisons(width, original))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('extensions', type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.extensions)))


if __name__ == '__main__':
    main()
