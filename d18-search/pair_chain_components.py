"""Replay frontier constraints learned from five-layer isolated-pair suffixes."""

from collections import Counter
from dataclasses import dataclass
import gzip
from itertools import combinations
import json
from math import factorial
from pathlib import Path

from late_pair_acceptance import (
    VARIABLES,
    WIDTH,
    accepted_ordinary,
    has_required_contacts,
    maximal_chain_rows,
)
from rank_activity import bit_positions
from rank_boundary_cuts import clear_tables, minimum_small
from tail_certificate_profiles import certificate_depth


TRACE = Path(__file__).with_name('results') / 'late-pair-chain-refinements.json.gz'
PAIR = (0, WIDTH - 1)
DEPTH = 5
PILOT_BOUNDARIES = {4, 5, 7, 8, 10, 11}


@dataclass(frozen=True)
class ChainComponent:
    size: int
    rank_masks: tuple[int, ...]
    swap_boundaries: frozenset[int]
    frontier: frozenset[int]

    @property
    def depth_bound(self):
        width = len(self.rank_masks)
        return max(certificate_depth(width + 1 - ranks.bit_length(), (ranks & -ranks).bit_length())
                   for ranks in self.rank_masks)


def representative(parent, index):
    while parent[index] != index:
        parent[index] = parent[parent[index]]
        index = parent[index]
    return index


def chain_component(image, variables, reference=None):
    """Find the component of a reference chain under adjacent rank exchanges."""
    width = len(variables)
    all_ones = (1 << width) - 1
    if reference is None:
        reference = range(width - 1, -1, -1)
    rows = tuple(bit_positions(maximal_chain_rows(image, variables)))
    if not rows:
        raise ValueError('The image contains no maximal chain')

    # A node consists of a last flip and a component before that flip.
    components = {0: ((),)}
    transitions = {0: {}}
    counts = {0: (1,)}
    for word in sorted(rows[1:], key=int.bit_count):
        previous = {bit: word ^ (1 << bit) for bit in bit_positions(word)
                    if word ^ (1 << bit) in components}
        labels = [(bit, prior) for bit, row in previous.items()
                  for prior in range(len(components[row]))]
        nodes = {label: index for index, label in enumerate(labels)}
        parent = list(range(len(nodes)))
        for left, right in combinations(previous, 2):
            lower = word ^ (1 << left) ^ (1 << right)
            for prior in range(len(components.get(lower, ()))):
                via_left = nodes[left, transitions[previous[left]][right, prior]]
                via_right = nodes[right, transitions[previous[right]][left, prior]]
                parent[representative(parent, via_left)] = representative(parent, via_right)

        groups = {}
        incoming = []
        sizes = []
        edges = {}
        for (bit, prior), node in nodes.items():
            part = groups.setdefault(representative(parent, node), len(groups))
            if part == len(incoming):
                incoming.append([])
                sizes.append(0)
            incoming[part].append((bit, prior))
            sizes[part] += counts[previous[bit]][prior]
            edges[bit, prior] = part
        components[word] = incoming
        transitions[word] = edges
        counts[word] = sizes

    word = part = 0
    for bit in reference:
        word |= 1 << bit
        next_part = transitions.get(word, {}).get((bit, part))
        if next_part is None:
            raise ValueError('The reference chain is absent from the image')
        part = next_part
    if word != all_ones:
        raise ValueError('The reference chain must reach the all-one word')
    count = counts[word][part]

    # Trace only paths in the chosen component to recover ranks and exchanges.
    todo = [(word, part)]
    seen = set()
    rank_masks = [0] * width
    swap_boundaries = set()
    frontier = set()
    while todo:
        word, part = todo.pop()
        if (word, part) in seen:
            continue
        seen.add((word, part))
        rank = width - word.bit_count()
        for bit, prior in components[word][part]:
            rank_masks[bit] |= 1 << rank
            previous = word ^ (1 << bit)
            todo.append((previous, prior))
            for other, _ in components[previous][prior]:
                alternate = word ^ (1 << other)
                if image >> alternate & 1:
                    swap_boundaries.add(rank + 1)
                else:
                    frontier.add(alternate)
    return ChainComponent(count, tuple(rank_masks), frozenset(swap_boundaries), frozenset(frontier))


def necessary_swap_boundaries(width, depth):
    """Find rank splits whose small side cannot stay on its reference wires."""
    first = (1,) * ((width + 1) // 2) + (2,) * (width // 2)
    needed = set()
    for size in range(1, width // 2 + 1):
        small = tuple(capacity for capacity in first if capacity <= size)
        if minimum_small(small, size + 1, depth - 1) > size:
            needed.update((size, width - size))
        clear_tables()
    return needed


def has_anchored_square(image, width, boundary):
    """Check for a full adjacent-rank diamond at the reference row of a cut."""
    row = (1 << width) - (1 << boundary)
    if not image >> row & 1:
        return False
    return any(all(image >> word & 1 for word in (row ^ high, row ^ low, row ^ high ^ low))
               for low in (1 << i for i in range(boundary))
               for high in (1 << j for j in range(boundary, width)))


def replay():
    with gzip.open(TRACE, 'rt') as stream:
        trace = json.load(stream)
    if len(trace) != 300:
        raise ValueError('Expected the 300 recorded refinement steps')
    width = len(VARIABLES)
    necessary = necessary_swap_boundaries(width, DEPTH)
    inverse_capacity = 1 << (DEPTH * (width // 2))
    minimum_chains = (factorial(width) + inverse_capacity - 1) // inverse_capacity
    learned = []
    rows_used = set()
    endings = set()
    depth_bounds = Counter()
    few_chains = missing_swaps = globally_complete = disconnected = 0
    for step, record in enumerate(trace):
        tail = tuple(tuple(map(tuple, layer)) for layer in record['layers'])
        if len(tail) != DEPTH or any(
            any(not 0 <= a < b < WIDTH for a, b in layer)
            or len({wire for edge in layer for wire in edge}) != 2 * len(layer)
            for layer in tail
        ):
            raise ValueError(f'Invalid matching at step {step}')
        if tail in endings or not has_required_contacts(tail, PAIR):
            raise ValueError(f'Invalid delayed ending at step {step}')
        endings.add(tail)
        image = accepted_ordinary(tail, PAIR)
        if not all(image & clause for clause in learned):
            raise ValueError(f'An earlier frontier already excludes step {step}')
        global_squares = {cut for cut in necessary if has_anchored_square(image, width, cut)}
        if not PILOT_BOUNDARIES <= global_squares:
            raise ValueError(f'Missing a pilot diamond at step {step}')
        component = chain_component(image, VARIABLES)
        if component.depth_bound != record['depth'] or component.depth_bound <= DEPTH:
            raise ValueError(f'Invalid certificate depth at step {step}')
        if component.frontier != set(record['frontier']) or not component.frontier:
            raise ValueError(f'Invalid frontier at step {step}')
        depth_bounds[component.depth_bound] += 1
        few_chains += component.size < minimum_chains
        missing = necessary - component.swap_boundaries
        missing_swaps += bool(missing)
        globally_complete += global_squares == necessary
        disconnected += global_squares == necessary and bool(missing)
        rows_used.update(component.frontier)
        learned.append(sum(1 << word for word in component.frontier))
        if step == 6:
            if global_squares != necessary or component.size != 48 or missing != {4, 10, 11}:
                raise ValueError('The example no longer separates the two swap tests')
            print(f'Example with all global diamonds has {component.size} reference chains '
                  f'and misses swaps at cuts {sorted(missing)}.')

    print(f'Checked {len(learned)} frontier constraints on distinct endings using {len(rows_used)} rows.')
    print(f'Preparation depth bounds: {dict(sorted(depth_bounds.items()))}.')
    print(f'{few_chains} components have fewer than {minimum_chains} chains. '
          f'{missing_swaps} miss a required swap boundary.')
    print(f'{globally_complete} have every global diamond, including {disconnected} with missing reference swaps.')


if __name__ == '__main__':
    replay()
