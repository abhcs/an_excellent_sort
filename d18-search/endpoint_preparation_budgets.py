"""Check five-layer preparation bounds on nested endpoint releases."""

from collections import Counter
import json
from pathlib import Path

from diamond_block_replay import apply
from endpoint_cube_descent import components, endpoint_placements
from isolated_pair_descent import isolated_pairs, project
from nine_wire_prefix_cover import WIDTH, budget_prefixes, normalized_placements
from prefix_compression import restriction_state
from two_layer_pair_acceptance import ordinary_prefix, profile


def releases(start):
    """Give original input signs and the surviving isolated pair."""
    for left, right in start[0]:
        for deleted, sign in ((left, -2), (right, 2)):
            labels = tuple(v for v in range(WIDTH) if v != deleted)
            restricted = project(start, deleted)
            for pair in isolated_pairs(restricted):
                core = ordinary_prefix(restricted, pair)
                if profile(core).count((2, 2)) > 3:
                    continue
                ordinary = tuple(label for v, label in enumerate(labels) if v not in pair)
                original_pair = tuple(labels[v] for v in pair)
                for placed, _ in endpoint_placements(*components(core)):
                    signs = [0] * WIDTH
                    signs[deleted] = sign
                    for label, kind in zip(ordinary, placed, strict=True):
                        signs[label] = 2 * kind
                    yield tuple(signs), original_pair


def nested_eight_wire_views(prefix, signs, pair):
    """Fix either member of the surviving pair to an inner sentinel."""
    for pin, kind in zip(pair, (-1, 1), strict=True):
        extra = tuple(kind if v == pin else s for v, s in enumerate(signs))
        gates, tracks, columns = restriction_state(prefix, extra)
        yield gates, frozenset(v for v, track in enumerate(tracks) if track in columns)


def eight_wire_failures(views):
    """Necessary conditions with five sorting layers still to come."""
    (low_gates, low_support), (high_gates, high_support) = views
    if min(len(low_gates), len(high_gates)) < 3:
        yield 'eight-wire count'
    for gates, _ in views:
        if len(gates) == 3 and len({v for edge in gates for v in edge}) < 6:
            yield 'eight-wire equality shape'
            break
    if len(low_gates) == len(high_gates) == 3 and len(low_support & high_support) % 2:
        yield 'paired sixth matching'


def count_before(prefix, signs):
    return len(restriction_state(prefix, signs)[0])


def audit():
    totals = Counter()
    starts = Counter()
    for _, start, middle, fifth in budget_prefixes():
        distinct = set(releases(start))
        if not distinct:
            continue
        cut_four = (*start, *middle)
        cut_five = (*cut_four, fifth)
        old_failure = any(count_before(cut_four, signs) < 3 or count_before(cut_five, signs) < 7
                          for signs in normalized_placements(start[0], WIDTH))
        flags = {'covered'}
        totals['distinct releases'] += len(distinct)
        for signs, pair in distinct:
            if signs.count(0) != 9:
                raise ValueError('An endpoint release did not retain nine reals')
            if count_before(cut_four, signs) < 3:
                flags.add('nine-wire count at cut four')
            wide_count = count_before(cut_five, signs)
            if wide_count < 7:
                flags.add('nine-wire count at cut five')
            views = tuple(nested_eight_wire_views(cut_five, signs, pair))
            if any(len(support) != 8 for _, support in views) or len(views[0][1] & views[1][1]) != 7:
                raise ValueError('The nested views do not omit distinct real slots')
            failures = set(eight_wire_failures(views))
            flags.update(failures)
            totals.update(failures)
            if failures == {'paired sixth matching'}:
                totals['paired obstruction alone'] += 1
            if failures and wide_count >= 7:
                flags.add('eight-wire obstruction with the local nine-wire count met')
                totals['eight-wire obstruction with the local nine-wire count met'] += 1
        if len(flags) > 1 and not old_failure:
            flags.add('additional archived prefixes excluded')
        starts.update(flags)
    return dict(totals), dict(starts)


def check_eight_wire_upper_bound():
    source = Path(__file__).resolve().parents[1] / 'depth-hand-proofs/results/eight-wire-first-layer-profile.json'
    network = json.loads(source.read_bytes())['network']
    if len(network) != 6 or len(network[0]) != 3:
        raise ValueError('The eight-wire positive control has the wrong profile')
    if any(apply(network, row) != 256 - (1 << (8 - row.bit_count())) for row in range(256)):
        raise ValueError('The eight-wire positive control does not sort')


if __name__ == '__main__':
    check_eight_wire_upper_bound()
    totals, starts = audit()
    print('Releases', json.dumps(totals, sort_keys=True))
    print('Archived prefixes', json.dumps(starts, sort_keys=True))
