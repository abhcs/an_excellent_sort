"""Check the host-specific six-layer refutations after the 945 control's first two layers."""

from argparse import ArgumentParser
from collections import defaultdict
from itertools import combinations
import json
from pathlib import Path

from check_common_merger_three import check_lrat
from common_endpoint_merger import ENDPOINTS, EXTRA, HIGH, LOW, SYMMETRIC_ROWS, WIDTH, full_words, ordinary_words
from common_merger_host_cover import SORTERS, align, census, select
from diamond_classes import mapped_image
from netsat import sorted_mask
from preparation_image_cover import fastcore


DATA = Path(__file__).with_name('results')
ORBIT_CERTIFICATES = DATA / 'common-merger-two-orbit-certs.json'


def prefix_image(image, prefix):
    for layer in prefix:
        image = fastcore.apply_layer(WIDTH, image, layer)
    return image


def checked_support(checker, record):
    rows = record['rows']
    support = set(rows)
    if len(rows) != len(support) or any(not 0 <= row < 1 << WIDTH for row in support):
        raise ValueError('Malformed proof row support')
    check_lrat(checker, DATA / record['proof'], WIDTH, rows, record['cnf_sha256'], depth=6, cosat=True)
    return support


def transport_prefix(prefix, order, dual):
    """Relabel and untangle the prefix, keeping the running labels of its wires."""
    labels = list(order)
    result = []
    for layer in prefix:
        transported = []
        for a, b in layer:
            left, right = labels[a], labels[b]
            if (left > right) != dual:
                labels[a], labels[b] = right, left
            transported.append(tuple(sorted((left, right))))
        result.append(tuple(sorted(transported)))
    return tuple(result)


def report_cover(label, cover, hosts):
    complete_shapes = set.intersection(*cover.values())
    cases = {case for host in hosts if host['shape'] in complete_shapes for case in host['cases']}
    print(f'{label}: {sum(map(len, cover.values()))} image/prefix exclusions.')
    print(f'Every prefix is excluded on the same {len(complete_shapes)} images reaching {len(cases)} starts.')


def symmetry_cover(hosts, prefix, initial_supports, extra_supports):
    """Use each proved support on every relabelling that preserves the common rows."""
    core = full_words(ordinary_words(HIGH, LOW, ENDPOINTS, EXTRA) | set(SYMMETRIC_ROWS))
    chain = {sorted_mask(WIDTH, weight) for weight in range(WIDTH + 1)}
    if not chain <= core:
        raise ValueError('Prefix transport requires the complete sorted chain')
    orders, complete = fastcore.automorphisms(core, WIDTH, budget=400_000)
    if not complete:
        raise ValueError('The common-row symmetries were not fully enumerated')
    sources = {host['shape']: full_words(host['ordinary']) for host in hosts}
    if any(not core <= image for image in sources.values()):
        raise ValueError('A projected host lacks the common rows')
    optional = (8, 13)
    if optional not in prefix[1]:
        raise ValueError('The optional second-layer edge is absent from the original prefix')
    partial = prefix[0], tuple(edge for edge in prefix[1] if edge != optional)
    free = sorted(set(range(WIDTH)) - {wire for edge in partial[1] for wire in edge})
    if free != [0, 8, 13]:
        raise ValueError('The partial second layer must leave the three specified wires free')
    ordered = [support for support in (*initial_supports, *extra_supports)
               if all((word >> a & 1) <= (word >> b & 1)
                      for word in support for a, b in zip(free, free[1:]))]
    image_cover = defaultdict(set)
    original_cover = defaultdict(set)
    partial_cover = defaultdict(set)
    for order, dual in orders:
        if sorted(order) != list(range(WIDTH)) or mapped_image(core, order, dual) != core:
            raise ValueError('An alleged symmetry changes the common rows')
        inverse = tuple(sorted(range(WIDTH), key=order.__getitem__))
        candidate = transport_prefix(prefix, inverse, dual)
        incomplete = transport_prefix(partial, inverse, dual)
        if transport_prefix(candidate, order, dual) != prefix:
            raise ValueError('A transported prefix failed to map back to the proved prefix')
        shapes = image_cover[candidate]
        originals = original_cover[candidate]
        partial_shapes = partial_cover[incomplete]
        for shape, source in sources.items():
            if shape in originals and shape in partial_shapes:
                continue
            before_optional = prefix_image(mapped_image(source, order, dual), partial)
            if shape not in partial_shapes and any(support <= before_optional for support in ordered):
                partial_shapes.add(shape)
            if shape in originals:
                continue
            image = prefix_image(before_optional, ((optional,),))
            if any(support <= image for support in initial_supports):
                originals.add(shape)
                shapes.add(shape)
            elif shape not in shapes and any(support <= image for support in extra_supports):
                shapes.add(shape)
    print(f'{len(orders)} common-row symmetries give {len(image_cover)} distinct two-layer prefixes.')
    report_cover('Original supports', original_cover, hosts)
    report_cover('All supports', image_cover, hosts)
    if any(shapes != sources.keys() for shapes in image_cover.values()):
        raise ValueError('A projected host retains an exact prefix in the symmetry orbit')
    completions = {}
    for (first, second), shapes in partial_cover.items():
        unused = sorted(set(range(WIDTH)) - {wire for edge in second for wire in edge})
        for extra in ((), *((edge,) for edge in combinations(unused, 2))):
            completion = first, tuple(sorted((*second, *extra)))
            if completion in completions:
                raise ValueError('Distinct partial prefixes share a completed prefix')
            completions[completion] = shapes
    print(f'{len(partial_cover)} partial prefixes allow {len(completions)} distinct two-layer completions.')
    report_cover('Supports ordered on the free wires', completions, hosts)
    if any(shapes != sources.keys() for shapes in partial_cover.values()):
        raise ValueError('A projected host retains an extension of a partial prefix')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--checker', type=Path, required=True, help='path to the independent lrat-check executable')
    parser.add_argument('--orbit', action='store_true', help='also transport the proof supports under common-row symmetries')
    args = parser.parse_args()
    checker = args.checker.resolve()
    data = census()
    covered, hosts, _ = select(data, align(data, SYMMETRIC_ROWS))
    by_shape = {host['shape']: host for host in hosts}
    prefix = tuple(tuple(map(tuple, layer)) for layer in json.loads(SORTERS.read_text())['945'][:2])
    certificates = json.loads((DATA / 'common-merger-two-945-certs.json').read_text())
    checked_shapes = set()
    checked_cases = set()
    supports = []
    for record in certificates:
        shapes = set(record['shapes'])
        if not shapes or shapes & checked_shapes or not shapes <= by_shape.keys():
            raise ValueError('The certificate groups do not partition the selected host shapes')
        support = checked_support(checker, record)
        cases = set()
        for shape in shapes:
            host = by_shape[shape]
            image = prefix_image(full_words(host['ordinary']), prefix)
            if not support <= image:
                raise ValueError(f'The proof rows are absent from projected shape {shape}')
            cases.update(host['cases'])
        supports.append(support)
        checked_shapes.update(shapes)
        checked_cases.update(cases)
        print(f'{record["proof"]} verified on {len(support)} rows shared by {len(shapes)} images'
              f' reaching {len(cases)} starts.')
    if checked_shapes != by_shape.keys() or len(checked_cases) != covered:
        raise ValueError('The verified proof groups do not cover the full projected family')
    print(f'The fixed two-layer prefix has no six-layer ending on any of the {len(hosts)} images'
          f' covering {covered} starts.')
    if args.orbit:
        orbit_supports = []
        for record in json.loads(ORBIT_CERTIFICATES.read_text()):
            support = checked_support(checker, record)
            orbit_supports.append(support)
            print(f'{record["proof"]} verified on {len(support)} rows.')
        symmetry_cover(hosts, prefix, supports, orbit_supports)


if __name__ == '__main__':
    main()
