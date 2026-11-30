"""Transport checked D(17) matching catalogues through families of fourths."""

from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path

from d17_cut_four import archive_state, fibers, unordered_pairs
from d17_fifth_intersection import edge_bits
from d17_residual_replay import ALTERNATE_CATALOGUES, archived_alternate_catalogues
from r0381_obligation_cover import layers_key, map_image
from r0381_sparse_thirds import HERE, WIDTH, fastcore
from signed_fourth_cover import BITS, edges_in


PROOF = HERE / 'results' / 'r0381-d17-catalogue-families.json'
NARROW = 11
WIDE_EDGES = tuple(BITS)


@lru_cache(maxsize=2)
def read_catalogue_families(path, _state):
    starts = {}
    for row in json.loads(path.read_text()):
        prefix = layers_key(row['layers'])
        if len(prefix) != 3 or prefix in starts or not row['rules']:
            raise ValueError('Invalid start in the D(17) catalogue family archive')
        starts[prefix] = row['rules']
    return starts


def catalogue_families(image, layers):
    starts = read_catalogue_families(PROOF, archive_state(PROOF))
    if records := starts.get(layers_key(layers)):
        return FourthCatalogueFamilies(image, records)
    return None


def catalogue_tail_context(prior):
    context = prior.copy()
    context.update(b'transported-d17-catalogues-v1')
    for path in (Path(__file__), PROOF, ALTERNATE_CATALOGUES):
        context.update(sha256(path.read_bytes()).digest())
    return context


class FourthCatalogueFamilies:
    def __init__(self, image, records):
        prefixes, self.rows = archived_alternate_catalogues()
        references = {ref: fastcore.outputs(NARROW, prefix) for ref, prefix in prefixes.items()}
        self.edges = {ref: [(a, b, edge_bits(NARROW)[a, b]) for a, b in sorted(unordered_pairs(NARROW, source))]
                      for ref, source in references.items()}
        for ref, rows in self.rows.items():
            scope = sum(bit for _, _, bit in self.edges[ref])
            if any(row & ~scope for row in rows):
                raise ValueError(f'An alternate catalogue for reference {ref} uses an ordered pair')
        checked_sources = {}
        self.by_required_edge = defaultdict(list)
        for real, fixed, pattern, ref, dual, order in records:
            if (type(real) is not int or type(fixed) is not int or type(pattern) is not int
                    or not 0 < real < 1 << WIDTH or real.bit_count() != NARROW
                    or not 0 <= fixed < 1 << WIDTH or real & fixed or pattern < 0
                    or ref not in references or type(dual) is not bool or sorted(order) != list(edges_in(real))):
                raise ValueError('Invalid signed source in the D(17) catalogue family archive')
            if (real, fixed) not in checked_sources:
                source = fibers(image, real).get(fixed, ())
                if not source:
                    raise ValueError('An archived catalogue family has no signed source')
                unordered = unordered_pairs(WIDTH, source)
                scope = sum(BITS[e] for e in unordered)
                swaps = sum(BITS[e] for e in fastcore.nonredundant(WIDTH, source)) & ~scope
                checked_sources[real, fixed] = source, scope, swaps
            source, scope, swaps = checked_sources[real, fixed]
            if pattern & ~scope:
                raise ValueError('A catalogue family projects to an ordered comparator')
            matching = tuple(WIDE_EDGES[i] for i in edges_in(pattern))
            if len({v for edge in matching for v in edge}) != 2 * len(matching):
                raise ValueError('A catalogue family projection repeats a wire')
            child = fastcore.apply_layer(WIDTH, source, matching)
            complement = (1 << NARROW) - 1 if dual else 0
            mapped = map_image((word ^ complement for word in references[ref]), tuple(order), False)
            if any((word | fixed) not in child for word in mapped):
                raise ValueError('A catalogue family lacks its signed D(17) reference')
            required = pattern & -pattern
            self.by_required_edge[required].append((scope, pattern, swaps, ref, tuple(order)))

        # The effective fifth scope depends only on the reference and its routed wires.
        @lru_cache(maxsize=1024)
        def projection(ref, order):
            translation = {BITS[tuple(sorted((order[a], order[b])))]: bit for a, b, bit in self.edges[ref]}
            return sum(translation), translation

        self.projection = projection

    def fifths(self, fourth, fifths):
        if not fifths:
            return fifths
        bits = tuple(BITS[e] for e in fourth)
        fourth_mask = sum(bits)
        live = None
        for required in (0, *bits):
            for scope, pattern, swaps, ref, order in self.by_required_edge.get(required, ()):
                if fourth_mask & scope != pattern:
                    continue
                if live is None:
                    live = [(fifth, sum(BITS[e] for e in fifth)) for fifth in fifths]
                route = list(range(WIDTH))
                for i in edges_in(fourth_mask & swaps):
                    a, b = WIDE_EDGES[i]
                    route[a], route[b] = b, a
                fifth_scope, translation = self.projection(ref, tuple(route[v] for v in order))
                allowed = self.rows[ref]
                projected = {}
                kept = []
                for fifth, mask in live:
                    key = mask & fifth_scope
                    if key not in projected:
                        projected[key] = sum(translation[1 << i] for i in edges_in(key)) in allowed
                    if projected[key]:
                        kept.append((fifth, mask))
                live = kept
                if not live:
                    return []
        return fifths if live is None else [fifth for fifth, _ in live]
