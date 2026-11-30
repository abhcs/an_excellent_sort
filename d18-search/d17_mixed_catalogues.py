"""Build mixed nine- and eleven-wire joins before cut-four replay."""

from hashlib import sha256
from io import StringIO
from pathlib import Path
import subprocess

from d17_catalogue_families import NARROW, WIDE_EDGES
from d17_fifth_intersection import edge_bits
from r0381_sparse_thirds import HERE, WIDTH, signed_views, write_atlas, write_views
from signed_fourth_cover import BITS, edges_in


# Suffix receipts from the original mixed join still prove their batches.
ORIGINAL_VERIFIER = bytes.fromhex('2f7e2d6391edea37e1ebe2bf529bf175318e6d7aae7b6f2ce66bc64ad5d93ed6')


def compile_mixed_screen(directory):
    binary = directory / 'matching_atlas_screen_11'
    if not binary.is_file():
        subprocess.run(['c++', '-O3', '-std=c++17', '-DD18_CATALOGUE_NARROW=11',
                        str(HERE / 'matching_atlas_screen.cpp'), '-o', str(binary)], check=True)
    return binary


def mixed_tail_context(prior, binary):
    context = prior.copy()
    context.update(b'd18-mixed-catalogue-join-v1')
    context.update(ORIGINAL_VERIFIER)
    context.update(sha256(binary.read_bytes()).digest())
    return context


def combined_mixed_tail_context(prior):
    context = prior.copy()
    context.update(b'd18-combined-mixed-catalogues-v1')
    context.update(sha256(Path(__file__).read_bytes()).digest())
    return context


class MixedCatalogueScreen:
    def __init__(self, binary, atlas, families, *, nine_preimages=None):
        self.binary = binary
        self.families = families
        self.nine_preimages = nine_preimages
        padded_bits = tuple(edge_bits(NARROW)[edge] for edge in edge_bits(9))

        def padded(mask):
            return sum(padded_bits[i] for i in edges_in(mask))

        self.atlas = [(padded(scope), [padded(row) for row in rows]) for scope, rows in atlas]
        self.reference_ids = {}
        for ref, rows in families.rows.items():
            self._add_reference(ref, families.edges[ref], rows)
        if nine_preimages is not None:
            for ref, rows in nine_preimages.rows.items():
                if ref < 0:
                    self._add_reference(ref, nine_preimages.edges[ref], rows)
        header = StringIO()
        write_atlas(header, self.atlas)
        self.header = header.getvalue()

    def _add_reference(self, ref, edges, rows):
        self.reference_ids[ref] = len(self.atlas)
        self.atlas.append((sum(bit for _, _, bit in edges), sorted(rows)))

    def routed_views(self, fourth, mask):
        return self._routed_views(fourth, mask, self.families)

    def _routed_views(self, fourth, mask, families):
        views = set()
        for required in (0, *(BITS[edge] for edge in fourth)):
            for scope, pattern, swaps, ref, order in families.by_required_edge.get(required, ()):
                if mask & scope != pattern:
                    continue
                route = list(range(WIDTH))
                for i in edges_in(mask & swaps):
                    a, b = WIDE_EDGES[i]
                    route[a], route[b] = b, a
                views.add((self.reference_ids[ref], tuple(route[v] for v in order)))
        return views

    def requests(self, fourths, states, locate, *, max_views):
        requests = StringIO()
        selected = []
        for fourth in fourths:
            mask = sum(BITS[edge] for edge in fourth)
            routed = self.routed_views(fourth, mask)
            if not routed:
                continue
            narrow = set(signed_views(fourth, states, locate))
            if not narrow:
                continue
            if self.nine_preimages is not None:
                routed.update(self._routed_views(fourth, mask, self.nine_preimages))
            if not selected:
                requests.write(self.header)
            for ref, order in narrow:
                unused = tuple(v for v in range(WIDTH) if v not in order)
                routed.add((ref, order + unused[:NARROW - 9]))
            if len(routed) > max_views:
                routed = sorted(routed, key=lambda view: (len(self.atlas[view[0]][1]), view))[:max_views]
            write_views(requests, len(selected), routed, self.atlas)
            used = {v for edge in fourth for v in edge}
            active = [edge for edge in WIDE_EDGES if used.intersection(edge)]
            print(len(active), *(v for edge in active for v in edge), file=requests)
            selected.append(fourth)
        return selected, requests
