# Rank proofs that constrain every two-layer start

An 18-wire row set with no five-layer sorting completion can impose
a condition on the first five layers of a depth-ten candidate.
The prefix must do more than reroute the rows by a fixed permutation.
This gives a constraint on several unknown matchings at once. The
checked support below gives such a constraint at all 411 two-layer
starts. The starting prefixes still have open completion obligations.

## Rank tests on subsets and relabelled images

Let $W$ be a set of Boolean rows containing the sorted row of each
weight. Suppose a full comparator-prefix image contains $W$, with
some fixed placement of its coordinates. If a suffix sorts the full
image, first express the suffix in the coordinates of $W$. Untangle
its comparisons by swapping labels downstream of any comparison
whose orientation is reversed. The resulting comparators are standard,
with a possible permutation at the output. On every sorted row in
$W$, the standard suffix fixes that row. Since the intended result
has the same sorted row, the output permutation fixes all sorted
rows, and is the identity. Thus the standard suffix sorts the full
relabelled image in the usual rank order.

The real precursor of that relabelled image may have a final wire
permutation. Its attainable ranks on each wire still form an interval.
Place distinct ranks at the inputs. Exchanging two adjacent rank
values either leaves the output unchanged or exchanges those two
values there. A comparator receiving both puts them in the same
order in both runs. A comparator receiving only one cannot distinguish
the two values in their order relative to a distinct third rank.
This property persists through later comparisons and fixed relabels.
Since adjacent rank exchanges connect all input permutations, every
attainable rank between the smallest and largest also occurs.

If a wire is zero on a row with $z$ zeros, it attains a rank at most
$z-1$ on some real input. If it is one there, it attains a rank at
least $z$. To see this, realize that Boolean input by ranks below and
above a threshold. Thus the interval computed from any two such
witnesses in $W$ is contained in the true attainable interval. The
same holds at each later stage on the transported rows. The sorted
rows in $W$ witness that the interval of each wire contains its own
index, even after relabelling the prefix.

This last fact also gives the ending normal form used by the rank
tests. After removing redundant comparisons, the connected blocks
of the remaining layers are consecutive rank intervals. Start with
singleton blocks past the last layer. At a comparison joining two
blocks, the incoming rank of either endpoint must lie in their union.
If the blocks are nonadjacent, the interval of either input cannot
reach the other block without including an impossible intermediate
rank. Each endpoint therefore stays in its own block, and the
comparison is ordered. All effective comparisons in the layer lie
within or between adjacent blocks, preserving the interval property
for the next backward step. In particular, effective final pairs are
adjacent.

The rank proofs used here keep idleness available. A comparison that
does nothing on the observed rows can be recorded by two idle
activities, even if it acts on another input. Its absence from the
record does not change any observed column later in the actual
suffix. Rank bounds and block quotas use the capacity of the actual
remaining layers. The actual final matching must still be supported
by every recorded activity. This justifies replaying the two- and
three-activity tests on a subset of rows. It also justifies using the
same refutation for a permuted copy inside another full prefix image.
[Rank activity proof](three-layer-endings.md#rank-constraints-before-choosing-the-first-matching)

## Comparison orders independent of their schedule

Label the coordinates of $W$ by their canonical positions. Write
$a\preceq b$ if every row has $W_a\le W_b$. A comparator that
encounters two comparable labels has a fixed routing on all rows.
The lesser label leaves through the minimum port. This may exchange
the labels on the physical wires. If they are equal on all rows,
either routing represents the same values. An incomparable pair
has both Boolean orders among the rows.

Start the full input cube with the rows of $W$ in any placement.
If every comparison through the cut meets comparable current
labels, the full image still contains one permuted copy of $W$.
The preceding lemma transfers its refutation. Therefore every
depth-ten sorter must meet an incomparable pair by layer five,
for every placement of any support with a five-layer rank proof.
The rule allows arbitrary layer sizes and may be checked incrementally
on a partial schedule. If a placement reaches layer four intact,
the fifth matching must hit its current incomparable-pair graph.
This is a shared requirement when several placements survive.

For the checked support, take all rows satisfying the union of the
first five ordinary comparison layers of the repository's 17-wire
control and the five relations $i\preceq17$ for
$i\in\{0,1,2,5,6\}$. Its 201 rows have a five-layer refutation by
three rank activities, and they specify 89 ordered pairs of
different labels. This rules out every five-layer preparation whose
gates use these orders, or their deterministic transports, in any
sequence. Gate times and the comparisons involving label 17 need
not follow the control schedule.

An archive gives one placement through each of the 411 two-layer
starts. The checker validates the permutation and both matchings
in each row against the refuted support. An incomparable comparison
is therefore still required in layers three through five at every
start, for its recorded placement. The proof does not assert that
the remaining layers cannot supply those comparisons.

At each current placement there are 122,825 labelled perfect
matchings that compare only comparable labels. Choosing one of them
changes the placement but preserves the comparison graph up to
relabelling, so the same count applies at the next layer. The rule
excludes all three-layer continuations of that form at every start,
before imposing other reductions.

The [effective comparison proof](effective-rank-prefix.md) also
refutes all one-comparison variants of this support. It combines
the resulting two-comparison requirement with a dependency-chain
bound from the Green reference image.

An explicit limit comes from sorting three disjoint six-wire blocks
in five layers. To route the support deterministically through that
prefix, each block must receive a chain of six labels. Otherwise two
incomparable labels occur in both relative orders and a fixed output
permutation cannot sort that block on both rows. The support has the
five-element antichain $\{4,10,11,13,17\}$, so three chains cannot
cover it. This prefix is instead excluded by the existing three-run
merger bound. A separate rank replay also refutes its 343-row image
with five layers left. [Three-run merger bound](merger-interval-descent.md)

~~~sh
export PYTHONPATH=d18-search:thin-layers:thin-layers/hand
python3 d18-search/stationary_rank_prefix.py \
  thin-layers/results/controls/sorter17_depth10.json --cut 5 --depth 10 \
  --contacts 0 1 2 5 6 --start-cover d18-search/results/stationary-rank-start-placements.json
~~~

The same transport applies at cut four to the archived `e18_4`
exclusion. Its reference image is exactly the up-sets of the
four-dimensional Boolean lattice on sixteen labels times a chain
on two labels. In the reference network, sorting along one cube
dimension preserves the inequalities along earlier dimensions,
because minimum and maximum are monotone. The result satisfies all
cube cover relations, and any row that already satisfies them is
fixed. The checker independently verifies equality with the 504-row
reference image and its 66 ordered pairs. Every four-layer prefix
that only routes comparable labels of this order has the same known
six-layer obstruction. [Archived depth-ten exclusion](README.md#the-solver-netsatpy)

~~~sh
PYTHONPATH=d18-search:thin-layers:thin-layers/hand \
  python3 d18-search/stationary_rank_prefix.py --green
~~~

## Transporting row supports across optional gates

Use one label per submatching of a disjoint optional template.
Attach all labels to each incoming row. At an optional comparator,
an inverted row moves for exactly the labels that choose the gate,
and stays for the other labels. An ordered row stays for every
label. Combine rows with identical outputs by taking the union of
their labels. At a fixed later layer apply its action to each row
and take the same unions. For any previously refuted row support,
intersect its rows' labels. This gives exactly the submatchings
covered by that proof, without listing their images separately.

The saved bank contains 20 checked width-18 supports for five
remaining layers. They were extracted by dropping groups of rows
from fixed-control images and replaying two rank activities. The
stored supports are replayed before the optional-family calculation.
The labelled recurrence agrees with explicit propagation on 2,240
small submatchings. The reported labels are choices in retained
prefix-image families, so they can overlap across different contacts.

For a freely chosen submatching of the third ordinary template, the
same bank covers 11,426 labels across the four control orientations.
Two entire families close. The other labelled choices remain open
under this bank.

~~~sh
export PYTHONPATH=d18-search:thin-layers:thin-layers/hand
python3 d18-search/optional_rank_support.py \
  thin-layers/results/controls/sorter17_depth10.json \
  d18-search/results/dobbelaere17-74-10.json --cut 5 --depth 10 --optional 3 \
  --bank d18-search/results/optional-rank-supports.json
~~~
