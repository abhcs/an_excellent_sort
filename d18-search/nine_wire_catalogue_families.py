"""Reuse a nine-wire catalogue on fourths with the same effective matching."""

from functools import lru_cache
import gzip
from hashlib import sha256
import json

from d17_catalogue_families import FourthCatalogueFamilies, NARROW as MIXED_WIDTH
from d17_cut_four import archive_state, checked_fifth_pattern, unordered_pairs
from nine_wire_catalogue_inclusions import NARROW
from r0381_obligation_cover import layers_key, map_image
from r0381_sparse_thirds import HERE, WIDTH, edge_bits, fastcore
from signed_fourth_cover import BITS, edges_in


PROOF = HERE / 'results' / 'r0381-nine-wire-catalogue-preimages.json.gz'
# Original checker from 6b59bdb. Its complete receipts also certify the current replay's partitions.
ORIGINAL_VERIFIER = bytes.fromhex('4e572bb44a10b19faa92262ae43464b5f84fecf4d39845bdf913b92d88168d7d')


@lru_cache(maxsize=2)
def read_nine_families(path, _state):
    starts = {}
    with gzip.open(path, 'rt') as stream:
        for row in json.load(stream):
            layers = layers_key(row['layers'])
            if len(layers) != 3 or layers in starts or not row['rules']:
                raise ValueError('Invalid start in the nine-wire catalogue preimages')
            starts[layers] = row['rules']
    return starts


def nine_family_starts():
    return read_nine_families(PROOF, archive_state(PROOF))


def checked_family_rule(image, raw, references):
    raw_source, raw_matching, ref, fixed, dual, raw_order = raw
    order = tuple(raw_order)
    if (not raw_source or any(type(word) is not int or not 0 <= word < 1 << WIDTH for word in raw_source)
            or raw_source != sorted(set(raw_source))):
        raise ValueError('Invalid nine-wire catalogue preimage states')
    source = frozenset(raw_source)
    matching = tuple(map(tuple, raw_matching))
    if (not source <= image or type(ref) is not int or ref not in references
            or type(fixed) is not int or not 0 <= fixed < 1 << WIDTH or type(dual) is not bool
            or len(order) != NARROW or len(set(order)) != NARROW
            or any(type(v) is not int or not 0 <= v < WIDTH or fixed >> v & 1 for v in order)
            or any(not 0 <= a < b < WIDTH for a, b in matching)
            or len({v for edge in matching for v in edge}) != 2 * len(matching)):
        raise ValueError('Invalid nine-wire catalogue preimage placement')
    flip = (1 << NARROW) - 1 if dual else 0
    mapped = frozenset(fixed | word for word in map_image((word ^ flip for word in references[ref]), order, False))
    projection = checked_fifth_pattern(source, matching, mapped)
    if projection is None or projection[1].bit_count() != len(matching):
        raise ValueError('A nine-wire catalogue preimage fails its effective matching check')
    scope, pattern = projection
    swaps = sum(BITS[edge] for edge in fastcore.nonredundant(WIDTH, source)) & ~scope
    pad = tuple(v for v in range(WIDTH) if v not in order)[:MIXED_WIDTH - NARROW]
    # The negative IDs distinguish these rows from the D(17) eleven-wire references.
    return scope, pattern, swaps, -(ref + 1), order + pad


def extend_nine_catalogue_families(image, layers, families, templates, atlas, *, transferred=()):
    records = (*nine_family_starts().get(layers_key(layers), ()), *transferred)
    if not records:
        return families, 0
    wanted = {row[2] for row in records}
    if any(type(ref) is not int or not 0 <= ref < len(templates) for ref in wanted):
        raise ValueError('Unknown reference in the nine-wire catalogue preimages')
    references = {ref: fastcore.outputs(NARROW, templates[ref]) for ref in wanted}
    rules = {checked_family_rule(image, raw, references) for raw in records}
    if len(rules) != len(records):
        raise ValueError('Duplicate rule in the nine-wire catalogue preimages')
    if families is None:
        families = FourthCatalogueFamilies(image, ())
    narrow_bits = edge_bits(NARROW)
    mixed_bits = edge_bits(MIXED_WIDTH)
    padded_bits = tuple(mixed_bits[edge] for edge in narrow_bits)
    for ref, child in references.items():
        scope, rows = atlas[ref]
        unordered = unordered_pairs(NARROW, child)
        if scope != sum(narrow_bits[edge] for edge in unordered):
            raise ValueError('A transported nine-wire catalogue must project onto unordered pairs')
        key = -(ref + 1)
        families.rows[key] = frozenset(sum(padded_bits[i] for i in edges_in(row)) for row in rows)
        families.edges[key] = tuple((a, b, mixed_bits[a, b]) for a, b in sorted(unordered))
    for scope, pattern, swaps, ref, order in sorted(rules):
        families.by_required_edge[pattern & -pattern].append((scope, pattern, swaps, ref, order))
    return families, len(rules)


def nine_wire_family_tail_context(prior):
    context = prior.copy()
    context.update(b'd18-nine-wire-catalogue-preimages-v1')
    context.update(ORIGINAL_VERIFIER)
    context.update(sha256(PROOF.read_bytes()).digest())
    return context
