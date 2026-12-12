"""Check exact containment between whole-start images under relabeling and duality."""

from argparse import ArgumentParser
from array import array
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
import json
from typing import NamedTuple

from diamond_classes import fastcore, mapped_image
from nine_wire_prefix_cover import COVER, WIDTH
from signed_landing_majority import PROJECTED_WIDTH, first_image
from signed_landing_union import same_role_edges, same_role_path_edges


class ColumnImage(NamedTuple):
    weights: tuple
    columns: tuple

    def dual(self):
        all_rows = (1 << sum(mask.bit_count() for mask in self.weights)) - 1
        return ColumnImage(self.weights[::-1], tuple(all_rows ^ column for column in self.columns))


def column_image(rows, width):
    length = (len(rows) + 7) // 8
    weights = [bytearray(length) for _ in range(width + 1)]
    columns = [bytearray(length) for _ in range(width)]
    for i, row in enumerate(rows):
        offset, bit = i // 8, 1 << (i % 8)
        weights[row.bit_count()][offset] |= bit
        while row:
            lowest = row & -row
            columns[lowest.bit_length() - 1][offset] |= bit
            row ^= lowest
    return ColumnImage(tuple(int.from_bytes(data, 'little') for data in weights),
                       tuple(int.from_bytes(data, 'little') for data in columns))


# Each field reserves a guard bit above all possible row counts. Subtracting
# the requested counts leaves every guard set exactly when none is too large.
FIELD_BITS = PROJECTED_WIDTH + 2
GUARD = 1 << (FIELD_BITS - 1)


def pack(counts):
    return sum(count << (i * FIELD_BITS) for i, count in enumerate(counts))


def count_profile(table):
    weights = tuple(mask.bit_count() for mask in table.weights)
    columns = []
    for column in table.columns:
        ones = tuple((column & mask).bit_count() for mask in table.weights)
        zeros = tuple(total - hits for total, hits in zip(weights, ones, strict=True))
        columns.append(pack((*ones, *zeros)))
    return pack(weights), tuple(columns)


def contains_counts(left, right, guard):
    return ((right | guard) - left) & guard == guard


def has_matching(domains):
    """Test the one-coordinate count constraints simultaneously."""
    matched = {}

    def assign(wire, seen):
        for target in domains[wire]:
            if target in seen:
                continue
            seen.add(target)
            if target not in matched or assign(matched[target], seen):
                matched[target] = wire
                return True
        return False

    return all(assign(wire, set()) for wire in sorted(range(len(domains)), key=lambda i: len(domains[i])))


def find_embedding(source, target, domains):
    """Split the weighted row groups by each newly identified coordinate."""
    assigned = [-1] * len(source.columns)

    def extend(todo, used, groups):
        if not todo:
            return tuple(assigned)
        options = {}
        for wire in todo:
            left_ones = tuple(left & source.columns[wire] for left, _, _ in groups)
            ones = tuple(mask.bit_count() for mask in left_ones)
            available = []
            for candidate in domains[wire]:
                if used >> candidate & 1:
                    continue
                right_ones = tuple(right & target.columns[candidate] for _, right, _ in groups)
                gaps = tuple(mask.bit_count() - count for mask, count in zip(right_ones, ones, strict=True))
                if all(0 <= gap <= slack for gap, (_, _, slack) in zip(gaps, groups, strict=True)):
                    available.append((candidate, right_ones, gaps))
            if not available:
                return None
            options[wire] = left_ones, available
        wire = min(options, key=lambda i: len(options[i][1]))
        left_ones, available = options[wire]
        rest = tuple(i for i in todo if i != wire)
        for candidate, right_ones, gaps in available:
            assigned[wire] = candidate
            refined = []
            for (left, right, slack), left_yes, right_yes, gap in zip(
                groups, left_ones, right_ones, gaps, strict=True
            ):
                if left_yes:
                    refined.append((left_yes, right_yes, gap))
                if left != left_yes:
                    refined.append((left ^ left_yes, right ^ right_yes, slack - gap))
            result = extend(rest, used | (1 << candidate), refined)
            if result is not None:
                return result
        return None

    groups = tuple((left, right, right.bit_count() - left.bit_count())
                   for left, right in zip(source.weights, target.weights, strict=True) if left)
    if any(slack < 0 for _, _, slack in groups):
        return None
    return extend(tuple(range(len(assigned))), 0, groups)


def all_images(path_only):
    raw = COVER.read_bytes()
    manifest = json.loads(COVER.with_suffix('.summary.json').read_text())
    if sha256(raw).hexdigest() != manifest['sha256']:
        raise ValueError('The complete eighteen-wire cover changed')
    starts = tuple(map(json.loads, raw.splitlines()))
    if len(starts) != 411:
        raise ValueError('Expected 411 normalized starts')
    edges = same_role_path_edges if path_only else same_role_edges
    for record in starts:
        prefix = tuple(tuple(map(tuple, layer)) for layer in record['layers'])
        landings = sorted(edges(prefix))
        if not landings:
            continue
        physical = fastcore.apply_layer(WIDTH, first_image(prefix[0]), prefix[1])
        high_ports = {b for _, b in prefix[0]}
        for edge in landings:
            high = edge[0] in high_ports
            port = edge[high]
            below = (1 << port) - 1
            rows = array('I', ((word & below) | ((word >> (port + 1)) << port)
                               for word in physical if bool(word >> port & 1) == high))
            yield (record['case_id'], edge), rows


def audit(minimum, path_only=False):
    rows = dict(all_images(path_only))
    images = {key: column_image(image, PROJECTED_WIDTH) for key, image in rows.items()}
    starts = {case for case, _ in images}
    expected = (223, 627) if path_only else (396, 1603)
    if (len(starts), len(images)) != expected:
        raise ValueError('The same-role landing census changed')

    count = PROJECTED_WIDTH + 1
    weight_guard = pack((GUARD,) * count)
    column_guard = pack((GUARD,) * (2 * count))

    source_groups = defaultdict(list)
    target_groups = defaultdict(list)
    by_placement = {}
    for key, table in images.items():
        for dual, oriented in ((False, table), (True, table.dual())):
            weight, columns = count_profile(oriented)
            by_placement[key, dual] = columns
            profile = weight, tuple(sorted(columns))
            target_groups[profile].append((key, dual))
            if not dual:
                source_groups[profile].append(key)

    targets = defaultdict(list)
    for (weight, columns), placements in target_groups.items():
        targets[weight].append((columns, placements))
    eligible = {weight: tuple(entry for other, entries in targets.items()
                              if contains_counts(weight, other, weight_guard) for entry in entries)
                for weight in {weight for weight, _ in source_groups}}

    @lru_cache(maxsize=100_000)
    def compatible(one_column, target_columns):
        return tuple(i for i, value in enumerate(target_columns)
                     if contains_counts(one_column, value, column_guard))

    # Check coordinate matching once per pair of profiles, independent of
    # both physical layouts. A profile may occur in several starts.
    possible = {}
    upper_bound = 0
    for (weight, columns), keys in source_groups.items():
        possible_starts = {key[0] for key in keys}
        placements = []
        for target_columns, entries in eligible[weight]:
            domains = tuple(compatible(column, target_columns) for column in columns)
            if has_matching(domains):
                placements.extend(entries)
                possible_starts.update(key[0] for key, _ in entries)
        upper_bound = max(upper_bound, len(possible_starts))
        if len(possible_starts) >= minimum:
            for key in keys:
                possible[key] = placements

    print(f'{len(images):,} full landing images from {len(starts)} starts.')
    print(f'Weight and one-coordinate counts give a ceiling of {upper_bound} starts and '
          f'leave {len(possible)} images that could reach {minimum}.', flush=True)

    @lru_cache(maxsize=64)
    def words(key):
        return frozenset(rows[key])

    coverage = Counter()
    for left_key, placements in possible.items():
        source = images[left_key]
        left_columns = by_placement[left_key, False]
        by_start = defaultdict(list)
        for right_key, dual in placements:
            if right_key[0] != left_key[0]:
                by_start[right_key[0]].append((right_key, dual))
        ceiling = len(by_start) + 1
        for candidates in sorted(by_start.values(), key=len):
            if ceiling < minimum:
                break
            for right_key, dual in candidates:
                domains = tuple(compatible(column, by_placement[right_key, dual]) for column in left_columns)
                target = images[right_key].dual() if dual else images[right_key]
                permutation = find_embedding(source, target, domains)
                if permutation is not None:
                    if not mapped_image(rows[left_key], permutation, dual) <= words(right_key):
                        raise ValueError('The coordinate map failed the direct row containment check')
                    break
            else:
                ceiling -= 1
        coverage[ceiling] += 1
    print(f'Certified coverage ceilings for those images {dict(sorted(coverage.items()))}.')
    print(f'{sum(freq for count, freq in coverage.items() if count >= minimum)} images reach {minimum} starts.')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--paths-only', action='store_true', help='Check the signed ten-wire path landings only')
    parser.add_argument('--minimum-starts', type=int, default=206,
                        help='Required coverage for a potential source image (default 206)')
    args = parser.parse_args()
    if args.minimum_starts < 1:
        parser.error('--minimum-starts must be positive')
    audit(args.minimum_starts, args.paths_only)


if __name__ == '__main__':
    main()
