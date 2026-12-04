"""Transfer a checked fifth projection through other fourth matchings."""

from d17_cut_four import unordered_pairs
from diamond_classes import mapped_image
from fifth_preimage_orientations import minimum_preimage_supports
from r0381_sparse_thirds import WIDTH, fastcore
from signed_fourth_cover import BITS, edges_in


EDGES = tuple(BITS)


def fixed_route(matching, descending):
    order = list(range(WIDTH))
    for a, b in matching:
        if descending & BITS[a, b]:
            order[a], order[b] = b, a
    return tuple(order)


def fourth_preimage_routes(parent, fourth, source):
    for preimage in minimum_preimage_supports(parent, fourth, source, limit=8):
        unordered = unordered_pairs(WIDTH, preimage)
        scope = sum(BITS[edge] for edge in unordered)
        pattern = sum(BITS[edge] for edge in fourth if edge in unordered)
        descending = sum(BITS[edge] for edge in fastcore.nonredundant(WIDTH, preimage) if edge not in unordered)
        yield scope, pattern, descending, fixed_route(fourth, descending)


def routed_mask(mask, order):
    return sum(BITS[tuple(sorted((order[a], order[b])))] for a, b in (EDGES[i] for i in edges_in(mask)))


def transported_fifth_cuts(fourth, image, supports):
    """Replay the fixed swaps and insert the old exclusion in the new wire order."""
    chosen = sum(BITS[edge] for edge in fourth)
    cuts = set()
    for source, (scope, pattern), routes in supports:
        for scope_four, pattern_four, descending, undo in routes:
            if chosen & scope_four != pattern_four:
                continue
            route = fixed_route(fourth, descending)
            order = tuple(route[wire] for wire in undo)
            if not mapped_image(source, order, False) <= image:
                raise ValueError('A routed fifth support is absent from the fourth image')
            cuts.add((routed_mask(scope, order), routed_mask(pattern, order)))
    return cuts
