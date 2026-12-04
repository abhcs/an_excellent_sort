"""Lower-bound suffix depth using output formulas and final-layer constraints."""

from functools import cache, lru_cache
from itertools import combinations, islice

from rank_activity import bit_positions


def threshold_buckets(width, image):
    buckets = [set() for _ in range(width + 1)]
    for word in image:
        buckets[word.bit_count()].add(word)
    return buckets


def edge_certificate(width, image, depth, *, rounds=3):
    """Find an integer norm witness that rules out depth on one threshold.

    Return the one-count threshold and the numerator and denominator of a
    squared-norm ratio above 2**depth, or None if no witness was found.
    """
    buckets = threshold_buckets(width, image)
    capacity = 1 << depth
    for k in range(1, width + 1):
        negative = buckets[k - 1]
        neighbors = [tuple(y for wire in bit_positions(x) if (y := x ^ (1 << wire)) in negative)
                     for x in buckets[k]]
        neighbors = [row for row in neighbors if row]
        weights = {y: 1 for row in neighbors for y in row}
        for _ in range(rounds):
            positive_weights = [sum(weights[y] for y in row) for row in neighbors]
            numerator = sum(w * w for w in positive_weights)
            denominator = sum(w * w for w in weights.values())
            if numerator > capacity * denominator:
                return k, numerator, denominator
            next_weights = dict.fromkeys(weights, 0)
            for row, weight in zip(neighbors, positive_weights, strict=True):
                for y in row:
                    next_weights[y] += weight
            weights = next_weights
    return None


def maximal_masks(values, row_count):
    """Keep masks that are maximal by inclusion."""
    by_row = [0] * row_count
    retained = []
    for value in sorted(values, key=int.bit_count, reverse=True):
        candidates = (1 << len(retained)) - 1
        for row in bit_positions(value):
            candidates &= by_row[row]
            if not candidates:
                break
        if candidates:
            continue
        bit = 1 << len(retained)
        retained.append(value)
        for row in bit_positions(value):
            by_row[row] |= bit
    return retained


def two_cover(forms, union_rows, intersection_rows):
    """Can two forms cover all rows under these two gate operations?"""
    eligible = [form & union_rows for form in forms if form & intersection_rows == intersection_rows]
    rows = tuple(bit_positions(union_rows))
    by_row = {row: sum(1 << i for i, form in enumerate(eligible) if form >> row & 1) for row in rows}
    full = (1 << len(eligible)) - 1
    for form in eligible:
        candidates = full
        for row in bit_positions(union_rows ^ form):
            candidates &= by_row[row]
            if not candidates:
                break
        if candidates:
            return True
    return False


def penultimate_covers(forms, union_rows, fixed_rows):
    """Compute the attainable coverage after one more gate with all fixed rows correct."""
    eligible = {form & union_rows for form in forms if form & fixed_rows == fixed_rows}
    if two_cover(eligible, union_rows, 0):
        return {union_rows}
    coverage = eligible | {left | right for left, right in combinations(eligible, 2)}
    full = (1 << len(forms)) - 1
    by_row = {row: sum(1 << i for i, form in enumerate(forms) if form >> row & 1)
              for row in bit_positions(fixed_rows)}
    for i, form in enumerate(forms):
        partners = full & ~((1 << i) - 1)
        for row in bit_positions(fixed_rows & ~form):
            partners &= by_row[row]
            if not partners:
                break
        coverage.update(union_rows & form & forms[j] for j in bit_positions(partners))
    return coverage


def _column_masks(width, rows):
    return tuple(sum(1 << i for i, word in enumerate(rows) if word >> wire & 1)
                 for wire in range(width))


def separates(width, positive, negative, depth, *, frontier_limit=1_000):
    """Return whether a monotone formula of the given depth separates the rows.

    The result is None if an intermediate frontier exceeds the limit. A limit
    of None permits all frontier sizes. Constants are allowed at the leaves.
    """
    rows = (*positive, *negative)
    yes = (1 << len(positive)) - 1
    no = ((1 << len(rows)) - 1) ^ yes
    return separates_columns(_column_masks(width, rows), yes, no, depth, frontier_limit=frontier_limit)


def separates_columns(columns, yes, no, depth, *, frontier_limit=1_000):
    """Separate labeled rows using the supplied Boolean columns as leaves."""
    if depth < 0:
        raise ValueError('Formula depth must be nonnegative')
    full = yes | no
    row_count = full.bit_length()
    correct = {yes, no, *((column & full) ^ no for column in columns)}
    for level in range(depth):
        if full in correct:
            return True
        forms = maximal_masks(correct, row_count)
        if frontier_limit is not None and len(forms) > frontier_limit:
            return None
        if level == depth - 1:
            return two_cover(forms, yes, no) or two_cover(forms, no, yes)
        if level == depth - 2:
            for union_rows, fixed_rows in ((yes, no), (no, yes)):
                coverage = penultimate_covers(forms, union_rows, fixed_rows)
                if union_rows in coverage or two_cover(maximal_masks(coverage, row_count), union_rows, 0):
                    return True
            return False
        correct = set(forms)
        for left, right in combinations(forms, 2):
            both = left & right
            either = left ^ right
            correct.add(both | (either & yes))
            correct.add(both | (either & no))
    return full in correct


def complementary_middle_columns(columns, low, middle, high, depth, *, pair_limit=2_000_000):
    """Can two shallow AND/OR formulas agree on the outer rows and split the middle?

    Both formulas must be zero on low and one on high. They must have
    opposite values on every row in middle. Return None on a work limit.
    """
    if depth < 0:
        raise ValueError('Formula depth must be nonnegative')
    full = low | middle | high
    leaves = frozenset(column & full for column in columns)
    return _complementary_patterns(leaves, low, middle, high, depth, pair_limit)


@lru_cache(maxsize=512)
def _complementary_patterns(leaves, low, middle, high, depth, pair_limit):
    full = low | middle | high
    forms = {0, full, *leaves}
    budget = pair_limit
    for _ in range(depth - 1):
        if budget is not None:
            budget -= len(forms) * (len(forms) - 1) // 2
            if budget < 0:
                return None
        forms |= {mask for a, b in combinations(forms, 2) for mask in (a & b, a | b)}

    outer = low | high
    labels = {form & middle for form in forms if form & outer == high}
    if any((label ^ middle) in labels for label in labels):
        return True
    if depth == 0:
        return False

    # An OR root becomes an AND root when both children are complemented.
    for flip, ones, zeros in ((0, high, low), (full, low, high)):
        by_label = {}
        for form in forms:
            form ^= flip
            if form & ones == ones:
                by_label.setdefault(form & middle, set()).add(form & zeros)

        # For a fixed middle label, fewer wrong outer rows only makes an
        # AND root easier to realize. Retain the inclusion-minimal errors.
        choices = []
        for label, errors in sorted(by_label.items()):
            minimal = []
            for error in sorted(errors, key=lambda x: (x.bit_count(), x)):
                if not any(prev & error == prev for prev in minimal):
                    minimal.append(error)
            choices.append((label, minimal))

        flip_middle = flip & middle
        for i, (left, left_errors) in enumerate(choices):
            for right, right_errors in islice(choices, i + 1):
                label = (left & right) ^ flip_middle
                if label in labels:
                    continue
                if budget is not None:
                    budget -= len(left_errors) * len(right_errors)
                    if budget < 0:
                        return None
                if any((a & b) == 0 for a in left_errors for b in right_errors):
                    if not middle or (label ^ middle) in labels:
                        return True
                    labels.add(label)
    return False


def obstructing_threshold(width, image, depth, *, frontier_limit=1_000):
    """Return a one-count threshold that provably needs more than depth layers."""
    buckets = threshold_buckets(width, image)
    thresholds = sorted(range(1, width + 1), key=lambda k: -min(len(buckets[k]), len(buckets[k - 1])))
    for k in thresholds:
        if separates(width, buckets[k], buckets[k - 1], depth, frontier_limit=frontier_limit) is False:
            return k
    return None


def _middle_parity_conflict(low, middle, high, can_compute, pair_probe_limit):
    """Find incompatible row labels when one of the ranks needs a final gate."""
    parent = list(range(len(middle)))
    parity = [0] * len(middle)
    evidence = []

    def root(row):
        distance = 0
        while parent[row] != row:
            distance ^= parity[row]
            row = parent[row]
        return row, distance

    pairs = combinations(range(len(middle)), 2)
    for a, b in islice(pairs, pair_probe_limit):
        first, first_parity = root(a)
        second, second_parity = root(b)
        rows = middle[a], middle[b]
        for bits in ((1, 0), (0, 1), (0, 0), (1, 1)):
            needed = 1 ^ bits[0] ^ bits[1]
            relative = first_parity ^ second_parity
            if first == second and relative == needed:
                continue
            positive = (*high, *(word for word, bit in zip(rows, bits, strict=True) if bit))
            negative = (*low, *(word for word, bit in zip(rows, bits, strict=True) if not bit))
            if can_compute(positive, negative):
                continue
            evidence.append((*rows, *bits))
            if first == second:
                return 'inconsistent parity', tuple(evidence)
            parent[first] = second
            parity[first] = relative ^ needed
            if (len(evidence) == len(middle) - 1
                    and all(left != right for _, _, left, right in evidence)):
                # Both children would be constant on the middle rows.
                # One of the two ranks was already proved to require a gate.
                return 'constant middle rows', tuple(evidence)
            break
    return None


def final_pairs_cover(width, required, blocked):
    # A suffix of the rank path can leave its first bit idle or pair it with
    # the next bit. All bits that require a final gate must be covered.
    feasible = [False] * (width + 2)
    feasible[width + 1] = True
    for k in range(width, 0, -1):
        feasible[k] = ((k not in required and feasible[k + 1])
                       or (k < width and k not in blocked and feasible[k + 2]))
    return feasible[1]


def paired_rank_obstruction(width, image, depth, *, frontier_limit=1_000, pair_probe_limit=0):
    """Give a final-layer obstruction. Use None to test all middle-row pairs."""
    if depth < 1:
        raise ValueError('The paired rank test needs a final layer')
    buckets = tuple(tuple(sorted(rows)) for rows in threshold_buckets(width, image))

    def can_compute(positive, negative):
        return separates(width, positive, negative, depth - 1, frontier_limit=frontier_limit) is not False

    required = {k for k in range(1, width + 1) if not can_compute(buckets[k], buckets[k - 1])}
    if not required:
        return None
    candidates = (required | {k - 1 for k in required}) - {0, width}
    blocked = {}
    for k in sorted(candidates):
        low, middle, high = buckets[k - 1:k + 2]
        for word in middle:
            # The pair's two inputs need opposite values on each middle row.
            if not can_compute((*high, word), low):
                blocked[k] = word, 1
                break
            if not can_compute(high, (*low, word)):
                blocked[k] = word, 0
                break

    feasible = final_pairs_cover(width, required, blocked)
    if feasible and pair_probe_limit != 0:
        for k in sorted(candidates - blocked.keys()):
            low, middle, high = buckets[k - 1:k + 2]
            if conflict := _middle_parity_conflict(low, middle, high, can_compute, pair_probe_limit):
                blocked[k] = conflict
                feasible = final_pairs_cover(width, required, blocked)
                if not feasible:
                    break
    if not feasible:
        return tuple(sorted(required)), tuple((k, *witness) for k, witness in blocked.items())
    return None


def two_layer_rank_shape(width, image, depth, *, frontier_limit=1_000, joint_middle=False):
    """Return a possible final block shape, or None if the formula bounds exclude all shapes.

    A shape gives each final block's first threshold, size, and penultimate
    comparisons to the next block. It is a relaxation of an actual ending.
    With joint_middle, check whole-bucket split patterns at formula depths
    up to three in addition to the single-row tests.
    """
    if depth < 2:
        raise ValueError('The rank block test needs two final layers')
    buckets = tuple(tuple(sorted(rows)) for rows in threshold_buckets(width, image))

    @cache
    def can_compute(low, high, available, middle_word=None, value=0):
        positive, negative = buckets[high], buckets[low]
        if middle_word is not None:
            if value:
                positive = (*positive, middle_word)
            else:
                negative = (*negative, middle_word)
        return separates(width, positive, negative, available, frontier_limit=frontier_limit) is not False

    def can_pair(low, middle, high, available):
        return _complementary_buckets(buckets[low], buckets[middle], buckets[high], available,
                                      lambda rows: _column_masks(width, rows))

    return _rank_shape(width, depth, buckets, can_compute, can_pair if joint_middle else None)


def partial_first_rank_shape(width, image, depth, partial, *, idle=(), frontier_limit=1_000,
                             joint_middle=False):
    """Test a partial first matching followed by a suffix with two normalized last layers.

    The joint_middle test uses the same superset of possible leaf columns.
    """
    if depth < 3:
        raise ValueError('The partial-matching test requires a first and two final layers')
    partial = tuple(partial)
    used = {v for edge in partial for v in edge}
    idle = set(idle)
    wires = set(range(width))
    if (len(used) != 2 * len(partial) or any(not 0 <= a < b < width for a, b in partial)
            or used & idle or not idle <= wires):
        raise ValueError('Invalid partial first matching')
    untouched = tuple(sorted(wires - used))
    choices = (*partial, *combinations(sorted(wires - used - idle), 2))
    buckets = tuple(tuple(sorted(rows)) for rows in threshold_buckets(width, image))

    def leaves_on(rows):
        columns = _column_masks(width, rows)
        leaves = {columns[wire] for wire in untouched}
        for a, b in choices:
            leaves.update((columns[a] & columns[b], columns[a] | columns[b]))
        return leaves

    @cache
    def can_compute(low, high, available, middle_word=None, value=0):
        positive, negative = buckets[high], buckets[low]
        if middle_word is not None:
            if value:
                positive = (*positive, middle_word)
            else:
                negative = (*negative, middle_word)
        rows = (*positive, *negative)
        yes = (1 << len(positive)) - 1
        no = ((1 << len(rows)) - 1) ^ yes
        return separates_columns(leaves_on(rows), yes, no, available, frontier_limit=frontier_limit) is not False

    def can_pair(low, middle, high, available):
        return _complementary_buckets(buckets[low], buckets[middle], buckets[high], available, leaves_on)

    return _rank_shape(width, depth - 1, buckets, can_compute, can_pair if joint_middle else None)


def _complementary_buckets(low, middle, high, available, leaves_on):
    if available > 3:
        return None
    columns = leaves_on((*middle, *low, *high))
    mid_mask = (1 << len(middle)) - 1
    lo_mask = ((1 << len(low)) - 1) << len(middle)
    hi_mask = ((1 << len(high)) - 1) << (len(middle) + len(low))
    return complementary_middle_columns(columns, lo_mask, mid_mask, hi_mask, available)


def _rank_shape(width, depth, buckets, can_compute, can_pair=None):
    @cache
    def pair_possible(low, middle, high, available):
        if not can_compute(low, high, available):
            return False
        if can_pair is not None:
            paired = can_pair(low, middle, high, available)
            if paired is not None:
                return paired
        return all(can_compute(low, high, available, word, value)
                   for word in buckets[middle] for value in (0, 1))

    @cache
    def final_allowed(start, size):
        first = can_compute(start - 1, start, depth - 1)
        if size == 1:
            return first
        return ((first and can_compute(start, start + 1, depth - 1))
                or pair_possible(start - 1, start, start + 1, depth - 1))

    @cache
    def shape(start, size, used, check_final):
        end = start + size - 1
        idle = can_compute(start - 1, end, depth - 2)
        if end == width:
            return ((start, size, 0),) if idle or used == size else None
        for next_size in range(1, min(2, width - end) + 1):
            if check_final and not final_allowed(end + 1, next_size):
                continue
            next_idle = can_compute(end, end + next_size, depth - 2)
            for crossings in range(min(size - used, next_size) + 1):
                if used + crossings < size and not idle:
                    continue
                if (crossings and not (idle and next_idle)
                        and not pair_possible(start - 1, end, end + next_size, depth - 2)):
                    continue
                if (tail := shape(end + 1, next_size, crossings, check_final)) is not None:
                    return ((start, size, crossings), *tail)
        return None

    def find_shape(check_final):
        for first_size in range(1, min(2, width) + 1):
            if check_final and not final_allowed(1, first_size):
                continue
            if (result := shape(1, first_size, 0, check_final)) is not None:
                return result
        return None

    if find_shape(False) is None:
        return None
    return find_shape(True)
