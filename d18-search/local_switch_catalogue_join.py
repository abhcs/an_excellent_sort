"""Join checked local fifth exclusions to the cut-three catalogues."""

import gzip
from io import StringIO
import json
import subprocess

from d17_fifth_family_replay import allowed_rows
from r0381_sparse_thirds import HERE, WIDTH, edge_bits, fastcore, image_lookup, signed_views, write_atlas
from signed_branch_replay import (
    CERTIFICATE, VIEW_COUNTS, bounded_join_flags, compile_fiber_counter, cut_three,
    replay_catalogues, shifted_edges, view_priority, write_bounded_views,
)
from signed_fourth_cover import BITS, edges_in


def prepare_local_catalogue_join(directory, token, seed):
    stock = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    templates, base_atlas = replay_catalogues(token, stock['templates'], 2, 1)
    locate = image_lookup(templates, allow_missing=True)
    counter = compile_fiber_counter(directory, name='local_edit_cut_three')
    _, _, _, states = cut_three(seed[:2], seed[2], counter, rich_slices=True)
    binary = directory / 'matching_atlas_screen'
    subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'matching_atlas_screen.cpp'), '-o', str(binary)], check=True)
    narrow_bits = edge_bits(9)
    wide_edges = tuple(BITS)

    def excludes(scoped):
        atlas = base_atlas.copy()
        domains = {}
        problems = []
        targets = []
        for fourth, rules in sorted(scoped.items()):
            image = rules[0][0]
            base = set(signed_views(fourth, states, locate))
            if not base:
                continue
            forbidden = set()
            for _, scope, pattern in rules:
                if scope != pattern or not pattern:
                    raise ValueError('Expected a nonempty local trigger')
                edges = tuple(wide_edges[i] for i in edges_in(pattern))
                wires = sorted({wire for edge in edges for wire in edge})
                positions = {v: i for i, v in enumerate(wires)}
                projected = sum(narrow_bits[positions[a], positions[b]] for a, b in edges)
                wires.extend(v for v in range(WIDTH) if v not in positions)
                if projected not in domains:
                    domains[projected] = len(atlas)
                    atlas.append((projected, allowed_rows(projected, frozenset((projected,)))))
                forbidden.add((domains[projected], tuple(wires[:9])))
            views = sorted(base, key=lambda view: view_priority(atlas, view))[:VIEW_COUNTS[-1] - len(forbidden)]
            views.extend(sorted(forbidden))
            active = fastcore.nonredundant(WIDTH, image)
            normalized = shifted_edges(image, fourth)
            start = len(problems)
            problems.append((views, active))
            if normalized != active:
                problems.append((views, normalized))
            targets.append((fourth, start, len(problems) - 1))

        if not problems:
            return set(), set()
        request = StringIO()
        write_atlas(request, atlas)
        for index, (views, active) in enumerate(problems):
            write_bounded_views(request, index, views, atlas, active)
        flags = bounded_join_flags(binary, request, len(problems))
        unconditional = {fourth for fourth, full, _ in targets if not flags[full]}
        normalized = {fourth for fourth, full, shifted in targets if flags[full] and not flags[shifted]}
        return unconditional, normalized

    return excludes
