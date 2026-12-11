"""Constrain the next wide matching with depth bounds on signed restrictions."""

from collections import Counter
from functools import cache
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from random import Random

from isolated_pair_descent import CONTROL_NETWORKS, COVER, WIDTH
from netsat import verify_all
from prefix_compression import restriction_state, structural_trace
from rank_activity import bit_positions


def track_depths(width, gates):
    """Earliest comparator depth on each track in the given gate order."""
    depths = [0] * width
    for a, b in gates:
        depths[a] = depths[b] = 1 + max(depths[a], depths[b])
    return depths


def critical_options(prefix, signs, minimum):
    """Return the projected depth and the required next edge scope, if tight."""
    retained, tracks, functions = restriction_state(prefix, signs)
    depths = track_depths(len(signs), retained)
    depth = max(depths)
    if depth != minimum:
        return depth, None

    options = set()
    for a, b in combinations(range(len(signs)), 2):
        x, y = tracks[a], tracks[b]
        if signs[x] or signs[y] or max(depths[x], depths[y]) != minimum:
            continue
        left, right = functions[x], functions[y]
        if left & ~right and right & ~left:
            options.add((a, b))
    return depth, frozenset(options)


def signed_scopes(prefix, placements, minimum, *, structural_screen=False):
    """Return one early contradiction or the scopes shared by the next matching."""
    scopes = {}
    for signs in placements:
        if structural_screen:
            gates, _ = structural_trace(prefix, signs)
            if max(track_depths(len(signs), gates)) > minimum:
                continue
        depth, options = critical_options(prefix, signs, minimum)
        if depth < minimum or options == frozenset():
            return signs, {}
        if options is not None:
            scopes.setdefault(options, signs)
    # A narrower scope implies any scope containing it.
    minimal = {}
    for scope in sorted(scopes, key=lambda edges: (len(edges), tuple(sorted(edges)))):
        if not any(other <= scope for other in minimal):
            minimal[scope] = scopes[scope]
    return None, minimal


def singleton_placements(width):
    return tuple(tuple(sign if i == wire else 0 for i in range(width))
                 for wire in range(width) for sign in (-1, 1))


def count_perfect_next(width, prefix, scopes):
    """Count active perfect matchings with and without the shared requirements."""
    _, tracks, functions = restriction_state(prefix, (0,) * width)
    neighbors = [0] * width
    covered = {}
    for a, b in combinations(range(width), 2):
        if functions[tracks[a]] & ~functions[tracks[b]]:
            neighbors[a] |= 1 << b
            covered[a, b] = sum(1 << i for i, scope in enumerate(scopes) if (a, b) in scope)

    @cache
    def count(free, pending):
        if not free:
            return int(not pending)
        first = free & -free
        a = first.bit_length() - 1
        rest = free ^ first
        return sum(count(rest ^ (1 << b), pending & ~covered[a, b])
                   for b in bit_positions(rest & neighbors[a]))

    full = (1 << width) - 1
    total = count(full, 0)
    admissible = count(full, (1 << len(scopes)) - 1)
    count.cache_clear()
    return total, admissible


def check_controls():
    directory = Path(__file__).resolve().parents[1]
    networks = (*CONTROL_NETWORKS, 'd18-search/results/dobbelaere18-78-11.json')
    for name in networks:
        layers = json.loads((directory / name).read_text())['layers']
        width = max(v for layer in layers for edge in layer for v in edge) + 1
        if not verify_all(width, layers):
            raise ValueError(f'The control {name} does not sort')
        lower_bound = 9 if width == 17 else 10
        placements = singleton_placements(width)
        for cut, next_layer in enumerate(layers):
            minimum = lower_bound - (len(layers) - cut)
            if minimum < 0:
                continue
            rejected, scopes = signed_scopes(layers[:cut], placements, minimum)
            matching = set(map(tuple, next_layer))
            if rejected is not None or any(scope.isdisjoint(matching) for scope in scopes):
                raise ValueError(f'A signed depth scope rejected control {name} at cut {cut}')


def sample_matching(rng, size):
    wires = list(range(WIDTH))
    rng.shuffle(wires)
    return tuple(tuple(sorted(edge)) for edge in zip(wires[:2 * size:2], wires[1:2 * size:2], strict=True))


def sample_signed_placements():
    rng = Random(161)
    placements = set()
    while len(placements) < 2048:
        signs = [0] * WIDTH
        for wire in rng.sample(range(WIDTH), 5):
            signs[wire] = rng.choice((-1, 1))
        placements.add(tuple(signs))
    return tuple(sorted(placements))


def check_cover_sample(placements, lower_bound, cut, seed, draws, *, count_perfect=False):
    raw = COVER.read_bytes()
    manifest = json.loads(COVER.with_suffix('.summary.json').read_text())
    records = tuple(map(json.loads, raw.splitlines()))
    if len(records) != 411 or sha256(raw).hexdigest() != manifest['sha256']:
        raise ValueError('The two-layer cover changed')
    rng = Random(seed)
    stats = Counter()
    minimum = lower_bound - (10 - cut)
    for index, row in enumerate(records):
        prefix = tuple(tuple(map(tuple, layer)) for layer in row['layers'])
        for _ in range(cut - 2):
            prefix += (sample_matching(rng, 9 if cut > 3 or index % 3 == 0 else 8),)
        rejected, scopes = signed_scopes(prefix, placements, minimum, structural_screen=True)
        if rejected is not None:
            stats['rejected prefix'] += 1
            continue
        stats['prefix with scopes'] += bool(scopes)
        if count_perfect:
            total, admissible = count_perfect_next(WIDTH, prefix, scopes)
            stats['active perfect'] += total
            stats['rejected perfect'] += total - admissible
            stats['affected perfect families'] += admissible < total
        for size in (6, 7, 8, 9):
            for _ in range(draws):
                matching = set(sample_matching(rng, size))
                failed = next((s for scope, s in scopes.items() if scope.isdisjoint(matching)), None)
                if failed is not None:
                    stats[size] += 1
                    projected, _, _ = restriction_state((*prefix, tuple(sorted(matching))), failed)
                    if max(track_depths(WIDTH, projected)) >= minimum + 1:
                        raise ValueError('A missed scope does not shorten the projected prefix')
    print(f'Cut {cut}: {len(records)} sampled prefixes, {draws} next matchings per size for each.'
          f' Rejected by size {dict((s, stats[s]) for s in (6, 7, 8, 9))}.'
          f' Early contradictions {stats["rejected prefix"]},'
          f' prefixes with scopes {stats["prefix with scopes"]}.', flush=True)
    if count_perfect:
        print(f'Exact count: {stats["rejected perfect"]} of {stats["active perfect"]} active perfect'
              f' matchings rejected across {stats["affected perfect families"]} affected prefixes.', flush=True)


if __name__ == '__main__':
    check_controls()
    check_cover_sample(sample_signed_placements(), 9, 3, 804, 10, count_perfect=True)
    check_cover_sample(singleton_placements(WIDTH), 10, 6, 18, 3)
