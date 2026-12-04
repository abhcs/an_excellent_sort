"""Check compatibility of the first suffix matchings of signed slices."""

from functools import cache

from component_clauses import fourth_clauses
from diamond_block_replay import run_prefix
from diamond_classes import fastcore
from diamond_slice_discover import check_signed
from diamond_slice_replay import check_layers
from late_layer_rules import matchings, pairs


@cache
def edge_bits(width):
    return {edge: 1 << i for i, edge in enumerate(pairs(width))}


@cache
def matching_masks(width):
    bits = edge_bits(width)
    return tuple(sum(bits[edge] for edge in layer) for layer in matchings(list(range(width))))


def nonredundant_mask(width, image):
    bits = edge_bits(width)
    return sum(bits[edge] for edge in fastcore.nonredundant(width, image))


def checked_prefix(width, layers, *, depth=4):
    if width not in (9, 10, 11) or len(layers) != depth:
        raise ValueError(f'Expected {depth} prefix layers on nine, ten or eleven wires')
    for layer in layers:
        check_layers([layer], set(range(width)))
        if any(a >= b for a, b in layer):
            raise ValueError('Expected min-first comparators in the narrow prefix')
    return tuple(tuple(map(tuple, layer)) for layer in layers)


@cache
def suffix_matchings(binary, width, prefix, *, remaining=5, final_mask=None):
    clauses = fourth_clauses(width, prefix[:-1], prefix[-1]) if remaining == 5 and final_mask is None else None
    output = run_prefix(binary, prefix, idle=True, channels=width, component_clauses=clauses,
                        projected=True, first_matchings=True, depth=len(prefix) + remaining, final_mask=final_mask)
    masks = []
    end = 0
    while end < len(output) and output[end] == 'first':
        masks.append(int(output[end + 1], 16))
        end += 2
    status = end + remaining + 1
    if len(output) <= status or output[status] != ('FOUND' if masks else 'none'):
        raise ValueError(f'Incomplete first-matching replay {output[end:]}')
    return tuple(sorted(masks))


def verify_intersection(binary, prefix, target, start, witnesses, tails):
    ambient = 11
    active = nonredundant_mask(ambient, target)
    live = [mask for mask in matching_masks(ambient) if mask & active == mask]
    if len(live) != start:
        raise ValueError('The initial fifth-matching count changed')
    target = set(target)
    for layers, real, fixed, permutation, expected, remaining in witnesses:
        width = real.bit_count()
        narrow_prefix = checked_prefix(width, layers)
        if (not 0 < real < 1 << ambient or not 0 <= fixed < 1 << ambient or real & fixed
                or sorted(permutation) != list(range(width))):
            raise ValueError('Invalid signed slice in fifth-matching intersection')
        check_signed(target, [(width, narrow_prefix)], (0, real, fixed, False, permutation))
        masks = suffix_matchings(binary, width, narrow_prefix)
        if masks != tuple(sorted(expected)):
            raise ValueError('The restricted fifth-matching catalogue changed')

        selected = [wire for wire in range(ambient) if real >> wire & 1]
        destinations = [selected[index] for index in permutation]
        bits = edge_bits(ambient)
        lifts = [bits[tuple(sorted((destinations[a], destinations[b])))] for a, b in pairs(width)]
        source = fastcore.outputs(width, narrow_prefix)
        unordered = nonredundant_mask(width, source)
        constrained = sum(bit for i, bit in enumerate(lifts) if unordered >> i & 1)
        allowed = {sum(bit for i, bit in enumerate(lifts) if mask >> i & 1) for mask in masks}
        if any(mask & constrained != mask for mask in allowed):
            raise ValueError('A restricted first matching uses an ordered pair')
        live = [mask for mask in live if mask & constrained in allowed]
        if len(live) != remaining:
            raise ValueError('The number of compatible fifth matchings changed')
    if [mask for mask, *_ in tails] != live:
        raise ValueError('The recorded tails do not cover the compatible fifth matchings')
    bits = edge_bits(ambient)
    for mask, *expected in tails:
        layer = [edge for edge, bit in bits.items() if mask & bit]
        output = run_prefix(binary, [*prefix, layer], idle=True, channels=ambient, projected=True)
        if len(output) < 6 or output[5] != 'none' or list(map(int, output[1:5])) != expected:
            raise ValueError('A compatible fifth matching did not replay as refuted')
