#!/usr/bin/env python3
"""Find candidate signed-slice or fourth-image maps for the diamond replay."""

import argparse
from array import array
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import ctypes
import gzip
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from diamond_classes import fastcore, mapped_image
from diamond_slice_replay import CHANNELS, FULL, HAND, WITNESSES


Profile = ctypes.c_uint16 * ((CHANNELS + 1) ** 2)
SHORT = ctypes.c_uint16
INT = ctypes.c_int


def compile_search(directory):
    path = Path(directory) / 'diamond_slice_search.so'
    subprocess.run(['cc', '-O3', '-shared', '-fPIC', str(HAND / 'diamond_slice_search.c'),
                    '-o', str(path)], check=True)
    return path


def opened_search(path):
    lib = ctypes.CDLL(str(path))
    words = ctypes.POINTER(SHORT)
    offsets = ctypes.POINTER(INT)
    profiles = ctypes.POINTER(Profile)
    lib.diamond_profile.argtypes = [words, INT, profiles]
    lib.diamond_profile.restype = None
    lib.diamond_signed_slice.argtypes = [INT, INT, INT, words, INT, offsets, profiles, words, INT, INT, offsets]
    lib.diamond_signed_slice.restype = INT
    lib.diamond_inclusion.argtypes = [INT, INT, INT, INT, words, INT, offsets, profiles, words, INT, offsets]
    lib.diamond_inclusion.restype = INT
    return lib


class Library:
    def __init__(self, lib, entries):
        self.lib = lib
        self.keys = []
        images = array('H')
        offsets = [0]
        for identifier, dual, states in entries:
            self.keys.append((identifier, dual))
            images.extend(states)
            offsets.append(len(images))
        self.words = (SHORT * len(images)).from_buffer(images)
        if not images:
            raise ValueError('Expected a nonempty image library')
        self.offsets = (INT * len(offsets))(*offsets)
        self.profiles = (Profile * len(self.keys))()
        sizes = [b - a for a, b in zip(offsets, offsets[1:])]
        self.minimum = min(sizes)
        self.size_ordered = all(a <= b for a, b in zip(sizes, sizes[1:]))
        for i, (start, end) in enumerate(zip(offsets, offsets[1:])):
            pointer = ctypes.cast(ctypes.byref(self.words, start * ctypes.sizeof(SHORT)),
                                  ctypes.POINTER(SHORT))
            lib.diamond_profile(pointer, end - start, self.profiles[i])

    def signed(self, width, states, budget=700, *, ambient=CHANNELS):
        if not 0 < width <= ambient <= CHANNELS or not states or states[-1] >= 1 << ambient:
            raise ValueError('Expected a nonempty image in the ambient width')
        image = (SHORT * len(states)).from_buffer(states)
        out = (INT * (width + 2))()
        found = self.lib.diamond_signed_slice(ambient, width, len(image), image, len(self.keys),
                                             self.offsets, self.profiles, self.words,
                                             self.minimum, budget, out)
        if found >= 0:
            identifier, dual = self.keys[found]
            real, fixed, *permutation = out
            return identifier, real, fixed, dual, permutation
        return None

    def includes(self, states, budget=900, *, ambient=CHANNELS, allow_equal=False):
        if not 0 < ambient <= CHANNELS or not states or states[-1] >= 1 << ambient:
            raise ValueError('Expected a nonempty image in the ambient width')
        image = (SHORT * len(states)).from_buffer(states)
        out = (INT * ambient)()
        found = self.lib.diamond_inclusion(ambient, self.size_ordered, allow_equal, len(image), image,
                                           len(self.keys), self.offsets, self.profiles, self.words,
                                           budget, out)
        if found >= 0:
            identifier, dual = self.keys[found]
            return identifier, dual, list(out)
        return None


def synthetic_libraries(lib, templates):
    entries = defaultdict(list)
    for key, (width, layers) in enumerate(templates):
        image = sorted(fastcore.outputs(width, layers))
        for dual in (False, True):
            flip = (1 << width) - 1 if dual else 0
            entries[width].append((key, dual, [state ^ flip for state in image]))
    return {width: Library(lib, data) for width, data in entries.items()}


def check_signed(states, templates, witness):
    key, real, fixed, dual, permutation = witness
    width, layers = templates[key]
    reals = [wire for wire in range(real.bit_length()) if real >> wire & 1]
    image = fastcore.outputs(width, layers)
    mapped = mapped_image(image, [reals[wire] for wire in permutation], dual)
    if not all((fixed | word) in states for word in mapped):
        raise ValueError(f'Signed cut search returned an invalid map {witness}')


def orientations(case, image):
    yield case, False, image
    yield case, True, [word ^ FULL for word in image]


def compact(states):
    return array('H', sorted(states))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('classes', type=Path)
    parser.add_argument('--templates', type=Path, default=WITNESSES,
                        help='a JSON or gzip proof archive supplying synthetic templates')
    parser.add_argument('--inclusions', action='store_true',
                        help='search for strict inclusions of old fourth images')
    parser.add_argument('--first', type=int)
    parser.add_argument('--last', type=int, help='first class index excluded from the scan')
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    with gzip.open(args.classes, 'rt') as stream:
        classes = json.load(stream)['classes']
    first = args.first if args.first is not None else next(
        (i for i, row in enumerate(classes) if row['representative'][0] >= 4), len(classes))
    last = args.last if args.last is not None else len(classes)
    if args.jobs < 1 or not 0 <= first <= last <= len(classes):
        parser.error('Expected a valid class range and a positive job count')
    data = json.loads((HAND / 'case0_exceptional.json').read_text())
    roots = [fastcore.outputs(CHANNELS, [data['L1'], data['L2'], third]) for third in data['L3s']]

    def image(rep, layer):
        return fastcore.apply_layer(CHANNELS, roots[rep], layer)

    with TemporaryDirectory() as temp:
        lib = opened_search(compile_search(temp))
        if args.inclusions:
            old = [row['representative'] for row in classes if row['representative'][0] < 4]
            library = Library(lib, (entry for i, row in enumerate(old)
                                    for entry in orientations(i, compact(image(*row)))))
        else:
            if args.templates.suffix == '.gz':
                with gzip.open(args.templates, 'rt') as stream:
                    templates = json.load(stream)['templates']
            else:
                templates = json.loads(args.templates.read_text())['templates']
            libraries = sorted(synthetic_libraries(lib, templates).items())

        def search(case):
            target = image(*classes[case]['representative'])
            states = compact(target)
            if args.inclusions:
                hit = library.includes(states)
                if hit:
                    source, dual, mapping = hit
                    rep, fourth = old[source]
                    if not mapped_image(image(rep, fourth), mapping, dual) < target:
                        raise ValueError(f'Invalid inclusion for class {case}')
                    return [case, rep, fourth, dual, mapping]
            else:
                for width, kit in libraries:
                    hit = kit.signed(width, states)
                    if hit:
                        check_signed(target, templates, hit)
                        return [case, *hit]
            return None

        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            # Keep the batch bounded even when a frontier has hundreds of thousands of images.
            for start in range(first, last, 2048):
                for witness in pool.map(search, range(start, min(last, start + 2048))):
                    if witness:
                        print(json.dumps(witness, separators=(',', ':')))


if __name__ == '__main__':
    main()
