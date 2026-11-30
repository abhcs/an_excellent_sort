"""Use the small initial D(17) catalogues at checked D(18) placements."""

from functools import lru_cache
import gzip
from hashlib import sha256
import json
from pathlib import Path

from d17_catalogue_families import FourthCatalogueFamilies, NARROW
from d17_catalogue_preimages import check_support, placed_rule
from d17_cut_four import archive_state, unordered_pairs
from d17_fifth_intersection import edge_bits
from d17_initial_catalogues import CATALOGUES, read_catalogues
from r0381_obligation_cover import layers_key
from r0381_sparse_thirds import HERE, fastcore


PROOF = HERE / 'results' / 'r0381-d17-initial-catalogue-preimages.json.gz'


@lru_cache(maxsize=2)
def read_placements(path, _state):
    with gzip.open(path, 'rt') as stream:
        proof = json.load(stream)
    starts = {}
    used = set()
    for row in proof['starts']:
        prefix = layers_key(row['layers'])
        if len(prefix) != 3 or prefix in starts or not row['placements']:
            raise ValueError('Invalid start in the initial D(17) catalogue transfers')
        placements = [(i, fixed, dual, tuple(order)) for i, fixed, dual, order in row['placements']]
        if (len(set(placements)) != len(placements)
                or any(type(i) is not int or not 0 <= i < len(proof['supports']) for i, *_ in placements)):
            raise ValueError('Invalid support reference in the initial D(17) catalogue transfers')
        starts[prefix] = placements
        used.update(i for i, *_ in placements)
    if used != set(range(len(proof['supports']))):
        raise ValueError('The initial D(17) catalogue archive has unused supports')
    return proof['supports'], starts


def initial_preimage_starts():
    return read_placements(PROOF, archive_state(PROOF))


@lru_cache(maxsize=2)
def checked_supports(_placement_state, _catalogue_state):
    records, _ = initial_preimage_starts()
    prefixes, _, rows = read_catalogues()
    images = {ref: fastcore.outputs(NARROW, prefixes[ref]) for ref in rows}
    supports = tuple(check_support(record, images) for record in records)
    bits = edge_bits(NARROW)
    edges = {ref: tuple((a, b, bits[a, b]) for a, b in sorted(unordered_pairs(NARROW, image)))
             for ref, image in images.items()}
    for ref, masks in rows.items():
        scope = sum(bit for _, _, bit in edges[ref])
        if any(mask & ~scope for mask in masks):
            raise ValueError('An initial D(17) catalogue uses an ordered pair')
    return supports, rows, edges


def extend_initial_catalogues(image, layers, families):
    _, starts = initial_preimage_starts()
    if not (placements := starts.get(layers_key(layers))):
        return families, 0
    supports, rows, edges = checked_supports(archive_state(PROOF), archive_state(CATALOGUES))
    rules = {placed_rule(image, supports[i], fixed, dual, order) for i, fixed, dual, order in placements}
    if families is None:
        families = FourthCatalogueFamilies(image, ())
    for rule in sorted(rules):
        _, pattern, _, ref, _ = rule
        families.rows[ref] = rows[ref]
        families.edges[ref] = edges[ref]
        families.by_required_edge[pattern & -pattern].append(rule)
    return families, len(rules)


def initial_tail_context(prior):
    context = prior.copy()
    context.update(b'd18-initial-catalogue-transfers-v1')
    for path in (Path(__file__), PROOF, CATALOGUES):
        context.update(sha256(path.read_bytes()).digest())
    return context
