"""Bound the reach of one complete 17-wire two-layer image by row counts."""

from argparse import ArgumentParser
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
import json

from diamond_classes import fastcore, mapped_image
from isolated_pair_descent import COVER, WIDTH as START_WIDTH, census, project
from signed_landing_subsumption import (
    GUARD, column_image, contains_counts, count_profile, find_embedding, has_matching, pack,
)
from two_layer_cover import network, reflection, sentences, signature


WIDTH = START_WIDTH - 1
WEIGHT_GUARD = pack((GUARD,) * (WIDTH + 1))
COLUMN_GUARD = pack((GUARD,) * (2 * (WIDTH + 1)))
MAJORITY = 206


@lru_cache(maxsize=64)
def image(shape):
    return fastcore.outputs(WIDTH, network(shape))


@lru_cache(maxsize=100_000)
def mates(column, target):
    return tuple(j for j, value in enumerate(target)
                 if contains_counts(column, value, COLUMN_GUARD))


def projected_shapes(isolated_only):
    """Index the normalized singleton projections by the starts they reach."""
    hosts = defaultdict(set)
    if isolated_only:
        data = census()
        for case, projections in data['witnesses'].items():
            for _, _, shape_id in projections:
                hosts[data['shapes'][shape_id]].add(case)
        return hosts

    raw = COVER.read_bytes()
    manifest = json.loads(COVER.with_suffix('.summary.json').read_text())
    starts = list(map(json.loads, raw.splitlines()))
    if len(starts) != 411 or sha256(raw).hexdigest() != manifest['sha256']:
        raise ValueError('The normalized eighteen-wire cover changed')
    for start in starts:
        for deleted in range(START_WIDTH):
            projected = signature(WIDTH, *project(start['layers'], deleted))
            hosts[min(projected, reflection(projected))].add(start['case_id'])
    return hosts


def count_ceiling(hosts):
    """Find the greatest coverage allowed by weight and coordinate counts."""
    targets = defaultdict(lambda: defaultdict(list))
    profiles = {}
    max_rows = 0
    for shape in hosts:
        rows = image(shape)
        max_rows = max(max_rows, len(rows))
        table = column_image(rows, WIDTH)
        profiles[shape] = count_profile(table)
        for dual, (weight, columns) in enumerate((profiles[shape], count_profile(table.dual()))):
            targets[weight][tuple(sorted(columns))].append((shape, bool(dual)))

    for weight, groups in targets.items():
        targets[weight] = {columns: (set().union(*(hosts[shape] for shape, _ in placements)), placements)
                           for columns, placements in groups.items()}

    @lru_cache(maxsize=1024)
    def eligible(weight):
        return tuple((columns, cases, placements) for target, columns_by_case in targets.items()
                     if contains_counts(weight, target, WEIGHT_GUARD)
                     for columns, (cases, placements) in columns_by_case.items())

    @lru_cache(maxsize=80_000)
    def profile_has_matching(columns, target):
        return has_matching(tuple(mates(column, target) for column in columns))

    ceiling = 0
    candidates = []
    for shape in sentences(WIDTH, saturation=False):
        if shape in profiles:
            weight, columns = profiles[shape]
        else:
            rows = image(shape)
            if len(rows) > max_rows:
                continue
            weight, columns = count_profile(column_image(rows, WIDTH))
        columns = tuple(sorted(columns))
        covered = set()
        for target, cases, _ in eligible(weight):
            if cases <= covered:
                continue
            if profile_has_matching(columns, target):
                covered.update(cases)
        ceiling = max(ceiling, len(covered))
        if len(covered) >= MAJORITY:
            candidates.append((shape, len(covered), tuple(
                placement for target, _, placements in eligible(weight)
                if profile_has_matching(columns, target) for placement in placements
            )))
    return ceiling, candidates


@lru_cache(maxsize=64)
def oriented_table(shape, dual):
    table = column_image(image(shape), WIDTH)
    return table.dual() if dual else table


def exact_majority(hosts, candidates):
    """Check exact image containment for the sources that could reach a majority."""
    successful = 0
    for shape, ceiling, placements in candidates:
        source = oriented_table(shape, False)
        _, columns = count_profile(source)

        @lru_cache(maxsize=None)
        def embeds(target_shape, dual):
            target = oriented_table(target_shape, dual)
            _, target_columns = count_profile(target)
            domains = tuple(mates(column, target_columns) for column in columns)
            permutation = find_embedding(source, target, domains)
            if permutation is None:
                return False
            if not mapped_image(image(shape), permutation, dual) <= image(target_shape):
                raise ValueError('A permutation failed direct containment replay')
            return True

        targets_by_case = defaultdict(list)
        for target, dual in placements:
            for case in hosts[target]:
                targets_by_case[case].append((target, dual))
        if len(targets_by_case) != ceiling:
            raise ValueError('The exact candidates do not realize the count ceiling')
        covered = 0
        for targets in sorted(targets_by_case.values(), key=len):
            if any(embeds(*target) for target in targets):
                covered += 1
            else:
                ceiling -= 1
            if covered >= MAJORITY:
                print(f'{shape!r} is contained in projections from at least {covered} starts.', flush=True)
                successful += 1
                break
            if ceiling < MAJORITY:
                break
    return successful


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--isolated-only', action='store_true')
    parser.add_argument('--exact', action='store_true', help='Verify the majority candidates by row inclusion')
    args = parser.parse_args()
    hosts = projected_shapes(args.isolated_only)
    starts = set().union(*hosts.values())
    print(f'{len(hosts):,} projected shapes from {len(starts)} starts.', flush=True)
    ceiling, candidates = count_ceiling(hosts)
    print(f'Count-compatible coverage is at most {ceiling} starts.', flush=True)
    print(f'{len(candidates)} source shapes can reach at least {MAJORITY} starts by the count test.', flush=True)
    if args.exact:
        successful = exact_majority(hosts, candidates)
        print(f'{successful} source shapes reach {MAJORITY} starts by exact containment.')


if __name__ == '__main__':
    main()
