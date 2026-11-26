"""Check that one ambient fourth matching serves all the given signed slices."""

from collections import defaultdict
from functools import cache

from d17_fifth_intersection import edge_bits, nonredundant_mask
from diamond_classes import fastcore
from diamond_slice_discover import check_signed


AMBIENT = 14
NARROW = 11


@cache
def edge_geometry(width=AMBIENT):
    return tuple((edge, (1 << edge[0]) | (1 << edge[1])) for edge in edge_bits(width))


def edges_in(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def lift(active, catalogue, destinations, *, ambient=AMBIENT):
    ambient_bits = edge_bits(ambient)
    lifted = [(ambient_bits[tuple(sorted((destinations[a], destinations[b])))],
               (1 << destinations[a]) | (1 << destinations[b])) for a, b in edge_bits(len(destinations))]
    scope = sum(lifted[i][0] for i in edges_in(active))
    choices = []
    for matching in catalogue:
        if matching & ~active:
            raise ValueError('A narrow catalogue contains an ordered edge')
        edges = wires = 0
        for i in edges_in(matching):
            edge, endpoints = lifted[i]
            edges |= edge
            wires |= endpoints
        choices.append((edges, wires))
    return scope, choices


def join(views, ambient_active):
    """Return the edge scope and unions of compatible narrow matchings."""
    scope = 0
    partial = {(0, 0)}
    for view_scope, choices in views:
        overlap = scope & view_scope
        signatures = defaultdict(list)
        for edges, wires in choices:
            if edges & ~ambient_active == 0:
                signatures[edges & overlap].append((edges, wires))
        next_partial = set()
        for edges, wires in partial:
            for new_edges, new_wires in signatures[edges & overlap]:
                combined = edges | new_edges
                occupied = wires | new_wires
                if occupied.bit_count() == 2 * combined.bit_count():
                    next_partial.add((combined, occupied))
        scope |= view_scope
        partial = next_partial
    return scope, partial


def extensions(scope, partial, ambient_active, *, ambient=AMBIENT):
    geometry = edge_geometry(ambient)

    def match(available, edges):
        if not available:
            yield edges
            return
        bit = available & -available
        _, endpoints = geometry[bit.bit_length() - 1]
        yield from match(available ^ bit, edges)
        rest = sum(1 << i for i in edges_in(available ^ bit) if not geometry[i][1] & endpoints)
        yield from match(rest, edges | bit)

    for edges, occupied in partial:
        available = sum(1 << i for i in edges_in(ambient_active & ~scope)
                        if not geometry[i][1] & occupied)
        yield from match(available, edges)


def checked_slice(image, templates, index, real, fixed, dual, permutation, width, *, ambient=AMBIENT):
    if (not 0 <= index < len(templates) or not 0 < real < 1 << ambient
            or not 0 <= fixed < 1 << ambient or real & fixed or real.bit_count() != width
            or templates[index][0] != width or type(dual) is not bool
            or sorted(permutation) != list(range(width))):
        raise ValueError('Invalid signed slice in the matching proof')
    check_signed(image, templates, (index, real, fixed, dual, permutation))


def verify_compatibility(prefixes, references, catalogues, templates, records):
    """Return parents closed by all verified fourth-matching restrictions."""
    active = {i: nonredundant_mask(NARROW, fastcore.outputs(NARROW, prefix))
              for i, prefix in references.items()}
    lifted = {}
    closed = set()
    cut_count = 0
    geometry = edge_geometry()
    for key, witnesses, cuts in records:
        key = tuple(key)
        if key in closed or key not in prefixes or not witnesses:
            raise ValueError(f'Invalid fourth-matching proof for {key}')
        image = fastcore.outputs(AMBIENT, prefixes[key])
        ambient_active = nonredundant_mask(AMBIENT, image)
        views = []
        for ref, real, fixed, dual, permutation in witnesses:
            if ref not in catalogues:
                raise ValueError(f'Missing fourth catalogue for reference {ref}')
            checked_slice(image, [(NARROW, references[ref])], 0, real, fixed, dual, permutation, NARROW)
            identity = ref, real, tuple(permutation)
            if identity not in lifted:
                selected = list(edges_in(real))
                destinations = [selected[i] for i in permutation]
                lifted[identity] = lift(active[ref], catalogues[ref], destinations)
            views.append(lifted[identity])
        scope, partial = join(views, ambient_active)
        remaining = set(extensions(scope, partial, ambient_active))
        for matching, template, real, fixed, dual, permutation in cuts:
            if matching not in remaining or not 0 <= template < len(templates):
                raise ValueError(f'Unexpected remaining fourth matching for {key}')
            fourth = [geometry[i][0] for i in edges_in(matching)]
            target = fastcore.apply_layer(AMBIENT, image, fourth)
            checked_slice(target, templates, template, real, fixed, dual, permutation, templates[template][0])
            remaining.remove(matching)
        if remaining:
            raise ValueError(f'Fourth matchings remain for {key}')
        closed.add(key)
        cut_count += len(cuts)
    print(f'{len(closed):,} width-14 parents closed by fourth-matching compatibility and {cut_count:,} signed cuts',
          flush=True)
    return closed
