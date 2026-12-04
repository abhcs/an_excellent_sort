"""Rank constraints on two unknown layers before a normalized ending."""

from functools import cache, lru_cache
from itertools import combinations

from two_layer_topology import adjacent_matchings


@cache
def final_matchings(width):
    return tuple(sum(1 << a for a, _ in layer) for layer in adjacent_matchings(width))


@cache
def final_support(width, depth, lo, hi):
    """Final matchings whose blocks can be reached from one wire in depth layers."""
    last = final_matchings(width)
    count = hi - lo + 1
    capacity = 1 << (depth - 1)
    needed = count - capacity
    if needed <= 0:
        return (1 << len(last)) - 1
    if needed > capacity:
        return 0
    internal = ((1 << (hi - lo)) - 1) << lo
    return sum(1 << i for i, matching in enumerate(last) if (matching & internal).bit_count() >= needed)


def rank_columns(width, image):
    """Pack each wire's values in increasing order of the threshold rank."""
    if 0 not in image or (1 << width) - 1 not in image:
        raise ValueError('A comparator image must contain the constant words')
    words = sorted(image, key=int.bit_count, reverse=True)
    zero_count = tuple(width - word.bit_count() for word in words)
    all_rows = (1 << len(words)) - 1
    columns = tuple(sum(1 << i for i, word in enumerate(words) if word >> v & 1) for v in range(width))

    @lru_cache(maxsize=65_536)
    def interval(ones):
        zeros = all_rows ^ ones
        first_zero = (zeros & -zeros).bit_length() - 1
        last_one = ones.bit_length() - 1
        return zero_count[first_zero] - 1, zero_count[last_one]

    @lru_cache(maxsize=65_536)
    def pair_support(left, right, depth):
        low = final_support(width, depth, *interval(left & right))
        return low and (low & final_support(width, depth, *interval(left | right)))

    return columns, interval, pair_support


def compare_rank_columns(packed, layer):
    """Carry the same weighted rows through one matching, retaining repetitions."""
    columns, interval, pair_support = packed
    result = list(columns)
    for a, b in layer:
        result[a], result[b] = columns[a] & columns[b], columns[a] | columns[b]
    return tuple(result), interval, pair_support


def nonredundant_columns(columns):
    return [(a, b) for a, b in combinations(range(len(columns)), 2) if columns[a] & ~columns[b]]


def rank_activity_filter(width, image, active, *, remaining, required=(), maximal_first=False):
    return filter_rank_columns(rank_columns(width, image), active, remaining=remaining, required=required,
                               maximal_first=maximal_first)


def filter_rank_columns(packed, active, *, remaining, required=(), maximal_first=False):
    """Return surviving first edges, mandatory wires, and rounds of rejected activities.

    After the first matching there is one more unknown matching and then
    `remaining` layers. A rejected activity has no valid partner in that
    second matching. If a first matching is chosen with the most comparisons,
    every second edge must touch one of its wires.
    """
    if remaining < 1:
        raise ValueError('Rank activity bounds require a final matching')
    columns, interval, pair_support = packed
    width = len(columns)
    activities = [{} for _ in range(width)]
    for wire, ones in enumerate(columns):
        if wire not in required and final_support(width, remaining + 1, *interval(ones)):
            activities[wire][None] = ones
    for a, b in sorted(active):
        left, right = columns[a], columns[b]
        if pair_support(left, right, remaining + 1):
            activities[a][b] = left & right
            activities[b][a] = left | right

    def has_partner(wire, mate, ones):
        if final_support(width, remaining, *interval(ones)):
            return True
        for other, choices in enumerate(activities):
            if wire == other:
                continue
            for partner, values in choices.items():
                if other == mate:
                    if partner != wire:
                        continue
                elif partner == wire or (mate is not None and partner == mate):
                    continue
                if maximal_first and mate is None and partner is None:
                    continue
                # AND and OR are symmetric in the input columns. Share cached
                # results when the same pair is reached from the other wire.
                left, right = (ones, values) if ones <= values else (values, ones)
                if pair_support(left, right, remaining):
                    return True
        return False

    rounds = []
    while all(activities):
        rejected = tuple((v, m) for v, options in enumerate(activities) for m, ones in options.items()
                         if not has_partner(v, m, ones))
        if not rejected:
            break
        for v, mate in rejected:
            activities[v].pop(mate, None)
            if mate is not None:
                activities[mate].pop(v, None)
        rounds.append(rejected)
    isolated = next((v for v, options in enumerate(activities) if not options), None)
    edges = tuple((a, b) for a, options in enumerate(activities) for b in options if b is not None and a < b)
    mandatory = frozenset(v for v, options in enumerate(activities) if None not in options)
    return edges, mandatory, rounds, isolated


def shared_final_activity(width, image, active, *, remaining, required=(), maximal_first=False,
                          matching_check=False, first_compatible=None):
    return shared_final_columns(rank_columns(width, image), active, remaining=remaining, required=required,
                                maximal_first=maximal_first, matching_check=matching_check,
                                first_compatible=first_compatible)


def shared_final_columns(packed, active, *, remaining, required=(), maximal_first=False,
                         matching_check=False, first_compatible=None):
    """Keep the final matchings that support a sixth activity at every wire."""
    columns, interval, pair_support = packed
    width = len(columns)
    values = [{} for _ in range(width)]
    support = [{} for _ in range(width)]
    for wire, ones in enumerate(columns):
        if wire not in required and (last := final_support(width, remaining + 1, *interval(ones))):
            values[wire][None] = ones
            support[wire][None] = last
    for a, b in active:
        left, right = columns[a], columns[b]
        if last := pair_support(left, right, remaining + 1):
            values[a][b], values[b][a] = left & right, left | right
            support[a][b] = support[b][a] = last

    idle = [{mate: final_support(width, remaining, *interval(ones)) for mate, ones in options.items()}
            for options in values]
    partners = [{mate: [] for mate in options} for options in values]
    for a, b in combinations(range(width), 2):
        for mate, left in values[a].items():
            for other, right in values[b].items():
                if (mate == b) != (other == a) or (mate is not None and mate == other):
                    continue
                if maximal_first and mate is None and other is None:
                    continue
                if (left & ~right and (last := pair_support(left, right, remaining))
                        and (first_compatible is None or first_compatible(a, mate, b, other))):
                    partners[a][mate].append((b, other, last))
                    partners[b][other].append((a, mate, last))

    last = (1 << len(final_matchings(width))) - 1
    while last:
        revised = [{} for _ in range(width)]
        for wire, options in enumerate(support):
            for mate, current in options.items():
                choices = idle[wire][mate]
                for other, partner, final in partners[wire][mate]:
                    choices |= final & support[other].get(partner, 0)
                if available := current & choices & last:
                    revised[wire][mate] = available
        for a, options in enumerate(revised):
            # A sixth comparison needs support at both of its endpoints.
            for b in [mate for mate in options if mate is not None]:
                if common := options[b] & revised[b].get(a, 0):
                    options[b] = revised[b][a] = common
                else:
                    options.pop(b)
                    revised[b].pop(a, None)
        common_last = last
        for options in revised:
            union = 0
            for available in options.values():
                union |= available
            common_last &= union
        if common_last == last and revised == support:
            break
        last, support = common_last, revised
    if matching_check and 0 < last.bit_count() <= 16:
        return matching_supported_finals(last, support, idle, partners)
    return last, support


def required_cover_search(neighbors, required):
    """Share the matching-cover calculation across subsets of the graph."""
    @cache
    def extend(free):
        needed = free & required
        if not needed:
            return True
        wire = min(bit_positions(needed), key=lambda v: (neighbors[v] & free).bit_count())
        rest = free ^ (1 << wire)
        return any(extend(rest ^ (1 << other)) for other in bit_positions(neighbors[wire] & rest))

    return extend


def covers_required_wires(neighbors, required):
    """Test for a matching covering the required vertices of a bitset graph."""
    return required_cover_search(neighbors, required)((1 << len(neighbors)) - 1)


class MatchingDomainSupport:
    """Project matching activities using one covering table for the domain graph.

    An option equal to its wire denotes idleness. A comparator requires
    both of its endpoints to allow the other.
    """

    def __init__(self, domains):
        self.choices = tuple(frozenset(options) for options in domains)
        width = len(self.choices)
        if any(not 0 <= mate < width for options in self.choices for mate in options):
            raise ValueError('Invalid mate in matching domains')
        self.neighbors = [
            sum(1 << mate for mate in options if mate != wire and wire in self.choices[mate])
            for wire, options in enumerate(self.choices)
        ]
        required = sum(1 << wire for wire, options in enumerate(self.choices) if wire not in options)
        self.cover = required_cover_search(self.neighbors, required)
        self.full = (1 << width) - 1

    def _project(self, free):
        if not self.cover(free):
            return None
        support = [[] for _ in self.choices]
        for wire in bit_positions(free):
            rest = free ^ (1 << wire)
            if wire in self.choices[wire] and self.cover(rest):
                support[wire].append(wire)
            later = free >> (wire + 1) << (wire + 1)
            for mate in bit_positions(self.neighbors[wire] & later):
                if self.cover(rest ^ (1 << mate)):
                    support[wire].append(mate)
                    support[mate].append(wire)
        return [tuple(sorted(options)) for options in support]

    def project(self):
        """Keep precisely the activities in some matching, or return None."""
        result = self._project(self.full)
        return tuple(result) if result is not None else None

    def split(self, wire):
        """Project every feasible child with the designated wire fixed."""
        for mate in sorted(self.choices[wire]):
            if mate != wire and not (self.neighbors[wire] >> mate & 1):
                continue
            occupied = (1 << wire) | (1 << mate)
            child = self._project(self.full ^ occupied)
            if child is not None:
                child[wire], child[mate] = (mate,), (wire,)
                yield tuple(child)


def bit_positions(mask):
    while mask:
        bit = mask & -mask
        yield bit.bit_length() - 1
        mask ^= bit


def matching_domains(domains, idle, pairs):
    """Delete first-layer activities that preclude even a relaxed second matching."""
    width = len(domains)
    idle_bit = 1 << width

    def second_matchable(choices):
        if not all(choices):
            return False
        required = sum(1 << wire for wire, allowed in enumerate(choices) if not allowed & idle[wire])
        neighbors = [0] * width
        for (a, b), alternatives in pairs.items():
            if any(choices[a] & mate and choices[b] & others for mate, others in alternatives.items()):
                neighbors[a] |= 1 << b
                neighbors[b] |= 1 << a
        return covers_required_wires(neighbors, required)

    while all(domains):
        required = sum(1 << wire for wire, choices in enumerate(domains) if not choices & idle_bit)
        first_graph = [choices & ~idle_bit for choices in domains]
        if not covers_required_wires(first_graph, required) or not second_matchable(domains):
            return None
        rejected = [0] * width
        for wire, options in enumerate(domains):
            for activity in bit_positions(options & ~rejected[wire]):
                wire_bit = 1 << wire
                partner_bit = 1 << activity
                removed = wire_bit | (partner_bit & ~idle_bit)
                trial = [choices & ~removed for choices in domains]
                trial[wire] = partner_bit
                if activity != width:
                    trial[activity] = wire_bit
                if second_matchable(trial):
                    continue
                rejected[wire] |= partner_bit
                if activity != width:
                    rejected[activity] |= wire_bit
        if not any(rejected):
            return domains
        domains = [choices & ~drop for choices, drop in zip(domains, rejected, strict=True)]
    return None


def matching_supported_finals(last, support, idle, partners):
    """Recheck the shared final layers with whole-matching support."""
    width = len(support)

    def activity_bit(partner):
        return 1 << (width if partner is None else partner)

    retained = 0
    revised = [{} for _ in support]
    for index in bit_positions(last):
        final = 1 << index
        allowed = [tuple(mate for mate, masks in options.items() if masks & final) for options in support]
        domains = [sum(map(activity_bit, options)) for options in allowed]
        second_idle = [sum(activity_bit(mate) for mate in options if idle[wire][mate] & final)
                       for wire, options in enumerate(allowed)]
        pairs = {}
        for wire, options in enumerate(allowed):
            for mate in options:
                bit = activity_bit(mate)
                for other, its_mate, final_masks in partners[wire][mate]:
                    other_bit = activity_bit(its_mate)
                    if wire >= other or not (final_masks & final and domains[other] & other_bit):
                        continue
                    pair = pairs.setdefault((wire, other), {})
                    pair[bit] = pair.get(bit, 0) | other_bit
        checked = matching_domains(domains, second_idle, pairs)
        if checked is None:
            continue
        retained |= final
        for wire, options in enumerate(allowed):
            for mate in options:
                if checked[wire] & activity_bit(mate):
                    revised[wire][mate] = revised[wire].get(mate, 0) | final
    return retained, revised


def matching_final_support(matching, support, last):
    """Intersect the allowed final matchings of all activities in one layer."""
    mates = {wire: mate for a, b in matching for wire, mate in ((a, b), (b, a))}
    for wire, activities in enumerate(support):
        last &= activities.get(mates.get(wire), 0)
        if not last:
            break
    return last


def required_matchings(width, edges, required):
    """Enumerate matchings in the given graph that cover every required wire."""
    neighbors = [set() for _ in range(width)]
    for a, b in edges:
        neighbors[a].add(b)
        neighbors[b].add(a)

    def extend(free):
        if not free:
            yield ()
            return
        v = min(free, key=lambda w: (w not in required, len(free & neighbors[w]), w))
        if v not in required:
            yield from extend(free - {v})
        for w in sorted(free & neighbors[v]):
            edge = tuple(sorted((v, w)))
            for tail in extend(free - {v, w}):
                yield (edge, *tail)

    yield from extend(set(range(width)))


def rank_next_layer(columns, interval, pair_support, *, remaining, previous=(), maximal_previous=False,
                    final_candidates=None):
    """Find one matching satisfying rank reachability and a common final layer."""
    width = len(columns)
    values = list(columns)
    used = set()
    for a, b in previous:
        values[a], values[b] = columns[a] & columns[b], columns[a] | columns[b]
        used.update((a, b))
    idle = tuple(final_support(width, remaining, *interval(ones)) for ones in values)
    partners = [dict() for _ in range(width)]
    for a, b in combinations(range(width), 2):
        # Remove redundant comparisons and comparisons that can move to the previous layer.
        if not values[a] & ~values[b] or (maximal_previous and a not in used and b not in used):
            continue
        if support := pair_support(values[a], values[b], remaining):
            partners[a][b] = partners[b][a] = support

    @cache
    def search(free, last):
        if not free:
            return ()
        options = []
        for v in free:
            edges = [(w, last & mask) for w, mask in partners[v].items() if w in free and last & mask]
            stay = last & idle[v]
            if not edges and not stay:
                return None
            options.append((len(edges) + bool(stay), v, stay, edges))
        _, v, stay, edges = min(options)
        if stay and (tail := search(free - {v}, stay)) is not None:
            return tail
        for w, support in edges:
            if (tail := search(free - {v, w}, support)) is not None:
                return (tuple(sorted((v, w))), *tail)
        return None

    if final_candidates is None:
        final_candidates = (1 << len(final_matchings(width))) - 1
    return search(frozenset(range(width)), final_candidates)
