"""Use eleven-wire cut-two fibers to refute families of third matchings."""

import argparse
from collections import Counter
from functools import cache
import gzip
from itertools import combinations
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import NamedTuple

from cut_three_sparse_images import compile_visitor, sparse_two_layer_images
from d17_cut_four import SignedImageBank
from d17_cut_two_projection import inversion_masks, projected_fiber
from diamond_classes import mapped_image
from diamond_slice_discover import compile_search, opened_search
from r0381_obligation_cover import COVER, WIDTH, fastcore, layers_key, prefix_image
from signed_fourth_cover import BITS, edges_in, first_native_signed_fiber


NARROW = 11
ALL_ONES = (1 << NARROW) - 1
EDGES = tuple(BITS)


class Projection(NamedTuple):
    scope: int
    required: int
    swaps: int
    second: tuple
    fixed: int
    order: tuple
    complement: bool

    def proof(self, prefix, third, mask):
        if mask & self.scope != self.required:
            raise ValueError('The third matching does not have the required projection')
        order = list(range(WIDTH))
        fixed = self.fixed
        for index in edges_in(mask & self.swaps):
            a, b = EDGES[index]
            order[a], order[b] = b, a
            if (fixed >> a ^ fixed >> b) & 1:
                fixed ^= (1 << a) | (1 << b)
        return dict(layers=(*prefix, third), width=NARROW, second=self.second,
                    fixed=fixed, order=tuple(order[wire] for wire in self.order),
                    complement=self.complement)


def projection_lookup(bank, maximum):
    """Prove each distinct narrow projected image once across all starts."""
    inversions = inversion_masks(NARROW)

    @cache
    def lookup(fiber):
        unordered = tuple(edge for edge, (low, high) in inversions.items()
                          if fiber & low and fiber & high)
        patterns = [()]
        if maximum:
            patterns.extend((edge,) for edge in unordered)
        if maximum == 2:
            patterns.extend(pair for pair in combinations(unordered, 2)
                            if len(set((*pair[0], *pair[1]))) == 4)
        proofs = []
        for pattern in patterns:
            child = projected_fiber(fiber, pattern, NARROW)
            if child.bit_count() < bank.library.minimum:
                continue
            match = bank.match_fiber(child)
            if match is not None:
                ref, dual, order = match
                output = fastcore.apply_layer(NARROW, tuple(edges_in(fiber)), pattern)
                if (sorted(order) != list(range(NARROW)) or type(dual) is not bool
                        or not mapped_image(bank.images[ref], order, dual) <= output):
                    raise ValueError('A narrow projection fails the direct inclusion test')
                proofs.append((pattern, ref, dual, order))
        return unordered, tuple(proofs)

    return lookup


def find_projections(visitor, image, bank, lookup):
    rules = {}
    eligible = 0

    def check(real, fixed, fiber):
        nonlocal eligible
        if not (fiber & 1 and fiber >> ALL_ONES & 1):
            return
        eligible += 1
        unordered, proofs = lookup(fiber)
        if not proofs:
            return
        wires = tuple(edges_in(real))
        scope = sum(BITS[wires[a], wires[b]] for a, b in unordered)
        pending = {sum(BITS[wires[a], wires[b]] for a, b in pattern): (ref, dual, order)
                   for pattern, ref, dual, order in proofs}
        pending = {required: witness for required, witness in pending.items()
                   if (scope, required) not in rules}
        if pending:
            if len(wires) != NARROW or real & fixed:
                raise ValueError('A cut-two fiber has an invalid signed placement')
            source = {word | fixed for word in mapped_image(edges_in(fiber), wires, False)}
            if not source <= image:
                raise ValueError('A cut-two fiber fails direct inclusion')
            swaps = sum(BITS[edge] for edge in fastcore.nonredundant(WIDTH, source)) & ~scope
            for required, (ref, dual, order) in pending.items():
                rules[scope, required] = Projection(scope, required, swaps, ref, fixed,
                                                    tuple(wires[i] for i in order), dual)

    first_native_signed_fiber(visitor, image, NARROW, bank.library.minimum, check)
    return tuple(rules.values()), eligible


def covered_thirds(thirds, rules):
    """Index each comparison by the matching rows that contain it."""
    size = (len(thirds) + 7) // 8
    columns = [bytearray(size) for _ in EDGES]
    masks = []
    for row, third in enumerate(thirds):
        offset, bit = divmod(row, 8)
        mask = sum(BITS[edge] for edge in third)
        for edge in edges_in(mask):
            columns[edge][offset] |= 1 << bit
        masks.append(mask)
    containing = [int.from_bytes(column, 'little') for column in columns]
    uncovered = (1 << len(thirds)) - 1
    for rule in rules:
        matches = uncovered
        for edge in edges_in(rule.required):
            matches &= containing[edge]
            if not matches:
                break
        if not matches:
            continue
        for edge in edges_in(rule.scope ^ rule.required):
            matches &= ~containing[edge]
            if not matches:
                break
        for row in edges_in(matches):
            yield row, masks[row], rule
        uncovered ^= matches
        if not uncovered:
            break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', action='append')
    parser.add_argument('--maximum', type=int, choices=(0, 1, 2), default=1)
    parser.add_argument('--budget', type=int, default=-1,
                        help='limit each inclusion search, with -1 for exhaustive discovery')
    parser.add_argument('--cover', type=Path, help='check the source matching rows of an existing image cover')
    parser.add_argument('--output', type=Path, help='save the resulting cut-three certificates')
    args = parser.parse_args()
    if args.budget != -1 and args.budget < 1:
        parser.error('--budget must be positive or -1')
    if args.output is not None and args.cover is None:
        parser.error('--output requires --cover')
    rows = list(map(json.loads, COVER.read_bytes().splitlines()))
    cover = None if args.cover is None else json.loads(args.cover.read_bytes())
    names = set(args.case or ([cover['start']] if cover else ()))
    if cover is not None and names != {cover['start']}:
        parser.error('The requested case must match the cover')
    if names:
        rows = [row for row in rows if row['case_id'] in names]
        if len(rows) != len(names):
            parser.error('An unknown case was requested')
    totals = Counter()
    starts = fibers = 0
    archive = []
    with TemporaryDirectory(prefix='d18-sparse-third-projections-') as directory:
        visitor = compile_visitor(directory)
        search = opened_search(compile_search(directory))
        refs = sparse_two_layer_images(NARROW, 2)
        bank = SignedImageBank(search, refs, NARROW, None, min(map(len, refs.values())), budget=args.budget)
        lookup = projection_lookup(bank, args.maximum)
        for index, row in enumerate(rows, 1):
            prefix = layers_key(row['layers'])
            rules, eligible = find_projections(visitor, prefix_image(prefix), bank, lookup)
            counts = Counter(rule.required.bit_count() for rule in rules)
            starts += bool(rules)
            fibers += eligible
            totals.update(counts)
            if names:
                print(row['case_id'], eligible, dict(sorted(counts.items())), flush=True)
            elif index % 50 == 0:
                print(f'Checked {index:,} of {len(rows):,} starts.', flush=True)
            if cover is not None:
                thirds = [layers_key((entry['third'],))[0] for entry in cover['coverage']]
                matched = Counter()
                for index, mask, rule in covered_thirds(thirds, rules):
                    third = thirds[index]
                    matched[len(third)] += 1
                    if args.output is not None:
                        archive.append(rule.proof(prefix, third, mask))
                print('Excluded source rows by size', dict(sorted(matched.items())), flush=True)
        print(f'{starts:,} starts, {fibers:,} eligible signed fibers, '
              f'{lookup.cache_info().misses:,} distinct narrow images.')
        print('Verified rules by number of effective comparisons', dict(sorted(totals.items())))
    if args.output is not None:
        raw = (json.dumps(archive, separators=(',', ':')) + '\n').encode()
        args.output.write_bytes(gzip.compress(raw, mtime=0) if args.output.suffix == '.gz' else raw)


if __name__ == '__main__':
    main()
