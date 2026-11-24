#!/usr/bin/env python3
"""Encode and independently check the four diamond completions through depth nine."""

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import signal
import subprocess
import sys

from diamond_frontier import HAND


RESULTS = HAND.parent / 'results'
ARTIFACTS = RESULTS / 'diamond-prefix-lrat'
sys.path.insert(0, str(HAND.parent.parent / 'd18-search'))
import netsat


class Clauses:
    def __init__(self):
        self.rows = []

    def add_clause(self, clause):
        self.rows.append(clause)


def encode(data, index, cnf):
    prefix = [data['L1'], data['L2'], data['L3s'][index]]
    outputs = sorted(x for x in netsat.prefix_images(14, prefix) if not netsat.is_sorted(x, 14))
    clauses = Clauses()
    model = netsat.Model(14, 6, outputs, clause_sink=clauses)
    for x in outputs:
        model.add_input(x)
    assert model.ncl == len(clauses.rows)
    with cnf.open('w') as stream:
        print(f'p cnf {model.nv} {model.ncl}', file=stream)
        for clause in clauses.rows:
            print(*clause, 0, file=stream)
    return {'representative': index, 'prefix': prefix, 'unsorted_vectors': len(outputs),
            'variables': model.nv, 'clauses': model.ncl, 'cnf_sha256': sha256(cnf)}


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify(cnf, proof, checker, log):
    if proof.suffix == '.gz':
        with subprocess.Popen(['gzip', '-dc', str(proof)], stdout=subprocess.PIPE) as source:
            check = subprocess.run([checker, str(cnf)], stdin=source.stdout, capture_output=True, text=True)
            source.stdout.close()
            decompressed = source.wait()
        # lrat-check may stop at the first empty clause without reading trailing deletions.
        if decompressed not in (0, -signal.SIGPIPE):
            raise RuntimeError(f'cannot read proof archive {proof}')
    else:
        check = subprocess.run([checker, str(cnf), str(proof)], capture_output=True, text=True)
    log.write_text(check.stdout + check.stderr)
    if check.returncode != 0 or 'c VERIFIED' not in check.stdout.splitlines():
        raise RuntimeError(f'LRAT check failed. See {log}')


def case(index, data, directory, mode, solver, checker, seconds):
    cnf = directory / f'{index}.cnf'
    record = encode(data, index, cnf)
    if mode == 'encode':
        return record
    proof = directory / f'{index}.lrat'
    solver_log = directory / f'{index}.solver.log'
    if mode == 'solve':
        with solver_log.open('w') as stream:
            command = [solver, '-t', str(seconds), '--lrat', '--binary=false', str(cnf), str(proof)]
            run = subprocess.run(command, stdout=stream, stderr=subprocess.STDOUT)
        if run.returncode != 20:
            raise RuntimeError(f'{index} produced no UNSAT certificate. See {solver_log}')
    elif not proof.is_file():
        proof = directory / f'{index}.lrat.gz'
        if not proof.is_file():
            raise FileNotFoundError(proof)
    verify(cnf, proof, checker, directory / f'{index}.check.log')
    return {**record, 'proof': proof.name, 'proof_bytes': proof.stat().st_size,
            'proof_sha256': sha256(proof), 'lrat': 'VERIFIED', 'surviving_fourths': 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('encode', 'solve', 'check'))
    parser.add_argument('--directory', type=Path, default=ARTIFACTS)
    parser.add_argument('--solver', default=shutil.which('cadical'))
    parser.add_argument('--checker', default=shutil.which('lrat-check'))
    parser.add_argument('--seconds', type=int, default=900)
    parser.add_argument('--cases', type=int, nargs='+', choices=range(4), default=list(range(4)))
    args = parser.parse_args()
    if args.mode == 'solve' and args.solver is None:
        parser.error('provide --solver /path/to/cadical')
    if args.mode != 'encode' and args.checker is None:
        parser.error('provide --checker /path/to/lrat-check')
    args.directory.mkdir(parents=True, exist_ok=True)
    data = json.loads((HAND / 'case0_exceptional.json').read_text())
    for index in args.cases:
        print(json.dumps(case(index, data, args.directory, args.mode,
                              args.solver, args.checker, args.seconds)), flush=True)


if __name__ == '__main__':
    main()
