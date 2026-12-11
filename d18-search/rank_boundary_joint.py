"""Replay joint one- and zero-certificate bounds at the middle boundary."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from itertools import combinations_with_replacement
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from rank_boundary_cuts import POTENTIALS, WIDTH, cover_bounds, read_cover, validate_potentials


HALF = WIDTH // 2
CAP = HALF + 1
LAYERS = 4
PROOFS = Path(__file__).with_name('results') / 'rank-boundary-joint'


def compare(left, right):
    a, b = left
    c, d = right
    return (min(CAP, a + c), min(b, d)), (min(a, c), min(CAP, b + d))


def row(sense, rhs, coefficients):
    return sense, rhs, tuple(sorted((name, value) for name, value in coefficients.items() if value))


def flow_model(profile):
    """Count uses of each pair or idle type in each open matching."""
    initial = Counter((min(a, CAP), min(b, CAP)) for a, b in profile)
    types = sorted(initial)
    previous = {}
    variables = []
    constraints = []
    for layer in range(LAYERS):
        consumed = defaultdict(Counter)
        produced = defaultdict(Counter)
        for i, kind in enumerate(types):
            name = f'i{layer}_{i}'
            variables.append(name)
            consumed[kind][name] += 1
            produced[kind][name] += 1
        for i, (left, right) in enumerate(combinations_with_replacement(types, 2)):
            name = f'e{layer}_{i}'
            variables.append(name)
            consumed[left][name] += 1
            consumed[right][name] += 1
            for kind in compare(left, right):
                produced[kind][name] += 1
        for kind in types:
            balance = consumed[kind]
            balance.subtract(previous.get(kind, {}))
            constraints.append(row('E', initial[kind] if layer == 0 else 0, balance))
        previous = produced
        types = sorted(produced)

    neither, left_only, right_only = Counter(), Counter(), Counter()
    for (a, b), counts in previous.items():
        if a < CAP and b < CAP:
            neither.update(counts)
        elif b < CAP:
            left_only.update(counts)
        elif a < CAP:
            right_only.update(counts)
    constraints.extend((row('E', 0, neither), row('L', HALF, left_only), row('L', HALF, right_only)))
    return variables, constraints


def write_lp(path, variables, constraints):
    lines = ['Minimize', ' obj: dummy', 'Subject To']
    for sense, value, coefficients in constraints:
        terms = ' '.join(f'{coefficient:+d} {name}' for name, coefficient in coefficients)
        relation = '=' if sense == 'E' else '<='
        lines.append(f' {terms or "+0 dummy"} {relation} {value}')
    lines.extend(('Bounds', ' dummy = 0', 'Generals'))
    lines.extend(' ' + ' '.join(variables[i:i + 40]) for i in range(0, len(variables), 40))
    path.write_text('\n'.join([*lines, 'End', '']))


def read_header(stream, variables, constraints):
    """Bind the independent arithmetic proof to this exact flow model."""
    def fields(label=None):
        parts = stream.readline().split()
        if not parts or (label is not None and parts[0] != label):
            raise ValueError(f'Unexpected VIPR header line {parts}')
        return parts

    def coefficients(parts):
        count, *entries = parts
        pairs = dict(zip(map(names.__getitem__, map(int, entries[::2])),
                         map(int, entries[1::2]), strict=True))
        if len(pairs) != int(count):
            raise ValueError('Invalid number of VIPR coefficients')
        return pairs

    fields('VER')
    _, count = fields('VAR')
    names = [fields()[0].removeprefix('t_') for _ in range(int(count))]
    if sorted(names) != sorted([*variables, 'dummy']):
        raise ValueError('Wrong VIPR variables')
    _, count = fields('INT')
    integer_names = [names[int(fields()[0])] for _ in range(int(count))]
    if sorted(integer_names) != sorted(variables):
        raise ValueError('Wrong VIPR integrality declarations')
    if fields('OBJ') != ['OBJ', 'min'] or coefficients(fields()) != {'dummy': 1}:
        raise ValueError('Wrong VIPR objective')
    _, count, _ = fields('CON')
    actual = []
    for _ in range(int(count)):
        _, sense, rhs, *terms = fields()
        actual.append(row(sense, int(rhs), coefficients(terms)))
    expected = [*constraints, *(row('G', 0, {name: 1}) for name in names), row('L', 0, {'dummy': 1})]
    if Counter(actual) != Counter(expected) or fields('RTP') != ['RTP', 'infeas']:
        raise ValueError('VIPR certificate does not prove infeasibility of the expected model')


def saved_proofs():
    raw = json.loads((PROOFS / 'profiles.json').read_text())
    return {name: tuple(map(tuple, profile)) for name, profile in raw.items()}


def full_cover_profiles():
    return tuple(tuple(sorted(profile)) for profile in read_cover())


def verify(checker):
    profiles = full_cover_profiles()
    groups = Counter(profiles)
    proofs = saved_proofs()
    proved_profiles = set(proofs.values())
    if len(proved_profiles) != len(proofs) or not proved_profiles <= groups.keys():
        raise ValueError('Invalid list of proved profiles')
    with TemporaryDirectory(prefix='d18-joint-') as work:
        proof = Path(work) / 'proof.vipr'
        for name, profile in proofs.items():
            with proof.open('wb') as stream:
                subprocess.run(['zstd', '-dc', PROOFS / f'{name}.vipr.zst'], stdout=stream, check=True)
            with proof.open() as stream:
                read_header(stream, *flow_model(profile))
            result = subprocess.run([checker, proof], capture_output=True, text=True, check=True)
            if 'Successfully verified infeasibility.' not in result.stdout:
                raise ValueError(f'VIPR did not verify {name}')
            print(f'{name}: verified for {groups[profile]} starts', flush=True)
    weights = json.loads(POTENTIALS.read_text())
    left, right = cover_bounds(profiles, HALF, LAYERS, validate_potentials(HALF, weights[str(HALF)]))
    scalar = left | right
    joint = {i for i, profile in enumerate(profiles) if profile in proved_profiles}
    print(f'Middle boundary after layer six: {len(scalar)} scalar, {len(joint)} joint,'
          f' {len(joint | scalar)} distinct starts.')


def main():
    parser = ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--checker', type=Path, help='path to the independent VIPR checker')
    mode.add_argument('--write-models', type=Path, help='directory for the profile LP models')
    args = parser.parse_args()
    if args.checker:
        verify(args.checker.resolve())
    else:
        args.write_models.mkdir(parents=True, exist_ok=True)
        for i, profile in enumerate(sorted(set(full_cover_profiles()))):
            write_lp(args.write_models / f'profile-{i:02d}.lp', *flow_model(profile))


if __name__ == '__main__':
    main()
