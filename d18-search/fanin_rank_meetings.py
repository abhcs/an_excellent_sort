"""Replay rank-meeting and signed-cube bounds on the control and shared products."""

from convex_prefix_rewrite import track_heights
from early_fanin_descent import support_trace
from isolated_pair_descent import CONTROL_NETWORKS, HERE, fastcore
from netsat import apply_layers, cube_layers, sorted_mask
from paired_rank_paths import adjacent_pair_meetings, blocked_root, common_pair_requirements
from prefix_compression import restriction_state, structural_trace
from relabel import untangle
from sparse_third_projections import read_records
from two_layer_context import cubes
from two_layer_topology import normal_last_two


WIDTH = 17
# This topology realizes all the control's pair-meeting demands.
MEETING_WITNESS = (
    ((0, 2), (3, 16), (4, 6), (5, 13), (7, 14), (8, 12), (9, 11), (10, 15)),
    ((0, 6), (1, 3), (2, 13), (4, 9), (5, 16), (7, 11), (8, 10), (14, 15)),
    ((0, 15), (1, 4), (2, 12), (3, 16), (5, 13), (6, 8), (7, 10), (9, 14)),
    ((0, 6), (1, 5), (2, 4), (3, 7), (8, 14), (9, 12), (10, 13), (11, 16)),
    ((0, 2), (3, 5), (4, 6), (7, 9), (8, 10), (11, 12), (13, 14), (15, 16)),
    ((0, 1), (2, 3), (4, 5), (6, 7), (8, 9), (10, 11), (12, 13), (14, 15)),
)


def control_image():
    """Fix input 2 high and standardize the four-layer projection."""
    layers = read_records(HERE / 'results' / 'budget-counterexample18.json')['network'][:4]
    deleted = 2
    signs = tuple(int(v == deleted) for v in range(WIDTH + 1))
    projected = []
    previous = 0
    for end in range(1, len(layers) + 1):
        gates, _ = structural_trace(layers[:end], signs)
        projected.append(tuple((a - (a > deleted), b - (b > deleted)) for a, b in gates[previous:]))
        previous = len(gates)
    standard, _ = untangle(projected, range(WIDTH))
    return fastcore.outputs(WIDTH, standard)


def gossip_tail():
    """A normalized six-layer layout with full structural reach."""
    left = (((15, 16),),)
    middle = tuple(reversed(cube_layers(range(16), 4)))
    last = (tuple((v, v + 1) for v in range(1, 16, 2)),)
    return (*left, *middle, *last)


def cube_signs(face):
    reals = set(face['axes'])
    return tuple(0 if wire in reals else 1 if face['base'] >> wire & 1 else -1
                 for wire in range(WIDTH))


def replay():
    image = control_image()
    required = common_pair_requirements(WIDTH, (image,), rectangles=True)
    direct = {(*face['axes'], WIDTH - face['base'].bit_count() - 2)
              for face in cubes(WIDTH, image, dimension=2)}
    if len(image) != 702 or len(required) != 697 or set(required) != direct:
        raise ValueError('The signed rank-meeting requirements changed')

    tail = gossip_tail()
    if (not normal_last_two(WIDTH, *tail[-2:])
            or any(mask.bit_count() != WIDTH for mask in support_trace(WIDTH, tail))):
        raise ValueError('The full-reach control changed')
    controls = [('full-reach layout', tail)]
    for source in CONTROL_NETWORKS:
        network = read_records(HERE.parent / source)['layers']
        tail = network[-6:]
        controls.append((source.rsplit('/', 1)[-1], tail))
        known = fastcore.outputs(WIDTH, network[:-6])
        available = adjacent_pair_meetings(WIDTH, tail)
        if any(not available[a, b] >> rank & 1
               for a, b, rank in common_pair_requirements(WIDTH, (known,), rectangles=True)):
            raise ValueError('The rank-meeting test rejected a known sorter')

    for name, network in controls:
        blocked = blocked_root(WIDTH, required, adjacent_pair_meetings(WIDTH, network))
        if blocked is None:
            raise ValueError(f'A rooted placement survives for {name}')
        print(f'{name} has no placement of cut wire {blocked}.')

    if not normal_last_two(WIDTH, *MEETING_WITNESS[-2:]):
        raise ValueError('The meeting witness has an invalid ending')
    actual = adjacent_pair_meetings(WIDTH, MEETING_WITNESS)
    if any(not actual[a, b] >> rank & 1 for a, b, rank in required):
        raise ValueError('The meeting witness fails the rectangle requirements')
    counts = []
    for face in cubes(WIDTH, image, dimension=6):
        gates, _ = structural_trace(MEETING_WITNESS, cube_signs(face))
        counts.append(len(gates))
    if len(counts) != 9 or max(counts) >= 12:
        raise ValueError('The meeting witness no longer violates all nine six-real budgets')
    print(f'All {len(required)} meetings coexist, with six-real comparison counts {sorted(counts)}.')


def replay_shared_products():
    from six_wire_path_core import replay as replay_cover

    result = replay_cover()
    tail = result['baseline_merger']
    available = adjacent_pair_meetings(WIDTH, tail)
    for host in result['bank']:
        image = host['rows']
        requests = common_pair_requirements(WIDTH, (image,), rectangles=True)
        if any(not available[a, b] >> rank & 1 for a, b, rank in requests):
            raise ValueError('The baseline no longer meets the product rank requests')
        cube_counts = []
        failures = 0
        for width, size, depth in ((7, 16, 6), (8, 19, 6), (9, 25, 7)):
            count = 0
            for face in cubes(WIDTH, image, dimension=width):
                gates, _, _ = restriction_state(tail, cube_signs(face))
                if len(gates) < size or max(track_heights(gates, WIDTH)) < depth:
                    raise ValueError('The baseline no longer meets a product cube budget')
                count += 1
                if width == 9 and any(apply_layers(tail, row) != sorted_mask(WIDTH, row.bit_count())
                                      for row in face['corners']):
                    failures += 1
            cube_counts.append(count)
        if not failures:
            raise ValueError('The baseline sorts all nine-real cubes of a strengthened product')
        print(f'{len(image)} rows: {len(requests)} meetings, cube counts {cube_counts}, '
              f'{failures} unsorted nine-real cubes.')


if __name__ == '__main__':
    replay()
    replay_shared_products()
