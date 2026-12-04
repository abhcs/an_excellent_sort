"""Uniform rank-capacity obstructions for merging independent sorted runs."""

from argparse import ArgumentParser
from functools import cache
from itertools import combinations, combinations_with_replacement
import json
from pathlib import Path

from d17_fifth_intersection import edge_bits
from d17_fourth_compatibility import edges_in
from prefix_compression import restriction_state, structural_trace
from rank_activity import covers_required_wires
from two_layer_cover import type_step
from two_run_connectivity import component_masks


def rank_partner_interval(size, partner_size, excess):
    """Eligible positions, with excess equal to real width minus rank capacity."""
    trim = max(0, excess - partner_size)
    return range(trim, size - trim)


def minimum_first_crossings(a, b, remaining_after_first):
    """Bound first-layer crossings using two layers of rank capacity."""
    if remaining_after_first < 2:
        return 0
    a, b = max(a, b), min(a, b)
    capacity = 1 << (remaining_after_first - 1)
    excess = a + b - 2 * capacity
    if excess <= 0:
        return 0
    if a >= 2 * capacity:
        return b
    double_partners = max(0, b - 2 * (a - capacity + 1))
    minimum = max((excess + 1) // 2, excess - double_partners)
    if b >= capacity:
        minimum = max(minimum, (2 * excess + 2) // 3)
    return minimum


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


def first_crossing_cuts(prefix, width, remaining_after_first, *, real_widths=None):
    """Yield two-component restrictions and their first-layer crossing quotas."""
    if remaining_after_first < 2:
        return
    first = prefix[0] if prefix else ()
    limit = 1 << remaining_after_first
    widths = (width,) if real_widths is None else real_widths
    for signs in normalized_placements(first, width, tuple(r for r in widths if limit < r <= width)):
        groups = component_masks(prefix, signs)
        if len(groups) == 2:
            a, b = map(int.bit_count, groups)
            yield signs, groups, minimum_first_crossings(a, b, remaining_after_first)


def merger_placements(first, width, remaining):
    if remaining == 5:
        yield from normalized_placements(first, width, (17, 18, 13))
    yield from power_near_placements(first, width, remaining)


def component_limit(signs, remaining):
    return 3 if remaining == 5 and signs.count(0) == 13 else 2


def _singleton_forbidden(real_width, prefix_depth, remaining):
    return (remaining >= 2 and real_width == 1 << remaining
            and prefix_depth < 2 * remaining - 1)


def small_component_partner_domains(prefix, width, remaining):
    """Use the saturated singleton deadline to constrain a separated short run."""
    if remaining < 2:
        return {}
    power = 1 << remaining
    if width <= power or not _singleton_forbidden(power, len(prefix) + 1, remaining):
        return {}
    groups = component_masks(prefix, (0,) * width)
    if len(groups) != 2:
        return {}
    short, long = sorted(groups, key=int.bit_count)
    extra = width - power - short.bit_count() + 1
    if extra < 0:
        return {}
    if 2 * extra >= long.bit_count():
        return dict.fromkeys(edges_in(short), 0)

    partners = long
    if extra:
        for removed in combinations(edges_in(long), extra):
            for sign in (-1, 1):
                placement = [0] * width
                for wire in removed:
                    placement[wire] = sign
                _, tracks = structural_trace(prefix, placement)
                partners &= ~sum(1 << wire for wire, track in enumerate(tracks) if placement[track])
                if not partners:
                    return dict.fromkeys(edges_in(short), 0)
    return dict.fromkeys(edges_in(short), partners)


def singleton_states_before_two_layers(prefix, width, remaining):
    """Cache signed states and singleton positions two layers before the deadline."""
    if remaining < 2:
        return {}
    power = 1 << remaining
    if power > width or not _singleton_forbidden(power, len(prefix) + 2, remaining):
        return {}
    first = prefix[0] if prefix else ()
    states = {}
    for signs in normalized_placements(first, width, (power,)):
        singletons = sum(group for group in component_masks(prefix, signs) if group.bit_count() == 1)
        if singletons:
            _, tracks = structural_trace(prefix, signs)
            placed = tuple(signs[track] for track in tracks)
            states[placed] = states.get(placed, 0) | singletons
    return states


def projected_singleton_domains(states, first_matching):
    """Return mandatory final-window partners without enumerating the second matching."""
    mates = {wire: mate for a, b in first_matching for wire, mate in ((a, b), (b, a))}
    domains = {}
    for placed, singletons in states.items():
        after = type_step(placed, first_matching)
        reals = sum(1 << wire for wire, sign in enumerate(after) if not sign)
        for wire in edges_in(singletons):
            mate = mates.get(wire)
            if mate is not None and not placed[mate]:
                continue
            routed = wire if not after[wire] else mate
            partners = reals ^ (1 << routed)
            domains[routed] = domains.get(routed, partners) & partners
    return domains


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


@cache
def _weight_rows(width):
    """Boolean input assignments of each weight as bitsets."""
    rows = [1]
    for variable in range(width):
        shift = 1 << variable
        rows = tuple(low | (high << shift) for low, high in zip((*rows, 0), (0, *rows)))
    return rows


def _local_ranks(column, weights, size):
    """Exact local rank endpoints from full signed input weights."""
    low = next(rank for rank, rows in enumerate(reversed(weights[:-1])) if rows & ~column)
    high = size - next(weight for weight, rows in enumerate(weights) if rows & column)
    return low, high


def _cross_rank_fit(left, right, a, b, capacity):
    low_a, high_a = left
    low_b, high_b = right
    min_width = high_a + high_b - min(low_a, low_b) + 1
    max_width = max(high_a + b, high_b + a) - low_a - low_b
    return max(min_width, max_width) <= capacity


def two_component_crossing_domains(prefix, width, remaining):
    """Intersect required first-suffix partners across the signed two-component cuts."""
    domains = {}
    placements = []
    if remaining < 2:
        return domains, placements
    capacity = 1 << (remaining - 1)
    first = prefix[0] if prefix else ()
    for signs in power_near_placements(first, width, remaining):
        groups = component_masks(prefix, signs)
        if len(groups) != 2:
            continue
        short, long = sorted(groups, key=int.bit_count)
        a, b = long.bit_count(), short.bit_count()
        weights = _weight_rows(a + b)
        _, tracks, functions = restriction_state(prefix, signs)
        longer = {x: _local_ranks(functions[tracks[x]], weights, a) for x in edges_in(long)}
        narrowed = False
        for y in edges_in(short):
            right = _local_ranks(functions[tracks[y]], weights, b)
            partners = sum(1 << x for x, left in longer.items()
                           if _cross_rank_fit(left, right, a, b, capacity))
            before = domains.get(y)
            after = partners if before is None else before & partners
            if before != after:
                domains[y] = after
                narrowed = True
        if narrowed:
            placements.append((signs, groups))
    return domains, placements


def crossing_domains_feasible(width, domains):
    """Test for a physical matching satisfying all mandatory partner domains."""
    if not domains:
        return True
    universal = (1 << width) - 1
    neighbors = [0] * width
    for a, b in combinations(range(width), 2):
        if domains.get(a, universal) & (1 << b) and domains.get(b, universal) & (1 << a):
            neighbors[a] |= 1 << b
            neighbors[b] |= 1 << a
    return covers_required_wires(neighbors, sum(1 << wire for wire in domains))


def _can_supply_columns(columns, acceptable, target):
    """Can a matching produce at least target acceptable output columns?"""
    current = tuple(map(acceptable, columns))
    deficit = target - sum(current)
    if deficit <= 0:
        return True

    gains = [[] for _ in columns]
    usable = 0
    for (a, left), (b, right) in combinations(enumerate(columns), 2):
        gain = acceptable(left & right) + acceptable(left | right) - current[a] - current[b]
        if gain > 0:
            gains[a].append((1 << b, gain))
            usable |= (1 << a) | (1 << b)

    @cache
    def maximize(free):
        if not free:
            return 0
        first = free & -free
        rest = free ^ first
        best = maximize(rest)
        for mate, gain in gains[first.bit_length() - 1]:
            if rest & mate:
                best = max(best, gain + maximize(rest ^ mate))
        return best

    return maximize(usable) >= deficit


def _preparable_split(prefix, signs, groups, capacity):
    short, long = sorted(groups, key=int.bit_count)
    a, b = long.bit_count(), short.bit_count()
    weights = _weight_rows(a + b)
    _, tracks, functions = restriction_state(prefix, signs)
    shorter = tuple(functions[tracks[y]] for y in edges_in(short))
    longer = tuple(functions[tracks[x]] for x in edges_in(long))

    trim = a - capacity
    if trim:
        low, high = weights[trim], weights[a + b - trim]

        def in_band(column):
            return not (column & low or high & ~column)

        if not _can_supply_columns(longer, in_band, b):
            return False

    def fixed_rank(size, columns):
        @cache
        def acceptable(column):
            lo, hi = _local_ranks(column, weights, size)
            return lo == hi

        forced = a + b - 2 * capacity + 2
        return _can_supply_columns(columns, acceptable, min(size, forced))

    return fixed_rank(b, shorter) and (a != b or fixed_rank(a, longer))


def _crossing_edges(bits, left, right):
    return sum(bits[tuple(sorted((a, b)))] for a in edges_in(left) for b in edges_in(right))


def _two_run_sixth_scopes(prefix, width, remaining):
    if width == 18 and len(prefix) == 5 and remaining == 4:
        from effective_rank_prefix import two_run_effective_scopes

        return two_run_effective_scopes(width, prefix[:2], prefix[2:], remaining)
    return {}


def crossing_requirements(prefix, width, remaining_after_next):
    """For each scope, require this many comparisons in the next layer."""
    if remaining_after_next < 2:
        return {}
    bits = edge_bits(width)
    required = {}
    for _, (left, right), minimum in first_crossing_cuts(prefix, width, remaining_after_next):
        scope = _crossing_edges(bits, left, right)
        required[scope] = max(minimum, required.get(scope, 0))
    for wire, partners in small_component_partner_domains(prefix, width, remaining_after_next).items():
        scope = _crossing_edges(bits, 1 << wire, partners)
        required[scope] = max(1, required.get(scope, 0))
    for edges, minimum in _two_run_sixth_scopes(prefix, width, remaining_after_next).items():
        scope = sum(bits[edge] for edge in edges)
        required[scope] = max(minimum, required.get(scope, 0))
    seen = set()
    first = prefix[0] if prefix else ()
    power = 1 << remaining_after_next
    for signs in merger_placements(first, width, remaining_after_next):
        groups = component_masks(prefix, signs)
        reals = signs.count(0)
        singleton_required = _singleton_forbidden(reals, len(prefix) + 1, remaining_after_next)
        if (len(groups) == 2 and reals in (power - 1, power)
                and not (singleton_required and any(group.bit_count() == 1 for group in groups))):
            left, right = groups
            scope = _crossing_edges(bits, left, right)
            if scope not in required and not _preparable_split(prefix, signs, groups, power // 2):
                required[scope] = 1
        if groups in seen:
            continue
        seen.add(groups)
        minimum = len(groups) - component_limit(signs, remaining_after_next)
        if minimum > 0:
            scope = sum(_crossing_edges(bits, left, right) for left, right in combinations(groups, 2))
            required[scope] = max(minimum, required.get(scope, 0))
        if singleton_required:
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
    parser.add_argument('--project-two-run-ranks', action='store_true',
                        help='project rank obligations across the two layers ahead of this cut')
    args = parser.parse_args()
    if args.width < 1 or args.remaining < 2:
        parser.error('Expected a positive width and at least two suffix layers')
    raw = json.loads(args.prefix.read_bytes())
    prefix = raw['layers'] if isinstance(raw, dict) else raw
    if args.project_two_run_ranks:
        from two_run_rank_projection import RankProjection, first_activity_feasible, rank_probes

        edges = tuple(combinations(range(args.width), 2))
        probes = rank_probes(args.width, prefix[:2], prefix[2:], args.remaining)
        supported, required = RankProjection(args.width, probes, edges).first_activity_domains()
        print(json.dumps(dict(probes=len(probes), available_edges=supported,
                              required_wires=sorted(required),
                              feasible=first_activity_feasible(args.width, supported, required))))
        return
    if prefix:
        bits = edge_bits(args.width)
        chosen = sum(bits[tuple(sorted(edge))] for edge in prefix[-1])
        for signs, groups, minimum in first_crossing_cuts(prefix[:-1], args.width, args.remaining):
            actual = (chosen & _crossing_edges(bits, *groups)).bit_count()
            if actual < minimum:
                print(json.dumps(dict(signs=signs, components=[tuple(edges_in(group)) for group in groups],
                                      crossings=actual, required_crossings=minimum)))
                return
        for wire, partners in small_component_partner_domains(prefix[:-1], args.width, args.remaining).items():
            if not chosen & _crossing_edges(bits, 1 << wire, partners):
                print(json.dumps(dict(short_component_wire=wire, allowed_partners=tuple(edges_in(partners)))))
                return
        for scope, minimum in _two_run_sixth_scopes(prefix[:-1], args.width, args.remaining).items():
            actual = (chosen & sum(bits[edge] for edge in scope)).bit_count()
            if actual < minimum:
                print(json.dumps(dict(effective_scope=sorted(scope), effective_comparisons=actual,
                                      required_effective_comparisons=minimum)))
                return
        if len(prefix) >= 2:
            states = singleton_states_before_two_layers(prefix[:-2], args.width, args.remaining)
            for wire, partners in projected_singleton_domains(states, prefix[-2]).items():
                if not chosen & _crossing_edges(bits, 1 << wire, partners):
                    print(json.dumps(dict(routed_singleton=wire, allowed_partners=tuple(edges_in(partners)))))
                    return
        if args.width == 18 and len(prefix) == 6 and args.remaining == 4:
            from two_run_rank_projection import RankProjection, rank_probes

            probes = rank_probes(args.width, prefix[:2], prefix[2:-1], args.remaining)
            domains = RankProjection(args.width, probes, prefix[-1]).next_domains(prefix[-1])
            if not crossing_domains_feasible(args.width, domains):
                print(json.dumps(dict(rank_probe_partner_failure={wire: tuple(edges_in(mask))
                                                                 for wire, mask in domains.items()})))
                return
    witness = obstruction(prefix, args.width, args.remaining)
    if witness is None:
        domains, placements = two_component_crossing_domains(prefix, args.width, args.remaining)
        if not crossing_domains_feasible(args.width, domains):
            print(json.dumps(dict(required_partners={v: tuple(edges_in(mask))
                                                      for v, mask in domains.items()},
                                  incompatible_restrictions=placements)))
            return
        print('No obstruction in the checked restricted widths.')
        return
    signs, groups = witness
    print(json.dumps(dict(signs=signs, components=[tuple(edges_in(group)) for group in groups])))


if __name__ == '__main__':
    main()
