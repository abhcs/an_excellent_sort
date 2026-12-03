"""Audit direct signed copies of two-layer D(17) sparse-start images."""

from argparse import ArgumentParser
from itertools import permutations
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from augmentation_cover import third_symmetries
from d17_cut_four import SignedImageBank
from dense_third_switches import COVER, WIDTH, fastcore
from diamond_slice_discover import compile_search, opened_search
from r0381_sparse_thirds import generators
from r0381_third_cover import burnside
from signed_fourth_cover import fiber_visitor_path, first_native_signed_fiber, load_fiber_visitor
from sparse_merger_scopes import D17_CAPS


def sparse_two_layer_images(width, cap):
    """It suffices to pad the first layer to cap and relabel it to adjacent pairs."""
    first = tuple((2 * i, 2 * i + 1) for i in range(cap))
    initial = fastcore.outputs(width, (first,))
    active = set(fastcore.nonredundant(width, initial))
    group = [(tuple(wire for pair in pairs for wire in pair) + idle, dual)
             for dual in (False, True)
             for pairs in permutations(tuple(edge[::-1] if dual else edge for edge in first))
             for idle in permutations(range(2 * cap, width))]
    seconds = [(), *fastcore.canonical_layers(width, active, cap, group)]
    return {second: fastcore.apply_layer(width, initial, second) for second in seconds}


def compile_visitor(directory):
    source = Path(__file__).with_name('nine_real_fibers.cpp')
    counter = Path(directory) / 'wide-fiber-scan'
    subprocess.run(['c++', '-std=c++17', '-O3', '-fPIC', '-shared', '-DD18_FIBER_VISITOR',
                    str(source), '-o', str(fiber_visitor_path(counter))], check=True)
    return load_fiber_visitor(counter)


def perfect_thirds(prefix):
    image = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    group = third_symmetries(image)
    expected = burnside(active, generators(group), group, idle_sets=(0,))[WIDTH // 2]
    thirds = fastcore.canonical_layers(WIDTH, active, WIDTH // 2, group,
                                       requirements=((active, WIDTH // 2),))
    if len(thirds) != expected or len(set(thirds)) != expected:
        raise ValueError('The perfect-third enumeration disagrees with the orbit count')
    return image, thirds


def audit(visitor, search, row, widths):
    image, thirds = perfect_thirds(row['layers'])
    for width in widths:
        refs = sparse_two_layer_images(width, D17_CAPS[width])
        minimum = min(map(len, refs.values()))
        bank = SignedImageBank(search, refs, width, None, minimum, budget=-1)
        all_ones_index = (1 << width) - 1
        fibers = hits = 0
        for third in thirds:
            child = fastcore.apply_layer(WIDTH, image, third)

            def check(real, high, fiber):
                nonlocal fibers
                # Each template contains the all-zero and all-one words.
                if not (fiber & 1 and fiber >> all_ones_index & 1):
                    return None
                fibers += 1
                return bank.match_signed_fiber(child, real, high, fiber)

            hits += first_native_signed_fiber(visitor, child, width, minimum, check) is not None
        yield width, len(refs), minimum, len(thirds), fibers, hits


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--case', default='n18-r0000')
    parser.add_argument('--width', type=int, choices=tuple(D17_CAPS), action='append')
    args = parser.parse_args()
    row = next((row for row in map(json.loads, COVER.read_bytes().splitlines())
                if row['case_id'] == args.case and len(row['layers'][1]) == WIDTH // 2), None)
    if row is None:
        parser.error('The requested case must have a perfect second layer')
    with TemporaryDirectory(prefix='d18-sparse-cut-three-') as temporary:
        visitor = compile_visitor(temporary)
        search = opened_search(compile_search(temporary))
        for width, refs, minimum, thirds, fibers, hits in audit(visitor, search, row,
                                                               args.width or D17_CAPS):
            print(f'{width} reals. {refs:,} templates with at least {minimum:,} states. '
                  f'{fibers:,} eligible fibers checked across {thirds:,} perfect-third classes. '
                  f'{hits:,} classes excluded.', flush=True)


if __name__ == '__main__':
    main()
