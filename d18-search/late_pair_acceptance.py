"""Screen late isolated-pair suffixes by the maximal chains they accept."""

from argparse import ArgumentParser
from collections import Counter
from itertools import chain, combinations
from random import Random

from extreme_wire_lift import compare, inversion
from isolated_pair_descent import TWO_RUN_MERGER
from prefix_compression import variable_tables
from rank_activity import bit_positions, rank_columns
from three_layer_endings import find_ending
from two_layer_profiles import accepted_inputs


PAIR = (14, 15)
RUN = (*range(14), 16)
WIDTH = len(RUN) + len(PAIR)
WORDS = 1 << len(RUN)
FULL = (1 << WORDS) - 1
VARIABLES = variable_tables(len(RUN))
MERGER_WORDS = tuple(sum(1 << v for v in (*RUN[i:], *PAIR[j:]))
                     for i in range(len(RUN) + 1) for j in range(len(PAIR) + 1))
MERGER_COLUMNS = tuple(sum(((word >> v) & 1) << i for i, word in enumerate(MERGER_WORDS))
                       for v in range(WIDTH))

CONTROL = (
    ((1, 15), (2, 12), (4, 9), (6, 14)),
    ((2, 6), (5, 11), (7, 15), (10, 14)),
    ((0, 2), (1, 5), (3, 7), (4, 6), (8, 10), (9, 13), (11, 15), (12, 14)),
    ((1, 3), (2, 8), (5, 7), (9, 11), (13, 15), (14, 16)),
    tuple((a, a + 1) for a in range(1, 16, 2)),
)


def weight_masks():
    by_weight = [0] * (len(RUN) + 1)
    for word in range(WORDS):
        by_weight[word.bit_count()] |= 1 << word
    return tuple(by_weight)


def evaluate(columns, suffix):
    columns = list(columns)
    for layer in suffix:
        for a, b in layer:
            compare(columns, a, b)
    return columns


def accepted_ordinary(suffix, pair=PAIR):
    """Words of the ordinary wires accepted with all three pair states."""
    run = (wire for wire in range(WIDTH) if wire not in pair)
    baseline = dict(zip(run, VARIABLES, strict=True))
    bad = 0
    for lo, hi in ((0, 0), (0, FULL), (FULL, FULL)):
        inputs = baseline | {pair[0]: lo, pair[1]: hi}
        bad |= inversion(evaluate((inputs[v] for v in range(WIDTH)), suffix))
    return FULL ^ bad


def maximal_chain_rows(image, variables=VARIABLES):
    """Keep words on some increasing path from all zero to all one."""
    up = rising = image & 1
    down = falling = image & (1 << ((1 << len(variables)) - 1))
    for _ in variables:
        next_rise = next_fall = 0
        for wire, ones in enumerate(variables):
            step = 1 << wire
            next_rise |= (rising & ~ones) << step
            next_fall |= (falling & ones) >> step
        rising = image & next_rise
        falling = image & next_fall
        up |= rising
        down |= falling
    return up & down


def score(image, weights):
    leaves = []
    for variable in VARIABLES:
        one, zero = image & variable, image & ~variable
        a = next(k for k, words in enumerate(weights) if words & one)
        b = next(k for k, words in enumerate(reversed(weights)) if words & zero)
        leaves.append(a * b)
    return max(leaves), sum(max(0, count - 32) for count in leaves), -image.bit_count()


def has_required_contacts(suffix, pair=PAIR):
    first = tuple(set(edge) for edge in suffix[0] if len(set(edge).intersection(pair)) == 1)
    if len(first) != 2:
        return False
    outside = set(range(WIDTH)) - first[0] - first[1]
    return all(any(set(edge) & group and set(edge) & outside for edge in suffix[1]) for group in first)


def check_control():
    if not has_required_contacts(CONTROL) or inversion(evaluate(MERGER_COLUMNS, CONTROL)):
        raise ValueError('The control is not a five-layer merger with the required contacts')
    image = accepted_ordinary(CONTROL)
    words = set(bit_positions(image))
    accepted = accepted_inputs(WIDTH, CONTROL)
    independently = set()
    pair_states = (0, 1 << PAIR[1], sum(1 << v for v in PAIR))
    for ordinary in range(WORDS):
        lifted = sum(((ordinary >> i) & 1) << v for i, v in enumerate(RUN))
        if all((lifted | state) in accepted for state in pair_states):
            independently.add(ordinary)
    if words != independently:
        raise ValueError('Forward and backward acceptance disagree')
    kept = maximal_chain_rows(image)
    up = {0}
    down = {WORDS - 1}
    for word in sorted(words, key=int.bit_count):
        if any(word ^ (1 << v) in up for v in bit_positions(word)):
            up.add(word)
    for word in sorted(words, key=int.bit_count, reverse=True):
        if any(word ^ (1 << v) in down for v in bit_positions((WORDS - 1) ^ word)):
            down.add(word)
    if set(bit_positions(kept)) != up & down:
        raise ValueError('Maximal-chain checks disagree')
    weights = weight_masks()
    if (len(words), kept.bit_count(), score(image, weights)[0], score(kept, weights)[0]) != (232, 124, 21, 63):
        raise ValueError('The control has a different rank profile')
    columns, interval, _ = rank_columns(len(RUN), up & down)
    if interval(columns[RUN.index(6)]) != (6, 6):
        raise ValueError('The control no longer fixes rank six on wire six')
    if not find_ending(len(RUN), words, full_image=False).excludes:
        raise ValueError('The raw acceptance control has an open three-layer check')
    print('Control verified. Its 232 accepted words have 124 on maximal chains. The leaf bound rises from 21 to 63.')


def mutations(suffix):
    for i, layer in enumerate(suffix):
        for removed in (None, *layer):
            rest = tuple(edge for edge in layer if edge != removed)
            idle = sorted(set(range(WIDTH)) - {wire for edge in rest for wire in edge})
            for added in chain((None,), combinations(idle, 2)):
                if added != removed:
                    revised = rest if added is None else (*rest, added)
                    yield (*suffix[:i], tuple(sorted(revised)), *suffix[i + 1:])
        for (a, b), (c, d) in combinations(layer, 2):
            rest = tuple(edge for edge in layer if edge not in ((a, b), (c, d)))
            for edges in (((a, c), (b, d)), ((a, d), (b, c))):
                revised = (*rest, *(tuple(sorted(edge)) for edge in edges))
                yield (*suffix[:i], tuple(sorted(revised)), *suffix[i + 1:])


def probe(order, rounds, beam):
    weights = weight_masks()
    rng = Random(435877)
    seen = set()
    by_bound = Counter()
    current = [tuple(tuple(sorted(layer)) for layer in
                     ((*TWO_RUN_MERGER[0], (wire, PAIR[1])), *TWO_RUN_MERGER[1:])) for wire in (0, 1, 3)]
    for level in range(rounds):
        pool = []
        for merger in current:
            for suffix in chain((merger,), mutations(merger)):
                if suffix in seen:
                    continue
                seen.add(suffix)
                if not has_required_contacts(suffix) or inversion(evaluate(MERGER_COLUMNS, suffix)):
                    continue
                image = accepted_ordinary(suffix)
                raw, trimmed = score(image, weights), score(maximal_chain_rows(image), weights)
                by_bound[raw[0], trimmed[0]] += 1
                pool.append((raw if order == 'raw' else trimmed, rng.random(), suffix))
        current = [row[2] for row in sorted(pool)[:beam]]
        print(f'Round {level + 1}. Checked {sum(by_bound.values()):,} mergers so far.', flush=True)
    print(f'Inspected {len(seen):,} distinct suffixes.')
    print('Raw and chain-trimmed leaf bounds below or equal to 32',
          sum(n for (raw, _), n in by_bound.items() if raw <= 32),
          sum(n for (_, trimmed), n in by_bound.items() if trimmed <= 32))
    print('Smallest chain-trimmed leaf bound', min(trimmed for _, trimmed in by_bound))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--order', choices=('raw', 'chain'))
    parser.add_argument('--rounds', type=int, default=6)
    parser.add_argument('--beam', type=int, default=24)
    args = parser.parse_args()
    if args.rounds < 1 or args.beam < 1:
        parser.error('Rounds and beam width must be positive')
    check_control()
    if args.order:
        probe(args.order, args.rounds, args.beam)
