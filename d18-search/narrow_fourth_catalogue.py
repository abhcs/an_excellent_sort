#!/usr/bin/env python3
"""Reuse six- and five-layer bounds on fourth matchings projected to eleven wires."""

from argparse import ArgumentParser
from array import array
from collections import Counter
from hashlib import sha256
from itertools import chain, combinations, permutations
import json
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory

from cut_three_sparse_images import sparse_first
from d17_cut_four import D17CutBank, unordered_pairs
from diamond_classes import fastcore, mapped_image
from local_fourth_switches import relabel_matching
from prefix_compression import restriction_state, restrictions, two_layer_schedules
from preparation_comparisons import minimum_comparisons, minimum_five_layer_comparisons
from signed_fourth_cover import edges_in


WIDTH = 11
IDENTITY = tuple(range(WIDTH))
BITS = {edge: 1 << i for i, edge in enumerate(combinations(IDENTITY, 2))}
FIRST = sparse_first(2)
SECOND_LAYERS = (((0, 4), (5, 6)), ((4, 5), (6, 7)), ((0, 2), (4, 5)))


def fifth_scopes(prefix, available):
    """Minimum effective fifth comparisons on the full image and its signed restrictions."""
    minimum = minimum_five_layer_comparisons(WIDTH) - sum(map(len, prefix))
    gates = tuple(edge for layer in prefix for edge in layer)
    if next(two_layer_schedules(gates, 4), None) is not None:
        # Two capped preparation layers, a capped fifth, and five more layers
        # would give a depth-eight eleven-wire sorter forbidden by S11.
        minimum = max(minimum, 5)
    yield available, minimum

    for width in (10, 9):
        for signs in restrictions(WIDTH, width):
            gates, tracks, functions = restriction_state(prefix, signs)
            minimum = minimum_five_layer_comparisons(width) - len(gates)
            if minimum <= 0:
                continue
            real = {wire: functions[track] for wire, track in enumerate(tracks) if track in functions}
            scope = frozenset((a, b) for a, b in available if a in real and b in real
                              and real[a] & ~real[b] and real[b] & ~real[a])
            yield scope, minimum


def possible_fifths(prefix, image):
    """Generate the projected fifths that meet every necessary count."""
    available = frozenset(unordered_pairs(WIDTH, image))
    bounds = {}
    for scope, minimum in fifth_scopes(prefix, available):
        if minimum > min(5, len(scope)):
            return
        bounds[scope] = max(bounds.get(scope, 0), minimum)
    scopes = sorted(bounds.items(), key=lambda row: (len(row[0]) / row[1], -row[1], sorted(row[0])))
    reduced = []
    for scope, minimum in scopes:
        if not any(previous <= scope and bound >= minimum for previous, bound in reduced):
            reduced.append((scope, minimum))
    fifths = fastcore.canonical_layers(WIDTH, available, 5, [(IDENTITY, False)], requirements=reduced[:64])
    extra = [(sum(BITS[edge] for edge in scope), minimum) for scope, minimum in reduced[64:]]
    for fifth in fifths:
        mask = sum(BITS[edge] for edge in fifth)
        if all((mask & scope).bit_count() >= minimum for scope, minimum in extra):
            yield fifth


def five_layer_witness(image, banks):
    """Find a checked five-layer refutation on the whole image or a signed slice."""
    states = array('H', sorted(image))
    for source in banks:
        width = source.width
        if width == WIDTH:
            if source.excludes_image(image):
                return width
            continue
        match = source.library.signed(width, states, budget=350, ambient=WIDTH)
        if match is not None:
            ref, real, fixed, dual, order = match
            if real.bit_count() != width or real & fixed or (real | fixed) >> WIDTH:
                raise ValueError('Invalid signed slice in the five-layer refutation')
            source.checked_map((ref, dual, order), tuple(edges_in(real)), fixed, image)
            return width
    return None


def checked_symmetries(prefix, image):
    """Return a verified signed symmetry group for a narrow preparation."""
    group, complete = fastcore.automorphisms(image, WIDTH, budget=2_000_000)
    if complete:
        if (IDENTITY, False) not in group or any(
            tuple(sorted(order)) != IDENTITY or mapped_image(image, order, dual) != image
            for order, dual in group
        ):
            raise ValueError('Invalid symmetry of the narrow image')
    else:
        # The subgroup permuting untouched wires already quotients the large
        # factorial symmetry. Adjacent transpositions generate that subgroup.
        occupied = {wire for layer in prefix for edge in layer for wire in edge}
        free = tuple(wire for wire in IDENTITY if wire not in occupied)
        for a, b in zip(free, free[1:]):
            swap = list(IDENTITY)
            swap[a], swap[b] = b, a
            if mapped_image(image, swap, False) != image:
                raise ValueError('An untouched-wire transposition fails the image check')
        group = []
        for permutation in permutations(free):
            order = list(IDENTITY)
            for wire, mapped in zip(free, permutation):
                order[wire] = mapped
            group.append((tuple(order), False))

    return group


def fourth_catalogue(second, bank, *, replay_five=False):
    """Return labelled fourths still possible for a two-by-two preparation, and orbit counts."""
    if (len(second) != 2 or len({wire for edge in second for wire in edge}) != 4
            or any(not 0 <= a < b < WIDTH for a, b in second)):
        raise ValueError('Expected two disjoint ascending comparisons on eleven wires')
    prefix = FIRST, second
    image = fastcore.outputs(WIDTH, prefix)
    active = unordered_pairs(WIDTH, image)
    group = checked_symmetries(prefix, image)

    minimum = minimum_comparisons(WIDTH) - sum(map(len, prefix))
    fourths = fastcore.canonical_layers(WIDTH, active, 5, group, requirements=[(active, minimum)])
    counts = Counter()
    allowed = set()
    five_layer_banks = tuple(bank.five_layer_bank(width) for width in (WIDTH, 9, 10)) if replay_five else ()
    for fourth in fourths:
        child = fastcore.apply_layer(WIDTH, image, fourth)
        if bank.excludes_image(child):
            counts['six-layer image inclusion'] += 1
            continue
        fifths = possible_fifths((*prefix, fourth), child)
        first = next(fifths, None)
        if first is None:
            counts['no fifth satisfying the comparison bounds'] += 1
            continue
        if five_layer_banks and all(
            five_layer_witness(fastcore.apply_layer(WIDTH, child, fifth), five_layer_banks)
            for fifth in chain((first,), fifths)
        ):
            counts['all fifths refuted by five-layer images'] += 1
            continue
        counts['remaining'] += 1
        # A signed image relabelling transports unordered pairs. Any
        # deterministic output swaps can be routed into the next layer.
        allowed.update(relabel_matching(fourth, order) for order, _ in group)
    return allowed, counts


def catalogue_cache(directory):
    """Namespace reusable catalogue results by the proof implementation and inputs."""
    from r0381_sparse_thirds import CERTIFICATE
    from signed_branch_replay import fixed_third_receipt_directory

    shared = fixed_third_receipt_directory(directory, sha256(CERTIFICATE.read_bytes()).hexdigest())
    local = Path(__file__).parent
    identity = sha256(f'projected-fourth-v1 {shared.name}'.encode())
    for path in (Path(__file__), local / 'cut_three_sparse_images.py', local / 'local_fourth_switches.py'):
        identity.update(sha256(path.read_bytes()).digest())
    return directory / 'projected-fourths' / identity.hexdigest()


def load_catalogue_record(directory):
    """Read a locally generated catalogue receipt after checking its content digest."""
    for path in sorted(directory.glob('*.json')):
        data = path.read_bytes()
        if sha256(data).hexdigest() == path.stem:
            return json.loads(data)
    return None


def save_catalogue_record(directory, record):
    data = (json.dumps(record, separators=(',', ':')) + '\n').encode()
    directory.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=directory, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            temporary.replace(directory / (sha256(data).hexdigest() + '.json'))
        finally:
            temporary.unlink(missing_ok=True)


def replay_catalogue(second, bank, *, replay_five=False, cache=None):
    if cache is None:
        return fourth_catalogue(second, bank, replay_five=replay_five)

    key = sha256(json.dumps([second, replay_five], separators=(',', ':')).encode()).hexdigest()
    directory = cache / key
    record = load_catalogue_record(directory)
    if record is not None:
        scope = unordered_pairs(WIDTH, fastcore.outputs(WIDTH, (FIRST, second)))
        allowed = {tuple(map(tuple, layer)) for layer in record['allowed']}
        if len(allowed) != len(record['allowed']) or any(
            len(layer) not in (4, 5) or len({v for edge in layer for v in edge}) != 2 * len(layer)
            or not scope.issuperset(layer) for layer in allowed
        ):
            raise ValueError('Invalid cached eleven-wire catalogue')
        counts = record['counts']
        if any(type(value) is not int or value < 0 for value in counts.values()):
            raise ValueError('Invalid cached eleven-wire orbit count')
        return allowed, Counter(counts)

    allowed, counts = fourth_catalogue(second, bank, replay_five=replay_five)
    save_catalogue_record(directory, dict(allowed=sorted(allowed), counts=counts))
    return allowed, counts


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--replay-five', action='store_true',
                        help='use checked D(17) five-layer refutations on each possible fifth')
    args = parser.parse_args()
    with TemporaryDirectory(prefix='d18-narrow-fourth-catalogue-') as temporary:
        bank = D17CutBank(Path(temporary))
        for second in SECOND_LAYERS:
            allowed, counts = fourth_catalogue(second, bank, replay_five=args.replay_five)
            print(second, dict(counts), len(allowed), 'labelled fourths remain', flush=True)


if __name__ == '__main__':
    main()
