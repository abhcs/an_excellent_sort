"""Find preimages of a hard set with the fewest effective comparisons."""

from collections import defaultdict
from functools import cache
from itertools import combinations

from rank_activity import bit_positions


@cache
def orientation_masks(size):
    full = (1 << (1 << size)) - 1
    # Bit q in low[i] is set exactly when orientation q has bit i clear.
    return full, tuple(full // ((1 << (1 << i)) + 1) for i in range(size))


def free_coordinates(mask, free, low):
    """Include every orientation agreeing with an old one outside free."""
    for i in bit_positions(free):
        stride = 1 << i
        mask |= ((mask & low[i]) << stride) | ((mask & ~low[i]) >> stride)
    return mask


def preimage_options(image, matching, target):
    """Find possible input orientations of the fifth for each required output."""
    groups = defaultdict(list)
    for word in image:
        output = word
        reversed_edges = 0
        for i, (a, b) in enumerate(matching):
            if word >> a & 1 and not word >> b & 1:
                output ^= (1 << a) | (1 << b)
                reversed_edges |= 1 << i
        if output in target:
            groups[output].append((reversed_edges, word))
    if groups.keys() != target:
        raise ValueError('The hard output set is absent from the projected image')
    return groups


def ordered_preimages(groups, matching):
    all_edges = (1 << len(matching)) - 1
    for output, options in groups.items():
        unequal = sum(1 << i for i, (a, b) in enumerate(matching) if ((output >> a) ^ (output >> b)) & 1)
        yield all_edges ^ unequal, sorted(options, key=lambda pair: (pair[0].bit_count(), pair[1]))


def choose_preimages(rows, free, reversed_edges):
    support = set()
    for quiet, options in rows:
        word = next((word for orientation, word in options
                     if not (orientation ^ reversed_edges) & ~(free | quiet)), None)
        if word is None:
            raise ValueError('The fixed orientations omit a required output')
        support.add(word)
    return frozenset(support)


def oriented_preimage_support(image, matching, target, free, reversed_edges):
    """Reconstruct a support from its allowed fifth orientations."""
    target = frozenset(target)
    if not target:
        raise ValueError('Expected a nonempty hard image')
    if (type(free) is not int or type(reversed_edges) is not int or min(free, reversed_edges) < 0
            or free & reversed_edges or (free | reversed_edges) >> len(matching)):
        raise ValueError('Invalid preimage orientation')
    rows = ordered_preimages(preimage_options(image, matching, target), matching)
    return choose_preimages(rows, free, reversed_edges)


def minimum_preimage_supports(image, matching, target, *, limit=24):
    """Yield checked-set preimage choices with a minimum number of unordered gates.

    Fixed orientation bits constrain only comparisons with unequal outputs.
    The order of each free bit can vary between different required outputs.
    """
    target = frozenset(target)
    if not target or limit < 1:
        raise ValueError('Expected a nonempty hard image and a positive support limit')
    full, low = orientation_masks(len(matching))
    rows = tuple(ordered_preimages(preimage_options(image, matching, target), matching))
    domains = {free_coordinates(sum(1 << orientation for orientation, _ in options), quiet, low)
               for quiet, options in rows}

    # A row whose domain contains another row's domain adds no constraint.
    minimal = []
    for domain in sorted(domains, key=lambda mask: (mask.bit_count(), mask)):
        if not any(previous & domain == previous for previous in minimal):
            minimal.append(domain)

    supports = set()
    for count in range(len(matching) + 1):
        for coordinates in combinations(range(len(matching)), count):
            free = sum(1 << i for i in coordinates)
            viable = full
            for domain in minimal:
                viable &= free_coordinates(domain, free, low)
                if not viable:
                    break
            # Expanded domains contain every setting of the free bits.
            for i in coordinates:
                viable &= low[i]
            for fixed in sorted(bit_positions(viable), key=lambda value: (value.bit_count(), value)):
                support = choose_preimages(rows, free, fixed)
                if support in supports:
                    continue
                supports.add(support)
                yield support
                if len(supports) == limit:
                    return
        if supports:
            return
