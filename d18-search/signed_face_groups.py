"""Replay the depth-eight controls for groups of neighboring signed faces."""

from collections import Counter
from functools import cache
from hashlib import sha256
from itertools import combinations
import json

from isolated_pair_descent import COVER, HERE, WIDTH
from netsat import apply_layers, sorted_mask, verify_all
from ordinal_window_coupling import face_rows
from two_layer_cover import half_blind_family, type_step


def role_masks(face):
    return tuple(sum(1 << i for i, value in enumerate(face) if value == sign) for sign in (-1, 1))


def groups(faces, distance, same_weight=False):
    masks = tuple(map(role_masks, faces))
    free = set(range(len(faces)))
    while free:
        visit = [free.pop()]
        for i in visit:
            low, high = masks[i]
            near = [j for j in free if ((low ^ masks[j][0]) | (high ^ masks[j][1])).bit_count() <= distance
                    and (not same_weight or low.bit_count() == masks[j][0].bit_count())]
            free.difference_update(near)
            visit.extend(near)
        yield tuple(faces[i] for i in visit)


def fixed_pins(faces):
    return {i: column[0] for i, column in enumerate(zip(*faces))
            if column[0] and column.count(column[0]) == len(faces)}


def pin_matching(faces, active):
    """Find disjoint comparisons each fixing a previously varying wire."""
    real_masks = tuple(sum(1 << i for i in active if face[i] == 0) for face in faces)
    signs = {i: next((face[i] for face in faces if face[i]), 0) for i in active}
    partners = {i: 0 for i in active}
    for a, b in combinations(active, 2):
        pair = (1 << a) | (1 << b)
        if signs[a] and signs[a] == signs[b] and all(mask & pair != pair for mask in real_masks):
            partners[a] |= 1 << b
    needed = len(active) - 10

    @cache
    def choose(free, count):
        if count == 0:
            return ()
        if free.bit_count() < 2 * count:
            return None
        head = free & -free
        a = head.bit_length() - 1
        rest = free ^ head
        available = partners[a] & rest
        while available:
            bit = available & -available
            available ^= bit
            more = choose(rest ^ bit, count - 1)
            if more is not None:
                return ((a, bit.bit_length() - 1, signs[a]), *more)
        return choose(rest, count)

    return choose(sum(1 << i for i in active), needed)


def witness(faces, ten, twelve):
    pins = fixed_pins(faces)
    active = tuple(i for i in range(WIDTH) if i not in pins)
    count = len(active)
    if count <= 12:
        matching, network = (), twelve
    else:
        matching, network = pin_matching(faces, active), ten
        if matching is None:
            return count, None
    for a, b, sign in matching:
        pins[a if sign < 0 else b] = sign
    low = tuple(i for i in range(WIDTH) if pins.get(i) == -1)
    middle = tuple(i for i in range(WIDTH) if i not in pins)
    high = tuple(i for i in range(WIDTH) if pins.get(i) == 1)
    order = (*low, *middle, *high)
    position = {wire: rank for rank, wire in enumerate(order)}
    preparation = tuple(tuple(sorted((position[a], position[b]))) for a, b, _ in matching)
    for face in faces:
        routed = type_step(tuple(face[i] for i in order), preparation)
        if routed[:len(low)] != (-1,) * len(low) or routed[len(low) + len(middle):] != (1,) * len(high):
            raise ValueError('The preparation did not put the promised sentinels at the extremes')
    suffix = tuple(tuple((a + len(low), b + len(low)) for a, b in layer if b < len(middle))
                   for layer in network)
    return count, (order, ((preparation,) if matching else ()) + suffix)


def replay():
    ten = json.loads((HERE / 'results/ten-wire-four-pairs-depth-seven.json').read_text())['layers']
    source = json.loads((HERE / 'results/twelve-wire-six-layer-preparation.json').read_text())
    twelve = source['preparation'] + source['suffix']
    if len(ten) != 7 or len(twelve) != 8 or not verify_all(10, ten) or not verify_all(12, twelve):
        raise ValueError('The small sorter controls failed replay')
    raw = COVER.read_bytes()
    manifest = json.loads(COVER.with_suffix('.summary.json').read_text())
    starts = list(map(json.loads, raw.splitlines()))
    if len(starts) != 411 or sha256(raw).hexdigest() != manifest['sha256']:
        raise ValueError('The normalized eighteen-wire cover changed')

    rules = ((2, True), (2, False), (4, False), (6, False))
    unresolved = Counter()
    large_groups = Counter()
    same_sign_groups = 0
    for start in starts:
        layers = start['layers']
        faces = sorted({tuple(type_step(signs, layers[1]))
                        for signs in half_blind_family(WIDTH, layers).values()})
        if any(-1 in column and 1 in column for column in map(set, zip(*faces))):
            raise ValueError('One wire has both sentinel polarities')
        for rule in rules:
            has_unresolved = False
            for component in groups(faces, *rule):
                width, result = witness(component, ten, twelve)
                large_groups[rule] += width > 12
                same_sign_groups += rule[1]
                if result is None:
                    has_unresolved = True
                elif width > 12:
                    order, network = result
                    if any(apply_layers(network, row) != sorted_mask(WIDTH, row.bit_count())
                           for face in component for row in face_rows(tuple(face[i] for i in order))):
                        raise ValueError('The compressed group sorter failed a Boolean input')
            unresolved[rule] += has_unresolved
    expected = (0, 145, 201, 249)
    if (tuple(unresolved[rule] for rule in rules) != expected
            or (same_sign_groups, large_groups[(2, True)]) != (2830, 2)):
        raise ValueError('The neighboring-face census changed')
    print(f'All {same_sign_groups:,} same-sign groups across 411 starts have depth-eight controls.')
    for rule in rules[1:]:
        print(f'Distance at most {rule[0]} leaves at most {unresolved[rule]} starts outside the independent group controls.')


if __name__ == '__main__':
    replay()
