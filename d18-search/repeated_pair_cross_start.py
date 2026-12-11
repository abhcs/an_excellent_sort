"""Transfer the repeated-pair proof between two-layer starts using signed wire types."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import cache
from random import Random

from consecutive_incidence import catalogue, obstruction
from effective_rank_prefix import row_columns
from nine_wire_prefix_cover import WIDTH, normalized_placements
from prefix_compression import restriction_state
from r0381_third_cover import single_sentinel_scopes
from repeated_pair_obstruction import fastcore, repeated_pair, saved_prefixes, tight_supports, verify_profile
from signed_fourth_cover import BITS
from two_layer_cover import type_step


SEEDS = {('n18-r0293', 'count witness'), ('n18-r0331', 'count witness'),
         ('n18-r0315', 'crown witness'), ('n18-r0366', 'crown witness')}


def typed_columns(start, placements):
    return tuple(zip(*(type_step(signs, start[1]) for signs in placements), strict=True))


def replay_counts(columns, layers, *, initial_counts=(0, 0, 0, 0)):
    """Bound effective comparisons by counting every real-real comparison."""
    counts = list(initial_counts)
    columns = list(columns)
    for layer in layers:
        for a, b in layer:
            low, high, hits = compare_types(columns[a], columns[b])
            columns[a], columns[b] = low, high
            for i, hit in enumerate(hits):
                counts[i] += hit
    return tuple(counts)


@cache
def port_types(color):
    return (tuple(0 if color >> i & 1 else -1 for i in range(4)),
            tuple(1 if color >> i & 1 else 0 for i in range(4)))


@cache
def compare_types(left, right):
    pairs = tuple(zip(left, right, strict=True))
    return tuple(map(min, pairs)), tuple(map(max, pairs)), tuple(a == b == 0 for a, b in pairs)


def find_placements(start, source_colors, source_columns, source_counts):
    """Assign signs to first pairs preserving the cut-two profile and counts."""
    first, second = start
    remaining = source_colors.copy()
    populations = Counter(source_columns)
    counts = list(source_counts)
    port = {wire: (pair, end) for pair, edge in enumerate(first) for end, wire in enumerate(edge)}
    adjacent = [set() for _ in first]
    for a, b in second:
        left, _ = port[a]
        right, _ = port[b]
        adjacent[left].add(right)
        adjacent[right].add(left)

    order = []
    pending = set(range(len(first)))
    while pending:
        pair = min(pending, key=lambda i: (not adjacent[i].difference(pending), len(adjacent[i]), i))
        order.append(pair)
        pending.remove(pair)
    rank = {pair: i for i, pair in enumerate(order)}
    events = [[] for _ in first]
    for a, b in second:
        left, right = port[a], port[b]
        pair = max((left[0], right[0]), key=rank.get)
        events[pair].append((left, right))
    for wire in sorted(port.keys() - {wire for edge in second for wire in edge}):
        pair, end = port[wire]
        events[pair].append(((pair, end), None))

    assigned = [0] * len(first)

    def emitted(pair):
        columns = Counter()
        counts = [0] * 4
        for (a, i), right in events[pair]:
            left = port_types(assigned[a])[i]
            if right is None:
                columns[left] += 1
            else:
                b, j = right
                low, high, hits = compare_types(left, port_types(assigned[b])[j])
                columns.update((low, high))
                for k, hit in enumerate(hits):
                    counts[k] += hit
        return columns, counts

    def choose(depth):
        if depth == len(order):
            return not any(counts)
        pair = order[depth]
        for color, available in remaining.items():
            if not available:
                continue
            assigned[pair] = color
            columns, hits = emitted(pair)
            if any(n > populations[col] for col, n in columns.items()):
                continue
            if any(hit > left for hit, left in zip(hits, counts, strict=True)):
                continue
            remaining[color] -= 1
            populations.subtract(columns)
            for i, hit in enumerate(hits):
                counts[i] -= hit
            if choose(depth + 1):
                return True
            remaining[color] += 1
            populations.update(columns)
            for i, hit in enumerate(hits):
                counts[i] += hit
        return False

    if choose(0):
        placements = []
        for i in range(4):
            signs = [0] * WIDTH
            for color, (low, high) in zip(assigned, first, strict=True):
                signs[high if color >> i & 1 else low] = 1 if color >> i & 1 else -1
            placements.append(tuple(signs))
        return tuple(placements)
    return None


def translated_middle(source, middle, target, columns, random):
    """Try relabellings within equal type classes and retain a dense legal lift."""
    buckets = defaultdict(list)
    for wire, types in enumerate(target):
        buckets[types].append(wire)
    best = ()
    for trial in range(128):
        available = {types: wires.copy() for types, wires in buckets.items()}
        if trial:
            for wires in available.values():
                random.shuffle(wires)
        order = [available[types].pop() for types in source]
        state = list(columns)
        layers = []
        for seed in middle:
            layer = []
            for a, b in seed:
                low, high = sorted((order[a], order[b]))
                order[a], order[b] = low, high
                if state[low] & ~state[high]:
                    layer.append((low, high))
                    state[low], state[high] = state[low] & state[high], state[low] | state[high]
            layers.append(tuple(layer))
        if tuple(sorted(map(len, layers))) > tuple(sorted(map(len, best))):
            best = tuple(layers)
        if min(map(len, best)) >= 8:
            break
    return best


@cache
def start_scopes(start):
    return single_sentinel_scopes(start)


def earlier_supports(prefix):
    """Test the earlier depth and count scopes and collect the tight nine-real supports."""
    supports = set()
    for signs in normalized_placements(prefix[0], WIDTH):
        gates, tracks, values = restriction_state(prefix, signs)
        if len(gates) < 3:
            return None
        if len(gates) == 3:
            supports.add(sum(1 << wire for wire, track in enumerate(tracks) if track in values))
    for end, scopes_for in enumerate((start_scopes, single_sentinel_scopes), start=2):
        mask = sum(BITS[edge] for edge in prefix[end])
        if any(not mask & scope for scope in scopes_for(prefix[:end])):
            return None
    return tuple(sorted(supports))


def audit(*, earlier=False):
    verify_profile()
    saved = tuple(saved_prefixes())
    starts = {case: prefix[:2] for case, prefix, source in saved if source == 'count witness'}
    random = Random(18412)
    matched = set()
    dense = set()
    after_counts = set()
    after_triples = set()
    if earlier:
        blocked, _ = catalogue(WIDTH)

    @cache
    def packed(start):
        return row_columns(WIDTH, fastcore.outputs(WIDTH, start))

    for case, prefix, source in saved:
        if (case, source) not in SEEDS:
            continue
        supports = tight_supports(prefix)
        core, _ = repeated_pair(supports)
        placements = tuple(supports[support] for support in core)
        start, middle = prefix[:2], prefix[2:]
        colors = Counter(sum((signs[a] == 0) << i for i, signs in enumerate(placements))
                         for a, _ in start[0])
        cut_two = typed_columns(start, placements)
        counts = replay_counts(tuple(zip(*placements, strict=True)), start)
        if replay_counts(cut_two, middle, initial_counts=counts) != (3,) * 4:
            raise ValueError('The seed does not have four structural bounds of three')

        successes = dense_successes = 0
        for other, target in starts.items():
            signs = find_placements(target, colors, cut_two, counts)
            if signs is None:
                continue
            routed = typed_columns(target, signs)
            if Counter(routed) != Counter(cut_two) or replay_counts(tuple(zip(*signs, strict=True)), target) != counts:
                raise ValueError('The cut-two type profile changed across starts')
            third, fourth = translated_middle(cut_two, middle, routed, packed(target), random)
            placed = (*target, third, fourth)
            real = []
            for placement in signs:
                gates, tracks, values = restriction_state(placed, placement)
                if len(gates) > 3:
                    raise ValueError('The transported preparation exceeds its comparison bound')
                real.append(sum(1 << wire for wire, track in enumerate(tracks) if track in values))
            if repeated_pair(real) is None:
                raise ValueError('The transported supports lost the obstruction')
            matched.add(other)
            successes += 1
            if min(len(third), len(fourth)) >= 8:
                dense.add(other)
                dense_successes += 1
                if earlier and (tight := earlier_supports(placed)) is not None:
                    after_counts.add(other)
                    if obstruction(blocked, tight) is None:
                        after_triples.add(other)
        print(f'{case} {source}: {successes} starts, {dense_successes} with a dense continuation')

    print(f'{len(matched)} starts overall, {len(dense)} with a dense continuation')
    if earlier:
        print(f'{len(after_counts)} starts with a dense continuation after the depth and count scopes')
        print(f'{len(after_triples)} starts with a dense continuation also passing the three-view lookup')


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--earlier', action='store_true',
                        help='check which exclusions survive the earlier depth, count and three-view tests')
    audit(earlier=parser.parse_args().earlier)
