"""Verify common three-layer prefix families via matching counts and LRAT."""

from argparse import ArgumentParser
from functools import cache
import gzip
from hashlib import sha256
from itertools import combinations
import json
from math import prod
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from common_endpoint_merger import SYMMETRIC_ROWS, WIDTH, full_words
from common_merger_host_cover import SORTERS, align, census, select
from interval_suffix_catalogues import interval_rows
from netsat import Model, apply_layers, is_sorted
from preparation_image_cover import fastcore
from rank_activity import bit_positions


DATA = Path(__file__).with_name('results')


class Clauses:
    def __init__(self):
        self.rows = []

    def add_clause(self, clause):
        self.rows.append(clause)


def witness_traces(width, images, prefix, required, targets):
    """Find a preimage for each target using swaps only on the required edges."""
    traces = tuple(set() for _ in prefix)
    required = tuple(set(layer) for layer in required)
    for image in images:
        picked = {}
        for start in image:
            word, swaps, path = start, 0, []
            for layer, mandatory in zip(prefix, required, strict=True):
                for a, b in layer:
                    if word >> a & 1 and not word >> b & 1:
                        if (a, b) not in mandatory:
                            break
                        word ^= (1 << a) | (1 << b)
                        swaps += 1
                else:
                    path.append(word)
                    continue
                break
            else:
                candidate = swaps, start, path
                if word in targets and (word not in picked or candidate < picked[word]):
                    picked[word] = candidate
        if picked.keys() != targets:
            raise ValueError('A projected image lacks a target trace using just the required swaps')
        for _, _, path in picked.values():
            for states, word in zip(traces, path, strict=True):
                states.add(word | ((1 << WIDTH) - (1 << width)))
    return traces


def matching_counts(required, states):
    """Count extensions by size, allowing any additional ordered comparison."""
    occupied = {wire for edge in required for wire in edge}
    if len(occupied) != 2 * len(required):
        raise ValueError('Required comparisons do not form a matching')
    free = ((1 << WIDTH) - 1) ^ sum(1 << wire for wire in occupied)
    neighbors = [0] * WIDTH
    for a, b in combinations(bit_positions(free), 2):
        if all(not (row >> a & 1) or row >> b & 1 for row in states):
            neighbors[a] |= 1 << b
            neighbors[b] |= 1 << a

    @cache
    def visit(remaining):
        if not remaining:
            return (1,)
        bit = remaining & -remaining
        rest = remaining ^ bit
        totals = list(visit(rest))
        totals.extend([0] * (remaining.bit_count() // 2 + 1 - len(totals)))
        for mate in bit_positions(neighbors[bit.bit_length() - 1] & rest):
            for size, ways in enumerate(visit(rest ^ (1 << mate)), 1):
                totals[size] += ways
        return tuple(totals)

    return (0,) * len(required) + visit(free)


def check_lrat(checker, archive, width, rows, digest, *, depth=5, cosat=False):
    sink = Clauses()
    model = Model(width, depth, rows, phi=True, cosat=cosat, nored0=False, clause_sink=sink)
    for row in rows:
        model.add_input(row)
    cnf = (f'p cnf {model.nv} {len(sink.rows)}\n' +
           ''.join(' '.join(map(str, clause)) + ' 0\n' for clause in sink.rows)).encode()
    check_lrat_cnf(checker, archive, cnf, digest)


def check_lrat_cnf(checker, archive, cnf, digest):
    if sha256(cnf).hexdigest() != digest:
        raise ValueError('The regenerated comparator formula differs from the certified formula')
    with TemporaryDirectory() as directory:
        path = Path(directory)
        (path / 'problem.cnf').write_bytes(cnf)
        proof = path / 'proof.lrat'
        if archive.suffix == '.zst':
            subprocess.run(['zstd', '-d', '-q', str(archive), '-o', str(proof)], timeout=30, check=True)
        else:
            proof.write_bytes(gzip.decompress(archive.read_bytes()))
        result = subprocess.run([str(checker), 'problem.cnf', 'proof.lrat'], cwd=path,
                                capture_output=True, text=True, timeout=30, check=True)
        if 'c VERIFIED' not in result.stdout.splitlines():
            raise ValueError('The LRAT proof was not verified')


def check_common_tail_after_two(hosts, prefix, tail):
    if len(tail) != 6 or any(
        len({wire for edge in layer for wire in edge}) != 2 * len(layer)
        or any(not 0 <= a < b < WIDTH for a, b in layer) for layer in tail
    ):
        raise ValueError('The common-image witness is not six standard matchings')
    shared = None
    for host in hosts:
        image = full_words(host['ordinary'])
        for layer in prefix:
            image = fastcore.apply_layer(WIDTH, image, layer)
        shared = image if shared is None else shared & image
    if not all(is_sorted(apply_layers(tail, row), WIDTH) for row in shared):
        raise ValueError('A common state fails the six-layer completion')
    return len(shared)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--checker', type=Path, required=True, help='path to the independent lrat-check executable')
    args = parser.parse_args()
    checker = args.checker.resolve()
    data = census()
    covered, hosts, _ = select(data, align(data, SYMMETRIC_ROWS))
    nets = json.loads(SORTERS.read_text())
    certificates = json.loads((DATA / 'common-merger-three-certs.json').read_text())
    families = []
    for name, record in certificates.items():
        start, width = record['interval']
        if start != 0 or not 0 < width <= WIDTH:
            raise ValueError('The certificate requires a left-aligned slice')
        prefix = tuple(tuple((a, b) for a, b in layer if b < width) for layer in nets[name][:3])
        required = tuple(tuple(map(tuple, layer)) for layer in record['required'])
        if any(not set(mandatory) <= set(layer) for mandatory, layer in zip(required, prefix, strict=True)):
            raise ValueError('A required swap is absent from the recorded comparison schedule')
        rows = frozenset(record['rows'])
        if len(rows) != len(record['rows']) or any(not 0 <= row < 1 << width for row in rows):
            raise ValueError('Malformed shared row support')
        images = (interval_rows(WIDTH, full_words(host['ordinary']), 0, width) for host in hosts)
        states = witness_traces(width, images, prefix, required, rows)
        check_lrat(checker, DATA / f'common-merger-three-{name}.lrat.gz',
                   width, sorted(rows), record['cnf_sha256'])
        counts = tuple(matching_counts(edges, words) for edges, words in zip(required, states, strict=True))
        family = prod(map(sum, counts))
        dense_family = prod(layer[8] if len(layer) > 8 else 0 for layer in counts)
        families.append((required, family, dense_family))
        print(f'{name} LRAT verified on {len(rows)} shared rows. Excluded {family:,} labelled prefixes,'
              f' including {dense_family:,} with eight comparisons in every layer.')
        common = check_common_tail_after_two(hosts, nets[name][:2], record['positive_common_tail_after_two'])
        print(f'After two fixed layers, a verified six-layer tail sorts the {common} common states.')
    for (left, _, _), (right, _, _) in combinations(families, 2):
        if not any(a != b and set(a).intersection(b) for u, v in zip(left, right, strict=True)
                   for a in u for b in v):
            raise ValueError('The prefix families may overlap')
    print(f'{sum(total for _, total, _ in families):,} disjoint labelled prefixes in total,'
          f' including {sum(dense for _, _, dense in families):,} with all three matchings of size eight.')
    print(f'The two prefix exclusions hold on {len(hosts)} projected images covering {covered} starts.')


if __name__ == '__main__':
    main()
