"""Exclude perfect thirds by checking signed eleven- and twelve-wire products."""

from argparse import ArgumentParser
from collections import Counter
from functools import cache
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory, TemporaryFile

from augmentation_cover import third_symmetries
from fifth_slice_families import checked_layers
from prefix_compression import variable_tables
from r0381_obligation_cover import prefix_image
from r0381_sparse_thirds import COVER, WIDTH, edges_in, fastcore, generators
from r0381_third_cover import FULL, IDENTITY, burnside, fixed_matchings, pack_image
from seven_layer_preparation import minimum_seven_layer_comparisons
from sparse_third_projections import read_records, write_records


def checked_product_fiber(parent, third, complete, upper):
    """Check and return the signed product as a full-width fiber."""
    low_bits = (1 << len(third)) - 1
    if (len(third) != WIDTH // 2 or type(complete) is not int or type(upper) is not int
            or min(complete, upper) < 0 or complete & upper or (complete | upper) & ~low_bits):
        raise ValueError('Invalid matching-product certificate')
    fixed = high = 0
    for i, (a, b) in enumerate(third):
        if complete >> i & 1:
            continue
        if upper >> i & 1:
            fixed |= 1 << b
            high |= 1 << b
        else:
            fixed |= 1 << a
    pairs = complete.bit_count()
    reals = WIDTH - fixed.bit_count()
    if pairs >= minimum_seven_layer_comparisons(reals):
        raise ValueError('The product exceeds the seven-layer comparison limit')
    fiber = frozenset(word for word in fastcore.apply_layer(WIDTH, parent, third) if word & fixed == high)
    expected = 3 ** pairs * 2 ** (reals - 2 * pairs)
    if len(fiber) != expected:
        raise ValueError('A signed product is absent from the cut-three image')
    return reals, fiber


def check_products(case, proofs):
    prefix = checked_layers(WIDTH, case['layers'], 2)
    parent = prefix_image(prefix)
    active = set(fastcore.nonredundant(WIDTH, parent))
    checked = set()
    widths = Counter()
    for raw, complete, upper in proofs:
        third, = checked_layers(WIDTH, (raw,), 1)
        if third in checked or not active.issuperset(third):
            raise ValueError('A matching-product proof repeats a third or uses an inactive comparison')
        checked.add(third)
        width, _ = checked_product_fiber(parent, third, complete, upper)
        widths[width] += 1
    return dict(sorted(widths.items()))


def census(case, binary):
    prefix = checked_layers(WIDTH, case['layers'], 2)
    parent = prefix_image(prefix)
    active = set(fastcore.nonredundant(WIDTH, parent))
    group = third_symmetries(parent)
    orders = sorted({order for order, _ in group if order != IDENTITY})
    labelled = fixed_matchings(active, IDENTITY, idle_sets=(0,))[9]
    representatives = burnside(active, generators(group), group, idle_sets=(0,))[9]
    proofs = []
    report = None
    with TemporaryFile(mode='w+') as request:
        print(len(parent), *sorted(parent), file=request)
        print(len(active), file=request)
        for edge in sorted(active):
            print(*edge, file=request)
        print(len(orders), file=request)
        for order in orders:
            print(*order, file=request)
        request.seek(0)
        with subprocess.Popen([str(binary)], stdin=request, stdout=subprocess.PIPE, text=True) as process:
            for line in process.stdout:
                tag, *values = line.split()
                numbers = list(map(int, values))
                if report is not None:
                    raise ValueError('The matching-product census contains output after its totals')
                if tag == 'p' and len(numbers) == 2 + WIDTH:
                    complete, upper, *wires = numbers
                    proofs.append((tuple(zip(wires[::2], wires[1::2], strict=True)), complete, upper))
                elif tag == 'c' and len(numbers) == 2:
                    report = tuple(numbers)
                else:
                    raise ValueError('Invalid matching-product census output')
            if process.wait():
                raise RuntimeError('The matching-product census failed')
    if report != (labelled, representatives):
        raise ValueError('The census disagrees with the independent perfect-matching counts')
    counts = check_products(case, proofs)
    return dict(case=case['case_id'], labelled=labelled, representatives=representatives,
                by_width=counts, proofs=proofs)


def polarity_limits(image):
    """Find which hard matching products still fit the cut-two order bounds."""
    packed = pack_image(image)
    columns = tuple(packed & value for value in variable_tables(WIDTH))
    above = tuple(sum(1 << b for b, other in enumerate(columns) if a != b and not column & ~other)
                  for a, column in enumerate(columns))
    below = tuple(sum(1 << b for b in range(WIDTH) if above[b] >> a & 1) for a in range(WIDTH))
    incomparable = tuple(FULL & ~(up | down | (1 << wire))
                         for wire, (up, down) in enumerate(zip(above, below, strict=True)))
    chains = tuple((1 << a) | (1 << b) | (1 << c) for b in range(WIDTH)
                   for a in edges_in(below[b]) for c in edges_in(above[b]))

    @cache
    def width(free):
        if not free:
            return 0
        bit = free & -free
        wire = bit.bit_length() - 1
        return max(width(free ^ bit), 1 + width(free & incomparable[wire]))

    @cache
    def two_antichains(free):
        for chain in chains:
            if free & chain == chain:
                return max(two_antichains(free ^ (1 << wire)) for wire in edges_in(chain))
        return free.bit_count()

    def available_after_antichain(size, candidates, available):
        if not size:
            yield available
            return
        while candidates.bit_count() >= size:
            bit = candidates & -candidates
            candidates ^= bit
            unrelated = incomparable[bit.bit_length() - 1]
            yield from available_after_antichain(size - 1, candidates & unrelated, available & unrelated)

    order_width = width(FULL)
    prior = set()
    remaining = set()
    for reals in range(11, 15):
        budget = min(reals // 2, minimum_seven_layer_comparisons(reals) - 1)
        for pairs in range(reals - WIDTH // 2, budget + 1):
            if 2 * pairs > order_width or reals + 4 * pairs > 3 * order_width:
                continue
            prior.add(reals)
            if reals + 3 * pairs > 2 * order_width + budget:
                continue
            available = set(available_after_antichain(2 * pairs, FULL, FULL))
            if any(mask.bit_count() >= reals - 2 * pairs and two_antichains(mask) >= reals - pairs - budget
                   for mask in available):
                remaining.add(reals)
                break
    return prior, remaining


def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--case', action='append', help='run the complete canonical census on this two-layer start')
    mode.add_argument('--proof', type=Path, help='check archived matching-product certificates')
    mode.add_argument('--audit-polarity', action='store_true', help='check the order bound on all starts')
    parser.add_argument('--output', type=Path, help='save the complete census and its proof records')
    args = parser.parse_args()
    if args.output and not args.case:
        parser.error('An output archive requires a complete case census')
    cases = {row['case_id']: row for row in map(json.loads, COVER.read_bytes().splitlines())}
    if args.audit_polarity:
        before, after = Counter(), Counter()
        for case in cases.values():
            image = prefix_image(checked_layers(WIDTH, case['layers'], 2))
            prior, remaining = polarity_limits(image)
            before.update(prior)
            after.update(remaining)
        for reals in range(11, 15):
            print(f'{reals} real wires. {before[reals]} of {len(cases)} starts before the polarity bound, '
                  f'{after[reals]} after it.')
    elif args.proof:
        for record in read_records(args.proof):
            counts = check_products(cases[record['case']], record['proofs'])
            if counts != {int(width): count for width, count in record['by_width'].items()}:
                raise ValueError('The checked product counts differ from the archive')
            print(record['case'], counts)
    else:
        if any(name not in cases for name in args.case):
            parser.error('Unknown two-layer start')
        with TemporaryDirectory(prefix='d18-third-matching-products-') as directory:
            binary = Path(directory) / 'third_matching_products'
            source = Path(__file__).with_suffix('.cpp')
            subprocess.run(['c++', '-O3', '-std=c++17', str(source), '-o', str(binary)], check=True)
            records = []
            for name in args.case:
                result = census(cases[name], binary)
                records.append(result)
                print(name, result['labelled'], result['representatives'], result['by_width'], flush=True)
                if args.output:
                    write_records(args.output, records)


if __name__ == '__main__':
    main()
