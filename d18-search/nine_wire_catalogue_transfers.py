"""Transport a checked cut-three preimage to another fixed third."""

from functools import lru_cache, reduce
import gzip
from hashlib import sha256
import json
from operator import and_, or_
from pathlib import Path

from d17_cut_four import archive_state
from nine_wire_catalogue_families import PROOF as SOURCE_PROOF, nine_family_starts
from r0381_obligation_cover import layers_key, map_image
from r0381_sparse_thirds import HERE, WIDTH
from signed_fourth_cover import edges_in


PROOF = HERE / 'results' / 'r0381-nine-wire-catalogue-transfers.json.gz'


def compact_preimage(raw):
    source, matching, ref, fixed, dual, order = raw
    highs = reduce(and_, source)
    varying = reduce(or_, source) ^ highs
    if fixed & ~varying != highs or any(not varying >> v & 1 for v in order):
        raise ValueError('A nine-wire reference lies outside its preimage support')
    slots = {wire: index for index, wire in enumerate(edges_in(varying))}

    def project(word):
        return sum(1 << slots[v] for v in edges_in(word & varying))

    return (frozenset(map(project, source)), tuple((slots[a], slots[b]) for a, b in matching),
            ref, project(fixed), dual, tuple(slots[v] for v in order))


def transport_preimage(preimage, high, dual, order):
    source, matching, ref, fixed, ref_dual, destinations = preimage
    if (len(order) != reduce(or_, source).bit_length() or len(set(order)) != len(order)
            or type(high) is not int or not 0 <= high < 1 << WIDTH or type(dual) is not bool
            or any(type(v) is not int or not 0 <= v < WIDTH or high >> v & 1 for v in order)):
        raise ValueError('Invalid placement of a transported nine-wire preimage')
    flip = (1 << len(order)) - 1 if dual else 0
    mapped = sorted(word | high for word in map_image((word ^ flip for word in source), order, False))
    route = list(range(WIDTH))
    placed_matching = []
    for a, b in matching:
        left, right = order[a], order[b]
        # Reorienting an effective comparator swaps its two output tracks.
        if (left > right) != dual:
            route[left], route[right] = right, left
        placed_matching.append(tuple(sorted((left, right))))

    varying = sum(1 << v for v in destinations)
    routed_order = tuple(route[v] for v in order)
    fixed, = map_image((fixed ^ (flip & ~varying),), routed_order, False)
    return mapped, sorted(placed_matching), ref, fixed | high, ref_dual != dual, tuple(routed_order[v] for v in destinations)


@lru_cache(maxsize=2)
def read_nine_transfers(path, _state, _source_state):
    with gzip.open(path, 'rt') as stream:
        proof = json.load(stream)
    sources = nine_family_starts()
    origins = tuple(layers_key(raw) for raw in proof['origins'])
    if len(set(origins)) != len(origins) or any(origin not in sources for origin in origins):
        raise ValueError('Unknown or duplicate origin of a nine-wire catalogue transfer')
    placements = {}
    for item in proof['starts']:
        layers = layers_key(item['layers'])
        if len(layers) != 3 or layers in placements or not item['placements']:
            raise ValueError('Invalid destination in the nine-wire catalogue transfers')
        placements[layers] = item['placements']
    supports = {}
    for records in placements.values():
        for origin, index, *_ in records:
            if (type(origin) is not int or not 0 <= origin < len(origins)
                    or type(index) is not int or not 0 <= index < len(sources[origins[origin]])):
                raise ValueError('Invalid support reference in the nine-wire catalogue transfers')
            if (origin, index) not in supports:
                supports[origin, index] = compact_preimage(sources[origins[origin]][index])
    return supports, placements


def nine_transfers():
    return read_nine_transfers(PROOF, archive_state(PROOF), archive_state(SOURCE_PROOF))


def transported_nine_records(layers):
    supports, starts = nine_transfers()
    return tuple(transport_preimage(supports[origin, index], fixed, dual, tuple(order))
                 for origin, index, fixed, dual, order in starts.get(layers_key(layers), ()))


def nine_wire_transfer_tail_context(prior):
    from nine_wire_catalogue_families import __file__ as checker

    context = prior.copy()
    context.update(b'd18-nine-wire-catalogue-transfers-v1')
    for path in (Path(__file__), Path(checker), PROOF, SOURCE_PROOF):
        context.update(sha256(path.read_bytes()).digest())
    return context
