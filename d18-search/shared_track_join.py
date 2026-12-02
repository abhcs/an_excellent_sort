"""Send checked eleven-wire shared-track requirements to the matching join."""

from io import StringIO
import subprocess

from r0381_sparse_thirds import WIDTH, read_enumerated_matchings
from rank_activity import bit_positions, rank_columns
from signed_branch_replay import write_bounded_views


def shared_track_header(bank, counter, parent):
    """Record the reference columns and their checked cut-three placements."""
    stream = StringIO()
    references = sorted(bank.images)
    indices = {ref: i for i, ref in enumerate(references)}
    print(len(references), file=stream)
    for ref in references:
        image = bank.images[ref]
        columns, _, _ = rank_columns(bank.width, image)
        words = (len(image) + 63) // 64
        print(words, file=stream)
        for column in columns:
            print(*(column >> (64 * i) & ((1 << 64) - 1) for i in range(words)), file=stream)
    placements = sorted({known for known, _ in bank.discover(counter, parent)})
    print(len(placements), file=stream)
    for ref, high, dual, order in placements:
        print(indices[ref], high, int(dual), *order, file=stream)
    return stream.getvalue()


def write_track_problem(stream, index, views, atlas, active, fourth):
    write_bounded_views(stream, index, views, atlas, active)
    print(len(fourth), *(wire for edge in fourth for wire in edge), file=stream)


def shared_track_join_flags(screen, requests, size):
    """Run feasibility queries without listing fifth matchings."""
    result = subprocess.run([str(screen), '--shared-tracks', '0'], input=requests.getvalue(),
                            text=True, capture_output=True, check=True)
    rows = [tuple(map(int, line.split())) for line in result.stdout.splitlines()]
    if len(rows) != size or any(row not in ((i,), (i, *([0] * WIDTH))) for i, row in enumerate(rows)):
        raise ValueError('Invalid shared-track join results')
    return [len(row) == 1 for row in rows]


def shared_track_fifths(screen, requests, size, limit):
    """Return each complete list, or None if it exceeds the enumeration limit."""
    result = subprocess.run([str(screen), '--enumerate-shared-tracks', str(limit)], input=requests.getvalue(),
                            text=True, capture_output=True, check=True)
    rows = read_enumerated_matchings(result.stdout, size, require_match=False)
    if any(len(row) > limit + 1 for row in rows):
        raise ValueError('The shared-track enumeration exceeded its search limit')
    return [row if len(row) <= limit else None for row in rows]


def shared_track_mates(screen, requests, size):
    """Query each permitted fifth activity under the joined requirements."""
    result = subprocess.run([str(screen), '--shared-tracks'], input=requests.getvalue(),
                            text=True, capture_output=True, check=True)
    rows = [tuple(map(int, line.split())) for line in result.stdout.splitlines()]
    if len(rows) != size or any(len(row) != WIDTH + 1 or row[0] != i
                                or any(not 0 <= mask < 1 << (WIDTH + 1) or mask >> wire & 1
                                       for wire, mask in enumerate(row[1:]))
                                for i, row in enumerate(rows)):
        raise ValueError('Invalid shared-track mate domains')
    return [tuple(tuple(wire if mate == WIDTH else mate for mate in bit_positions(mask))
                  for wire, mask in enumerate(row[1:])) for row in rows]
