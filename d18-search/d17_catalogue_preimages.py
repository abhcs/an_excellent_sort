"""Reuse a narrow D(17) catalogue preimage at checked signed placements."""

from functools import lru_cache
import gzip
from hashlib import sha256
import json
from pathlib import Path

from d17_catalogue_families import FourthCatalogueFamilies, NARROW
from d17_cut_four import archive_state, unordered_pairs
from d17_residual_replay import ALTERNATE_CATALOGUES, archived_alternate_catalogues
from r0381_obligation_cover import layers_key, map_image
from r0381_sparse_thirds import HERE, WIDTH, fastcore
from signed_fourth_cover import BITS, edges_in


PROOF = HERE / 'results' / 'r0381-d17-catalogue-preimages.json.gz'
FULL_NARROW = (1 << NARROW) - 1


def check_support(raw, references):
    packed, raw_matching, ref, dual, order = raw
    states = int(packed, 16)
    if (not 0 < states.bit_length() <= 1 << NARROW or states < 0
            or type(ref) is not int or ref not in references
            or type(dual) is not bool or sorted(order) != list(range(NARROW))):
        raise ValueError('Invalid narrow D(17) catalogue preimage')
    words = tuple(edges_in(states))
    matching = tuple(map(tuple, raw_matching))
    if (any(not 0 <= a < b < NARROW for a, b in matching)
            or len({v for edge in matching for v in edge}) != 2 * len(matching)):
        raise ValueError('Invalid matching on a D(17) catalogue preimage')
    child = fastcore.apply_layer(NARROW, words, matching)
    flip = FULL_NARROW if dual else 0
    known = map_image((word ^ flip for word in references[ref]), tuple(order), False)
    if not known <= child:
        raise ValueError('A narrow preimage fails to produce its D(17) catalogue reference')

    unordered = unordered_pairs(NARROW, words)
    inverted = set(fastcore.nonredundant(NARROW, words))
    route = list(range(NARROW))
    for a, b in matching:
        if (a, b) in inverted and (a, b) not in unordered:
            route[a], route[b] = b, a
    effective = tuple(edge for edge in matching if edge in unordered)
    return words, unordered, effective, ref, tuple(route[v] for v in order)


@lru_cache(maxsize=2)
def read_catalogue_preimages(path, _state, _catalogue_state):
    with gzip.open(path, 'rt') as stream:
        proof = json.load(stream)
    refs, _ = archived_alternate_catalogues()
    references = {ref: fastcore.outputs(NARROW, prefix) for ref, prefix in refs.items()}
    supports = tuple(check_support(row, references) for row in proof['supports'])
    starts = {}
    used = set()
    for row in proof['starts']:
        prefix = layers_key(row['layers'])
        if len(prefix) != 3 or prefix in starts or not row['placements']:
            raise ValueError('Invalid start in the D(17) catalogue preimage archive')
        placements = [(i, fixed, dual, tuple(order)) for i, fixed, dual, order in row['placements']]
        if (len(set(placements)) != len(placements)
                or any(type(i) is not int or not 0 <= i < len(supports) for i, *_ in placements)):
            raise ValueError('Invalid support reference in the D(17) catalogue preimage archive')
        starts[prefix] = placements
        used.update(i for i, *_ in placements)
    if used != set(range(len(supports))):
        raise ValueError('The D(17) catalogue preimage archive has unused supports')
    return supports, starts


def catalogue_preimage_starts():
    return read_catalogue_preimages(PROOF, archive_state(PROOF), archive_state(ALTERNATE_CATALOGUES))


def placed_rule(image, support, fixed, dual, order):
    if (type(fixed) is not int or not 0 <= fixed < 1 << WIDTH or type(dual) is not bool
            or len(order) != NARROW or len(set(order)) != NARROW
            or any(type(v) is not int or not 0 <= v < WIDTH or fixed >> v & 1 for v in order)):
        raise ValueError('Invalid signed placement of a D(17) catalogue preimage')
    words, unordered, effective, ref, ref_order = support
    flip = FULL_NARROW if dual else 0
    source = {word | fixed for word in map_image((word ^ flip for word in words), order, False)}
    if not source <= image:
        raise ValueError('A D(17) catalogue preimage is absent from the target image')
    lifted = {(a, b): BITS[tuple(sorted((order[a], order[b])))] for a, b in unordered}
    scope = sum(lifted.values())
    pattern = sum(lifted[edge] for edge in effective)
    swaps = sum(BITS[edge] for edge in fastcore.nonredundant(WIDTH, source)) & ~scope
    route = list(range(WIDTH))
    for a, b in effective:
        left, right = order[a], order[b]
        if (left > right) != dual:
            route[left], route[right] = right, left
    return scope, pattern, swaps, ref, tuple(route[order[v]] for v in ref_order)


def extend_catalogue_families(image, layers, families):
    supports, starts = catalogue_preimage_starts()
    if not (placements := starts.get(layers_key(layers))):
        return families, 0
    if families is None:
        families = FourthCatalogueFamilies(image, ())
    known = {rule for group in families.by_required_edge.values() for rule in group}
    count = 0
    for i, fixed, dual, order in placements:
        rule = placed_rule(image, supports[i], fixed, dual, order)
        if rule in known:
            continue
        known.add(rule)
        pattern = rule[1]
        families.by_required_edge[pattern & -pattern].append(rule)
        count += 1
    return families, count


def preimage_tail_context(prior):
    context = prior.copy()
    context.update(b'transported-d17-catalogue-preimages-v1')
    for path in (Path(__file__), PROOF):
        context.update(sha256(path.read_bytes()).digest())
    return context
