"""Check rank activity isolation while keeping distinct matching families."""

from collections import defaultdict
from io import StringIO
from pathlib import Path
import subprocess

from rank_activity import MatchingDomainSupport


def compile_rank_isolation(directory):
    source = Path(__file__).with_suffix('.cpp')
    binary = directory / source.stem
    subprocess.run(['c++', '-O3', '-std=c++17', str(source), '-o', str(binary)], check=True)
    return binary


def matching_domains(width, matching):
    mates = list(range(width))
    for a, b in matching:
        mates[a], mates[b] = b, a
    return tuple((mate,) for mate in mates)


def split_matching_domains(domains, wire):
    """Cover the matching family by assigning one wire's mate or idleness."""
    result = []
    for mate in domains[wire]:
        child = []
        for other, options in enumerate(domains):
            if other == wire:
                child.append((mate,))
            elif other == mate:
                child.append((wire,) if wire in options else ())
            else:
                child.append(tuple(value for value in options if value != wire and value != mate))
        result.append(tuple(child))
    return result


def live_rank_families(binary, width, problems, remaining=3):
    """Return the mask of families still allowed at each image.

    A family lists the possible next-layer mates separately at each wire.
    Idleness is represented by the wire itself. Every actual matching in a
    family must have all its activities in the corresponding lists.
    """
    stream = StringIO()
    print(width, remaining, file=stream)
    limits = []
    for case, (image, families) in enumerate(problems):
        if not 1 <= len(families) <= 64 or any(len(row) != width for row in families):
            raise ValueError('Expected one to 64 families of the given width')
        print(case, len(image), len(families), file=stream)
        print(*sorted(image), file=stream)
        limits.append(1 << len(families))
        for options in zip(*families, strict=True):
            by_mate = defaultdict(int)
            for group, mates in enumerate(options):
                for mate in mates:
                    if not 0 <= mate < width:
                        raise ValueError('Invalid mate in a rank family')
                    by_mate[mate] |= 1 << group
            print(len(by_mate), *(value for pair in by_mate.items() for value in pair), file=stream)
    if not limits:
        return []
    result = subprocess.run([str(binary)], input=stream.getvalue(), text=True, capture_output=True, check=True)
    rows = [tuple(map(int, line.split())) for line in result.stdout.splitlines()]
    if len(rows) != len(limits) or any(len(row) != 2 or row[0] != i or not 0 <= row[1] < limit
                                      for i, (row, limit) in enumerate(zip(rows, limits, strict=True))):
        raise ValueError('Invalid rank-family results')
    return [row[1] for row in rows]


def _split_supported_family(domains, limit, support=None):
    choices = [(len(options), wire) for wire, options in enumerate(domains)
               if 1 < len(options) <= limit]
    if not choices:
        return [domains]
    _, wire = min(choices)
    if support is None:
        support = MatchingDomainSupport(domains)
    return list(support.split(wire))


def screen_rank_families(binary, width, problems, *, remaining=3, split_limits=(16, 8)):
    """Screen complete matching families without enumerating their matchings.

    Each problem starts with one mate domain per wire. Return the indices
    still open and the numbers closed by matching support, by the unsplit
    rank test, and by each successive split.
    """
    limits = tuple(split_limits)
    initial = []
    counts = [0, 0] + [0] * len(limits)
    for index, (image, domains) in enumerate(problems):
        if len(domains) != width:
            raise ValueError('A matching family has the wrong width')
        support = MatchingDomainSupport(domains)
        supported = support.project()
        if supported is None:
            counts[0] += 1
        else:
            children = _split_supported_family(supported, limits[0], support) if limits else [supported]
            families = [supported]
            if children != families and len(children) < 64:
                families.extend(children)
            initial.append((index, image, families))

    # The unsplit label and its first children use the same native columns.
    pending = []
    live = live_rank_families(binary, width, ((image, families) for _, image, families in initial), remaining)
    for (index, image, families), flags in zip(initial, live, strict=True):
        if not flags & 1:
            counts[1] += 1
            continue
        if len(families) == 1:
            pending.append((index, image, families))
            continue
        children = [family for i, family in enumerate(families[1:], 1) if flags >> i & 1]
        if children:
            pending.append((index, image, children))
        else:
            counts[2] += 1

    for stage, limit in enumerate(limits[1:], 3):
        next_batch = []
        unchanged = []
        before = len(pending)
        for index, image, families in pending:
            children = [child for family in families for child in _split_supported_family(family, limit)]
            if len(children) > 64 or children == families:
                unchanged.append((index, image, families))
            elif children:
                next_batch.append((index, image, children))
        live = live_rank_families(binary, width, ((image, families) for _, image, families in next_batch), remaining)
        pending = unchanged + [
            (index, image, [family for i, family in enumerate(families) if flags >> i & 1])
            for (index, image, families), flags in zip(next_batch, live, strict=True) if flags
        ]
        counts[stage] = before - len(pending)
    return tuple(sorted(index for index, _, _ in pending)), tuple(counts)


def fifths_needing_replay(binary, width, images, matchings):
    """Filter complete fifth lists while keeping each matching in its own family."""
    problems, batches, retained = [], [], []
    for i, (image, fifths) in enumerate(zip(images, matchings, strict=True)):
        retained.append([])
        for start in range(0, len(fifths), 64):
            batch = fifths[start:start + 64]
            problems.append((image, [matching_domains(width, fifth) for fifth in batch]))
            batches.append((i, batch))
    for (i, batch), flags in zip(batches, live_rank_families(binary, width, problems), strict=True):
        retained[i].extend(fifth for j, fifth in enumerate(batch) if flags >> j & 1)
    return retained
