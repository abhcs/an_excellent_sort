#!/usr/bin/env python3
"""Group screened fourth matchings by explicitly checked image equivalences."""

import argparse
from collections import defaultdict
import gzip
from itertools import combinations
import json
from pathlib import Path
import sys

from diamond_frontier import HAND


sys.path.insert(0, str(HAND.parent))
import fastcore


def check_map(source, target, permutation, complement):
    image = {sum(1 << target_wire for source_wire, target_wire in enumerate(permutation)
                 if (bool(word & (1 << source_wire)) != complement)) for word in source}
    return image == target


def group(frontiers, data):
    records = []
    buckets = defaultdict(list)
    summaries = []
    for frontier in sorted(frontiers, key=lambda row: row['representative']):
        index = frontier['representative']
        prefix = [data['L1'], data['L2'], data['L3s'][index]]
        after_three = fastcore.outputs(14, prefix)
        rows = [tuple(map(tuple, layer)) for layer in frontier['fourths']]
        keys = fastcore.child_keys(14, after_three, rows)
        census = {'representative': index, 'fourths': len(rows),
                  'invariant_buckets': len({key[3] for key in keys})}
        for layer, key in zip(rows, keys):
            image = fastcore.apply_layer(14, after_three, layer)
            bucket = buckets[key[3]]
            for group_index in bucket:
                record, representative_image = records[group_index]
                if image == representative_image:
                    witness = tuple(range(14)), False
                else:
                    witness = fastcore.equivalent(image, representative_image, 14)
                if witness is None:
                    continue
                permutation, complement = witness
                if sorted(permutation) != list(range(14)) or not check_map(
                    image, representative_image, permutation, complement
                ):
                    raise ValueError(f'invalid wire map for representative {index}, layer {layer}')
                record['members'].append([index, layer, permutation, complement])
                break
            else:
                bucket.append(len(records))
                records.append(({'representative': [index, layer], 'members': []}, image))
        summaries.append({**census, 'cumulative_checked_classes': len(records)})
    return summaries, records, len(buckets)


def idle_dominations(records, data):
    """Link a class to a strictly smaller image obtained by an added idle-pair gate."""
    membership = {}
    for class_index, (record, _) in enumerate(records):
        index, layer = record['representative']
        membership[index, layer] = class_index
        for index, layer, _, _ in record['members']:
            membership[index, layer] = class_index

    links = {}
    for index in sorted({index for index, _ in membership}):
        image = fastcore.outputs(14, [data['L1'], data['L2'], data['L3s'][index]])
        nonredundant = set(fastcore.nonredundant(14, image))
        for prefix_index, layer in membership:
            if prefix_index != index or len(layer) == 7:
                continue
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
    parser.add_argument('--witnesses', type=Path, help='write a gzip-compressed JSON file of checked maps')
    args = parser.parse_args()
    if not fastcore.available:
        parser.error('fastcore could not be built')
    with args.frontier.open() as stream:
        frontiers = [json.loads(line) for line in stream if line.strip()]
    data = json.loads((HAND / 'case0_exceptional.json').read_text())
    summaries, records, buckets = group(frontiers, data)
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
