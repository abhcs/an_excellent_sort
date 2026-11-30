"""Carry checked D(17) exclusions through a third that acts by fixed routing."""

from hashlib import sha256
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from signed_fourth_cover import BITS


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
        extra = []
        for scope, (ref, fixed, dual, order) in sorted(
                inherited.items(), key=lambda entry: (entry[0].bit_count(), entry[0])):
            if any(known & scope == known for known in direct) or any(
                    known & scope == known for known in extra):
                continue
            self.bank.checked_map((ref, dual, tuple(range(self.bank.width))), order, fixed, image)
            extra.append(scope)
        print(f'{len(extra):,} additional D(17) scopes carried from cut two.', flush=True)
        return sorted([*direct, *extra], key=lambda scope: (scope.bit_count(), scope))
