"""Exclude fifths by joining signed projections with checked nine-wire refutations."""

from argparse import ArgumentParser
from contextlib import closing
from functools import cache, lru_cache
import gzip
from io import StringIO
from itertools import islice
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from d17_cut_four import (
    D17CutBank, FIFTH_PROJECTION_MINIMUM, FIFTH_SCOPE_WITNESSES, FIFTH_TEN_WIRE_FIBERS,
    FIFTH_TEN_WIRE_MINIMUM, checked_fifth_pattern, checked_oriented_support, enlarged_fibre_placements, fibers,
    has_nine_wire_refutation, unordered_pairs,
)
from fifth_fiber_rank_replay import (
    PROOF as DENSE_PROOF, checked_archive_start, checked_layers_for_fifths, fiber_catalogues, local_catalogues,
)
from fifth_preimage_orientations import minimum_preimage_supports
from fifth_slice_families import checked_layers
from oriented_fifth_routes import fourth_preimage_routes, transported_fifth_cuts
from r0381_sparse_thirds import CERTIFICATE, HERE, WIDTH, edge_bits, fastcore, read_enumerated_matchings, write_atlas
from rank_activity import bit_positions
from rank_family_isolation import compile_rank_isolation, live_rank_families
from rank_layer_projection import (
    fifth_track_scopes, partial_catalogue_check, prepare_rank_mate_replay, projected_mates, rank_mate_finals,
    replay_mate_tree, write_mate_problem,
)
from signed_fourth_cover import BITS


PROOF = HERE / 'results' / 'r0169-8033-signed-fifth-projections.json'
FIBRE_MINIMA = {10: FIFTH_TEN_WIRE_MINIMUM, 11: 200, 12: 280, 13: 350}


def narrow_layer(width, mask):
    edges = tuple(edge_bits(width))
    if type(mask) is not int or mask < 0 or mask >> len(edges):
        raise ValueError('A forbidden row has an invalid comparison')
    layer = tuple(edges[edge] for edge in bit_positions(mask))
    if len({wire for pair in layer for wire in pair}) != 2 * len(layer):
        raise ValueError('A forbidden row is not a matching')
    return layer


class FifthFibre:
    def __init__(self, source, wires, fixed, active):
        self.source = frozenset(source)
        self.wires = wires
        self.width = len(wires)
        self.real = sum(1 << wire for wire in wires)
        self.fixed = fixed
        bits = edge_bits(self.width)
        self.lift = {BITS[wires[a], wires[b]]: bits[a, b]
                     for a, b in unordered_pairs(self.width, source) if BITS[wires[a], wires[b]] & active}
        self.ambient = {local: wide for wide, local in self.lift.items()}
        self.scope = sum(self.lift.values())
        self.forbidden = set()

    def projection(self, fifth):
        return sum(self.lift.get(BITS[edge], 0) for edge in fifth)

    def record(self):
        return dict(real=self.real, fixed=self.fixed, forbidden=sorted(self.forbidden))

    def cuts(self):
        scope = sum(self.lift)
        for row in self.forbidden:
            yield scope, sum(self.ambient[1 << edge] for edge in bit_positions(row))


def checked_fibre(image, active, record):
    real, fixed = record['real'], record['fixed']
    if (type(real) is not int or not 0 < real < 1 << WIDTH or real.bit_count() not in FIBRE_MINIMA
            or type(fixed) is not int or not 0 <= fixed < 1 << WIDTH or real & fixed):
        raise ValueError('Invalid signed fibre placement')
    wires = tuple(bit_positions(real))
    source = fibers(image, real).get(fixed)
    if not source:
        raise ValueError('The recorded signed fibre is absent')
    narrow = tuple(sum(1 << i for i, wire in enumerate(wires) if word >> wire & 1) for word in source)
    return FifthFibre(narrow, wires, fixed, active)


def candidate_fibres(small, counter, image, active, width, limit):
    options = {}
    with closing(small.discover(counter, image, stream=True, include_fiber=True)) as results:
        for (_, fixed, _, _), _, (packed, wires) in islice(results, FIFTH_SCOPE_WITNESSES):
            if packed.bit_count() >= FIFTH_PROJECTION_MINIMUM:
                options[packed, wires] = fixed
    selected = sorted(options, key=lambda option: (-option[0].bit_count(), option))[:FIFTH_TEN_WIRE_FIBERS]
    seeds = [(wires, options[packed, wires]) for packed, wires in selected]
    return [FifthFibre(source, wires, fixed, active) for source, wires, fixed in
            enlarged_fibre_placements(image, seeds, width - 9, FIBRE_MINIMA[width], limit)]


def projection_cuts(candidates):
    return sorted({cut for fibre in candidates for cut in fibre.cuts()})


def checked_fibres(image, active, cuts, refutes):
    candidates = [checked_fibre(image, active, cut) for cut in cuts]
    if len({(fibre.real, fibre.fixed) for fibre in candidates}) != len(candidates):
        raise ValueError('A signed fibre is listed twice')
    for fibre, cut in zip(candidates, cuts, strict=True):
        for mask in cut['forbidden']:
            if (type(mask) is not int or mask & ~fibre.scope or mask in fibre.forbidden
                    or not refutes(fibre.width, fibre.source, mask)):
                raise ValueError('A forbidden row has no checked nine-wire refutation')
            fibre.forbidden.add(mask)
    return candidates


def checked_oriented_fifth(bank, image, record):
    fifth, = checked_layers(WIDTH, (record['fifth'],), 1)
    witness = record['witness']
    width = len(witness[3])
    if width not in (9, 10, 11):
        raise ValueError('Invalid hard output width for a fifth projection')
    return checked_oriented_support(bank.five_layer_bank(width), image, fifth, witness,
                                    record['free'], record['reverse'])


def learn_oriented_cuts(screen, atlas, job, scopes, cuts, bank, counter, *, rounds, batch):
    """Learn short projections from actual hard images of sampled fifths."""
    cuts = set(cuts)
    records = []
    sampled = 0
    image = job[2]
    active = sum(BITS[edge] for edge in job[-1])
    for attempt in range(rounds + 1):
        fifths = sample_fifths(screen, atlas, job, scopes, sorted(cuts), batch)
        if not fifths:
            return True, sampled, records
        if attempt == rounds:
            break
        sampled += len(fifths)
        masks = [sum(BITS[edge] for edge in fifth) for fifth in fifths]
        before = len(records)
        for fifth, mask in zip(fifths, masks, strict=True):
            if any(mask & scope == pattern for scope, pattern in cuts):
                continue
            child = fastcore.apply_layer(WIDTH, image, fifth)
            witness = bank.fifth_witness(counter, child)
            if witness is None:
                continue
            target = bank.five_layer_banks[len(witness[-1])].mapped_witnesses[witness]
            choices = []
            for source in minimum_preimage_supports(image, fifth, target, limit=12):
                projection = checked_fifth_pattern(source, fifth, target)
                if projection is None:
                    raise ValueError('The minimized preimage fails its direct inclusion check')
                scope, pattern = projection
                score = sum(other & scope == pattern for other in masks), -(scope & active).bit_count()
                choices.append((score, source, scope, pattern))
            _, source, scope, pattern = max(choices, key=lambda choice: choice[0])
            free = sum(1 << i for i, edge in enumerate(fifth) if pattern & BITS[edge])
            reverse = sum(1 << i for i, (a, b) in enumerate(fifth) if not free >> i & 1
                          and any(word >> a & 1 and not word >> b & 1 for word in source))
            records.append(dict(fifth=fifth, witness=witness, free=free, reverse=reverse))
            cuts.add((scope, pattern))
        if len(records) == before:
            break
    return False, sampled, records


def sample_fifths(screen, atlas, job, scopes, cuts, limit):
    request = StringIO()
    write_atlas(request, atlas)
    write_mate_problem(request, 0, atlas, job, scopes, cuts)
    result = subprocess.run([str(screen), '--enumerate-projection-cuts', str(limit - 1)], input=request.getvalue(),
                            text=True, capture_output=True, check=True)
    fifths, = read_enumerated_matchings(result.stdout, 1, require_match=False)
    if len(fifths) > limit:
        raise ValueError('The join exceeded its requested sample size')
    return fifths


def excludes_fifths(screen, atlas, job, scopes, candidates, *, support_cuts=(), rank_tree=None, rank_isolation=None):
    cuts = sorted(set(support_cuts).union(projection_cuts(candidates)))
    one_hits = lambda _: scopes
    forbidden = lambda _: cuts
    (_, domains), = projected_mates(screen, atlas, [job], max_options=0 if rank_tree is None else None,
                                    one_hit_scopes=one_hits, projection_cuts=forbidden)
    if rank_tree is None:
        return domains is not None and not any(domains)

    def check_leaf(atlas, job, domains, leaf):
        if leaf['test'] == 'rank':
            family = tuple(tuple(wire if mate is None else mate for mate in options)
                           for wire, options in enumerate(domains))
            return not any(live_rank_families(rank_isolation(), WIDTH, [(job[2], [family])]))
        if leaf['test'] != 'formula':
            raise ValueError('Unknown rank test in the mate case split')
        feasible = partial_catalogue_check(WIDTH, atlas, *job[-2:], scopes, cuts)
        return not rank_mate_finals(WIDTH, job[2], domains, 6, maximal=True, first_feasible=feasible,
                                    history_cover=True, second_formulas=True)

    return bool(replay_mate_tree(screen, atlas, job, domains, rank_tree, scopes=one_hits,
                                 projection_cuts=forbidden, check_leaf=check_leaf))


def discover(screen, atlas, job, scopes, candidates, refutes, *, rounds, batch, support_cuts=()):
    """Learn narrow patterns from a bounded sample of still-feasible fifths."""
    sampled = 0
    for _ in range(rounds):
        cuts = sorted(set(support_cuts).union(projection_cuts(candidates)))
        fifths = sample_fifths(screen, atlas, job, scopes, cuts, batch)
        if not fifths:
            return True, sampled
        sampled += len(fifths)
        for fifth in fifths:
            rejected = False
            for fibre in candidates:
                mask = fibre.projection(fifth)
                if mask in fibre.forbidden or refutes(fibre.width, fibre.source, mask):
                    fibre.forbidden.add(mask)
                    rejected = True
            if not rejected:
                # This witness survives even the complete tables on these fibres.
                return False, sampled
    return False, sampled


def run(directory, checkpoints, proof, *, discovery=False, learn_preimages=False, rounds=128, batch=24,
        fibre_widths=(10,), fibre_limit=FIFTH_TEN_WIRE_FIBERS):
    stock = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    prefix, third = checked_archive_start(proof, stock)
    fourths = checked_layers_for_fifths(proof['branches'])
    rejected = set()
    counter, screen, atlas, problems = prepare_rank_mate_replay(
        directory, checkpoints, prefix, third, fourths,
        on_sorted_rejection=lambda _, fourth: rejected.add(fourth))
    bank = D17CutBank(directory)
    small = bank.five_layer_bank(9)
    parent = fastcore.outputs(WIDTH, (*prefix, third))
    one_hits = fifth_track_scopes(bank, counter, parent)

    @cache
    def oriented_supports(fourth):
        child = fastcore.apply_layer(WIDTH, parent, fourth)
        return tuple(checked_oriented_fifth(bank, child, cut) for cut in fourths[fourth].get('oriented', ()))

    @cache
    def routed_supports(fourth):
        return tuple((source, cut, tuple(fourth_preimage_routes(parent, fourth, source)))
                     for source, cut in oriented_supports(fourth))

    @cache
    def rank_isolation():
        return compile_rank_isolation(directory)

    @cache
    def dense_fibres():
        archive = json.loads(DENSE_PROOF.read_bytes())
        if checked_archive_start(archive, stock) != (prefix, third):
            raise ValueError('The dense fibre archive does not cover this fixed third')
        return checked_layers_for_fifths(archive['branches']), local_catalogues(small)

    @lru_cache(maxsize=32_768)
    def refutes(width, source, mask):
        layer = narrow_layer(width, mask)
        child = fastcore.apply_layer(width, source, layer)
        return has_nine_wire_refutation(small, child, layer, width=width)

    records = []
    pending = dict(fourths)
    for job in problems:
        fourth = job[1]
        row = pending.pop(fourth)
        row_atlas = atlas
        use_dense_fibres = row.get('dense_fibres', False)
        if use_dense_fibres:
            dense, check_view = dense_fibres()
            attached = fiber_catalogues(job, atlas, check_view, dense[fourth]['slices'])
            if attached is None:
                raise ValueError('The dense fibres close this branch before the recorded proof')
            row_atlas, job = attached
        active = sum(BITS[edge] for edge in job[-1])
        scopes = one_hits(job)
        oriented = list(row.get('oriented', ()))
        support_cuts = {cut for _, cut in oriented_supports(fourth)}
        donor = row.get('routed_from')
        if donor is not None:
            anchor, = checked_layers(WIDTH, (donor,), 1)
            if anchor not in fourths or anchor == fourth:
                raise ValueError('Invalid donor fourth for routed fifth cuts')
            routes = routed_supports(anchor)
            if not routes:
                raise ValueError('The donor fourth has no oriented fifth supports')
            support_cuts.update(transported_fifth_cuts(fourth, job[2], routes))
        raw_cuts = row.get('cuts', ()) if discovery else row['cuts']
        candidates = checked_fibres(job[2], active, raw_cuts, refutes)
        if discovery:
            known = {(fibre.real, fibre.fixed) for fibre in candidates}
            sampled = 0
            closed = False
            for width in fibre_widths:
                placed = candidate_fibres(small, counter, job[2], active, width, fibre_limit)
                candidates.extend(fibre for fibre in placed if (fibre.real, fibre.fixed) not in known)
                closed, visited = discover(screen, row_atlas, job, scopes, candidates, refutes,
                                           rounds=rounds, batch=batch, support_cuts=support_cuts)
                sampled += visited
                if closed:
                    break
            if not closed and learn_preimages:
                cuts = support_cuts.union(projection_cuts(candidates))
                closed, visited, learned = learn_oriented_cuts(screen, row_atlas, job, scopes, cuts, bank, counter,
                                                               rounds=rounds, batch=batch)
                sampled += visited
                oriented.extend(learned)
                support_cuts.update(projection for _, projection in
                                    (checked_oriented_fifth(bank, job[2], cut) for cut in learned))
            if not closed:
                print(f'Fourth {fourth} remains open after sampling {sampled:,} fifths.', flush=True)
                continue
            row = dict(fourth=fourth, cuts=[fibre.record() for fibre in candidates if fibre.forbidden])
            if use_dense_fibres:
                row['dense_fibres'] = True
            if oriented:
                row['oriented'] = oriented
            if donor is not None:
                row['routed_from'] = donor
            print(f'Sampled {sampled:,} fifths during discovery.', flush=True)
        rank_tree = row.get('rank_tree')
        if not excludes_fifths(screen, row_atlas, job, scopes, candidates,
                               support_cuts=support_cuts, rank_tree=rank_tree, rank_isolation=rank_isolation):
            raise ValueError('The checked constraints still permit a completion')
        records.append(row)
        rank_test = f' and rank checks on {rank_tree["options"]:,} mate and idle choices' if rank_tree else ''
        print(f'Closed fourth {fourth} from {len(support_cuts) + sum(len(fibre.forbidden) for fibre in candidates):,} '
              f'checked signed projections{rank_test}.', flush=True)
    if pending.keys() != rejected:
        raise ValueError('Some fourths were neither prepared nor excluded by the sorted-pair check')
    for fourth, row in pending.items():
        if not discovery and (row['cuts'] or 'rank_tree' in row or row.get('dense_fibres') or row.get('oriented')
                              or row.get('routed_from') is not None):
            raise ValueError('The sorted-pair exclusion precedes the recorded projection proof')
        records.append(dict(fourth=fourth, cuts=[]))
        print(f'Closed fourth {fourth} by the sorted-pair check.', flush=True)
    return dict(case=proof['case'], third=third, branches=records)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('proof', type=Path, default=PROOF, nargs='?')
    parser.add_argument('--fourth-checkpoints', type=Path, help='reuse checked narrow catalogues')
    parser.add_argument('--discover', type=Path, metavar='OUTPUT')
    parser.add_argument('--learn-preimages', action='store_true', help='derive additional cuts from hard output images')
    parser.add_argument('--rounds', type=int, default=128)
    parser.add_argument('--batch', type=int, default=24)
    parser.add_argument('--width', type=int, choices=FIBRE_MINIMA, default=10, help='initial fibre width in discovery')
    parser.add_argument('--max-width', type=int, choices=FIBRE_MINIMA, help='widen discovery up to this width')
    parser.add_argument('--fibres', type=int, default=FIFTH_TEN_WIRE_FIBERS)
    args = parser.parse_args()
    if min(args.rounds, args.batch, args.fibres) <= 0:
        parser.error('the round, batch and fibre limits must be positive')
    if args.learn_preimages and args.discover is None:
        parser.error('--learn-preimages requires --discover')
    max_width = args.width if args.max_width is None else args.max_width
    if max_width < args.width:
        parser.error('the maximum fibre width precedes the initial width')
    proof = json.loads(args.proof.read_bytes())
    with TemporaryDirectory(prefix='d18-signed-fifth-projection-') as temp:
        result = run(Path(temp), args.fourth_checkpoints, proof, discovery=args.discover is not None,
                     learn_preimages=args.learn_preimages,
                     rounds=args.rounds, batch=args.batch, fibre_widths=range(args.width, max_width + 1),
                     fibre_limit=args.fibres)
    if args.discover is not None:
        args.discover.write_text(json.dumps(result, separators=(',', ':')) + '\n')
    print(f'Checked {len(result["branches"]):,} fourth branches.')


if __name__ == '__main__':
    main()
