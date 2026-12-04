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
    FIFTH_TEN_WIRE_MINIMUM, enlarged_fibre_placements, fibers, has_nine_wire_refutation, unordered_pairs,
)
from fifth_fiber_rank_replay import checked_archive_start, checked_layers_for_fifths
from late_layer_rules import matchings
from r0381_sparse_thirds import CERTIFICATE, HERE, WIDTH, edge_bits, fastcore, read_enumerated_matchings, write_atlas
from rank_activity import bit_positions
from rank_layer_projection import fifth_track_scopes, prepare_rank_mate_replay, projected_mates, write_mate_problem
from signed_fourth_cover import BITS


PROOF = HERE / 'results' / 'r0169-8033-signed-fifth-projections.json'
PADDED = 11
FIBRE_MINIMA = {10: FIFTH_TEN_WIRE_MINIMUM, 11: 200}


@cache
def padded_bits(width):
    bits = edge_bits(PADDED)
    return tuple(bits[edge] for edge in edge_bits(width))


@cache
def padded_mask(width, mask):
    if width == PADDED:
        return mask
    bits = padded_bits(width)
    return sum(bits[i] for i in bit_positions(mask))


def padded_catalogue(width, scope, rows):
    return padded_mask(width, scope), tuple(padded_mask(width, row) for row in rows)


def padded_wires(wires):
    spare = tuple(wire for wire in range(WIDTH) if wire not in wires)
    return (*wires, *spare[:PADDED - len(wires)])


@cache
def narrow_layers(width):
    bits = edge_bits(width)
    return {sum(bits[edge] for edge in layer): tuple(layer)
            for layer in matchings(tuple(range(width)))}


@lru_cache(maxsize=128)
def legal_rows(width, scope):
    return tuple(mask for mask in narrow_layers(width) if not mask & ~scope)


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
        self.scope = sum(self.lift.values())
        self.forbidden = set()

    def projection(self, fifth):
        return sum(self.lift.get(BITS[edge], 0) for edge in fifth)

    def record(self):
        return dict(real=self.real, fixed=self.fixed, forbidden=sorted(self.forbidden))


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


def attached_catalogues(base, job, candidates):
    atlas = list(base)
    views = {(ref, padded_wires(wires)) for ref, wires in job[-2]}
    for fibre in candidates:
        if not fibre.forbidden:
            continue
        remaining = tuple(row for row in legal_rows(fibre.width, fibre.scope) if row not in fibre.forbidden)
        if not remaining:
            return None
        views.add((len(atlas), padded_wires(fibre.wires)))
        atlas.append(padded_catalogue(fibre.width, fibre.scope, remaining))
    return atlas, (*job[:-2], views, job[-1])


def sample_fifths(screen, atlas, job, scopes, limit):
    request = StringIO()
    write_atlas(request, atlas)
    write_mate_problem(request, 0, atlas, job, scopes)
    result = subprocess.run([str(screen), '--enumerate-one-hit', str(limit - 1)], input=request.getvalue(),
                            text=True, capture_output=True, check=True)
    fifths, = read_enumerated_matchings(result.stdout, 1, require_match=False)
    if len(fifths) > limit:
        raise ValueError('The join exceeded its requested sample size')
    return fifths


def excludes_fifths(screen, base, job, scopes, candidates):
    attached = attached_catalogues(base, job, candidates)
    if attached is None:
        return True
    atlas, extended = attached
    (_, domains), = projected_mates(screen, atlas, [extended], max_options=0, one_hit_scopes=lambda _: scopes)
    return domains is not None and not any(domains)


def discover(screen, base, job, scopes, candidates, refutes, *, rounds, batch):
    """Learn narrow patterns from a bounded sample of still-feasible fifths."""
    sampled = 0
    for _ in range(rounds):
        attached = attached_catalogues(base, job, candidates)
        if attached is None:
            break
        fifths = sample_fifths(screen, *attached, scopes, batch)
        if not fifths:
            break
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
                return None, sampled
    else:
        return None, sampled
    return [fibre.record() for fibre in candidates if fibre.forbidden], sampled


def run(directory, checkpoints, proof, *, discovery=False, rounds=128, batch=24,
        fibre_width=10, fibre_limit=FIFTH_TEN_WIRE_FIBERS):
    stock = json.loads(gzip.decompress(CERTIFICATE.read_bytes()))
    prefix, third = checked_archive_start(proof, stock)
    fourths = checked_layers_for_fifths(proof['branches'])
    counter, screen, atlas, problems = prepare_rank_mate_replay(
        directory, checkpoints, prefix, third, fourths, catalogue_width=PADDED)
    base = [padded_catalogue(9, scope, rows) for scope, rows in atlas]
    bank = D17CutBank(directory)
    small = bank.five_layer_bank(9)
    one_hits = fifth_track_scopes(bank, counter, fastcore.outputs(WIDTH, (*prefix, third)))

    @lru_cache(maxsize=32_768)
    def refutes(width, source, mask):
        layer = narrow_layers(width)[mask]
        child = fastcore.apply_layer(width, source, layer)
        return has_nine_wire_refutation(small, child, layer, width=width)

    records = []
    for (fourth, row), job in zip(fourths.items(), problems, strict=True):
        if job[1] != fourth:
            raise ValueError('The prepared fourth matching changed')
        active = sum(BITS[edge] for edge in job[-1])
        scopes = one_hits(job)
        if discovery:
            candidates = candidate_fibres(small, counter, job[2], active, fibre_width, fibre_limit)
            cuts, sampled = discover(screen, base, job, scopes, candidates, refutes, rounds=rounds, batch=batch)
            if cuts is None:
                print(f'Fourth {fourth} remains open after sampling {sampled:,} fifths.', flush=True)
                continue
            row = dict(fourth=fourth, cuts=cuts)
            print(f'Sampled {sampled:,} fifths during discovery.', flush=True)
        candidates = [checked_fibre(job[2], active, cut) for cut in row['cuts']]
        if len({(fibre.real, fibre.fixed) for fibre in candidates}) != len(candidates):
            raise ValueError('A signed fibre is listed twice')
        for fibre, cut in zip(candidates, row['cuts'], strict=True):
            for mask in cut['forbidden']:
                if (type(mask) is not int or mask not in narrow_layers(fibre.width) or mask & ~fibre.scope
                        or mask in fibre.forbidden or not refutes(fibre.width, fibre.source, mask)):
                    raise ValueError('A forbidden row has no checked nine-wire refutation')
                fibre.forbidden.add(mask)
        if not excludes_fifths(screen, base, job, scopes, candidates):
            raise ValueError('A fifth matching still satisfies all checked constraints')
        records.append(row)
        print(f'Closed fourth {fourth} from {sum(len(fibre.forbidden) for fibre in candidates):,} '
              'checked signed projections.', flush=True)
    return dict(case=proof['case'], third=third, branches=records)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('proof', type=Path, default=PROOF, nargs='?')
    parser.add_argument('--fourth-checkpoints', type=Path, help='reuse checked narrow catalogues')
    parser.add_argument('--discover', type=Path, metavar='OUTPUT')
    parser.add_argument('--rounds', type=int, default=128)
    parser.add_argument('--batch', type=int, default=24)
    parser.add_argument('--width', type=int, choices=FIBRE_MINIMA, default=10, help='fibre width in discovery')
    parser.add_argument('--fibres', type=int, default=FIFTH_TEN_WIRE_FIBERS)
    args = parser.parse_args()
    if min(args.rounds, args.batch, args.fibres) <= 0:
        parser.error('the round, batch and fibre limits must be positive')
    proof = json.loads(args.proof.read_bytes())
    with TemporaryDirectory(prefix='d18-signed-fifth-projection-') as temp:
        result = run(Path(temp), args.fourth_checkpoints, proof, discovery=args.discover is not None,
                     rounds=args.rounds, batch=args.batch, fibre_width=args.width, fibre_limit=args.fibres)
    if args.discover is not None:
        args.discover.write_text(json.dumps(result, separators=(',', ':')) + '\n')
    print(f'Checked {len(result["branches"]):,} fourth branches.')


if __name__ == '__main__':
    main()
