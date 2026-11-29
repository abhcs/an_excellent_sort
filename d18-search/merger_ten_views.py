"""Ten-wire signed restrictions with no real comparison in the first merger layer."""

from itertools import product

from r0381_sparse_thirds import WIDTH, edge_bits, fastcore, image_lookup, signed_views
from d17_fourth_compatibility import join, lift
from nine_wire_merge_atlas import merge_catalogue
from prefix_compression import restriction_state
from signed_branch_replay import shifted_edges
from signed_row_cover import pairwise_rows
from ten_wire_pair_catalogue import PAIRS, five_pair_catalogue


def blind_ten_views(blocks, matching):
    """Keep a contiguous pair in each run and follow it through a blind layer."""
    for starts in product(*(range(len(block) - 1) for block in blocks)):
        signs = [-1] * WIDTH
        real = []
        for block, start in zip(blocks, starts, strict=True):
            for wire in block[start + 2:]:
                signs[wire] = 1
            for wire in block[start:start + 2]:
                signs[wire] = 0
                real.append(wire)
        signs = tuple(signs)
        if any(signs[a] == signs[b] == 0 for a, b in matching):
            continue
        gates, tracks, _ = restriction_state((matching,), signs)
        if gates:
            raise ValueError('A blind signed restriction kept a real comparison')
        yield tuple(tracks.index(wire) for wire in real), signs


def mixed_fifth_excludes(blocks, image, fourth, states, locate, nine_atlas, ten_atlas):
    destinations = {dest for dest, _ in blind_ten_views(blocks, fourth)}
    if not destinations:
        return False
    views = [(ten_atlas, dest) for dest in sorted(destinations)]
    views.extend((nine_atlas[ref], dest) for ref, dest in dict.fromkeys(signed_views(fourth, states, locate)))
    bits = edge_bits(WIDTH)
    output = fastcore.apply_layer(WIDTH, image, fourth)
    active = sum(bits[e] for e in shifted_edges(output, fourth))
    domains = []
    for (scope, rows), dest in views:
        # Count the admissible rows before lifting any into the ambient graph.
        allowed = sum(bit for (a, b), bit in edge_bits(len(dest)).items()
                      if bits[tuple(sorted((dest[a], dest[b])))] & active)
        domain = [row for row in rows if not row & ~allowed]
        if not domain:
            return True
        domains.append((scope, domain, dest))
    smallest = sorted(domains, key=lambda view: len(view[1]))[:32]
    lifted = [lift(scope, rows, dest, ambient=WIDTH) for scope, rows, dest in smallest]
    return not all(pairwise_rows(lifted)[0])


def verify_mixed_sample(token, records, blocks, image, states, *, jobs):
    from r0381_block_merger import replay_catalogues

    fourth = ((0, 17), (1, 16), (3, 15), (5, 8), (6, 13), (7, 10), (9, 12), (11, 14))
    ten_destinations = ((2, 3, 4, 8, 12, 7, 6, 11, 16, 17), (2, 3, 4, 8, 7, 11, 12, 6, 16, 17))
    nine_destinations = ((16, 4, 2, 12, 6, 8, 17, 11, 7), (2, 8, 3, 12, 16, 13, 11, 17, 7))
    routed = dict(blind_ten_views(blocks, fourth))
    if not set(ten_destinations) <= routed.keys():
        raise ValueError('A ten-wire witness is no longer blind through layer four')
    cut_four = fastcore.apply_layer(WIDTH, image, fourth)
    pair_image = fastcore.outputs(10, [PAIRS])
    for dest in ten_destinations:
        signs = routed[dest]
        _, tracks, _ = restriction_state((fourth,), signs)
        fixed = sum(1 << v for v, track in enumerate(tracks) if signs[track] == 1)
        embedded = {fixed | sum(1 << v for i, v in enumerate(dest) if word >> i & 1) for word in pair_image}
        if not embedded <= cut_four:
            raise ValueError('The routed ten-wire product failed direct image inclusion')

    templates, nine_atlas = replay_catalogues(token, [records[13]], 2, jobs)
    locate = image_lookup(templates, allow_missing=True)
    if not {(0, dest) for dest in nine_destinations} <= set(signed_views(fourth, states, locate)):
        raise ValueError('A nine-wire image inclusion changed')
    ten_atlas = five_pair_catalogue(token, merge_catalogue(token, 4, jobs)[:2], jobs)
    lifted = [lift(*ten_atlas, dest, ambient=WIDTH) for dest in ten_destinations]
    lifted.extend(lift(*nine_atlas[0], dest, ambient=WIDTH) for dest in nine_destinations)
    bits = edge_bits(WIDTH)
    active = sum(bits[e] for e in shifted_edges(cut_four, fourth))
    domains = [(scope, [(row, wires) for row, wires in choices if not row & ~active])
               for scope, choices in lifted]
    counts = tuple(len(join(domains[:i], active)[1]) for i in range(1, len(domains) + 1))
    if counts != (126, 18, 6, 0) or all(pairwise_rows(domains)[0]):
        raise ValueError('The mixed merger obstruction changed')
    print(f'Two ten-wire and two nine-wire views leave successive row counts {counts}.', flush=True)
