"""Screen the isolated-pair descent with the three cubes forced by its first two layers."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from functools import cache
from hashlib import sha256
from itertools import chain, combinations
import json

from isolated_pair_descent import CONTROL_NETWORKS, COVER, HERE, isolated_pairs, project
from late_pair_acceptance import (
    MERGER_COLUMNS, PAIR, RUN, VARIABLES, WIDTH, WORDS, accepted_ordinary, evaluate,
    inversion, maximal_chain_rows, mutations, weight_masks,
)
from netsat import verify_all
from rank_activity import bit_positions
from sparse_third_projections import read_records
from two_layer_cover import type_step


FACET_CONTROL = (
    ((1, 9), (2, 10), (3, 4), (5, 6), (7, 14), (8, 15), (11, 12), (13, 16)),
    ((0, 8), (1, 3), (2, 4), (5, 7), (6, 14), (10, 15), (11, 13), (12, 16)),
    ((1, 5), (2, 6), (3, 7), (4, 14), (8, 11), (9, 13), (10, 12), (15, 16)),
    ((0, 6), (2, 3), (4, 8), (7, 10), (9, 11), (12, 13)),
    ((0, 3), (4, 5), (6, 8), (7, 9), (10, 11), (12, 14)),
    ((0, 2), (3, 6), (5, 7), (8, 9), (10, 12), (11, 13), (14, 15)),
    ((0, 1), (2, 4), (3, 5), (6, 7), (8, 10), (9, 12), (11, 14), (13, 15)),
    tuple((a, a + 1) for a in range(1, 16, 2)),
)


def ordinary_prefix(prefix, pair):
    labels = {v: i for i, v in enumerate(wire for wire in range(WIDTH) if wire not in pair)}
    return tuple(tuple((labels[a], labels[b]) for a, b in layer if a in labels and b in labels)
                 for layer in prefix)


def requirements(image, weights):
    """Minimum one and zero certificate sizes required by an enclosing image."""
    return tuple((next(k for k, mask in enumerate(weights) if mask & image & variable),
                  next(k for k, mask in enumerate(reversed(weights)) if mask & image & ~variable))
                 for variable in VARIABLES)


def profile(prefix):
    first, second = prefix
    inputs = [(1, 1)] * len(RUN)
    for a, b in first:
        inputs[a], inputs[b] = (2, 1), (1, 2)
    outputs = inputs.copy()
    for i, j in second:
        a, b = inputs[i]
        c, d = inputs[j]
        outputs[i], outputs[j] = (a + c, min(b, d)), (min(a, c), b + d)
    return tuple(outputs)


def check_middle_cube(prefix, counts):
    first, second = prefix
    singleton, = set(range(len(RUN))) - {v for edge in first for v in edge}
    mates = {wire: other for a, b in second for wire, other in ((a, b), (b, a))}
    if singleton not in mates:
        raise ValueError('The ordinary singleton is idle in both layers')
    options = []
    degrees = Counter()
    for low, high in (*first, (singleton, singleton)):
        p, q = min(low, mates.get(low, low)), max(high, mates.get(high, high))
        degrees.update((p, q))
        left, right = 1 << p, 1 << q
        choices = [(left, ((low, -1),)), (right, ((high, 1),))]
        if low != high:
            choices.append((left | right, ((low, -1), (high, 1))))
        options.append(tuple(choices))

    @cache
    def select(i, needed):
        if i == len(options):
            return () if not needed else None
        for mask, pins in options[i]:
            if mask & needed == mask:
                rest = select(i + 1, needed ^ mask)
                if rest is not None:
                    return (*pins, *rest)
        return None

    high = sum(1 << v for v, (a, _) in enumerate(counts) if a == 1)
    low = sum(1 << v for v, (_, b) in enumerate(counts) if b == 1)
    if high & low:
        raise ValueError('The two extremal position sets intersect')
    omitted = (0, *(1 << v for v, degree in degrees.items() if degree == 1))
    for omit in omitted:
        pins = select(0, (high | low) ^ omit)
        if pins is None:
            raise ValueError('No signed witness realizes a required cube')
        signs = dict(pins)
        placed = [signs.get(v, 0) for v in range(len(RUN))]
        for layer in prefix:
            if any(placed[a] == placed[b] == 0 for a, b in layer):
                raise ValueError('Two reals meet in a required cube restriction')
            placed = type_step(placed, layer)
        expected = tuple(((high & ~omit) >> v & 1) - ((low & ~omit) >> v & 1) for v in range(len(RUN)))
        if placed != expected:
            raise ValueError('The signed restriction has wrong output positions')


def cover_profiles():
    library = defaultdict(set)
    checked = 0
    largest = {}
    weights = weight_masks()
    source = COVER.read_bytes()
    if sha256(source).hexdigest() != read_records(COVER.with_suffix('.summary.json'))['sha256']:
        raise ValueError('The complete D(18) cover changed')
    for row in map(json.loads, source.splitlines()):
        case = row['case_id']
        for wire in range(WIDTH + 1):
            restricted = project(row['layers'], wire)
            for pair in isolated_pairs(restricted):
                prefix = ordinary_prefix(restricted, pair)
                counts = profile(prefix)
                columns = evaluate(VARIABLES, prefix)
                exact = tuple((next(i for i, layer in enumerate(weights) if layer & col),
                               next(i for i, layer in enumerate(reversed(weights)) if layer & ~col)) for col in columns)
                if counts != exact:
                    raise ValueError('The two-layer calculation disagrees with the full Boolean cube')
                check_middle_cube(prefix, counts)
                library[tuple(sorted(counts))].add(case)
                size = sum(a == 1 or b == 1 for a, b in counts)
                largest[case] = max(largest.get(case, 0), size)
                checked += 1
    return dict(library), largest, checked


def anchored(image):
    """Group the supports of zero-anchored cubes by dimension."""
    for wire, ones in enumerate(VARIABLES):
        image &= ~ones | (image << (1 << wire))
    masks = defaultdict(list)
    for word in bit_positions(image):
        masks[word.bit_count()].append(word)
    return masks


REVERSE_BITS = bytes(int(f'{byte:08b}'[::-1], 2) for byte in range(256))


def complemented(image):
    return int.from_bytes(image.to_bytes(WORDS // 8, 'little').translate(REVERSE_BITS)[::-1], 'little')


def fits_profile(signature, needed, plus, minus, *, missing_facets=0):
    choices = []
    for wire, (minimum_one, minimum_zero) in enumerate(needed):
        positive, negative = bool(plus >> wire & 1), bool(minus >> wire & 1)
        missing = bool(missing_facets >> wire & 1)
        matches = tuple((1 << i, missing and a + b == 4) for i, (a, b) in enumerate(signature)
                        if (a == 1, b == 1) == (positive, negative) and a >= minimum_one and b >= minimum_zero
                        and (not missing or a + b >= 4))
        if not matches:
            return False
        choices.append(matches)
    choices.sort(key=len)

    @cache
    def inject(index, remaining, exceptions):
        return not remaining or any(inject(index + 1, remaining ^ bit, exceptions - cost)
                                    for bit, cost in choices[index] if bit & remaining and cost <= exceptions)

    return inject(0, (1 << len(RUN)) - 1, 1)


def has_middle_cube(image, plus, minus):
    free = (WORDS - 1) ^ (plus | minus)
    remaining = free
    while image >> (plus | remaining) & 1:
        if not remaining:
            return True
        remaining = (remaining - 1) & free
    return False


def compatible_profiles(image, needed, high, low, library):
    feasible = set()
    complete = set()
    with_facets = set()
    missing_by_support = {}
    for signature in library:
        positives = sum(a == 1 for a, _ in signature)
        negatives = sum(b == 1 for _, b in signature)
        for plus in high[positives]:
            for minus in low[negatives]:
                if plus & minus or not fits_profile(signature, needed, plus, minus):
                    continue
                feasible.add(signature)
                if has_middle_cube(image, plus, minus):
                    complete.add(signature)
                    if (plus, minus) not in missing_by_support:
                        missing_by_support[plus, minus] = sum(
                            1 << v for v in bit_positions(plus | minus)
                            if not has_middle_cube(image, plus & ~(1 << v), minus & ~(1 << v)))
                    missing = missing_by_support[plus, minus]
                    if not missing or fits_profile(signature, needed, plus, minus, missing_facets=missing):
                        with_facets.add(signature)
                        break
            if signature in with_facets:
                break
    return feasible, complete, with_facets


def product_columns(pair):
    run = tuple(v for v in range(WIDTH) if v not in pair)
    rows = tuple(sum(1 << v for v in (*run[i:], *pair[j:])) for i in range(len(run) + 1) for j in range(3))
    return tuple(sum(((word >> v) & 1) << i for i, word in enumerate(rows)) for v in range(WIDTH))


def normalize_merger(suffix, pair):
    ordinary = [i for i in range(WIDTH) if i not in pair]
    labels = dict(zip(ordinary, RUN, strict=True)) | dict(zip(pair, PAIR, strict=True))
    result = []
    for layer in suffix:
        revised = []
        for a, b in layer:
            if labels[a] > labels[b]:
                labels[a], labels[b] = labels[b], labels[a]
            revised.append((labels[a], labels[b]))
        result.append(tuple(sorted(revised)))
    if any(v != label for v, label in labels.items()):
        raise ValueError('The merger has a nonidentity terminal relabeling')
    return tuple(result)


def control_mergers():
    by_pair = {pair: product_columns(pair) for pair in combinations(range(WIDTH), 2)}
    mergers = set()
    for name in CONTROL_NETWORKS:
        layers = read_records(HERE.parent / name)['layers']
        if len(layers) != 10 or not verify_all(WIDTH, layers):
            raise ValueError('Invalid ten-layer control')
        for skip in combinations(range(10), 2):
            suffix = tuple(layer for i, layer in enumerate(layers) if i not in skip)
            for pair, product in by_pair.items():
                if not inversion(evaluate(product, suffix)):
                    mergers.add(normalize_merger(suffix, pair))
    return tuple(sorted(mergers))


def check_facet_control(library):
    if inversion(evaluate(MERGER_COLUMNS, FACET_CONTROL)):
        raise ValueError('The facet control does not merge the two runs')
    image = maximal_chain_rows(accepted_ordinary(FACET_CONTROL))
    needed = requirements(image, weight_masks())
    high, low = anchored(image), anchored(complemented(image))
    large = [signature for signature in library if sum(a == 1 or b == 1 for a, b in signature) >= 12]
    _, complete, with_facets = compatible_profiles(image, needed, high, low, large)
    if len(complete) != 4 or with_facets:
        raise ValueError('The facet control does not separate the two checks')
    print('Facet control. Four majority-target rank profiles pass the three cubes, and all four fail the facets.')


def probe(library):
    controls = control_mergers()
    weights = weight_masks()
    visited = set()
    stats = Counter()
    for control in controls:
        for suffix in chain((control,), mutations(control)):
            if suffix in visited:
                continue
            visited.add(suffix)
            if inversion(evaluate(MERGER_COLUMNS, suffix)):
                continue
            stats['mergers'] += 1
            image = maximal_chain_rows(accepted_ordinary(suffix))
            needed = requirements(image, weights)
            if any(a * b > 4 for a, b in needed):
                continue
            stats['scalar'] += 1
            high, low = anchored(image), anchored(complemented(image))
            if max(high) < 4 or max(low) < 4:
                continue
            stats['separate cubes'] += 1
            if any((a in PAIR) != (b in PAIR) for a, b in suffix[0]):
                stats['separate cubes with immediate contact'] += 1
            feasible, complete, with_facets = compatible_profiles(image, needed, high, low, library)
            stats['profile'] += bool(feasible)
            stats['three cubes'] += bool(complete)
            stats['with facets'] += bool(with_facets)
    print(f'{len(controls)} controls and {len(visited):,} distinct suffixes in their one-step neighborhoods.')
    print(dict(stats))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--probe', action='store_true')
    args = parser.parse_args()
    library, largest, checked = cover_profiles()
    dual = {min(form, tuple(sorted((b, a) for a, b in form))) for form in library}
    print(f'{checked:,} projections verified across {len(largest)} starts.')
    print(f'{len(library)} rank profiles, or {len(dual)} up to reflection.')
    print(f'{sum(s >= 12 for s in largest.values())} starts have a projection with at least 12 extremal destinations.')
    check_facet_control(library)
    if args.probe:
        probe(library)
