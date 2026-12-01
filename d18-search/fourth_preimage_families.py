"""Transfer checked eleven-wire exclusions to families of fourth matchings."""

from argparse import ArgumentParser
from collections import defaultdict
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from d17_cut_four import D17CutBank, NARROW, checked_fifth_pattern, fourth_family_screen, mapped_image
from fifth_slice_families import checked_layers, preimage_rules, read_journal_fourths, signed_rules
from r0381_sparse_thirds import COVER, HERE, WIDTH, fastcore


PROOF = HERE / 'results' / 'r0169-4667-fourth-preimage-families.json'


def checked_source_rules(parent, record, references):
    fourth, = checked_layers(WIDTH, (record['fourth'],), 1)
    ref, fixed, dual, order = record['witness']
    if (ref not in references or type(dual) is not bool or type(fixed) is not int
            or not 0 <= fixed < 1 << WIDTH
            or len(order) != NARROW or any(type(v) is not int or not 0 <= v < WIDTH for v in order)
            or len(order) != len(set(order))):
        raise ValueError('Invalid eleven-wire witness')
    real = sum(1 << v for v in order)
    if fixed & real:
        raise ValueError('The witness fixes a real wire')
    mapped = frozenset(word | fixed for word in mapped_image(references[ref], order, dual))
    if not mapped <= fastcore.apply_layer(WIDTH, parent, fourth):
        raise ValueError('The eleven-wire witness is absent from the source fourth')

    rules = tuple(preimage_rules(parent, fourth, mapped, real, fixed))
    if rules:
        return rules

    # The witness can also have preimages in different fixed-input fibers.
    gates = tuple((1 << a, 1 << b) for a, b in fourth)
    needed = set(mapped)
    words = set()
    for word in sorted(parent):
        output = word ^ sum(lo | hi for lo, hi in gates if word & lo and not word & hi)
        if output in needed:
            words.add(word)
            needed.remove(output)
            if not needed:
                break
    support = frozenset(words)
    projection = checked_fifth_pattern(support, fourth, mapped)
    if projection is None:
        raise ValueError('The fourth preimages fail their image check')
    return ((support, projection),)


def checked_families(parent, records, references):
    rules = {rule for record in records for rule in checked_source_rules(parent, record, references)}
    families = defaultdict(set)
    for support, scope, pattern in signed_rules(parent, rules):
        if not support <= parent:
            raise ValueError('The transported preimages are absent from cut three')
        families[scope].add(pattern)
    return tuple(families.items())


def cut_three_image(record):
    prefix = next((row['layers'] for row in map(json.loads, COVER.read_bytes().splitlines())
                   if row['case_id'] == record['case']), None)
    if prefix is None:
        raise ValueError('Unknown two-layer start')
    return fastcore.outputs(WIDTH, checked_layers(WIDTH, (*prefix, record['third']), 3))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('journal', type=Path)
    parser.add_argument('--proof', type=Path, default=PROOF)
    args = parser.parse_args()
    record = json.loads(args.proof.read_bytes())
    parent = cut_three_image(record)
    with TemporaryDirectory() as directory:
        bank = D17CutBank(Path(directory))
        families = checked_families(parent, record['sources'], bank.images)
    excludes = fourth_family_screen(families)
    fourths = read_journal_fourths(args.journal)
    patterns = sum(len(patterns) for _, patterns in families)
    print(f'{patterns:,} checked fourth projections in {len(families):,} scopes.')
    print(f'{sum(map(excludes, fourths)):,} of {len(fourths):,} recorded fourths are excluded.')


if __name__ == '__main__':
    main()
