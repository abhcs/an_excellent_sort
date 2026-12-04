"""Uniform rank-capacity obstructions for merging independent sorted runs."""

from argparse import ArgumentParser
from functools import cache
from itertools import combinations, combinations_with_replacement
import json
from pathlib import Path

from d17_fifth_intersection import edge_bits
from d17_fourth_compatibility import edges_in
from two_run_connectivity import component_masks


def rank_partner_interval(size, partner_size, excess):
    """Eligible positions, with excess equal to real width minus rank capacity."""
    trim = max(0, excess - partner_size)
    return range(trim, size - trim)


def rank_obstruction(run_sizes, remaining):
    """Check necessary first-matching conditions for a merger."""
    return _rank_obstruction(tuple(sorted(run_sizes)), remaining)


@cache
def _rank_obstruction(sizes, remaining):
    if len(sizes) < 2:
        return False
    if remaining < 1:
        return True
    total = sum(sizes)
    capacity = 1 << (remaining - 1)
    if total > 2 * capacity:
        # Group all runs into two lists and apply the two-run bound.
        return True

    excess = total - capacity
    mandatory = tuple(size for size in sizes if size <= excess)
    if len(mandatory) == len(sizes) and total % 2:
        return True

    for index, size in enumerate(mandatory):
        largest_other = sizes[-2] if index == len(sizes) - 1 else sizes[-1]
        if (largest_other < excess
                or not rank_partner_interval(largest_other, size, excess)):
            return True

    # For each initial segment of mandatory runs, use the nesting of
    # eligible positions in every potential partner run.
    demand = 0
    for index, size in enumerate(mandatory):
        demand += size
        if index + 1 < len(mandatory) and mandatory[index + 1] == size:
            continue
        supply = 0
        for destination, target_size in enumerate(sizes):
            if index == 0 and destination == 0:
                continue
            source = sizes[index - 1] if destination == index else size
            if rank_partner_interval(source, target_size, excess):
                supply += len(rank_partner_interval(target_size, source, excess))
        if demand > supply:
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


def _singleton_forbidden(real_width, prefix_depth, remaining):
    return (remaining >= 2 and real_width == 1 << remaining
            and prefix_depth < 2 * remaining - 1)


def obstruction(prefix, width, remaining):
    """Return a signed restriction whose component merger needs more depth."""
    first = prefix[0] if prefix else ()
    for signs in merger_placements(first, width, remaining):
        groups = component_masks(prefix, signs)
        sizes = tuple(group.bit_count() for group in groups)
        if (remaining == 5 and len(groups) > component_limit(signs, remaining)
                or rank_obstruction(sizes, remaining)
                or (1 in sizes and _singleton_forbidden(signs.count(0), len(prefix), remaining))):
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
        if groups in seen:
            continue
        seen.add(groups)
        minimum = len(groups) - component_limit(signs, remaining_after_next)
        if minimum > 0:
            scope = sum(bits[tuple(sorted((a, b)))] for left, right in combinations(groups, 2)
                        for a in edges_in(left) for b in edges_in(right))
            required[scope] = max(minimum, required.get(scope, 0))
        if _singleton_forbidden(signs.count(0), len(prefix) + 1, remaining_after_next):
            real_wires = sum(groups)
            for group in groups:
                if group.bit_count() != 1:
                    continue
                wire = group.bit_length() - 1
                scope = sum(bits[tuple(sorted((wire, mate)))]
                            for mate in edges_in(real_wires ^ group))
                required[scope] = max(1, required.get(scope, 0))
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
