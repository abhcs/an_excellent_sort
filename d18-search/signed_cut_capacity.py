"""Join cut-support conditions from signed restrictions on ten and fourteen wires."""

from dataclasses import dataclass
from functools import lru_cache
import gzip
from itertools import combinations, islice, product
import json
from pathlib import Path

from early_fanin_descent import essential_inputs
from late_pair_acceptance import evaluate
from nine_wire_prefix_cover import COVER
from paired_routing import minimum_input_support, two_output_activities
from prefix_compression import restriction_state, variable_tables
from rank_activity import bit_positions, required_cover_search
from saturated_cut_capacity import next_eighteen_matching


WIDTH = 18
REALS = 14
WITNESSES = Path(__file__).with_name('results') / 'signed-cut-capacity-witnesses.json.gz'


@lru_cache(maxsize=12_000)
def support_count(column, width=REALS):
    return essential_inputs(column, variable_tables(width))


def signed_pair_views(first, reals=REALS):
    """Remove complete first pairs with ordered signs within each pair."""
    deleted = (WIDTH - reals) // 2
    for pairs in combinations(first, deleted):
        for signs in product(((-1, -1), (-1, 1), (1, 1)), repeat=deleted):
            kinds = [0] * WIDTH
            for (a, b), (lo, hi) in zip(pairs, signs, strict=True):
                kinds[a], kinds[b] = lo, hi
            yield tuple(kinds)


def valid_pair_view(first, signs):
    return (len(signs) == WIDTH and signs.count(0) in (10, 14)
            and all((signs[a], signs[b]) in ((0, 0), (-1, -1), (-1, 1), (1, 1)) for a, b in first))


@dataclass(frozen=True)
class MatchingDemands:
    required: int
    allowed: frozenset[tuple[int, int]]
    idle_one: frozenset[int]
    edge_one: frozenset[tuple[int, int]]
    edge_two: frozenset[tuple[int, int]]
    quota: bool


def projected_columns(prefix, kinds):
    _, tracks, functions = restriction_state(prefix, kinds)
    return tuple(functions.get(track) for track in tracks)


def comparison_counts(left, right, left_count, right_count, width):
    if left is not None and right is not None:
        return support_count(left & right, width), support_count(left | right, width)
    return tuple(size for size in (left_count, right_count) if size is not None)


def view_demands(prefix, kinds, remaining):
    """Compute the allowed next-layer activities of a signed projection."""
    if remaining not in (3, 4):
        raise ValueError('The signed cut check uses three or four remaining layers')
    width = kinds.count(0)
    if width not in (10, 14):
        raise ValueError('Expected ten or fourteen real inputs')
    physical = projected_columns(prefix, kinds)
    counts = tuple(support_count(col, width) if col is not None else None for col in physical)
    needed = minimum_input_support(width, remaining - 1)
    large = width if remaining == 3 else 10 if width == 14 else None
    span = (1 << remaining) - 1

    required = sum(1 << v for v, count in enumerate(counts) if count is not None and count < needed)
    idle_one = {v for v, count in enumerate(counts) if large is not None and count is not None and count >= large}
    allowed, one, two = set(), set(), set()
    for a in range(WIDTH):
        for b in range(a + 1, min(WIDTH, a + span + 1)):
            left, right = physical[a], physical[b]
            ca, cb = counts[a], counts[b]
            sizes = comparison_counts(left, right, ca, cb, width)
            if any(size < needed for size in sizes):
                continue
            edge = (a, b)
            allowed.add(edge)
            high = sum(size >= large for size in sizes) if large is not None else 0
            if high == 1:
                one.add(edge)
            elif high == 2:
                two.add(edge)
    return MatchingDemands(required, frozenset(allowed), frozenset(idle_one), frozenset(one), frozenset(two),
                           large is not None)


def accepts_matching(demands, matching, *, quotas=True):
    """Check a specific next matching against one of the view profiles."""
    busy = {wire for edge in matching for wire in edge}
    if demands.required & ~sum(1 << v for v in busy):
        return False
    if not set(matching) <= demands.allowed:
        return False
    if not quotas or not demands.quota:
        return True
    added = sum((edge in demands.edge_one) + 2 * (edge in demands.edge_two) for edge in matching)
    return len(demands.idle_one - busy) + added >= 2


def common_domains(profiles, span):
    allowed = {(a, b) for a in range(WIDTH) for b in range(a + 1, min(WIDTH, a + span + 1))}
    required = 0
    for profile in profiles:
        allowed.intersection_update(profile.allowed)
        required |= profile.required
    neighbors = [0] * WIDTH
    for a, b in allowed:
        neighbors[a] |= 1 << b
        neighbors[b] |= 1 << a
    return allowed, required, neighbors


def admits_common_matching(profiles, *, quotas=True):
    """Require one matching for all local demands, then test each quota inside it."""
    allowed, required, neighbors = common_domains(profiles, WIDTH - 1)
    cover = required_cover_search(neighbors, required)
    full = (1 << WIDTH) - 1
    if not cover(full):
        return False
    if quotas:
        for profile in profiles:
            if not profile.quota:
                continue
            one = [1 << v for v in profile.idle_one if not required >> v & 1]
            one.extend((1 << a) | (1 << b) for a, b in profile.edge_one & allowed)
            two = [(1 << a) | (1 << b) for a, b in profile.edge_two & allowed]
            if not two_output_activities(full, cover, one, two):
                return False
    return True


def covering_matching(profiles, span):
    """Return a matching that covers all required wires, if one exists."""
    _, required, neighbors = common_domains(profiles, span)
    extend = required_cover_search(neighbors, required)
    free = (1 << WIDTH) - 1
    if not extend(free):
        return None
    matching = []
    while free & required:
        wire = min(bit_positions(free & required), key=lambda v: (neighbors[v] & free).bit_count())
        rest = free ^ (1 << wire)
        mate = next(v for v in bit_positions(neighbors[wire] & rest) if extend(rest ^ (1 << v)))
        matching.append(tuple(sorted((wire, mate))))
        free = rest ^ (1 << mate)
    return tuple(sorted(matching))


def passes_local_support(prefix, kinds, remaining, matching):
    """Test an offered matching without building the whole local graph."""
    width = kinds.count(0)
    needed = minimum_input_support(width, remaining - 1)
    physical = projected_columns(prefix, kinds)
    counts = tuple(support_count(col, width) if col is not None else None for col in physical)
    busy = {v for edge in matching for v in edge}
    if any(v not in busy and count is not None and count < needed for v, count in enumerate(counts)):
        return False
    return all(all(size >= needed for size in comparison_counts(physical[a], physical[b], counts[a], counts[b], width))
               for a, b in matching)


def refine_local_requirements(prefix, remaining, views, *, seed_views=()):
    """Find a locally admissible matching or a set of views that excludes one."""
    learned = list(dict.fromkeys(tuple(kinds) for kinds in seed_views))
    profiles = [view_demands(prefix, kinds, remaining) for kinds in learned]
    seen = set(learned)
    views = tuple(dict.fromkeys(tuple(kinds) for kinds in views))
    for _ in range(len(views) + 1):
        matching = covering_matching(profiles, (1 << remaining) - 1)
        if matching is None:
            return None, tuple(learned)
        failed = next((kinds for kinds in views if kinds not in seen
                       and not passes_local_support(prefix, kinds, remaining, matching)), None)
        if failed is None:
            return matching, tuple(learned)
        profiles.append(view_demands(prefix, failed, remaining))
        learned.append(failed)
        seen.add(failed)
    raise ValueError('The refinement stopped making progress')


def check_controls():
    results = Path(__file__).with_name('results')
    for source in ('dobbelaere18-78-11.json', 'e18_4_d11.json'):
        network = json.loads((results / source).read_text())['layers']
        for remaining in (3, 4):
            prefix = network[:-remaining]
            actual = tuple(map(tuple, network[-remaining]))
            for width in (10, 14):
                for i, signs in enumerate(signed_pair_views(network[0], width)):
                    if width == 10 and i % 47:
                        continue
                    if not accepts_matching(view_demands(prefix, signs, remaining), actual):
                        raise ValueError(f'A signed view of {source} rejects its known next matching')


def semantic_supports(columns, variables):
    return tuple(sum(1 << i for i, mask in enumerate(variables)
                     if ((col & mask) >> (1 << i)) != (col & ~mask))
                 for col in columns)


def replay():
    with gzip.open(WITNESSES, 'rt') as stream:
        archive = json.load(stream)
    with gzip.open(WITNESSES.with_name('extreme-image-barrier.json.gz'), 'rt') as stream:
        source = json.load(stream)['witnesses']
    starts = {record['case_id']: record['layers'] for record in map(json.loads, COVER.read_bytes().splitlines())}
    variables = variable_tables(WIDTH)
    records = (*archive['joint'], *archive['mixed'], *archive['adaptive'])
    if len(records) != 115 or {record['case'] for record in records} != set(islice(source, len(records))):
        raise ValueError('The complete 115-prefix witness sample changed')
    wide_open = 0
    sizes = set()
    individually_open = 0
    for record in records:
        case, prefix = record['case'], record['layers']
        if len(prefix) != 6 or prefix[:5] != starts[case] + source[case]:
            raise ValueError('The six-layer prefix does not extend its archived five-layer prefix')
        sixth = prefix[5]
        if (any(not 0 <= a < b < WIDTH for a, b in sixth)
                or len({v for edge in sixth for v in edge}) != 2 * len(sixth)):
            raise ValueError('The saved sixth layer is not a matching')
        if any(not valid_pair_view(prefix[0], signs) for signs in record['signs']):
            raise ValueError('A view does not remove complete first pairs')
        demands = tuple(view_demands(prefix, signs, 4) for signs in record['signs'])
        separate = all(admits_common_matching((view,), quotas=False) for view in demands)
        if not separate:
            raise ValueError('A saved view excludes the seventh matching on its own')
        individually_open += separate
        if admits_common_matching(demands, quotas=False):
            raise ValueError('The combined view still admits a seventh matching')
        if any(not admits_common_matching(demands[:j] + demands[j + 1:], quotas=False)
               for j in range(len(demands))):
            raise ValueError('The saved obstruction is not inclusion-minimal')

        columns = evaluate(variables, prefix)
        supports = semantic_supports(columns, variables)
        wide_open += next_eighteen_matching(supports, 4, columns=columns, variables=variables)
        sizes.add(len(demands))

    example = archive['quota']
    prefix, signs = example['layers'], tuple(example['signs'])
    if len(prefix) != 7 or signs not in tuple(signed_pair_views(prefix[0])):
        raise ValueError('Invalid signed quota witness')
    demands = (view_demands(prefix, signs, 3),)
    if not admits_common_matching(demands, quotas=False) or admits_common_matching(demands):
        raise ValueError('The quota witness no longer separates the two tests')
    if wide_open != len(records):
        raise ValueError('The full-width comparison for the sample changed')

    print(f'Closed all four remaining layers of {len(records)} six-layer prefixes by joining signed views.')
    print(f'The minimal obstructions use {min(sizes)} to {max(sizes)} views. '
          f'Individual views alone leave {individually_open} of the prefixes open.')
    print(f'The full-width matching test leaves {wide_open} of the prefixes open.')
    print('The fourteen-real quota also separates the tests on a constructed seven-layer prefix.')
    check_controls()


if __name__ == '__main__':
    replay()
