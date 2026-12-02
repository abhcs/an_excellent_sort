#!/usr/bin/env python3
"""Group screened fourth matchings by explicitly checked image equivalences."""

import argparse
from array import array
from collections import defaultdict
from functools import lru_cache
import gzip
from itertools import combinations
import json
from pathlib import Path
import sys

from diamond_frontier import HAND


sys.path.insert(0, str(HAND.parent))
import fastcore


@lru_cache(maxsize=1024)
def permutation_tables(permutation):
    middle = len(permutation) // 2
    tables = []
    for part in (permutation[:middle], permutation[middle:]):
        table = [0]
        for wire in part:
            table += [mask | (1 << wire) for mask in table]
        tables.append(table)
    return tables


def mapped_image(source, permutation, complement):
    low, high = permutation_tables(tuple(permutation))
    middle = len(permutation) // 2
    mask = (1 << middle) - 1
    flip = (1 << len(permutation)) - 1 if complement else 0
    return {low[(word ^ flip) & mask] | high[(word ^ flip) >> middle] for word in source}


def check_map(source, target, permutation, complement):
    mapped = mapped_image(source, permutation, complement)
    return len(mapped) == len(target) and all(word in mapped for word in target)


def group_images(frontiers, prefixes, width, previous=()):
    records = []
    buckets = defaultdict(list)
    summaries = []
    seeds = defaultdict(list)
    for index, record in enumerate(previous):
        representative, layer = record['representative']
        seeds[representative].append((index, tuple(map(tuple, layer))))
    records.extend((record, None) for record in previous)
    for representative, rows in seeds.items():
        root = fastcore.outputs(width, prefixes[representative])
        keys = fastcore.child_keys(width, root, [layer for _, layer in rows])
        for (index, layer), key in zip(rows, keys):
            image = array('H', sorted(fastcore.apply_layer(width, root, layer)))
            records[index] = previous[index], image
            buckets[key[3]].append(index)
    for frontier in sorted(frontiers, key=lambda row: row['representative']):
        index = frontier['representative']
        after_three = fastcore.outputs(width, prefixes[index])
        rows = [tuple(map(tuple, layer)) for layer in frontier['fourths']]
        keys = fastcore.child_keys(width, after_three, rows)
        census = {'representative': index, 'fourths': len(rows),
                  'invariant_buckets': len({key[3] for key in keys})}
        for layer, key in zip(rows, keys):
            image = fastcore.apply_layer(width, after_three, layer)
            bucket = buckets[key[3]]
            for group_index in bucket:
                record, representative_image = records[group_index]
                if len(image) == len(representative_image) and all(word in image for word in representative_image):
                    witness = tuple(range(width)), False
                else:
                    witness = fastcore.equivalent(image, representative_image, width)
                if witness is None:
                    continue
                permutation, complement = witness
                if sorted(permutation) != list(range(width)) or not check_map(
                    image, representative_image, permutation, complement
                ):
                    raise ValueError(f'invalid wire map for representative {index}, layer {layer}')
                record['members'].append([index, layer, permutation, complement])
                break
            else:
                bucket.append(len(records))
                records.append(({'representative': [index, layer], 'members': []}, array('H', sorted(image))))
        summaries.append({**census, 'cumulative_checked_classes': len(records)})
    return summaries, records, len(buckets)


def group(frontiers, data, previous=()):
    prefixes = [[data['L1'], data['L2'], third] for third in data['L3s']]
    return group_images(frontiers, prefixes, 14, previous)


def idle_dominations(records, data):
    """Link a class to a strictly smaller image obtained by an added idle-pair gate."""
    membership = {}
    for class_index, (record, _) in enumerate(records):
        index, layer = record['representative']
        membership[index, tuple(map(tuple, layer))] = class_index
        for index, layer, _, _ in record['members']:
            membership[index, tuple(map(tuple, layer))] = class_index

    links = {}
    by_representative = defaultdict(list)
    for index, layer in membership:
        if len(layer) < 7:
            by_representative[index].append(layer)
    for index in sorted(by_representative):
        image = fastcore.outputs(14, [data['L1'], data['L2'], data['L3s'][index]])
        nonredundant = set(fastcore.nonredundant(14, image))
        for layer in by_representative[index]:
            source = membership[index, layer]
            if source in links:
                continue
            idle = sorted(set(range(14)) - {wire for edge in layer for wire in edge})
            before = fastcore.apply_layer(14, image, layer)
            for edge in combinations(idle, 2):
                if edge not in nonredundant:
                    continue
                larger = tuple(sorted(layer + (edge,)))
                target = membership.get((index, larger))
                if target is None or source == target:
                    continue
                after = fastcore.apply_layer(14, before, (edge,))
                if after < before:
                    assert len(after) == len(records[target][1]) < len(records[source][1])
                    links[source] = {'source_class': source, 'target_class': target, 'representative': index,
                                     'fourth': layer, 'added': edge, 'before': len(before), 'after': len(after)}
                    break
    return list(links.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('frontier', type=Path, help='JSONL from diamond_frontier.py --matchings')
    parser.add_argument('--prior-map', type=Path, help='extend an existing set of checked image classes')
    parser.add_argument('--witnesses', type=Path, help='write a gzip-compressed JSON file of checked maps')
    args = parser.parse_args()
    if not fastcore.available:
        parser.error('fastcore could not be built')
    with args.frontier.open() as stream:
        frontiers = [json.loads(line) for line in stream if line.strip()]
    data = json.loads((HAND / 'case0_exceptional.json').read_text())
    previous = []
    if args.prior_map:
        with gzip.open(args.prior_map, 'rt') as stream:
            previous = json.load(stream)['classes']
    summaries, records, buckets = group(frontiers, data, previous)
    links = idle_dominations(records, data)
    if args.witnesses:
        with gzip.open(args.witnesses, 'wt') as stream:
            json.dump({'classes': [record for record, _ in records], 'idle_dominations': links},
                      stream, separators=(',', ':'))
    print(json.dumps({'per_prefix': summaries, 'invariant_buckets': buckets,
                      'checked_equivalence_classes': len(records),
                      'strict_idle_dominations': len(links),
                      'independent_classes_after_dominance': len(records) - len(links)}, indent=2))


if __name__ == '__main__':
    main()
