"""Uniform rank-capacity obstructions for merging independent sorted runs."""

from argparse import ArgumentParser
from itertools import combinations, combinations_with_replacement
import json
from pathlib import Path

from d17_fifth_intersection import edge_bits
from d17_fourth_compatibility import edges_in
from two_run_connectivity import component_masks


def rank_obstruction(run_sizes, remaining):
    """Check a necessary first-matching condition for a merger."""
    sizes = sorted(run_sizes)
    if len(sizes) < 2:
        return False
    if remaining < 1:
        return True
    total = sum(sizes)
    capacity = 1 << (remaining - 1)
    if total > 2 * capacity:
        # Group all runs into two lists and apply the two-run bound.
        return True

    largest = sizes[-1]
    mandatory = total - capacity
    if largest <= mandatory and (total % 2 or sizes[-2] < mandatory):
        # All wires need comparison. Even an end of the largest run
        # needs a partner in a run of size at least mandatory.
        return True
    if largest < capacity:
        return False

    # All other runs must compare into the largest. Their partner
    # intervals are nested in increasing order of run size.
    outside = total - largest
    demand = 0
    for size in sizes[:-1]:
        demand += size
        first = max(0, total - size - capacity)
        last = min(largest - 1, capacity - (outside - size) - 1)
        if demand > max(0, last - first + 1):
            return True
    return False


def normalized_placements(first, width, real_widths):
    """Enumerate signed restrictions up to exchanges in the first matching."""
    used = {wire for edge in first for wire in edge}
    blocks = [*first, *((wire,) for wire in range(width) if wire not in used)]
    options = [tuple(combinations_with_replacement((-1, 0, 1), len(block))) for block in blocks]
    suffix = [width]
    for block in blocks:
        suffix.append(suffix[-1] - len(block))
    signs = [0] * width

    def choose(i, reals):
        if not 0 <= reals <= suffix[i]:
            return
        if i == len(blocks):
            yield tuple(signs)
            return
        for types in options[i]:
            for wire, sign in zip(blocks[i], types, strict=True):
                signs[wire] = sign
            yield from choose(i + 1, reals - types.count(0))

    # Normalizing the types on a first-layer pair preserves its
    # output, up to renaming the arbitrary real inputs.
    for reals in real_widths:
        yield from choose(0, reals)


def power_near_placements(first, width, remaining):
    """Signed restrictions at the two widths with the uniform merger bound."""
    if remaining >= 2:
        power = 1 << remaining
        yield from normalized_placements(first, width, (power - 1, power))


def merger_placements(first, width, remaining):
    if remaining == 5:
        yield from normalized_placements(first, width, (17, 18, 13))
    yield from power_near_placements(first, width, remaining)


def component_limit(signs, remaining):
    return 3 if remaining == 5 and signs.count(0) == 13 else 2


def obstruction(prefix, width, remaining):
    """Return a signed restriction whose component merger needs more depth."""
    first = prefix[0] if prefix else ()
    for signs in merger_placements(first, width, remaining):
        groups = component_masks(prefix, signs)
        if (remaining == 5 and len(groups) > component_limit(signs, remaining)
                or rank_obstruction((group.bit_count() for group in groups), remaining)):
            return signs, groups
    return None


def crossing_requirements(prefix, width, remaining_after_next):
    """For each scope, require this many cross-component gates in the next layer."""
    bits = edge_bits(width)
    required = {}
    seen = set()
    first = prefix[0] if prefix else ()
    for signs in merger_placements(first, width, remaining_after_next):
        groups = component_masks(prefix, signs)
        minimum = len(groups) - component_limit(signs, remaining_after_next)
        if minimum <= 0 or groups in seen:
            continue
        seen.add(groups)
        scope = sum(bits[tuple(sorted((a, b)))] for left, right in combinations(groups, 2)
                    for a in edges_in(left) for b in edges_in(right))
        required[scope] = max(minimum, required.get(scope, 0))
    return required


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('prefix', type=Path)
    parser.add_argument('--width', type=int, required=True)
    parser.add_argument('--remaining', type=int, required=True)
    args = parser.parse_args()
    if args.width < 1 or args.remaining < 2:
        parser.error('Expected a positive width and at least two suffix layers')
    raw = json.loads(args.prefix.read_bytes())
    prefix = raw['layers'] if isinstance(raw, dict) else raw
    witness = obstruction(prefix, args.width, args.remaining)
    if witness is None:
        print('No obstruction in the checked restricted widths.')
        return
    signs, groups = witness
    print(json.dumps(dict(signs=signs, components=[tuple(edges_in(group)) for group in groups])))


if __name__ == '__main__':
    main()
