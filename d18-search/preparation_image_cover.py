"""Verify the nine-wire preparation bound before a five-layer sorting suffix."""

from collections import defaultdict
from functools import cache
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from diamond_block_replay import compile_token, run_prefix
from diamond_classes import mapped_image
from prefix_compression import advance_landings
from r0381_sparse_thirds import HERE, fastcore


def image_signature(width, image):
    sizes = [0] * (width + 1)
    columns = [[0] * (width + 1) for _ in range(width)]
    for word in image:
        weight = word.bit_count()
        sizes[weight] += 1
        for v, column in enumerate(columns):
            column[weight] += word >> v & 1
    reversed_sizes = sizes[::-1]
    complemented = [tuple(size - ones for size, ones in zip(reversed_sizes, column[::-1], strict=True))
                    for column in columns]
    return min((tuple(sizes), tuple(sorted(map(tuple, columns)))),
               (tuple(reversed_sizes), tuple(sorted(complemented))))


class ImageRepresentatives:
    def __init__(self, width):
        self.width = width
        self.buckets = defaultdict(list)

    def add(self, image, comparisons):
        bucket = self.buckets[image_signature(self.width, image)]
        for other, _ in bucket:
            symmetry = fastcore.equivalent(image, other, self.width, budget=1_000_000)
            if symmetry is not None:
                if mapped_image(image, *symmetry) != other:
                    raise ValueError('Invalid signed equivalence of preparation images')
                return
        bucket.append((image, comparisons))

    def rows(self):
        return tuple(row for bucket in self.buckets.values() for row in bucket)


def orientations(width, component):
    image, comparisons = component
    yield component
    order = tuple(reversed(range(width)))
    complement = frozenset(mapped_image(image, order, True))
    if complement != image:
        yield complement, tuple((order[b], order[a]) for a, b in comparisons)


def join(offset, left, right):
    image, comparisons = left
    other_image, other_comparisons = right
    return (frozenset(a | b << offset for a, b in product(image, other_image)),
            comparisons + tuple((a + offset, b + offset) for a, b in other_comparisons))


def respects_singleton_limit(width, comparisons, limit):
    lows = [0] * width
    highs = [0] * width
    for a, b in comparisons:
        advance_landings(lows, highs, a, b)
        if max(lows[a], highs[b]) > limit:
            return False
    return True


@cache
def connected_images(width, count, singleton_limit=None):
    """Generate product factors by the last comparison in a connected component."""
    if width == 1:
        return ((frozenset((0, 1)), ()),) if count == 0 else ()
    if count < width - 1:
        return ()
    representatives = ImageRepresentatives(width)

    def extend(image, comparisons, edge):
        candidate = (*comparisons, edge)
        if singleton_limit is None or respects_singleton_limit(width, candidate, singleton_limit):
            representatives.add(fastcore.apply_layer(width, image, (edge,)), candidate)

    for image, comparisons in connected_images(width, count - 1, singleton_limit):
        for edge in fastcore.nonredundant(width, image):
            extend(image, comparisons, edge)
    for left_width in range(1, width // 2 + 1):
        right_width = width - left_width
        for left_count in range(left_width - 1, count - right_width + 1):
            right_count = count - 1 - left_count
            if left_width == right_width and left_count > right_count:
                continue
            for left, right in product(connected_images(left_width, left_count, singleton_limit),
                                       connected_images(right_width, right_count, singleton_limit)):
                for oriented in orientations(right_width, right):
                    image, comparisons = join(left_width, left, oriented)
                    for edge in product(range(left_width), range(left_width, width)):
                        extend(image, comparisons, edge)
    return representatives.rows()


def component_sizes(width, count, minimum=(1, 0), *, singleton_limit=None):
    """Unordered partitions of wires and comparison budgets into connected factors."""
    if width == count == 0:
        yield ()
    for size in range(minimum[0], min(width, count + 1) + 1):
        low = max(size - 1, minimum[1] if size == minimum[0] else 0)
        for cost in range(low, count + 1):
            if size == width and cost != count:
                continue
            if connected_images(size, cost, singleton_limit):
                other_shapes = component_sizes(width - size, count - cost, (size, cost),
                                               singleton_limit=singleton_limit)
                for other in other_shapes:
                    yield ((size, cost), *other)


def preparation_images(width, count, *, singleton_limit=None):
    representatives = ImageRepresentatives(width)
    for shape in component_sizes(width, count, singleton_limit=singleton_limit):
        # Global complementation fixes the orientation choice of the first nontrivial component.
        anchor = next((i for i, (size, _) in enumerate(shape) if size > 1), 0)
        for factors in product(*(connected_images(*part, singleton_limit) for part in shape)):
            choices = [(factor,) if i == anchor else tuple(orientations(size, factor))
                       for i, ((size, _), factor) in enumerate(zip(shape, factors, strict=True))]
            for rows in product(*choices):
                combined = frozenset((0,)), ()
                offset = 0
                for (size, _), row in zip(shape, rows, strict=True):
                    combined = join(offset, combined, row)
                    offset += size
                representatives.add(*combined)
    return representatives.rows()


def check_nine_wire_bound():
    with TemporaryDirectory(prefix='d18-preparation-cover-') as directory:
        token = compile_token(Path(directory))
        for count in range(7):
            representatives = preparation_images(9, count)
            for image, comparisons in representatives:
                prefix = tuple((edge,) for edge in comparisons)
                if fastcore.outputs(9, prefix) != image:
                    raise ValueError('The recorded preparation does not generate its image')
                result = run_prefix(token, prefix, channels=9, depth=len(prefix) + 5,
                                    block_mode=5, idle=True, projected=True)
                if result[6] != 'none':
                    raise ValueError(f'Five-layer completion remains for {prefix}')
            print(f'{count} preparation comparisons. All {len(representatives):,} images excluded.', flush=True)
    sharp = json.loads((HERE / 'results' / 'nine-profile-sharpness-recovery.json').read_bytes())
    network = sharp['records'][0]['result']['network']
    if (len(network) != 7 or sum(map(len, network[:2])) != 7
            or fastcore.outputs(9, network) != frozenset(512 - (1 << i) for i in range(10))):
        raise ValueError('The nine-wire sharpness sorter failed')
    print('Verified C_5(9) = 7 on all 512 inputs of the positive control.')


if __name__ == '__main__':
    check_nine_wire_bound()
