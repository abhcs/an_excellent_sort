"""Transfer families of third matchings by checked six-wire replacements."""

from functools import lru_cache
from itertools import combinations

from r0381_sparse_thirds import WIDTH, edges_in, fastcore
from signed_fourth_cover import BITS
from two_layer_path_shift import apply_local_layer, fiber_image, local_input_fibers, local_permuted_words


# On the six support wires in increasing order, replace the first matching
# by the second and permute its outputs by the last tuple.
REPLACEMENTS = (
    (((0, 5), (1, 3)), ((0, 3), (1, 4), (2, 5)), (0, 1, 2, 4, 3, 5)),
    (((0, 3), (1, 5)), ((0, 3), (1, 4), (2, 5)), (0, 1, 2, 3, 4, 5)),
    (((0, 5), (2, 4)), ((0, 4), (1, 2), (3, 5)), (2, 0, 1, 3, 4, 5)),
    (((1, 4), (2, 3)), ((0, 3), (1, 4), (2, 5)), (2, 1, 5, 0, 4, 3)),
    (((1, 3), (2, 4)), ((0, 3), (1, 4), (2, 5)), (1, 5, 2, 0, 3, 4)),
    (((0, 4), (2, 5)), ((0, 1), (2, 3), (4, 5)), (0, 1, 3, 4, 2, 5)),
    (((0, 3), (4, 5)), ((0, 2), (1, 5), (3, 4)), (0, 1, 2, 4, 5, 3)),
    (((0, 1), (2, 3)), ((0, 3), (1, 5), (2, 4)), (0, 2, 4, 1, 3, 5)),
)


def incidence_bitsets(thirds):
    """Index the thirds containing an edge or leaving a wire idle."""
    size = (len(thirds) + 7) // 8
    by_edge = {edge: bytearray(size) for edge in BITS}
    by_idle = [bytearray(size) for _ in range(WIDTH)]
    full = (1 << WIDTH) - 1
    for index, third in enumerate(thirds):
        byte, bit = index // 8, 1 << (index % 8)
        used = 0
        for a, b in third:
            used |= (1 << a) | (1 << b)
            by_edge[a, b][byte] |= bit
        for wire in edges_in(full ^ used):
            by_idle[wire][byte] |= bit
    return (
        {edge: int.from_bytes(bits, 'little') for edge, bits in by_edge.items()},
        [int.from_bytes(bits, 'little') for bits in by_idle],
    )


@lru_cache(maxsize=65_536)
def preserves_fibers(profile, rule):
    old, new, order = rule
    permutation = local_permuted_words(order)
    return all(
        fiber_image(permutation, apply_local_layer(6, words, new)) & ~apply_local_layer(6, words, old) == 0
        for words in profile
    )


def six_wire_enlargements(prefix, thirds):
    """Map source indices to a larger matching and its checked output permutation."""
    image = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    by_edge, by_idle = incidence_bitsets(thirds)
    fibers = local_input_fibers(prefix, image)
    rules_and_idle = [(rule, tuple(i for i in range(6) if all(i not in edge for edge in rule[0])))
                      for rule in REPLACEMENTS]
    covered = 0
    transfers = {}
    for wires in combinations(range(WIDTH), 6):
        for rule, (c, d) in rules_and_idle:
            old, new, order = rule
            removed = tuple((wires[a], wires[b]) for a, b in old)
            hits = by_edge[removed[0]] & by_edge[removed[1]] & by_idle[wires[c]] & by_idle[wires[d]]
            pending = hits & ~covered
            if not pending:
                continue
            added = tuple((wires[a], wires[b]) for a, b in new)
            if any(edge not in active for edge in added) or not preserves_fibers(fibers(wires), rule):
                continue
            output_map = list(range(WIDTH))
            for i, wire in enumerate(wires):
                output_map[wire] = wires[order[i]]
            output_map = tuple(output_map)
            for index in edges_in(pending):
                original = thirds[index]
                enlarged = tuple(sorted((*added, *(edge for edge in original if edge not in removed))))
                transfers[index] = enlarged, output_map
            covered |= pending
    return transfers
