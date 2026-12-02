"""Check signed prefix rewrites and the resulting next-layer requirements."""

from itertools import combinations

from prefix_compression import restriction_state, variable_tables


def ancestors(gates, width):
    """Include each gate itself in its dependency ancestors."""
    reaching = [0] * width
    result = []
    for index, (a, b) in enumerate(gates):
        previous = reaching[a] | reaching[b] | (1 << index)
        reaching[a] = reaching[b] = previous
        result.append(previous)
    return result


def partition(gates, width, first, last):
    """Isolate the dependency interval from first through last, inclusive."""
    previous = ancestors(gates, width)
    if not 0 <= first <= last < len(gates) or not previous[last] & (1 << first):
        raise ValueError('The interval endpoints must lie on a common dependency path')
    before, inside, after = [], [], []
    for index, gate in enumerate(gates):
        if not previous[last] & (1 << index):
            after.append(gate)
        elif previous[index] & (1 << first):
            inside.append(gate)
        else:
            before.append(gate)
    return tuple(before), tuple(inside), tuple(after)


def apply_gates(states, gates, columns):
    for a, b in gates:
        inverted = states & columns[a] & ~columns[b]
        distance = (1 << b) - (1 << a)
        moved = inverted << distance if distance > 0 else inverted >> -distance
        states = (states ^ inverted) | moved
    return states


def signed_rows(signs, columns):
    states = (1 << (1 << len(signs))) - 1
    for sign, column in zip(signs, columns, strict=True):
        if sign:
            states &= column if sign > 0 else ~column
    return states


def replace(gates, first, last, replacement, signed_inputs, columns):
    """Check that the replacement gives a subset at the end of this interval."""
    before, inside, after = partition(gates, len(columns), first, last)
    local = {wire for gate in inside for wire in gate}
    for a, b in replacement:
        if a == b or a not in local or b not in local:
            raise ValueError('A replacement comparison must use distinct interval tracks')
    source = apply_gates(signed_inputs, before, columns)
    target = apply_gates(source, inside, columns)
    if apply_gates(source, replacement, columns) & ~target:
        raise ValueError('The replacement produces a row outside the original image')
    return (*before, *replacement, *after)


def track_heights(gates, width):
    height = [0] * width
    for a, b in gates:
        height[a] = height[b] = 1 + max(height[a], height[b])
    return height


def next_scope(prefix, signs, rewrites):
    """Find physical next comparisons that can extend the rewritten prefix's height."""
    width = len(signs)
    gates, tracks, _ = restriction_state(prefix, signs)
    columns = variable_tables(width)
    signed_inputs = signed_rows(signs, columns)
    for first, last, replacement in rewrites:
        gates = replace(gates, first, last, replacement, signed_inputs, columns)
    height = track_heights(gates, width)
    if max(height) > len(prefix):
        raise ValueError('The rewritten prefix exceeds the original depth')
    image = apply_gates(signed_inputs, gates, columns)
    scope = set()
    for a, b in combinations(range(width), 2):
        u, v = tracks[a], tracks[b]
        if signs[u] or signs[v] or max(height[u], height[v]) < len(prefix):
            continue
        left, right = image & columns[u], image & columns[v]
        if left & ~right and right & ~left:
            scope.add((a, b))
    return frozenset(scope)


def main():
    from r0381_third_cover import single_sentinel_scopes
    from signed_fourth_cover import BITS

    # Four alternating paths, each of which can be prepared in two layers.
    prefix = (tuple((v, v + 1) for v in range(0, 18, 2)),
              tuple((v + 1, v + 2) for v in range(0, 16, 4)),
              tuple((v, v + 1) for v in range(0, 16, 4)))
    fourth = sum(BITS[edge] for edge in ((0, 5), (1, 12), (4, 9), (8, 13)))
    if any(not (ordinary & fourth) for ordinary in single_sentinel_scopes(prefix)):
        raise ValueError('The comparison control fails the original single-sentinel test')

    signs = (0,) * 17 + (1,)
    columns = variable_tables(len(signs))
    signed_inputs = signed_rows(signs, columns)
    gates, _, _ = restriction_state(prefix, signs)
    rewrites = []
    for v in range(0, 16, 4):
        first = gates.index((v + 2, v + 3))
        last = max(i for i, gate in enumerate(gates) if gate == (v, v + 1))
        replacement = ((v + 3, v + 2), (v, v + 3), (v + 1, v + 2))
        rewrites.append((first, last, replacement))
        gates = replace(gates, first, last, replacement, signed_inputs, columns)
    if max(track_heights(gates, len(signs))) != 2 or next_scope(prefix, signs, rewrites):
        raise ValueError('The separating control does not give a two-layer preparation')
    print('Four convex rewrites reduce the 17-wire prefix to two layers.')


if __name__ == '__main__':
    main()
