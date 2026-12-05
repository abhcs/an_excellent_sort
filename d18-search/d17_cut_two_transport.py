"""Carry checked D(17) exclusions through a third that acts by fixed routing."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from signed_fourth_cover import BITS, edges_in


def additional_fourth_scopes(known, proposed):
    """Return the proposed masks that have no subset among the other requirements."""
    known = set(known)
    proposed = set(proposed) - known
    if not proposed or 0 in known:
        return []
    ordered = sorted(proposed, key=lambda scope: (scope.bit_count(), scope))
    byte_count = (len(ordered) + 7) // 8
    containing = [bytearray(byte_count) for _ in BITS]
    for index, scope in enumerate(ordered):
        byte, bit = divmod(index, 8)
        for edge in edges_in(scope):
            containing[edge][byte] |= 1 << bit

    columns = tuple(int.from_bytes(rows, 'little') for rows in containing)
    frequency = tuple(column.bit_count() for column in columns)

    def discard_supersets(pending, scope):
        supersets = pending
        for edge in sorted(edges_in(scope), key=frequency.__getitem__):
            supersets &= columns[edge]
            if not supersets:
                return pending
        return pending ^ supersets

    pending = (1 << len(ordered)) - 1
    for scope in sorted(known, key=lambda scope: (scope.bit_count(), scope)):
        pending = discard_supersets(pending, scope)
        if not pending:
            return []

    # The smallest surviving scope cannot contain any other surviving scope.
    # Retain it and discard all of its supersets together.
    extra = []
    while pending:
        index = (pending & -pending).bit_length() - 1
        scope = ordered[index]
        extra.append(scope)
        pending = discard_supersets(pending, scope)
    return extra


def cut_two_placements(bank, counter, image, directory, *, fibers=None):
    """Keep candidate maps for an exact cut-two image and D(17) bank."""
    data = (sorted(image), sorted((ref, sorted(words)) for ref, words in bank.images.items()))
    key = sha256(json.dumps(data).encode()).hexdigest()
    path = directory / (key + '.json')
    if path.is_file():
        return json.loads(path.read_bytes())
    if fibers is None:
        placements = [witness for witness, _ in bank.discover(counter, image)]
    else:
        placements = [match[0] for real, fixed, fiber in fibers
                      if (match := bank.match_signed_fiber(image, real, fixed, fiber)) is not None]
    directory.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=directory, mode='w', delete=False) as stream:
        temporary = Path(stream.name)
        json.dump(placements, stream, separators=(',', ':'))
    try:
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    return placements


class CutTwoTransport:
    def __init__(self, bank, counter, image, directory, *, fibers=None):
        self.bank = bank
        self.placements = [
            (ref, fixed, dual, tuple(order), bank.mapped_scope(ref, order))
            for ref, fixed, dual, order in cut_two_placements(bank, counter, image, directory, fibers=fibers)
        ]
        self.inversions = {}
        for ref, words in bank.images.items():
            inverted = {(a, b) for a in range(bank.width) for b in range(bank.width)
                        if a != b and any(word >> a & 1 and not word >> b & 1 for word in words)}
            self.inversions[ref, False] = inverted
            self.inversions[ref, True] = {(b, a) for a, b in inverted}

    def through(self, third):
        mask = sum(BITS[edge] for edge in third)
        routed = {}
        for ref, fixed, dual, order, scope in self.placements:
            if mask & scope:
                continue
            local = {wire: index for index, wire in enumerate(order)}
            route = {}
            high = fixed
            for a, b in third:
                left, right = local.get(a), local.get(b)
                if left is None:
                    swap = fixed >> a & 1 and (right is not None or not (fixed >> b & 1))
                elif right is None:
                    swap = not (fixed >> b & 1)
                else:
                    swap = (left, right) in self.inversions[ref, dual]
                if swap:
                    route[a], route[b] = b, a
                    if (fixed >> a & 1) != (fixed >> b & 1):
                        high ^= (1 << a) | (1 << b)
            new_order = tuple(route.get(wire, wire) for wire in order)
            new_scope = self.bank.mapped_scope(ref, new_order) if route else scope
            routed.setdefault(new_scope, (ref, high, dual, new_order))
        return routed

    def fourth_scopes(self, third, counter, image, legal):
        direct = self.bank.fourth_scopes(counter, image, legal)
        available = sum(BITS[edge] for edge in legal)
        inherited = {}
        for scope, witness in self.through(third).items():
            inherited.setdefault(scope & available, witness)
        # Keep a subset-minimal collection of new requirements. Check each
        # retained placement against the actual cut-three image.
        extra = additional_fourth_scopes(direct, inherited)
        for scope in extra:
            ref, fixed, dual, order = inherited[scope]
            self.bank.checked_map((ref, dual, tuple(range(self.bank.width))), order, fixed, image)
        print(f'{len(extra):,} additional D(17) scopes carried from cut two.', flush=True)
        return sorted([*direct, *extra], key=lambda scope: (scope.bit_count(), scope))
