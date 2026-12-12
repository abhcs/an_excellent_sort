"""Comparison budgets for signed restrictions of the shared merger."""

from dataclasses import dataclass
from functools import cache

from netsat import neg
from prefix_compression import advance_landings, restriction_state, structural_trace
from two_layer_cover import type_step


@dataclass(frozen=True)
class View:
    kinds: tuple
    pair: tuple
    fork: tuple = ()
    preparation: tuple = ()

    def __post_init__(self):
        real_count = self.kinds.count(0)
        pair_sizes = {9: (0, 2), 10: (2,), 11: (2,), 12: (0,)}
        prepared = (*self.pair, *self.fork)
        if (any(kind not in (-1, 0, 1) for kind in self.kinds)
                or len(self.pair) not in pair_sizes.get(real_count, ())
                or len(self.fork) != (3 if real_count == 11 else 0)
                or len(self.preparation) != (6 if real_count == 12 else 0)
                or len(set(prepared)) != len(prepared)
                or any(not 0 <= v < len(self.kinds) or self.kinds[v] for v in prepared)
                or any(not 0 <= a < b < len(self.kinds) or self.kinds[a] or self.kinds[b]
                       for a, b in self.preparation)):
            raise ValueError('Invalid signed preparation view')

    def nine_wire_views(self):
        """Delete one real, including the two possible cuts of the prepared pair."""
        if self.kinds.count(0) != 10:
            raise ValueError('The nine-wire restrictions come from the ten-wire view')
        for i, kind in enumerate(self.kinds):
            if kind:
                continue
            for sign in (-1, 1):
                if i in self.pair and i != self.pair[int(sign > 0)]:
                    continue
                placed = list(self.kinds)
                placed[i] = sign
                yield View(tuple(placed), () if i in self.pair else self.pair)


@cache
def bounds(view):
    real_count = view.kinds.count(0)
    if real_count == 12:
        lows = [0] * len(view.kinds)
        highs = lows.copy()
        for a, b in view.preparation:
            advance_landings(lows, highs, a, b)
        omitted = max(max(lows), max(highs))
        # A singleton following this path deletes at least these comparisons.
        return tuple((t, max(wide, narrow + omitted) - len(view.preparation))
                     for t, wide, narrow in ((2, 10, 8), (3, 14, 12), (4, 17, 15),
                                             (5, 22, 20), (8, 39, 35)))
    if real_count == 11:
        # The pair and fork prepare three comparisons, and C_5(11) >= 12.
        return ((2, 5), (3, 9), (4, 12), (8, 32))
    if real_count == 10:
        return ((2, 3), (3, 8), (4, 12), (8, 28))
    prepared = int(bool(view.pair))
    return tuple((t, count - prepared) for t, count in ((2, 3), (3, 7), (4, 11), (8, 25)))


def passes(layers, view, *, checked_lift=False):
    """Check the same necessary budgets directly on a concrete matching schedule."""
    state = view.kinds
    for layer in layers:
        state = type_step(state, layer)
    if state != tuple(sorted(view.kinds)):
        return False
    at_cut = {t: structural_trace(layers[:t], view.kinds)[0] for t, _ in bounds(view)}
    if any(len(at_cut[t]) < need for t, need in bounds(view)):
        return False
    if view.kinds.count(0) == 10:
        used = [*view.pair, *(v for edge in at_cut[2] for v in edge)]
        repeated = len(set(used)) != len(used)
        if (repeated and len(at_cut[2]) == 3) or (not repeated and len(at_cut[8]) < 30):
            return False
        if checked_lift:
            first, _ = structural_trace(layers[:1], view.kinds)
            overlaps = any((a in view.pair) != (b in view.pair) for a, b in first)
            if not overlaps:
                prep = ((view.pair,), *layers[:2])
                effective, _, _ = restriction_state(prep, view.kinds)
                if len(effective) < 5:
                    return False
    return True


def require_at_least(model, literals, need, guards):
    from pysat.card import CardEnc, EncType

    need -= sum(lit is True for lit in literals)
    variables = [lit for lit in literals if not isinstance(lit, bool)]
    if need <= 0:
        return
    inactive = [neg(flag) for flag in guards]
    if need > len(variables):
        model.add(inactive)
        return
    encoding = CardEnc.atleast(variables, bound=need, top_id=model.nv, encoding=EncType.seqcounter)
    model.nv = max(model.nv, encoding.nv)
    for clause in encoding.clauses:
        model.add([*inactive, *clause])


def countable_ports(model, layer, reals):
    """A flag for each low output that participates in a real-real comparison."""
    outgoing = [[] for _ in reals]
    for (a, b), gate in model.g[layer].items():
        if reals[a] is not False and reals[b] is not False:
            outgoing[a].append((gate, reals[b]))
    counts = []
    for a, incident in enumerate(outgoing):
        if not incident:
            continue
        flag = model.new_var()
        counts.append(flag)
        model.add([-flag, reals[a]])
        model.add([-flag, *(gate for gate, _ in incident)])
        for gate, real_b in incident:
            model.add([-flag, -gate, real_b])
            model.add([-gate, neg(reals[a]), neg(real_b), flag])
    return tuple(counts)


def and_flag(model, terms):
    flag = model.new_var()
    for term in terms:
        model.add([-flag, term])
    model.add([flag, *(neg(term) for term in terms)])
    return flag


def or_flag(model, terms):
    flag = model.new_var()
    model.add([-flag, *terms])
    for term in terms:
        model.add([neg(term), flag])
    return flag


def first_layer_marks(model, view, *, mark_comparisons):
    """Route marks through the known signed types of the first layer."""
    marks = tuple(i in view.pair for i in range(model.n))
    after = tuple(model.new_var() for _ in marks)
    for i, value in enumerate(marks):
        model.add([model.used(0, i), after[i] if value else -after[i]])
    for (a, b), gate in model.g[0].items():
        x, y = view.kinds[a], view.kinds[b]
        if mark_comparisons and x == y == 0:
            landing = True, True
        elif x > y:
            landing = marks[b], marks[a]
        else:
            landing = marks[a], marks[b]
        for wire, value in zip((a, b), landing, strict=True):
            model.add([-gate, after[wire] if value else -after[wire]])
    return after


def repeated_track(model, view, second_reals):
    """Detect reuse of a logical real track in the two-layer preparation."""
    used = first_layer_marks(model, view, mark_comparisons=True)
    causes = [gate for (a, b), gate in model.g[0].items()
              if view.kinds[a] == view.kinds[b] == 0 and (a in view.pair or b in view.pair)]
    for (a, b), gate in model.g[1].items():
        for end in (a, b):
            causes.append(and_flag(model, (gate, second_reals[a], second_reals[b], used[end])))
    return or_flag(model, causes)


def require_effective_cut(model, selector, view, counts):
    """Require four effective comparisons when the first matching leaves the pair ordered."""
    marked = first_layer_marks(model, view, mark_comparisons=False)
    first_pair = model.g[0].get(view.pair, False)
    first_overlap = [gate for (a, b), gate in model.g[0].items()
                     if view.kinds[a] == view.kinds[b] == 0
                     and (a in view.pair) != (b in view.pair)]
    # When no comparison breaks the independent pairs, a second
    # comparison can be deterministic only if it repeats a first
    # comparison or uses the transported prepared pair. The normal
    # merger model already prohibits consecutive repeated gates.
    second_pair = or_flag(model, [and_flag(model, (gate, marked[a], marked[b]))
                                  for (a, b), gate in model.g[1].items()])
    require_at_least(model, counts, 4, (selector,))
    guards = (selector, *(-gate for gate in first_overlap))
    require_at_least(model, counts, 5, (*guards, first_pair))
    require_at_least(model, counts, 5, (*guards, second_pair))
    require_at_least(model, counts, 6, (*guards, first_pair, second_pair))


def require_view(model, selector, view, *, checked_lift=False):
    """Propagate sentinel positions and enforce preparation counts for one host."""
    if model.n != len(view.kinds) or model.r != 8:
        raise ValueError('This preparation bound is for an eight-layer tail')
    lower = {i: kind >= 0 for i, kind in enumerate(view.kinds)}
    upper = {i: kind > 0 for i, kind in enumerate(view.kinds)}
    floors = dict(bounds(view))
    counts = []
    repeated = None
    for t in range(model.r):
        if t == 0:
            reals = tuple(kind == 0 for kind in view.kinds)
        else:
            reals = tuple(model.new_var() for _ in view.kinds)
            for i, real in enumerate(reals):
                model.add([-real, lower[i]])
                model.add([-real, -upper[i]])
                model.add([real, -lower[i], upper[i]])
        counts.extend(countable_ports(model, t, reals))
        if t + 1 in floors:
            require_at_least(model, counts, floors[t + 1], (selector,))
        if t == 1 and view.kinds.count(0) == 10:
            repeated = repeated_track(model, view, reals)
            require_at_least(model, counts, 4, (selector, repeated))
            if checked_lift:
                require_effective_cut(model, selector, view, counts)
        lo_next = {i: model.new_var() for i in lower}
        hi_next = {i: model.new_var() for i in upper}
        model._evolve(lower, lo_next, t, 0, model.n - 1)
        model._evolve(upper, hi_next, t, 0, model.n - 1)
        lower, upper = lo_next, hi_next
    for i, kind in enumerate(sorted(view.kinds)):
        model.add([-selector, lower[i] if kind >= 0 else -lower[i]])
        model.add([-selector, upper[i] if kind > 0 else -upper[i]])
    if repeated is not None:
        require_at_least(model, counts, 30, (selector, -repeated))
