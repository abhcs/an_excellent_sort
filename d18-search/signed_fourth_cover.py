#!/usr/bin/env python3
"""Exclude maximal five-comparison thirds using signed slices of their images."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from contextlib import ExitStack
from ctypes import CDLL, CFUNCTYPE, POINTER, c_bool, c_int, c_uint, c_uint64, string_at
from functools import cache, lru_cache, reduce
import gzip
from hashlib import sha256
from io import StringIO
from itertools import combinations
import json
from multiprocessing import get_all_start_methods, get_context
from operator import or_
from pathlib import Path
import subprocess
from sys import byteorder
from tempfile import TemporaryDirectory, TemporaryFile
from threading import Lock

from augmentation_cover import idle_signed_slice, maximal_thirds, size_five_counts, third_representatives
from r0381_block_merger import replay_catalogues
from r0381_sparse_thirds import (
    CERTIFICATE, COVER, HAND, HERE, IDENTITY, WIDTH, count_tests, edge_bits, edges_in, fastcore,
    image_lookup, mate_constraints, signed_views, trace_cut, trace_third, write_atlas,
)
from r0381_third_cover import augmentable_pairs
from late_layer_rules import matchings
from prefix_compression import variable_tables


CASES = {
    'n18-r0011': (2082, 1104, 4, 165_890),
    'n18-r0045': (188, 96, 6, 193_327),
    'n18-r0046': (1740, 648, 30, 2_170_455),
    'n18-r0048': (1464, 1320, 14, 24_880),
    'n18-r0059': (87, 60, 36, 55_074),
    'n18-r0068': (512, 284, 26, 6_654_250),
    'n18-r0109': (824, 68, 17, 701_811),
    'n18-r0195': (148, 36, 12, 55_632),
    'n18-r0254': (47, 17, 6, 1_008),
    'n18-r0391': (453, 37, 21, 938_322),
}
IDLE_ORBITS = {
    'n18-r0011': (18, 4), 'n18-r0045': (12, 6), 'n18-r0046': (81, 30), 'n18-r0048': (24, 22),
    'n18-r0068': (41, 26),
    'n18-r0109': (17, 17), 'n18-r0391': (21, 21),
}
PEAK_REJECTIONS = {'n18-r0011': (298, 480), 'n18-r0045': (12, 4), 'n18-r0109': (994, 14_499)}
ORIENTED_PEAK_CASES = {'n18-r0011', 'n18-r0109'}
PROJECTED_PEAK_REJECTIONS = {'n18-r0046': 5500, 'n18-r0068': 134}
BITS = edge_bits(WIDTH)
INCIDENT = [sum(bit for edge, bit in BITS.items() if v in edge) for v in IDENTITY]


@cache
def matching_images(maximum=2):
    """Packed nine-wire images of matchings up to a given size."""
    full = (1 << 512) - 1
    masks = variable_tables(9)
    ordered = {edge: full ^ (masks[edge[0]] & ~masks[edge[1]]) for edge in edge_bits(9)}
    images = []
    for size in range(maximum + 1):
        for pairs in combinations(ordered, size):
            if len({v for edge in pairs for v in edge}) != 2 * size:
                continue
            image = full
            for pair in pairs:
                image &= ordered[pair]
            images.append((image, pairs))
    return images


@cache
def directed_inversions(width):
    masks = variable_tables(width)
    return {(a, b): ones & ~others for a, ones in enumerate(masks)
            for b, others in enumerate(masks) if a != b}


@lru_cache(maxsize=16_384)
def smallest_directed_matchings(fiber, maximum, width=9, *, ascending_only=False):
    """Cover absent words by the inversions of disjoint oriented comparisons."""
    all_wires = (1 << width) - 1
    missing = ((1 << (1 << width)) - 1) ^ fiber
    if not missing:
        return ((),)
    if missing & (1 | (1 << all_wires)):
        return ()
    inversions = directed_inversions(width)
    # A product of sorted pairs only orders the two endpoints of each pair.
    # Any order already universal in the fiber must occur in the product.
    forced = []
    available = all_wires
    for (a, b), inversion in inversions.items():
        if inversion & fiber:
            continue
        if ascending_only and a > b:
            return ()
        endpoints = (1 << a) | (1 << b)
        if endpoints & ~available:
            return ()
        available ^= endpoints
        forced.append((a, b))
        missing &= ~inversion

    @cache
    def cover(absent, free, budget):
        if not absent:
            return ((),)
        if not budget:
            return ()
        best = None
        for i, word in enumerate(edges_in(absent)):
            ones = word & free
            zeros = free ^ ones
            choices = ones.bit_count() * zeros.bit_count()
            if not choices:
                return ()
            if best is None or choices < best[0]:
                best = choices, ones, zeros
            if choices <= 3 or i == 15:
                break
        _, ones, zeros = best
        result = set()
        for a in edges_in(ones):
            for b in edges_in(zeros):
                if ascending_only and a > b:
                    continue
                rest = absent & ~inversions[a, b]
                for tail in cover(rest, free ^ (1 << a) ^ (1 << b), budget - 1):
                    result.add(tuple(sorted(((a, b), *tail))))
        return tuple(sorted(result))

    for budget in range(maximum - len(forced) + 1):
        result = cover(missing, available, budget)
        if result:
            return tuple(sorted(tuple(sorted((*forced, *pairs))) for pairs in result))
    return ()


def read_signed_fibers(lines, width):
    for line in lines:
        real, high, count, *words = map(int, line.split())
        fiber = sum(word << (i * 64) for i, word in enumerate(words))
        if len(words) != 1 << (width - 6) or real.bit_count() != width or real & high or count != fiber.bit_count():
            raise ValueError('Invalid packed signed fiber')
        yield real, high, fiber


SIGNED_FIBER_CALLBACK = CFUNCTYPE(c_bool, c_uint, c_uint, POINTER(c_uint64))


def fiber_visitor_path(counter):
    path = Path(counter)
    return path.with_name(f'{path.name}-visitor.so')


@lru_cache(maxsize=16)
def load_fiber_visitor(counter):
    path = fiber_visitor_path(counter)
    if not path.is_file():
        return None
    visitor = CDLL(str(path)).d18_visit_signed_fibers
    visitor.argtypes = (POINTER(c_uint), c_uint, c_uint, c_uint, SIGNED_FIBER_CALLBACK)
    visitor.restype = c_int
    return visitor


def first_native_signed_fiber(visitor, image, width, minimum, evaluate):
    """Run the same ordered fiber scan and stop on the first accepted placement."""
    if len(image) < minimum:
        return None
    words = 1 << (width - 6)
    result = None
    error = None

    @SIGNED_FIBER_CALLBACK
    def accept(real, high, packed):
        nonlocal result, error
        try:
            if byteorder == 'little':
                fiber = int.from_bytes(string_at(packed, 8 * words), 'little')
            else:
                fiber = sum(packed[i] << (64 * i) for i in range(words))
            result = evaluate(real, high, fiber)
            return result is None
        except BaseException as exc:
            error = exc
            return False

    states = (c_uint * len(image))(*image)
    status = visitor(states, len(image), width, minimum, accept)
    if error is not None:
        raise error
    if status:
        raise ValueError('The native signed-fiber scan failed')
    return result


def packed_signed_fibers(counter, image, width, option, *, stream=False):
    data = ' '.join(map(str, (len(image), *image)))
    command = [str(counter), option] if option else [str(counter)]
    if not stream:
        result = subprocess.run(command, input=data, text=True, capture_output=True, check=True)
        yield from read_signed_fibers(result.stdout.splitlines(), width)
        return

    # A signed-image witness may end this scan before the counter reaches
    # the remaining placements. The input file lets it run without a writer.
    with TemporaryFile(mode='w+') as source:
        source.write(data)
        source.seek(0)
        with subprocess.Popen(command, stdin=source, stdout=subprocess.PIPE, text=True) as process:
            try:
                yield from read_signed_fibers(process.stdout, width)
                if status := process.wait():
                    raise subprocess.CalledProcessError(status, command)
            finally:
                if process.poll() is None:
                    process.kill()


def matching_slices(counter, image, maximum, *, oriented=False, width=9):
    """Find signed fibers containing an image of a small matching."""
    option = None
    if (width, maximum, oriented) == (10, 4, True):
        option = '--ten-real-four-pairs'
    elif (width, maximum, oriented) == (10, 5, True):
        option = '--ten-real-five-pairs'
    elif (width, maximum, oriented) == (11, 4, True):
        option = '--eleven-real-four-pairs'
    elif width != 9:
        raise ValueError('Unsupported signed fiber width or pair count')
    elif maximum == 3:
        option = '--three-pairs'
    elif maximum == 4:
        option = '--four-pairs'
    for real, high, fiber in packed_signed_fibers(counter, image, width, option):
        wires = tuple(edges_in(real))
        if oriented or maximum >= 3:
            for pairs in smallest_directed_matchings(fiber, maximum, width, ascending_only=not oriented):
                yield real, high, tuple((wires[a], wires[b]) for a, b in pairs)
            continue
        size = maximum
        for needed, pairs in matching_images(maximum):
            if len(pairs) > size:
                break
            if needed & ~fiber:
                continue
            size = len(pairs)
            yield real, high, tuple((wires[a], wires[b]) for a, b in pairs)


def image_slices(counter, image, *, maximum=2):
    for real, high, pairs in matching_slices(counter, image, maximum):
        signs = tuple(0 if real >> v & 1 else 1 if high >> v & 1 else -1 for v in IDENTITY)
        matching = set(pairs)
        yield real, matching, trace_cut(signs, matching)


def fourth_scopes(prefix, third, image, ordinary, slices, *, fixed_third=False):
    """Compute necessary scoped counts for the fourth matching."""
    used = {v for edge in third for v in edge}
    active = set(fastcore.nonredundant(WIDTH, image))
    legal = active if fixed_third else {edge for edge in active if used.intersection(edge)}
    allowed = sum(BITS[edge] for edge in legal)
    tests = {}

    def require(scope, minimum):
        scope &= allowed
        tests[scope] = max(tests.get(scope, 0), minimum)

    for scope, minimum in count_tests(prefix, third, ordinary):
        require(scope, minimum)
    for real, matching, _ in slices:
        if len(matching) >= 3:
            continue
        scope = sum(BITS[a, b] for a, b in legal
                    if (a, b) not in matching and real >> a & 1 and real >> b & 1)
        require(scope, 3 - len(matching))
    for a, b in augmentable_pairs(image, active):
        require(INCIDENT[a] | INCIDENT[b], 1)

    ordered = sorted(tests.items(), key=lambda item: (item[0].bit_count() / item[1], -item[1], item[0]))
    minimal = []
    for scope, minimum in ordered:
        if not any(other_min >= minimum and not other & ~scope for other, other_min in minimal):
            minimal.append((scope, minimum))
    return legal, minimal


def fourth_matchings(prefix, third, image, ordinary, slices):
    legal, minimal = fourth_scopes(prefix, third, image, ordinary, slices)
    if any(scope.bit_count() < minimum for scope, minimum in minimal):
        return

    requirements = [({edge for edge in legal if BITS[edge] & scope}, minimum)
                    for scope, minimum in minimal[:64]]
    identity = [(IDENTITY, False)]
    for layer in fastcore.canonical_layers(WIDTH, legal, 9, identity, requirements=requirements):
        mask = sum(BITS[edge] for edge in layer)
        if all((mask & scope).bit_count() >= minimum for scope, minimum in minimal[64:]):
            yield layer


def prepare(counter, templates, atlas, screening=None):
    global worker_state, mate_screen
    worker_state = counter, image_lookup(templates, allow_missing=True), mate_constraints(atlas)
    mate_screen = None if screening is None else (*screening, catalogue_peak_check(atlas))


def projection_input(templates, atlas, *, require_complete=False):
    """Serialize the checked isomorphisms for signed projections of the fourth layer."""
    narrow = 9
    locate = image_lookup(templates, allow_missing=True)
    bits = edge_bits(narrow)
    seconds = [(layer, sum(bits[edge] for edge in layer)) for layer in matchings(list(range(narrow)))]
    projections = []
    for count in range(5):
        first = tuple((a, a + 1) for a in range(0, 2 * count, 2))
        repeats = sum(bits[edge] for edge in first)
        for second, mask in seconds:
            if (mask & repeats) or count + len(second) < 3:
                continue
            reference = locate((first, second))
            if reference is not None:
                index, order = reference
                projections.append((count, mask, index, *order))
            elif require_complete:
                raise ValueError(f'No atlas image for projected prefix {(first, second)}')
    result = StringIO()
    write_atlas(result, atlas)
    print(len(projections), file=result)
    for projection in projections:
        print(*projection, file=result)
    return result.getvalue()


def projection_request(header, views, indices):
    request = StringIO()
    request.write(header)
    print(len(views), file=request)
    for _, first, real, effects in views:
        print(len(first), *real, len(effects), file=request)
        for edge, effect in effects.items():
            print(indices[edge], *effect, file=request)
    return request


def read_fourth_partitions(journal, *, repair=True):
    saved = {}
    while True:
        offset = journal.tell()
        line = journal.readline()
        if not line:
            return saved
        if not line.endswith(b'\n'):
            if repair:
                journal.truncate(offset)
            return saved
        index, count, rows = json.loads(line)
        if (type(index) is not int or index < 0 or index in saved or type(count) is not int
                or not isinstance(rows, list) or count < len(rows)
                or any(not isinstance(row, str) or not row.startswith('m ') for row in rows)):
            raise ValueError('Invalid fourth-search partition in checkpoint')
        saved[index] = count, rows


def fourth_partition_plan(command, request):
    output = subprocess.run([*command, '--checkpoint-plan'], input=request, text=True,
                            capture_output=True, check=True).stdout.splitlines()
    if not output or output.pop() != 'c 0':
        raise ValueError('Invalid fourth-search partition plan')
    order = []
    seen = set()
    for line in output:
        kind, index = line.split()
        index = int(index)
        if kind != 'p' or index < 0 or index in seen:
            raise ValueError('Repeated or invalid planned fourth-search partition')
        seen.add(index)
        order.append(index)
    return order


def read_fourth_worker(process, skipped, plan, save):
    order, pending = [], []
    seen, produced = set(), {}
    computed = 0
    terminal = None
    for line in process.stdout:
        words = line.split()
        if not words or terminal is not None:
            raise ValueError('Invalid output from the checkpointed fourth search')
        kind, *fields = words
        if kind == 'm':
            pending.append(line.rstrip('\n'))
        elif kind == 'p' and len(fields) in (1, 2):
            index = int(fields[0])
            if index < 0 or index in seen:
                raise ValueError('Repeated or invalid fourth-search partition')
            if plan is not None and (len(order) >= len(plan) or plan[len(order)] != index):
                raise ValueError('The fourth worker diverged from its partition plan')
            seen.add(index)
            order.append(index)
            if len(fields) == 1:
                if pending or index not in skipped:
                    raise ValueError('The fourth search skipped an unassigned partition')
                skipped.remove(index)
            else:
                total = int(fields[1])
                if index in skipped or total < len(pending):
                    raise ValueError('Invalid fourth-search partition count')
                save(index, total, pending)
                produced[index] = total, pending
                computed += total
                pending = []
        elif kind == 'c' and len(fields) == 1:
            terminal = int(fields[0])
        else:
            raise ValueError('Unknown output from the checkpointed fourth search')
    if status := process.wait():
        raise subprocess.CalledProcessError(status, process.args)
    if terminal != computed or pending or skipped or (plan is not None and order != plan):
        raise ValueError('The checkpointed fourth search did not complete its partition cover')
    return order, produced


def fourth_checkpoint_digest(command, request):
    digest = sha256(Path(command[0]).read_bytes())
    digest.update(('\0'.join(command[1:]) + '\0' + request).encode())
    return digest


def fourth_checkpoint_path(command, request, directory):
    return directory / (fourth_checkpoint_digest(command, request).hexdigest() + '.jsonl')


def checkpointed_fourth_partitions(command, request, directory, *, workers=1, snapshot=False):
    from fcntl import LOCK_EX, LOCK_NB, flock

    if workers < 1:
        raise ValueError('At least one fourth worker is required')
    path = fourth_checkpoint_path(command, request, directory)
    if snapshot:
        with path.open('rb') as journal:
            saved = read_fourth_partitions(journal, repair=False)
        order = fourth_partition_plan(command, request)
        if saved.keys() - set(order):
            raise ValueError('The journal includes a partition outside the fourth-search plan')
        print(f'Checking tails from {len(saved):,} of {len(order):,} planned fourth-search partitions.', flush=True)
        return [index for index in order if index in saved], saved

    directory.mkdir(parents=True, exist_ok=True)
    with path.open('a+b') as journal:
        try:
            flock(journal, LOCK_EX | LOCK_NB)
        except BlockingIOError as error:
            raise ValueError(f'The fourth search is already using {path}') from error
        journal.seek(0)
        saved = read_fourth_partitions(journal)
        if saved:
            print(f'Reusing {len(saved):,} completed fourth-search partitions.', flush=True)
        plan = fourth_partition_plan(command, request) if workers > 1 else None
        if plan is None:
            skips = [set(saved)]
        else:
            all_ids = set(plan)
            if saved.keys() - all_ids:
                raise ValueError('The journal includes a partition outside the fourth-search plan')
            pending = [index for index in plan if index not in saved]
            skips = [all_ids - set(pending[i::workers]) for i in range(min(workers, len(pending)))]
            if skips:
                print(f'Checking {len(pending):,} of {len(plan):,} fourth-search partitions '
                      f'with {len(skips)} workers.', flush=True)

        lock = Lock()

        def save(index, count, rows):
            line = (json.dumps((index, count, rows)) + '\n').encode()
            with lock:
                journal.write(line)
                journal.flush()

        order = plan
        if skips:
            with ExitStack() as resources, ThreadPoolExecutor(max_workers=len(skips)) as pool:
                processes, futures = [], []
                try:
                    for skipped in skips:
                        source = resources.enter_context(TemporaryFile(mode='w+'))
                        print(len(skipped), *sorted(skipped), file=source)
                        source.write(request)
                        source.seek(0)
                        process = resources.enter_context(subprocess.Popen(
                            [*command, '--checkpoint'], stdin=source, stdout=subprocess.PIPE, text=True,
                        ))
                        processes.append(process)
                        futures.append(pool.submit(read_fourth_worker, process, skipped, plan, save))
                    for future in as_completed(futures):
                        order, produced = future.result()
                        if saved.keys() & produced.keys():
                            raise ValueError('Multiple fourth workers checked the same partition')
                        saved.update(produced)
                except BaseException:
                    for process in processes:
                        if process.poll() is None:
                            process.kill()
                    raise
        if set(order) != saved.keys():
            raise ValueError('The fourth replay is missing completed partitions')
        return order, saved


def checkpointed_fourths(command, request, directory, *, workers=1):
    order, saved = checkpointed_fourth_partitions(command, request, directory, workers=workers)
    rows = [row for index in order for row in saved[index][1]]
    rows.append(f'c {sum(saved[index][0] for index in order)}')
    return rows


def decode_fourth_matchings(rows):
    edges = tuple(BITS)
    for line in rows:
        kind, *words = line.split()
        selected = tuple(map(int, words))
        if kind != 'm' or not selected or any(not 0 <= n < len(edges) for n in selected):
            raise ValueError('Invalid compiled mate-screen output')
        matching = tuple(sorted(edges[n] for n in selected))
        if len({wire for edge in matching for wire in edge}) != 2 * len(matching):
            raise ValueError('A compiled fourth-layer matching repeats a wire')
        yield matching


def native_fourth_patterns(command, data, directory, families, *, snapshot):
    patterns = {(scope, pattern) for scope, forbidden in families for pattern in forbidden}
    if directory is None:
        return sorted(patterns)

    from fcntl import LOCK_EX, flock

    baseline = fourth_checkpoint_path(command, data, directory)
    if baseline.exists():
        return ()
    manifest = baseline.with_suffix('.families.json')
    if not manifest.exists() and (snapshot or not patterns):
        return ()
    directory.mkdir(parents=True, exist_ok=True)
    with manifest.open('a+b') as stream:
        flock(stream, LOCK_EX)
        stream.seek(0)
        saved = stream.read()
        if saved.endswith(b'\n'):
            frozen = [tuple(row) for row in json.loads(saved)]
            if not set(frozen) <= patterns:
                raise ValueError('A saved native fourth screen is missing verified family rules')
            return frozen
        if snapshot:
            return ()
        frozen = sorted(patterns)
        stream.truncate(0)
        stream.write((json.dumps(frozen) + '\n').encode())
        return frozen


def fourth_family_request(patterns, data):
    frequency = Counter(edge for _, pattern in patterns for edge in edges_in(pattern))
    prefix = StringIO()
    print(len(patterns), file=prefix)
    for scope, pattern in patterns:
        required = tuple(edges_in(pattern))
        anchor = min(required, key=frequency.__getitem__) if required else len(BITS)
        print(anchor, scope.bit_count(), len(required), *edges_in(scope), *required, file=prefix)
    return prefix.getvalue() + data


def write_eleven_slices(request, views, indices):
    print(len(views), file=request)
    for real, positive, pairs in views:
        ordered = (indices[tuple(sorted(pair))] for pair in pairs)
        # Only the five-pair balancing test needs the orientations of the prepared pairs.
        directions = (sum(1 << i for i, (a, b) in enumerate(pairs) if a > b),) if len(pairs) == 5 else ()
        print(real, positive, len(pairs), *directions, *ordered, file=request)


def screen_fourths(screen, header, views, legal, scopes, *, omissions=False, catalogue_join=False,
                   conflicts=(), path_triples=(), augmentations=(), eleven_slices=(), symmetries=(),
                   count_only=False, fixed_views=False, one_hit_scopes=(), checkpoint_dir=None,
                   checkpoint_workers=1, partitioned=False, snapshot=False, family_screen=None,
                   fourth_families=()):
    if eleven_slices and (count_only or not (omissions or catalogue_join)):
        raise ValueError('Eleven-wire slices require the omission screen')
    edges = tuple(BITS)
    indices = {edge: i for i, edge in enumerate(edges)}
    request = projection_request(header, views, indices)
    print(len(legal), *(indices[edge] for edge in sorted(legal)), file=request)
    print(len(scopes), file=request)
    for scope, minimum in scopes:
        print(scope.bit_count(), minimum, *edges_in(scope), file=request)
    if conflicts or path_triples or augmentations or eleven_slices or symmetries or one_hit_scopes:
        print(len(conflicts), file=request)
        for first, second in conflicts:
            print(indices[first], indices[second], file=request)
    if path_triples or augmentations or eleven_slices or symmetries or one_hit_scopes:
        print(len(path_triples), file=request)
        for triple in path_triples:
            print(*(indices[edge] for edge in triple), file=request)
    if augmentations or eleven_slices or symmetries or one_hit_scopes:
        print(len(augmentations), file=request)
        for target, trigger in augmentations:
            print(indices[target], len(trigger), *(indices[edge] for edge in trigger), file=request)
    if eleven_slices or symmetries or one_hit_scopes:
        write_eleven_slices(request, eleven_slices, indices)
    if symmetries or one_hit_scopes:
        print(len(symmetries), file=request)
        for order in symmetries:
            print(*order, file=request)
    if one_hit_scopes:
        print(len(one_hit_scopes), file=request)
        for scope in one_hit_scopes:
            print(scope.bit_count(), *edges_in(scope), file=request)
    command = [str(screen)]
    if count_only:
        command.append('--count')
    elif catalogue_join:
        command.append('--join')
    elif omissions:
        command.append('--omissions')
    if fixed_views:
        command.append('--fixed-views')
    data = request.getvalue()
    if family_screen is not None and not count_only:
        patterns = native_fourth_patterns(command, data, checkpoint_dir, fourth_families, snapshot=snapshot)
        if patterns:
            command[0] = str(family_screen())
            data = fourth_family_request(patterns, data)
            print(f'{len(patterns):,} verified D(17) projections precede the fourth-matching join.', flush=True)
    if partitioned:
        if checkpoint_dir is None:
            raise ValueError('Partitioned output requires a fourth checkpoint directory')
        order, saved = checkpointed_fourth_partitions(
            command, data, checkpoint_dir, workers=checkpoint_workers, snapshot=snapshot,
        )
        parts = []
        seen = set()
        count = 0
        for index in order:
            total, rows = saved[index]
            matchings = tuple(decode_fourth_matchings(rows))
            for matching in matchings:
                if matching in seen:
                    raise ValueError('Repeated compiled fourth-layer matching')
                seen.add(matching)
            count += total
            parts.append((index, matchings))
        return count, parts
    if checkpoint_dir is None:
        result = subprocess.run(command, input=data, text=True, capture_output=True, check=True).stdout.splitlines()
    else:
        result = checkpointed_fourths(command, data, checkpoint_dir, workers=checkpoint_workers)
    if not result:
        raise ValueError('No output from the compiled fourth-layer search')
    marker, count = result[-1].split()
    if marker != 'c' or int(count) < len(result) - 1:
        raise ValueError('Invalid compiled fourth-layer count')
    matchings = list(decode_fourth_matchings(result[:-1]))
    if len(set(matchings)) != len(matchings):
        raise ValueError('Repeated compiled fourth-layer matching')
    return int(count), matchings


def run_fourth_list(command, request, count):
    result = subprocess.run(command, input=request, text=True, capture_output=True, check=True)
    rows = [tuple(map(int, line.split())) for line in result.stdout.splitlines()]
    if len(rows) != count or any(i != j or flag not in (0, 1) for i, (j, flag) in enumerate(rows)):
        raise ValueError('Invalid compiled fourth-matching flags')
    return [bool(flag) for _, flag in rows]


def load_fourth_list(saved, count, *, allow_missing=False):
    if not saved.endswith(b'\n'):
        return None
    flags = json.loads(saved)
    if (not isinstance(flags, list) or len(flags) != count
            or any(type(flag) is not bool and not (allow_missing and flag is None) for flag in flags)):
        raise ValueError('Invalid cached fourth-matching flags')
    return flags


def checkpointed_fourth_subset(path, permitted, run, *, snapshot):
    """Share native flags across all checked subsets of the same batch."""
    count = len(permitted)
    subset = path.with_suffix('.preimages.jsonl')

    def read_saved(path, *, sparse=False):
        try:
            return load_fourth_list(path.read_bytes(), count, allow_missing=sparse)
        except FileNotFoundError:
            return None

    if snapshot:
        flags = read_saved(path)
        if flags is None:
            flags = read_saved(subset, sparse=True)
        if flags is None or any(keep and flag is None for keep, flag in zip(permitted, flags, strict=True)):
            return None
    else:
        from fcntl import LOCK_EX, flock

        with path.open('a+b') as receipt:
            flock(receipt, LOCK_EX)
            receipt.seek(0)
            flags = load_fourth_list(receipt.read(), count)
            if flags is None:
                with ExitStack() as stack:
                    sparse = None
                    if subset.exists() or not all(permitted):
                        sparse = stack.enter_context(subset.open('a+b'))
                        flock(sparse, LOCK_EX)
                        sparse.seek(0)
                        flags = load_fourth_list(sparse.read(), count, allow_missing=True)
                    if flags is None:
                        flags = [None] * count
                    pending = [i for i, (keep, flag) in enumerate(zip(permitted, flags, strict=True))
                               if keep and flag is None]
                    if pending:
                        for i, flag in zip(pending, run(pending), strict=True):
                            flags[i] = flag
                        target = receipt if None not in flags else sparse
                        target.truncate(0)
                        target.write((json.dumps(flags) + '\n').encode())
    return [keep and flag is True for keep, flag in zip(permitted, flags, strict=True)]


def prepare_fourth_list(screen, header, views, *, omissions=True, checkpoint_dir=None, snapshot=False,
                        fourth_families=None, eleven_slices=()):
    """Prepare a reusable signed-view request for preset matching batches."""
    if snapshot and checkpoint_dir is None:
        raise ValueError('A preset fourth snapshot requires a checkpoint directory')
    if eleven_slices and not omissions:
        raise ValueError('Eleven-wire slices require the omission screen')
    indices = {edge: i for i, edge in enumerate(BITS)}
    request = projection_request(header, views, indices)
    mode = '--check-list' if omissions else '--check-list-join'
    if eleven_slices:
        write_eleven_slices(request, eleven_slices, indices)
        mode = '--check-list-eleven'
    prefix = request.getvalue()
    command = [str(screen), mode]
    context = None
    if checkpoint_dir is not None:
        if not snapshot:
            checkpoint_dir.mkdir(parents=True, exist_ok=True)
        context = fourth_checkpoint_digest(command, prefix)

    def fourth_rows(fourths):
        request = StringIO()
        print(len(fourths), file=request)
        for fourth in fourths:
            print(len(fourth), *(indices[edge] for edge in fourth), file=request)
        return request.getvalue()

    excludes = None
    if fourth_families:
        from d17_cut_four import fourth_family_screen

        excludes = fourth_family_screen(fourth_families)

    def check(fourths):
        permitted = [True] * len(fourths) if excludes is None else [not excludes(fourth) for fourth in fourths]
        if not any(permitted):
            return [False] * len(fourths)

        def replay(positions):
            rows = fourth_rows([fourths[i] for i in positions])
            return run_fourth_list(command, prefix + rows, len(positions))

        if context is None:
            results = iter(replay([i for i, keep in enumerate(permitted) if keep]))
            return [next(results) if keep else False for keep in permitted]

        digest = context.copy()
        digest.update(fourth_rows(fourths).encode())
        path = checkpoint_dir / (digest.hexdigest() + '.jsonl')
        return checkpointed_fourth_subset(path, permitted, replay, snapshot=snapshot)

    return check


def check_fourth_list(screen, header, views, fourths, *, omissions=True, checkpoint_dir=None, snapshot=False):
    return prepare_fourth_list(screen, header, views, omissions=omissions, checkpoint_dir=checkpoint_dir,
                               snapshot=snapshot)(fourths)


@lru_cache(maxsize=4096)
def peak_partition(real_sets):
    """Split the wide wires wherever parity forces internal matching."""
    blocks = ((1 << WIDTH) - 1,)
    while True:
        count = len(blocks)
        for real in real_sets:
            parts = tuple((block, block & real) for block in blocks)
            # Each odd part spends an omission. Even parts have none left.
            if sum(part.bit_count() & 1 for _, part in parts) > (real.bit_count() & 1):
                return None
            blocks = tuple(piece for block, part in parts
                           for piece in ((part, block ^ part)
                                         if part and part != block and part.bit_count() % 2 == 0
                                         else (block,)))
        if len(blocks) == count:
            return blocks


def peak_matchable(active, views):
    """Find a matching that reaches the pair capacity of every real support."""
    views = tuple(views)
    if not views:
        return True
    reals = tuple(real for real, _ in views)
    blocks = peak_partition(tuple(sorted(set(reals))))
    if blocks is None:
        return False
    forbidden = {edge for _, pairs in views for edge in pairs}
    graph = [0] * WIDTH
    for edge in active:
        if edge not in forbidden:
            a, b = edge
            graph[a] |= 1 << b
            graph[b] |= 1 << a
    signatures = [sum(1 << i for i, real in enumerate(reals) if real >> v & 1) for v in IDENTITY]

    @cache
    def match(free, missing):
        if not free:
            return missing == 0
        available = 0
        options = []
        for v in edges_in(free):
            signature = signatures[v]
            available |= signature
            idle = signature & ~missing == 0
            mates = [(w, signature ^ signatures[w]) for w in edges_in(graph[v] & free)
                     if (signature ^ signatures[w]) & ~missing == 0]
            options.append((v, idle, mates))
        if missing & ~available:
            return False
        v, idle, mates = min(options, key=lambda row: row[1] + len(row[2]))
        free ^= 1 << v
        if idle and match(free, missing ^ signatures[v]):
            return True
        return any(match(free ^ (1 << w), missing ^ omission) for w, omission in mates)

    for block in blocks:
        missing = sum(1 << i for i, real in enumerate(reals) if (real & block).bit_count() & 1)
        if not match(block, missing):
            return False
    return True


def catalogue_peak_check(atlas):
    """Combine signed views whose catalogue entries all contain four comparisons."""
    narrow = tuple(edge_bits(9))
    support = {index: tuple(edges_in(reduce(or_, rows, 0))) for index, (_, rows) in enumerate(atlas)
               if all(row.bit_count() == 4 for row in rows)}

    @lru_cache(maxsize=32_768)
    def constraints(index, destination):
        real = sum(1 << v for v in destination)
        pairs = tuple(tuple(sorted((destination[a], destination[b]))) for a, b in narrow)
        available = sum(BITS[pairs[j]] for j in support[index])
        return real, sum(BITS[edge] for edge in pairs) & ~available

    def check(views, banned, fourth):
        real_sets = set()
        for index, destination in views:
            if index in support:
                real, absent = constraints(index, destination)
                real_sets.add(real)
                banned |= absent
        if not real_sets:
            return True
        used = {v for edge in fourth for v in edge}
        active = {edge for edge, bit in BITS.items() if not (banned & bit) and used.intersection(edge)}
        return peak_matchable(active, [(real, ()) for real in sorted(real_sets)])

    return check


def peak_obstruction(counter, image, fourth, *, oriented=False):
    """Check the nine-wire first-layer and peak bounds on the fourth-layer image."""
    views = set()
    for real, _, pairs in matching_slices(counter, image, 3, oriented=oriented):
        if len(pairs) < 3:
            return 'first'
        views.add((real, tuple(sorted(tuple(sorted(pair)) for pair in pairs))))
    if views:
        used = {v for edge in fourth for v in edge}
        active = {edge for edge in fastcore.nonredundant(WIDTH, image) if used.intersection(edge)}
        if not peak_matchable(active, sorted(views)):
            return 'peak'
    return None


def check_third(task):
    case, prefix, third = task
    counter, locate, check_mates = worker_state
    image = fastcore.outputs(WIDTH, [*prefix, third])
    ordinary = trace_third(prefix, third)
    slices = list(image_slices(counter, image))
    views = ordinary + [view for _, _, view in slices]
    unique = {(view[0], tuple(sorted(view[1]))): view for view in views}
    views = sorted(unique.values(), key=lambda view: (len(view[1]), view[0], tuple(sorted(view[1]))))
    count = short = peak = projected = 0
    compiled = case in PROJECTED_PEAK_REJECTIONS
    if compiled:
        screen, header, check_catalogue_peaks = mate_screen
        legal, scopes = fourth_scopes(prefix, third, image, ordinary, slices)
        count, candidates = screen_fourths(screen, header, views, legal, scopes)
    else:
        candidates = fourth_matchings(prefix, third, image, ordinary, slices)
    for layer in candidates:
        count += not compiled
        compatible = check_mates(signed_views(layer, views, locate), include_bans=compiled)
        if compatible is not None:
            if compiled:
                projected_views, banned = compatible
                if not check_catalogue_peaks(projected_views, banned, layer):
                    projected += 1
                    continue
            if case in PEAK_REJECTIONS:
                output = fastcore.apply_layer(WIDTH, image, layer)
                obstruction = peak_obstruction(counter, output, layer)
                if obstruction is None and case in ORIENTED_PEAK_CASES:
                    obstruction = peak_obstruction(counter, output, layer, oriented=True)
                if obstruction is not None:
                    short += obstruction == 'first'
                    peak += obstruction == 'peak'
                    continue
            raise ValueError(f'{case} retains a possible fifth after {third}, {layer}')
        if compiled:
            raise ValueError('Compiled mate survivor failed the original mate check')
    return case, count, short, peak, projected


def third_tasks(case, prefix):
    expected, maximal, _, _ = CASES[case]
    image = fastcore.outputs(WIDTH, prefix)
    active = set(fastcore.nonredundant(WIDTH, image))
    pairs = augmentable_pairs(image, active)
    census, masks = size_five_counts(prefix, active, pairs, expected)
    if census[2] != expected or len(masks) != expected:
        raise ValueError(f'{case} has a different size-five census')
    kept = list(maximal_thirds(image, active, masks))
    if len(kept) != maximal:
        raise ValueError(f'{case} has a different maximal size-five census')
    if case in IDLE_ORBITS:
        orbit_count, idle_count = IDLE_ORBITS[case]
        representatives = list(third_representatives(image, kept))
        kept = []
        for layer in representatives:
            used = sum(1 << v for edge in layer for v in edge)
            output = fastcore.apply_layer(WIDTH, image, layer)
            if idle_signed_slice(output, used) is None:
                kept.append(layer)
        if (len(representatives), len(kept)) != (orbit_count, idle_count):
            raise ValueError(f'{case} has a different idle-slice census')
    return [(case, prefix, layer) for layer in kept]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', choices=tuple(CASES), action='append')
    parser.add_argument('--jobs', type=int, default=2)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    cases = set(args.case or CASES)
    tasks = []
    expected = {}
    for row in map(json.loads, COVER.read_text().splitlines()):
        case = row['case_id']
        if case in cases:
            chosen = third_tasks(case, row['layers'])
            expected[case] = len(chosen)
            tasks.extend(chosen)

    with TemporaryDirectory(prefix='d18-fourth-slices-') as temporary:
        directory = Path(temporary)
        token = directory / 'tokcore2'
        counter = directory / 'nine-real-fibers'
        subprocess.run(['cc', '-O3', str(HAND / 'tokcore2.c'), '-o', str(token)], check=True)
        subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'nine_real_fibers.cpp'),
                        '-o', str(counter)], check=True)
        with gzip.open(CERTIFICATE, 'rt') as stream:
            proof = json.load(stream)
        templates, atlas = replay_catalogues(token, proof['templates'], 2, args.jobs)
        print(f'{len(atlas)} fifth-layer catalogues checked', flush=True)
        screening = None
        if cases.intersection(PROJECTED_PEAK_REJECTIONS):
            screen = directory / 'signed-mate-screen'
            subprocess.run(['c++', '-O3', '-std=c++17', str(HERE / 'signed_mate_screen.cpp'),
                            '-o', str(screen)], check=True)
            screening = screen, projection_input(templates, atlas)
        method = 'fork' if 'fork' in get_all_start_methods() else 'spawn'
        counts = defaultdict(list)
        with ProcessPoolExecutor(max_workers=args.jobs, mp_context=get_context(method), initializer=prepare,
                                 initargs=(counter, templates, atlas, screening)) as pool:
            for case, count, short, peak, projected in pool.map(check_third, tasks):
                counts[case].append((count, short, peak, projected))
                if len(counts[case]) == expected[case]:
                    total, first_bound, peak_bound, projected_bound = map(sum, zip(*counts[case]))
                    print(f'{case} has {sum(row[0] > 0 for row in counts[case])} thirds with a '
                          f'candidate fourth and {total:,} fourths without a fifth', flush=True)
                    if first_bound or peak_bound:
                        print(f'{first_bound} fourths fail the first-layer bound and {peak_bound} '
                              f'fail the peak bound after passing the shared mate check.', flush=True)
                    if projected_bound:
                        print(f'{projected_bound:,} fourths fail the combined four-comparison views '
                              f'after passing the shifted mate check.', flush=True)

    for case in cases:
        _, _, live, fourths = CASES[case]
        actual = counts[case]
        if (len(actual), sum(row[0] > 0 for row in actual), sum(row[0] for row in actual)) != (
                expected[case], live, fourths):
            raise ValueError(f'{case} has a different fourth-layer census')
        if tuple(sum(row[i] for row in actual) for i in (1, 2)) != PEAK_REJECTIONS.get(case, (0, 0)):
            raise ValueError(f'{case} has different three-pair rejections')
        if sum(row[3] for row in actual) != PROJECTED_PEAK_REJECTIONS.get(case, 0):
            raise ValueError(f'{case} has different projected-peak rejections')


if __name__ == '__main__':
    main()
