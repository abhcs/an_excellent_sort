#!/usr/bin/env python3
"""Measure the initial input support and short gate clauses of the four LRATs."""

import argparse
from bisect import bisect_left
from collections import Counter
import gzip
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from diamond_certificates import ARTIFACTS, Clauses, netsat
from diamond_frontier import HAND


def audit(index, data, scanner, proof):
    prefix = [data['L1'], data['L2'], data['L3s'][index]]
    inputs = sorted(x for x in netsat.prefix_images(14, prefix) if not netsat.is_sorted(x, 14))
    model = netsat.Model(14, 6, inputs, clause_sink=Clauses())
    gates = {v: (t + 4, edge) for t, row in enumerate(model.g) for edge, v in row.items()}
    structural = model.ncl
    ends = []
    for x in inputs:
        model.add_input(x)
        ends.append(model.ncl)
    command = [str(scanner), str(proof), str(model.ncl), str(max(gates))]
    extracted = subprocess.run(command, text=True, capture_output=True, check=True).stdout

    roots = Counter()
    structural_roots = 0
    negative_paths, disjoint_fourths = set(), set()
    for line in extracted.splitlines():
        kind, *rest = line.split()
        clause_id, *literals = map(int, rest)
        if kind == 'I':
            if clause_id <= structural:
                structural_roots += 1
            else:
                roots[inputs[bisect_left(ends, clause_id)]] += 1
            continue
        if not all(v < 0 for v in literals):
            continue
        chosen = tuple(sorted(gates[-v] for v in literals))
        layers = tuple(layer for layer, _ in chosen)
        if layers == (4, 5, 6, 7):
            negative_paths.add(chosen)
        if layers == (4, 4) and len({i for _, edge in chosen for i in edge}) == 4:
            disjoint_fourths.add(chosen)

    def span(clause):
        wires = [i for _, edge in clause for i in edge]
        return max(wires) - min(wires)

    summary = {'representative': index, 'input_groups': len(inputs), 'touched_input_groups': len(roots),
               'initial_structural_antecedents': structural_roots,
               'initial_input_antecedents': sum(roots.values()),
               'touched_groups_by_ones': dict(sorted(Counter(x.bit_count() for x in roots).items())),
               'negative_four_layer_clauses': len(negative_paths),
               'negative_four_layer_clauses_span_at_most_five': sum(span(p) <= 5 for p in negative_paths),
               'negative_disjoint_fourth_pairs': len(disjoint_fourths)}
    return summary, negative_paths, disjoint_fourths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=ARTIFACTS)
    args = parser.parse_args()
    data = json.loads((HAND / 'case0_exceptional.json').read_text())
    rows = []
    paths, pairs = [], []
    with TemporaryDirectory() as temp:
        scanner = Path(temp) / 'extract'
        source = HAND / 'diamond_lrat_extract.c'
        subprocess.run(['cc', '-O3', str(source), '-o', str(scanner)], check=True)
        for index in range(4):
            proof = args.directory / f'{index}.lrat'
            if proof.is_file():
                row, path_set, pair_set = audit(index, data, scanner, proof)
            else:
                proof = Path(temp) / 'proof.lrat'
                with gzip.open(args.directory / f'{index}.lrat.gz', 'rb') as packed, proof.open('wb') as raw:
                    shutil.copyfileobj(packed, raw, length=1 << 20)
                row, path_set, pair_set = audit(index, data, scanner, proof)
            rows.append(row)
            paths.append(path_set)
            pairs.append(pair_set)
    print(json.dumps({'proofs': rows, 'identical_four_layer_clauses_in_all_four': len(set.intersection(*paths)),
                      'identical_disjoint_fourth_pairs_in_all_four': len(set.intersection(*pairs))}, indent=2))


if __name__ == '__main__':
    main()
