"""Route all the changes of a short threshold chain through the same matchings."""

from functools import cache
from itertools import combinations, permutations

from netsat import neg
from paired_rank_paths import pack_rows
from prefix_compression import variable_tables
from rank_activity import bit_positions


def common_ordered_requirements(width, hosts, size=3):
    """Find ordered input marks and consecutive output ranks witnessed by every host."""
    images = tuple(pack_rows(width, rows) for rows in hosts)
    if not images:
        raise ValueError('Ordered paths require at least one input family')
    words = [[] for _ in range(width + 1)]
    for word in range(1 << width):
        words[word.bit_count()].append(word)
    by_rank = tuple(pack_rows(width, words[width - size - rank]) for rank in range(width - size + 1))
    columns = variable_tables(width)
    required = {}
    for order in permutations(range(width), size):
        clean, shift = ~0, 0
        offsets = []
        for wire in reversed(order):
            shift |= 1 << wire
            offsets.append(shift)
            clean &= ~columns[wire]
        ranks = (1 << len(by_rank)) - 1
        for image in images:
            bases = image & clean
            for offset in offsets:
                bases &= image >> offset
            ranks &= sum(1 << rank for rank in bit_positions(ranks) if bases & by_rank[rank])
            if not ranks:
                break
        if ranks:
            required[order] = ranks
    return required


def marked_predecessors(layer, positions):
    """Invert one matching, allowing either path at an unmarked partner."""
    index = {wire: mark for mark, wire in enumerate(positions)}
    choices = [positions]
    for a, b in layer:
        low, high = index.get(a), index.get(b)
        if low is not None and high is not None:
            if low > high:
                return ()
            swapped = []
            for choice in choices:
                before = list(choice)
                before[low], before[high] = before[high], before[low]
                swapped.append(tuple(before))
            choices.extend(swapped)
        elif low is not None:
            choices += [choice[:low] + (b,) + choice[low + 1:] for choice in choices]
        elif high is not None:
            choices += [choice[:high] + (a,) + choice[high + 1:] for choice in choices]
    return choices


def ordered_paths(layers):
    """Return a cached replay for these matchings and arbitrary ordered targets."""
    @cache
    def previous(t, positions):
        return marked_predecessors(layers[t], positions)

    def starts(target):
        states = {target}
        for t in reversed(range(len(layers))):
            states = {before for current in states for before in previous(t, current)}
        return states

    return starts


def failed_ordered_requirements(layers, requirements):
    by_rank = {}
    for order, ranks in requirements.items():
        for rank in bit_positions(ranks):
            by_rank.setdefault(rank, set()).add(order)
    if not by_rank:
        return ()
    size = len(next(iter(requirements)))
    starts = ordered_paths(layers)
    return tuple((order, rank) for rank, orders in sorted(by_rank.items())
                 for order in sorted(orders - starts(tuple(range(rank, rank + size)))))


def require_ordered_paths(model, order, rank, *, start=0, guard=()):
    """Encode each mark's path and the relative order at every shared comparison."""
    width, size = model.n, len(order)
    wires = range(width)
    marks = tuple(tuple(wire == source for wire in wires) for source in order)
    inactive = tuple(neg(flag) for flag in guard)

    def add(*literals):
        model.add([*inactive, *literals])

    for t in range(start, model.r):
        matching = model.g[t]
        if t == model.r - 1:
            following = tuple(tuple(wire == rank + i for wire in wires) for i in range(size))
        else:
            following = tuple(tuple(model.new_var() for _ in wires) for _ in range(size))
            for track in following:
                for a, b in combinations(track, 2):
                    add(-a, -b)
            for at_wire in zip(*following, strict=True):
                for a, b in combinations(at_wire, 2):
                    add(-a, -b)

        for track, after in zip(marks, following, strict=True):
            for wire in wires:
                add(neg(track[wire]), model.used(t, wire), after[wire])
            for (a, b), gate in matching.items():
                for wire in (a, b):
                    add(neg(track[wire]), -gate, after[a], after[b])
        for low, high in combinations(following, 2):
            for (a, b), gate in matching.items():
                add(-gate, neg(low[b]), neg(high[a]))
        marks = following
