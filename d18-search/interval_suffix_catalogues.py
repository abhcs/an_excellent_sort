"""Build and join narrow suffix catalogues on contiguous rank intervals."""

from collections import Counter, defaultdict
from functools import cache
from itertools import groupby

from component_depth_bound import LOWER
from d17_fifth_intersection import edge_bits
from d17_fourth_compatibility import lift
from fastcore import apply_layer, nonredundant
from rank_activity import bit_positions, required_matchings
from three_layer_endings import find_ending


def interval_rows(width, words, start, size):
    """Keep only rows with zeros before the interval and ones after it."""
    mask = (1 << size) - 1
    outside = ((1 << width) - 1) ^ (mask << start)
    high = (1 << width) - (1 << (start + size))
    return tuple(sorted(word >> start & mask for word in words if word & outside == high))


@cache
def reflections(width):
    return tuple(
        sum(((word >> wire & 1) ^ 1) << (width - 1 - wire) for wire in range(width))
        for word in range(1 << width)
    )


def packed(rows):
    return sum(1 << word for word in rows)


class SuffixBank:
    """Reuse equal and contained hard row sets when checking narrow endings."""

    def __init__(self, max_width, *, node_limit=500, support_limit=96):
        self.max_width = max_width
        self.node_limit = node_limit
        self.support_limit = support_limit
        self.answers = {}
        self.catalogues = {}
        self.supports = defaultdict(list)
        self.metrics = Counter()

    def remember(self, width, rows, depth):
        reflected = tuple(reflections(width)[word] for word in rows)
        for ambient in range(width, self.max_width + 1):
            bank = self.supports[ambient, depth]
            for start in range(ambient - width + 1):
                high = (1 << ambient) - (1 << (start + width))
                for image in (rows, reflected):
                    witness = packed(high | (word << start) for word in image)
                    if any(old & witness == old for old in bank):
                        continue
                    bank[:] = [old for old in bank if old & witness != witness]
                    bank.append(witness)
                    if len(bank) > self.support_limit:
                        bank.remove(max(bank, key=int.bit_count))

    def excludes(self, width, rows, depth):
        if depth < 3:
            raise ValueError('The suffix bank requires at least three layers')
        reflected = packed(reflections(width)[word] for word in rows)
        state = min(packed(rows), reflected)
        key = width, depth, state
        if key in self.answers:
            self.metrics['equal images'] += 1
            return self.answers[key]
        if any(witness & state == witness for witness in self.supports[width, depth]):
            self.metrics['contained proofs'] += 1
            return True
        words = tuple(bit_positions(state))
        if len(words) == 1 << width and width < len(LOWER) and LOWER[width] > depth:
            answer = True
        elif depth == 3:
            self.metrics['three-layer checks'] += 1
            answer = find_ending(width, words, node_limit=self.node_limit, full_image=False).excludes
        else:
            answer = self.excludes(width, words, depth - 1) and not self.catalogue(width, words, depth)[1]
        self.answers[key] = answer
        if answer:
            self.remember(width, words, depth)
        return answer

    def catalogue(self, width, rows, depth):
        """Return the local scope and all first choices still permitted in depth."""
        if depth < 4:
            raise ValueError('A first-matching catalogue requires at least four layers')
        key = width, depth, packed(rows)
        if key in self.catalogues:
            self.metrics['equal catalogues'] += 1
            return self.catalogues[key]
        local = edge_bits(width)
        edges = nonredundant(width, rows)
        active = sum(local[edge] for edge in edges)
        choices = []
        for matching in required_matchings(width, edges, set()):
            self.metrics['local first matchings'] += 1
            child = apply_layer(width, rows, matching)
            if not self.excludes(width, child, depth - 1):
                choices.append(sum(local[edge] for edge in matching))
        result = active, tuple(sorted(choices))
        self.catalogues[key] = result
        return result


def ordered_join(width, views, active):
    """Test a common matching, dropping choices beyond the remaining scopes."""
    geometry = tuple(edge_bits(width))
    incident = [0] * width
    for index, (a, b) in enumerate(geometry):
        incident[a] |= 1 << index
        incident[b] |= 1 << index

    @cache
    def conflicts(wires):
        blocked = 0
        for wire in bit_positions(wires):
            blocked |= incident[wire]
        return blocked

    views = tuple(views)
    footprint = [0] * (len(views) + 1)
    for i in range(len(views) - 1, -1, -1):
        footprint[i] = footprint[i + 1] | views[i][0]
    tables = tuple(
        (scope, tuple((edges, conflicts(wires) & ~edges)
                      for edges, wires in rows if not edges & ~active))
        for scope, rows in views
    )

    @cache
    def compatible(index, selected, forbidden):
        if index == len(tables):
            return True
        scope, rows = tables[index]
        future = footprint[index + 1]
        return any(
            compatible(index + 1, (selected | edges) & future,
                       (forbidden | (scope ^ edges) | blocked) & future)
            for edges, blocked in rows
            if edges & selected == scope & selected and not edges & forbidden
        )

    result = compatible(0, 0, 0)
    return result, compatible.cache_info().currsize


def interval_views(width, image, depth, bank, *, minimum=5):
    """Yield the hard interval views and their projected first matchings."""
    for size in range(minimum, min(width, bank.max_width) + 1):
        for start in range(width - size + 1):
            rows = interval_rows(width, image, start, size)
            if bank.excludes(size, rows, depth - 1):
                scope, choices = bank.catalogue(size, rows, depth)
                view = lift(scope, choices, range(start, start + size), ambient=width)
                yield start, size, view


def check_intervals(width, image, depth, bank):
    """Check the next matching against smaller normalized suffix proofs."""
    if depth < 4:
        raise ValueError('The interval check requires at least four layers')
    active = sum(edge_bits(width)[edge] for edge in nonredundant(width, image))
    views = []
    nodes = 0
    for _, group in groupby(interval_views(width, image, depth, bank), key=lambda item: item[1]):
        views.extend(group)
        # Checking in physical order keeps the unresolved overlap narrow.
        possible, nodes = ordered_join(width, (v for _, _, v in sorted(views)), active)
        if not possible:
            return False, tuple(views), nodes
    return True, tuple(views), nodes


def main():
    from argparse import ArgumentParser
    from pathlib import Path
    import json

    from fastcore import outputs

    parser = ArgumentParser(description=__doc__)
    parser.add_argument('networks', nargs='+', type=Path)
    parser.add_argument('--cut', required=True, type=int)
    parser.add_argument('--remaining', required=True, type=int)
    parser.add_argument('--max-width', default=7, type=int)
    args = parser.parse_args()
    bank = SuffixBank(args.max_width)
    for path in args.networks:
        stored = json.loads(path.read_bytes())
        layers = stored['layers'] if 'layers' in stored else stored['network']
        if not 0 <= args.cut <= len(layers):
            parser.error(f'Invalid cut for {path}')
        width = stored['n']
        image = outputs(width, layers[:args.cut])
        possible, views, nodes = check_intervals(width, image, args.remaining, bank)
        print(json.dumps(dict(network=path.name, excluded=not possible,
                              views=Counter(size for _, size, _ in views), nodes=nodes)))
    print(json.dumps(bank.metrics))


if __name__ == '__main__':
    main()
