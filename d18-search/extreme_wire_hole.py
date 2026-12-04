"""Exclude extreme-wire restorations with whole matching layers unspecified."""

import argparse
import json
from functools import cache
from itertools import product
from pathlib import Path

from netsat import apply_layers, sorted_mask
from rank_activity import bit_positions


class StateLimit(Exception):
    pass


def layer_choices(width, layer):
    occupied = {wire for gate in layer for wire in gate}
    yield layer
    for wire in range(width):
        if wire not in occupied:
            yield (*layer, (wire, width))


def input_rows(layer, larger, smaller, register):
    """Invert one layer on comparable rows that differ on one wire."""
    rows = [(larger, smaller)]
    for a, b in layer:
        left, right = 1 << a, 1 << b
        if (larger & left and not larger & right) or (smaller & left and not smaller & right):
            return ()
        change_larger = left | right if bool(larger & left) != bool(larger & right) else 0
        change_smaller = left | right if bool(smaller & left) != bool(smaller & right) else 0
        if change_larger or change_smaller:
            rows.extend((high ^ change_larger, low ^ change_smaller) for high, low in tuple(rows)
                        if (high ^ change_larger) & register)
    return rows


def moves_right(before, after):
    lost, gained = before & ~after, after & ~before
    if lost.bit_count() != gained.bit_count():
        return False
    while lost:
        first_loss, first_gain = lost & -lost, gained & -gained
        if first_loss > first_gain:
            return False
        lost ^= first_loss
        gained ^= first_gain
    return True


def pair_moves_in_one_layer(before, after):
    """The common-layer test for a single comparable pair of input rows."""
    high, low = before
    next_high, next_low = after
    marker, next_marker = high ^ low, next_high ^ next_low
    swaps = ((marker & ~next_high, ~high & next_marker),
             (low & ~next_high, ~high & next_low),
             (low & next_marker, marker & next_low))
    return all(moves_right(lost, gained) for lost, gained in swaps)


def advance(matchings, states, limit):
    result = {}
    for matching in matchings:
        for state, path in states.items():
            rows = tuple((apply_layers((matching,), high), apply_layers((matching,), low))
                         for high, low in state)
            result.setdefault(rows, (*path, matching))
            if limit is not None and len(result) > limit:
                raise StateLimit
    return result


def rewind(width, matchings_for, states, limit, reachable):
    result = {}
    for state, path in states.items():
        for matching in matchings_for(state):
            choices = (tuple(pair for pair in input_rows(matching, high, low, 1 << width)
                             if reachable(i, *pair)) for i, (high, low) in enumerate(state))
            route = (matching, *path)
            for rows in product(*choices):
                result.setdefault(rows, route)
                if limit is not None and len(result) > limit:
                    raise StateLimit
    return result


def columns(width, state):
    words = tuple(word for row in state for word in row)
    return tuple(sum(1 << i for i, word in enumerate(words) if word >> wire & 1)
                 for wire in range(width))


def layer_between(source, target):
    """Find one standard matching taking all source columns to target columns."""
    losing = []
    gaining = []
    for wire, (before, after) in enumerate(zip(source, target)):
        if before == after:
            continue
        if before & after == after:
            losing.append(wire)
        elif before & after == before:
            gaining.append(wire)
        else:
            return None
    if len(losing) != len(gaining):
        return None
    mates = {
        a: tuple(b for b in gaining if a < b and source[a] & source[b] == target[a]
                 and source[a] | source[b] == target[b])
        for a in losing
    }
    occupied = {}

    def augment(a, visited):
        for b in mates[a]:
            if b in visited:
                continue
            visited.add(b)
            if b not in occupied or augment(occupied[b], visited):
                occupied[b] = a
                return True
        return False

    if not all(augment(a, set()) for a in sorted(losing, key=lambda a: len(mates[a]))):
        return None
    return tuple(sorted((a, b) for b, a in occupied.items()))


def adjacent_submatchings(edges):
    if not edges:
        yield ()
        return
    first, *rest = edges
    yield from adjacent_submatchings(rest)
    compatible = [wire for wire in rest if wire > first + 1]
    for matching in adjacent_submatchings(compatible):
        yield ((first, first + 1), *matching)


def penultimate_submatchings(width, state):
    masks = columns(width, state)
    mates = [sum(1 << b for b in range(a + 1, min(a + 4, width))
                 if masks[a] != masks[b] and masks[a] & masks[b] == masks[a])
             for a in range(width)]

    def match(available):
        if not available:
            yield ()
            return
        first = (available & -available).bit_length() - 1
        others = available ^ (1 << first)
        yield from match(others)
        for mate in bit_positions(mates[first] & others):
            for rest in match(others ^ (1 << mate)):
                yield ((first, mate), *rest)

    return match((1 << width) - 1)


def restore_with_hole(width, layers, hole, words, *, free_tail=0, state_limit=None, join_limit=None):
    """Check the supplied inputs for every matching in one hole and every contact schedule."""
    if free_tail not in (0, 1, 2) or not 0 <= hole < len(layers) - free_tail:
        raise ValueError('The unspecified layer must be in the network')
    words = tuple(words)
    if not words or len(set(words)) != len(words) or any(not 0 < row < 1 << width for row in words):
        raise ValueError('Use distinct nonzero words of the ordinary width')
    layers = tuple(tuple(map(tuple, layer)) for layer in layers)
    ordinary = layers[:len(layers) - free_tail]
    for layer in ordinary[:hole] + ordinary[hole + 1:]:
        wires = {wire for edge in layer for wire in edge}
        if len(wires) != 2 * len(layer) or any(not 0 <= a < b < width for a, b in layer):
            raise ValueError('The fixed layers must be standard ordinary matchings')
    initial = tuple((word | (1 << width), word) for word in words)
    final = tuple((sorted_mask(width + 1, word.bit_count() + 1),
                   sorted_mask(width + 1, word.bit_count())) for word in words)
    first = {initial: ()}
    last = {final: ()}
    try:
        for layer in ordinary[:hole]:
            first = advance(layer_choices(width, layer), first, state_limit)
        source_pairs = tuple(frozenset(state[i] for state in first) for i in range(len(words)))

        @cache
        def reachable(i, high, low):
            return any(moves_right(x, high) and moves_right(y, low) for x, y in source_pairs[i])

        @cache
        def joinable(i, high, low):
            return any(pair_moves_in_one_layer(before, (high, low)) for before in source_pairs[i])

        following = ordinary[hole + 1:]
        if free_tail:
            ranks = {width - word.bit_count() for word in words}
            edges = sorted((ranks | {rank - 1 for rank in ranks}) & set(range(width)))
            endings = tuple(adjacent_submatchings(edges))
            test = joinable if not following and free_tail == 1 else reachable
            last = rewind(width, lambda _: endings, last, state_limit, test)
        if free_tail == 2:
            test = joinable if not following else reachable
            last = rewind(width, lambda state: penultimate_submatchings(width + 1, state),
                          last, state_limit, test)
        for i, layer in enumerate(reversed(following), 1):
            choices = tuple(layer_choices(width, layer))
            test = joinable if i == len(following) else reachable
            last = rewind(width, lambda _: choices, last, state_limit, test)
    except StateLimit:
        return {'result': 'state limit'}
    sources = tuple((columns(width + 1, state), path) for state, path in sorted(first.items()))
    targets = tuple((columns(width + 1, state), path) for state, path in sorted(last.items()))
    sizes = {'source_states': len(sources), 'target_states': len(targets)}
    checks = 0
    for source, prefix in sources:
        for target, suffix in targets:
            if join_limit is not None and checks >= join_limit:
                return dict(sizes, result='join limit', checks=checks)
            checks += 1
            matching = layer_between(source, target)
            if matching is not None:
                extension = (*prefix, matching, *suffix)
                return dict(sizes, result='probes admit restoration', checks=checks, extension=extension)
    return dict(sizes, result='excluded', checks=checks)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('network', type=Path)
    parser.add_argument('--hole', required=True, type=int, help='one-based unspecified layer')
    parser.add_argument('--inputs', nargs='+', required=True, type=int)
    parser.add_argument('--dual', action='store_true')
    parser.add_argument('--free-tail', default=0, type=int, choices=(0, 1, 2),
                        help='also leave this many normalized final layers free')
    parser.add_argument('--state-limit', default=20_000, type=int)
    parser.add_argument('--join-limit', default=200_000, type=int)
    args = parser.parse_args()
    data = json.loads(args.network.read_text())
    width, layers = data['n'], data['layers']
    if args.dual:
        layers = [[(width - 1 - b, width - 1 - a) for a, b in layer] for layer in layers]
    result = restore_with_hole(width, layers, args.hole - 1, args.inputs, free_tail=args.free_tail,
                               state_limit=args.state_limit, join_limit=args.join_limit)
    print(json.dumps(result))


if __name__ == '__main__':
    main()
