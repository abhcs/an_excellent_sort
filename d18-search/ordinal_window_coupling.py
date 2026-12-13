"""Replay the signed-window control and transport across one adjacent exchange."""

from hashlib import sha256
import json

from diamond_classes import fastcore
from isolated_pair_descent import COVER, WIDTH
from netsat import verify_all
from two_layer_cover import half_blind_family, type_step


WINDOW = 9
OFFSETS = (-7, 1, -3, 1, -1, 3, 1, -1)


def periodic_tail(width):
    return tuple(tuple(tuple(sorted((even, even + offset)))
                       for even in range(0, width, 2) if 0 <= even + offset < width)
                 for offset in OFFSETS)


def interval(layers, low, length):
    return tuple(tuple((a - low, b - low) for a, b in layer if low <= a < b < low + length)
                 for layer in layers)


def transport_exchange(layers, lower):
    """Recompile on a reference order exchanging lower and lower + 1."""
    swap = {lower: lower + 1, lower + 1: lower}
    meeting = (lower, lower + 1)
    result = []
    for index, layer in enumerate(layers):
        result.append(tuple(sorted(tuple(sorted((swap.get(a, a), swap.get(b, b))))
                                   for a, b in layer)))
        if meeting in layer:
            result.extend(tuple(sorted(later)) for later in layers[index + 1:])
            break
    return tuple(result)


def relabel_reference(layers, order):
    """Independently assign reference ranks to ports after every comparison."""
    ranks = list(order)
    result = []
    for layer in layers:
        renamed = []
        for a, b in layer:
            ranks[a], ranks[b] = sorted((ranks[a], ranks[b]))
            renamed.append((ranks[a], ranks[b]))
        result.append(tuple(sorted(renamed)))
    return tuple(result)


def window_failures():
    phases = periodic_tail(WINDOW + 1)
    if not all(verify_all(WINDOW, interval(phases, low, WINDOW)) for low in (0, 1)):
        raise ValueError('The control does not sort both phases of a nine-wire window')
    tail = periodic_tail(WIDTH)
    failures = {}
    for lower in range(WIDTH - 1):
        reference = list(range(WIDTH))
        reference[lower:lower + 2] = lower + 1, lower
        moved = transport_exchange(tail, lower)
        if moved != relabel_reference(tail, reference):
            raise ValueError('The adjacent-exchange transport differs from direct relabelling')
        for low, sign in ((lower + 1, -1), (lower - WINDOW + 1, 1)):
            if 0 <= low <= WIDTH - WINDOW:
                failures[low, sign] = not verify_all(WINDOW, interval(moved, low, WINDOW))
    return {kind for kind, fails in failures.items() if fails}


def face_rows(signs):
    reals = tuple(i for i, sign in enumerate(signs) if not sign)
    base = sum(1 << i for i, sign in enumerate(signs) if sign > 0)
    rows = {base}
    for wire in reals:
        rows.update(row | 1 << wire for row in tuple(rows))
    return rows


def face_exchanges(faces):
    """Find signed nine-wire faces differing by one real-sentinel exchange."""
    for face in faces:
        low = face.count(-1)
        reals = tuple(i for i, sign in enumerate(face) if not sign)
        for wire, sign in enumerate(face):
            if not sign:
                continue
            for real in reals:
                other = list(face)
                other[wire], other[real] = 0, sign
                other = tuple(other)
                if other in faces and face < other:
                    yield (low, sign), face, other


def replay():
    failures = window_failures()
    if len(failures) != 18:
        raise ValueError('The control does not fail at every boundary orientation')

    raw = COVER.read_bytes()
    manifest = json.loads(COVER.with_suffix('.summary.json').read_text())
    starts = list(map(json.loads, raw.splitlines()))
    if len(starts) != 411 or sha256(raw).hexdigest() != manifest['sha256']:
        raise ValueError('The normalized eighteen-wire cover changed')
    pairs = covered = 0
    for start in starts:
        layers = start['layers']
        faces = {tuple(type_step(signs, layers[1]))
                 for signs in half_blind_family(WIDTH, layers).values()}
        exchanges = tuple(face_exchanges(faces))
        pairs += len(exchanges)
        if exchanges:
            kind, first, second = exchanges[0]
            image = fastcore.outputs(WIDTH, layers)
            if not (face_rows(first) | face_rows(second)) <= image or kind not in failures:
                raise ValueError(f'The transported failure does not apply to {start["case_id"]}')
            covered += 1
    if (pairs, covered) != (1597, 223):
        raise ValueError('The signed-face exchange census changed')
    print('Eight periodic layers sort all nine-wire windows on one ordinal chain.')
    print(f'{pairs:,} exchanged face pairs occur across {covered} of 411 starts.')
    print('At each of these starts a placement of the control passes one face and fails its exchanged face.')


if __name__ == '__main__':
    replay()
