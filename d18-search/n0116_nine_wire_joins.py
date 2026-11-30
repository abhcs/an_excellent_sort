"""Check the two joined catalogue obstructions shared by four n18-r0116 fourths."""

import json

from d17_cut_four import unordered_pairs
from d17_fourth_compatibility import join, lift
from r0381_obligation_cover import layers_key, map_image
from r0381_sparse_thirds import HERE, WIDTH, edge_bits, fastcore


PROOF = HERE / 'results' / 'n0116-nine-wire-joins.json'
NARROW = 9


def checked_n0116_fourths(prefix, residual, templates, atlas):
    proof = json.loads(PROOF.read_bytes())
    layers = layers_key(proof['layers'])
    if layers[:2] != layers_key(prefix):
        raise ValueError('The n18-r0116 catalogue proof has a different two-layer start')

    third = layers[2]
    pending = {fourth for matching, fourth in residual if matching == third}
    proven = set()
    references = {}
    joins = set()
    image = fastcore.outputs(WIDTH, layers)
    active = (1 << len(edge_bits(WIDTH))) - 1
    for row in proof['fourths']:
        fourth = tuple(map(tuple, row['matching']))
        if fourth not in pending:
            continue
        output = fastcore.apply_layer(WIDTH, image, fourth)
        index = row['join']
        if type(index) is not int or not 0 <= index < len(proof['joins']):
            raise ValueError('Invalid join reference in the n18-r0116 catalogue proof')
        record = proof['joins'][index]
        placed = []
        for (ref, order), (fixed, dual) in zip(record['views'], row['signs'], strict=True):
            if (type(ref) is not int or not 0 <= ref < len(templates)
                    or type(fixed) is not int or not 0 <= fixed < 1 << WIDTH or type(dual) is not bool
                    or len(order) != NARROW or len(set(order)) != NARROW
                    or any(type(v) is not int or not 0 <= v < WIDTH or fixed >> v & 1 for v in order)):
                raise ValueError('Invalid signed placement in the n18-r0116 catalogue proof')
            if ref not in references:
                source = fastcore.outputs(NARROW, templates[ref])
                scope = sum(edge_bits(NARROW)[edge] for edge in unordered_pairs(NARROW, source))
                if atlas[ref][0] != scope:
                    raise ValueError('The n18-r0116 catalogue scope changed')
                references[ref] = source
            flip = (1 << NARROW) - 1 if dual else 0
            mapped = map_image((word ^ flip for word in references[ref]), tuple(order), False)
            if any((word | fixed) not in output for word in mapped):
                raise ValueError('A signed n18-r0116 reference is absent after its fourth')
            placed.append(lift(*atlas[ref], order, ambient=WIDTH))
        if index not in joins:
            counts = [len(join(placed[:end], active)[1]) for end in range(1, len(placed) + 1)]
            if counts != record['counts'] or not counts or counts[-1]:
                raise ValueError('The n18-r0116 catalogue join failed')
            joins.add(index)
        proven.add((third, fourth))
    return proven, len(joins)
