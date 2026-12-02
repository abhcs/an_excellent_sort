"""Check rank activity isolation while keeping distinct matching families."""

from collections import defaultdict
from io import StringIO
from pathlib import Path
import subprocess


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
