# Lower bounds from the formula depth of one output rank

Let $X$ be the Boolean image at a cut. If $t$ comparator layers
can sort $X$, each sorted output bit must be computable on $X$ by
a binary monotone formula of depth at most $t$. Trace the output
backward through the suffix, substituting AND at each minimum and OR
at each maximum. An idle wire needs no gate. The formula may reuse a
cut wire, and this necessary condition can be applied without fixing
any suffix matching.

For the output bit that is one exactly at weights at least $k$,
use the positive rows $P$ of weight $k$ and the negative rows $Q$
of weight $k-1$. If $X$ is a full comparator-prefix image, these
two buckets suffice to test a monotone formula on all of $X$.
For a higher-weight row, delete ones from a preimage to obtain a
weight-$k$ preimage whose cut output is coordinatewise smaller.
For a lower-weight row, add ones to a preimage to obtain a
weight-$(k-1)$ preimage whose cut output is larger. Monotonicity
of the prefix and the formula gives the claim. An obstruction from
any chosen subsets of the two buckets is also sound for the full cut.

## An edge-count certificate

Draw an edge between $x\in P$ and $y\in Q$ when they differ
in exactly one bit. Let $A$ be its biadjacency matrix. A monotone
formula separating $P$ from $Q$ with $L$ leaves satisfies
$\lVert A\rVert_2^2\le L$.

For every pair $(x,y)\in P\times Q$, start at the formula root,
which is one on $x$ and zero on $y$. At an OR gate, choose a
child with value one on $x$. At an AND gate, choose a child with
value zero on $y$. Break ties in a fixed order. Along any such
path the invariant holds, and the pairs reaching a given leaf
form a rectangle $P_i\times Q_i$. The rectangles partition the
whole product. At a leaf that reads a wire, every edge in the
rectangle must differ on that wire, so the edges there form a
matching. For nonnegative vectors $u,v$ of norm one, its
contribution to $u^\mathsf{T} A v$ is at most
$\lVert u|_{P_i}\rVert_2\lVert v|_{Q_i}\rVert_2$.
Cauchy–Schwarz bounds their sum by $\sqrt L$, because the sum of
their squared products over the partition is one. Nonnegative
vectors suffice for the norm of a nonnegative matrix.

In particular, any nonnegative integer vector $b$ on $Q$ with
$\lVert Ab\rVert_2^2>2^t\lVert b\rVert_2^2$ proves that $t$
remaining layers are insufficient. The [checker](rank_formula_bound.py)
starts at the all-ones vector and applies $A^\mathsf{T}A$ a few
times, using only integer arithmetic. On the full $n$-dimensional
cube the all-ones vector gives the ratio $k(n-k+1)$. At width
eighteen this gives a uniform depth lower bound of seven from
one output rank. On the [known eighteen-wire sorter](results/dobbelaere18-78-11.json)
at cut seven the rank with $k=7$ gives $6864/784>8$, proving
that its seven-layer prefix still requires four layers.

### Strict leaf bound at power-of-two rank parameters

On the full cube, put $\ell=n-k+1$. A formula for threshold $k$
needs **more than $k\ell$ leaves** if $k$ and $\ell$ are both powers
of two greater than one. In particular, finding the median of
$2^d-1$ inputs needs at least $2d-1$ binary monotone formula layers
for $d\ge2$.

Use the leaf rectangles $P_i\times Q_i$ from the edge-count
proof. Let $E_i$ be the number of Hamming-one edges in rectangle
$i$. Each such edge changes the same coordinate, so
$E_i\le\min(|P_i|,|Q_i|)\le\sqrt{|P_i||Q_i|}$. Since the
rectangles partition $P\times Q$,

$$
|P|k=\sum_i E_i\le\sum_i\sqrt{|P_i||Q_i|}
\le\sqrt{L|P||Q|}.
$$

The negative degree is $\ell$, so $|P|k=|Q|\ell$. If
$L=k\ell$, equality holds everywhere. Each leaf rectangle must
then have the same area, and the edges in it must match all rows
on both sides. Its two side lengths would each be

$$
\sqrt{\frac{|P||Q|}{k\ell}}
=\frac{|P|}{\ell}=\frac{\binom{k+\ell}{k}}{k+\ell}.
$$

This is impossible by parity. If $k\ne\ell$, the coefficient of
$x^k$ in $(1+x)^{k+\ell}\equiv(1+x^k)(1+x^\ell)\pmod 2$
is odd and the denominator is even. If $k=\ell$ then the side
length is $\binom{2k-1}{k}/k$. The numerator is odd because
$(1+x)^{2k-1}\equiv 1+x+\cdots+x^{2k-1}\pmod 2$.
For the median of 15, equality at 64 leaves would require
$6435/8$ rows on each side of every leaf rectangle.

For $k=\ell=2^{d-1}$, a formula of depth $2d-2$ has at most
$k\ell=2^{2d-2}$ leaves, so one more layer is necessary. The
[singleton merger rule](merger-rank-capacity.md#two-components-at-power-of-two-width)
uses this strict inequality inside a sorting prefix.

### A leaf bound for rank bands

For a nonconstant monotone Boolean function $F$, let $a(F)$ be the
fewest inputs set to one that force $F=1$, and let $b(F)$ be the
fewest set to zero that force $F=0$. A binary AND–OR formula for
$F$ needs at least $a(F)b(F)$ leaves. Simplify any constants first.
At an OR gate, $a(F)$ is at
most the smaller of the two children's one-certificate sizes.
The union of their zero certificates gives a zero certificate
for the parent. Thus its product is at most the sum of the two
children's products. At an AND gate the same argument interchanges
zeros and ones. A lone input has product one.

On $m$ reals, suppose a wire's attainable ranks range from $l$
through $u$, with ranks starting at zero. Its Boolean column has
$a=m-u$ and $b=l+1$. Threshold a real input just below the largest
attainable rank or just above the smallest one to attain the two
certificate sizes. Fewer fixed bits would violate the respective
rank endpoint. Therefore a depth-$h$ prefix that produces this
wire satisfies

$$
(m-u)(l+1)\le 2^h.
$$

In particular, no five-layer preparation on fifteen inputs can
put an output always in ranks $6,7$, or always in ranks $7,8$.
Either band requires at least 56 leaves. The [late pair rule](merger-rank-capacity.md#two-new-contacts-after-a-delayed-pair-crossing)
uses this bound without requiring either pivot to be the exact median.

### Rounding the two certificate bounds separately

A monotone formula with certificate sizes $a,b$ needs depth at least

$$
\lceil\log_2 a\rceil+\lceil\log_2 b\rceil.
$$

At an AND gate, take the child with the larger one-certificate size.
The parent's one-certificate uses at most twice that child's size, and
its zero-certificate uses at most the child's zero-certificate size.
Thus the sum of the two rounded logarithms increases by at most one
from this child to the parent. At an OR gate, take the child with the
larger zero-certificate size. At a leaf both sizes are one. Induction
proves the bound. The chosen path has at least
$\lceil\log_2 a\rceil$ AND gates and
$\lceil\log_2 b\rceil$ OR gates.

The induction works with a comparator prefix at the leaves. If a wire
needs certificate sizes at least $A,B$ after $d$ more layers, some
prefix wire with sizes $a,b$ has

$$
\max(0,\lceil\log_2(A/a)\rceil)+
\max(0,\lceil\log_2(B/b)\rceil)\le d.
$$

For example, sizes nine and nine require eight layers even though
their product is below $2^7$. This gives
[crossing requirements on the last three layers of a depth-ten candidate](merger-rank-capacity.md#rank-intervals-that-must-have-exits).

### Limits of the spectral test

The Hamming-one certificate has an early-cut ceiling.
On any image, each positive row has at most $k$ incident
edges and each negative row at most $n-k+1$. Hence
$\lVert A\rVert_2^2\le k(n-k+1)$. At width eighteen
this is at most 90, below the 128 leaves allowed with
seven layers remaining. This test alone therefore excludes
zero third-layer prefixes of a depth-ten candidate. Using
multiple output ranks with a common suffix, or a different
weight matrix, asks a stronger question.

One can weight arbitrary pairs of positive and negative rows.
For a real weight matrix $A$, let $A_i$ keep only entries
where the positive row has a one on wire $i$ and the negative
row has a zero. The same rectangle partition proves
$\|A\|_2^2\le L\max_i\|A_i\|_2^2$. Apply Cauchy–Schwarz
to singular vectors over the leaf rectangles. A rectangle
labelled $i$ is a submatrix of $A_i$, including when the weights
have mixed signs. The Hamming-one incidence is the special
case in which every masked matrix is a matching.
[Spectral rectangle bound](https://www.ucw.cz/~robert/papers/madv.pdf#page=10)

A numerical pilot tested nine distance-based weight choices
on 27 eighteen-wire images at cuts four through six.
It used the number of positive-one/negative-zero positions
to assign weights out to three such positions. The best
rank ratio on every image came from the Hamming-one matrix.

### A uniform ceiling for arbitrary rank weights

For a threshold at weight $k$, even arbitrary real weights
obey

$$
\|A\|_2^2\ \le\ k(n-k+1)\max_i\|A_i\|_2^2 .
$$

First take rows $x$ of weight $k$ and columns $y$ of weight
$k-1$. Write $q$ for the number of coordinates in $x\setminus y$.
For a distinguishing coordinate $i\in x\setminus y$, the
restrictions of $x,y$ to the other coordinates differ in
$2(q-1)$ positions. Sample $t\in[0,1]$ with density $2t$,
then include each coordinate other than $i$ in a set $S$
independently with probability $1-t$. The two words agree
on the sampled set with probability

$$
\int_0^1 2t\cdot t^{2(q-1)}\,dt=1/q.
$$

For each $i$, mask $A_i$ further to pairs that agree on
$S$. Averaging over masks and summing over $i$ gives
exactly $A$, entry by entry. For a fixed $i,S$, split the
rows and columns according to their restrictions to $S$.
Each surviving block is a submatrix of $A_i$, and the
blocks have disjoint row and column sets. On unit vectors
$u,v$, the absolute bilinear form of the masked matrix is
bounded by
$\|A_i\|_2\|u|_{x_i=1}\|_2\|v|_{y_i=0}\|_2$
by Cauchy–Schwarz over the blocks. Across all $i$, the
squared vector norms sum to $k$ on the row side and to
$n-k+1$ on the column side. A second Cauchy–Schwarz gives
the bound.

If rows can have weight larger than $k$ or columns weight
smaller than $k-1$, choose a weight-$k$ subword for each row
and a weight-$(k-1)$ superword for each column. The new
directional mask for coordinate $i$ keeps a rectangular
submatrix of the original $A_i$. The same random mask
argument works on the chosen subwords and superwords
with the original matrix indices. In particular, repeated
proxy words cause no change in the estimate.

The ceiling is sharp on the full two adjacent levels, where
the original Hamming-one incidence matrix attains it.
On 18 wires every such certificate has ratio at most 90.
It cannot distinguish seven remaining layers from a larger
depth at cut three, even with weights on distant pairs or
both signs of weight. This concerns the spectral bound on
an individual rank. The paired-rank and matching tests
below impose additional properties of a common suffix.

## Recursing on formula depth

Represent a formula by the rows on which it gives the desired bit.
Let $C_d$ contain the inclusion-maximal such masks obtainable at
depth at most $d$. At depth zero use the wire columns and the two
constants. At each successive depth make AND and OR combinations
of two masks from the prior frontier, retain the prior masks, and
discard any mask contained in another. On positive rows an OR
takes the union and an AND takes the intersection. On negative rows
the operations are reversed. Both operations preserve mask
inclusion, so a discarded mask can always be replaced by a
retained superset in a larger formula. This proves the recursion
by induction and lets every formula with the same mask share one
entry.

The last two levels need smaller tables. For an OR at the root,
both children must already be correct on every negative row. A
penultimate OR can combine only children that each meet this
requirement. A penultimate AND can combine any two whose union
covers the negative rows, and then covers their intersection on
the positive rows. Store only the resulting positive masks. Two
of them must cover all positive rows. Swapping positive and
negative gives the same test for an AND at the root.

If the full mask is absent, the threshold needs more than $d$
layers regardless of how the suffix wires are matched. A limit on
the intermediate frontier returns an inconclusive result. Formula
success for every threshold alone gives no sorting completion,
since the different threshold formulas still need a common network.

## Coupling two ranks through the final comparator

With $t$ layers left, an output at threshold $k$ must be
paired in the final layer if a formula of depth $t-1$
cannot compute its bit. The normalized final layer pairs
only adjacent output ranks.

For a proposed final pair of thresholds $k,k+1$, both
inputs to the comparator must be zero at weight $k-1$
and one at weight $k+1$. At any cut row $x$ of weight $k$,
the two inputs must have opposite values. In particular,
there must be a depth-$(t-1)$ formula for each value of
$x$ under the same requirements at weights $k-1$ and
$k+1$. A single row on which one value is impossible
rules out the pair.

The [checker](rank_formula_bound.py) reuses the single-rank
formula test with one extra row at a time. The remaining
problem is a matching on the output rank path covering all
thresholds that require a final comparison. At each rank
either leave it idle when permitted or pair it with the
next rank across an allowed edge. This recursion proves
an exclusion when neither choice can cover the path.

On five wires, take the prefix below, with wire 0 the low
bit in each binary mask.

~~~text
0–1  2–3
0–2  3–4
0–1  2–3
~~~

In threshold order, the formulas are $x_1\lor x_4$,
$x_3\lor(x_1\land x_4)$, $(x_1\lor x_2)\land(x_3\land x_4)$,
$x_0\lor(x_1\land x_2)$, and $x_0\land x_2$. Thresholds
2, 3 and 4 require a final comparison because they have no
depth-one formula. The two possible partners of threshold 3
are both excluded.

| Proposed pair | Weight-middle row | Depth-one formulas consistent on the outer weights |
| --- | --- | --- |
| 2 and 3 | 18 | $x_3$ or $x_3\land x_4$, both zero on row 18 |
| 3 and 4 | 26 | $x_0\lor x_2$, zero on row 26 |

The paired test therefore needs at least three more layers
for this prefix, while each single-rank formula fits in two.
It also rederives the four-layer exclusions on all eight
eighteen-wire cut-six examples below. It leaves the two
cut-five images treated by the twelve- and thirteen-wire
signed proofs open. On 172 small cases checked by exhaustive
matching enumeration, it excluded all 130 without a suffix
and accepted all 42 with a suffix.

### Parity constraints on middle rows

For the same proposed final pair, label each middle row by
the first input of the comparator. The second input has the
complementary label. Two rows can have equal labels only if
both $00$ and $11$ are realizable by depth-$(t-1)$ formulas
under the outer-rank requirements. They can have unequal
labels only if both $01$ and $10$ are realizable.

Thus a rejected two-row formula query can impose equality or
inequality between the labels. An inconsistent cycle rules
out the final pair. If the equalities connect all middle
rows, the two input formulas must be constant there with
opposite values. They would then compute the two rank
thresholds individually one layer early. This rules out
the pair whenever either threshold requires a final gate.
The checker optionally tests a bounded number of row pairs
and keeps their relative labels with a disjoint-set data
structure.

The seven-wire prefix below needs four more layers by this
test. The test with one middle row at a time leaves a
three-layer completion possible.

~~~text
0–1  2–3  4–5
1–2  3–5  4–6
1–4  2–5  3–6
~~~

Threshold 4 requires a final gate. The proposed pair
$(4,5)$ already fails on row 120, whose weight is four
and whose label cannot be one. For the other proposed
pair $(3,4)$, the following assignments are impossible
under the outer-rank requirements.

| Middle rows | Rejected assignment | Forced relation |
| --- | --- | --- |
| 97 and 104 | $10$ | Equal |
| 104 and 112 | $00$ | Unequal |
| 112 and 97 | $01$ | Equal |

All three rows have weight three. The two equalities
contradict the inequality, so threshold 4 has no possible
final partner. A bounded check of the two eighteen-wire
cut-five controls still leaves five layers open.

### Spectral quotas for the same middle labels

Let $L,M,H$ be the cut rows of weights $k-1,k,k+1$ for
a proposed final pair. Let $B$ and $C$ be the Hamming-one
incidence matrices from $L$ to $M$ and from $M$ to $H$.
Partition $M$ by the value of the first comparator input.
For each class $W$ of that partition, the edge-count bound gives
$\|B[:,W]\|_2^2\le 2^{t-1}$ and
$\|C[W,:]\|_2^2\le 2^{t-1}$.
For the lower incidence use the comparator input that is one on
$W$. For the upper incidence use the input that is zero there.
They have the required common values on the outer rows.

For a nonnegative integer vector $b$ on an outer bucket,
give each middle row the weight $(\sum_{u\sim m} b_u)^2$.
Each class must have total weight at most $2^{t-1}\sum_u b_u^2$.
These integer quotas can be tested on the same labels as the
formula parity constraints. For a synthetic strict example,
take eight singleton lower rows, split their wires into
parts of sizes three and five, and take as middle rows the
15 pairs crossing the parts. Put 5 on each lower row of
degree five and 3 on each lower row of degree three.
Each middle row weighs 64, and at predecessor depth two each
class has capacity 480. Two classes can fit at most 14 such
rows. Exact single-rank formula search already detects this
synthetic obstruction.

The quotas gave no further exclusions on the 720-state cut-four
image, the 223-row support, or the two 385- and 405-state
cut-five controls below. On the cut-four image and the support,
even the full incidence matrices fit the quotas. On the cut-five
controls, every penultimate boundary still allowed by the
single-row and pairwise formula label checks had either vacuous
quotas or a feasible labeling.

## Covering the rank blocks of the last two layers

Partition the output thresholds into the singleton and
two-rank blocks of a normalized final matching. In a block
with first threshold $a$ and last threshold $b$, every
wire immediately before the final layer must be zero at
weight $a-1$ and one at weight $b$. A wire can be idle in
the penultimate layer only if a formula of depth $t-2$
can meet these two requirements.

In last-two-layer normal form, penultimate comparisons
join adjacent final blocks. [Normal form](three-layer-endings.md)

Consider adjacent blocks
$[a,b]$ and $[b+1,c]$ in increasing threshold order. A
penultimate comparison sends its maximum to the earlier
block and its minimum to the later block. Both inputs of
this comparison must be zero at weight $a-1$ and one at
weight $c$. At weight $b$ its maximum must be one and its
minimum zero. Thus each row of that weight must admit both
labels in depth-$t-2$ formulas under the two outer
requirements. One impossible label forbids all penultimate
comparisons across this block boundary.

The [rank path recursion](rank_formula_bound.py) chooses a
block size of one or two and records how many of the
block's wires are already used by comparisons to the
previous block. At an allowed boundary it can use any
number of available wires on each side, up to the smaller
capacity. A block whose wires cannot be idle must use all
its wires across its two boundaries. The recursion first
tries the penultimate conditions alone and adds the
depth-$t-1$ requirements of the final blocks if a path
survives. It explores block sizes and comparison counts
while the formula table shares queries across all
occurrences of the same boundary. If no path is possible,
there is no completion.

This test excludes five-layer completions of both the
385-state and the 405-state eighteen-wire cut-five
images treated by the
[twelve- and thirteen-wire signed proofs](r0381-third-cover.md#five-layer-exclusions-on-twelve-and-thirteen-wires).
Both exclusions use only depth-three formula queries.
The final-layer test alone leaves both open. At the
preceding cut, the common 720-state image still admits
a block path for six layers. The checker also reproduces
all eight cut-six exclusions below, accepts the known
eleven-layer sorter at cuts six through nine, and agrees
with exhaustive two-layer matching checks on 116 small
images at widths two through six.

### Complementary patterns on the whole middle weight

The single-row test gives each middle row both possible labels
in separate formula queries. The same two formulas must
give opposite values on **all** those rows at once. This
holds both immediately before a final pair and immediately
before a penultimate comparison across two final blocks.

Write $L,M,H$ for the lower, middle, and upper row sets
in the corresponding query. Compute the set of middle
patterns of formulas that are zero on $L$ and one on $H$.
The comparison is possible only if the set contains two
patterns whose XOR has a one at every position in $M$.
The claim applies at any width and formula depth. An
exclusion remains valid if the row sets are enlarged or
if the allowed leaf columns are restricted.

To compute the patterns at depth $d$, generate the
columns attainable through depth $d-1$. These start with
the input columns and the two constants. Each step keeps
the existing columns and adds the AND and OR of each
pair. A formula with an AND root can use only children
that are one throughout $H$. For each pattern on $M$,
keep the inclusion-minimal subsets of $L$ on which such
children are one. Two children give an accepted root
exactly when their retained subsets are disjoint. The
root's middle pattern is the intersection of theirs.
The OR case does the same calculation on complemented
columns, exchanging $L$ and $H$, and complements the
resulting middle pattern. If the work limit is reached,
the implementation uses the single-row checks. The
rank path recursion uses the joint test at formula
depths up to three and reuses results when the row masks
and leaf columns agree.

The [48 saved eighteen-wire cut-five controls](prefixes/symbeam_pb_d5.jsonl)
already have signed-slice proofs. The single-row rank
shape test independently excludes 30. Whole-bucket
complementarity excludes the remaining 18 without
choosing a sixth matching. The local formula routine
agrees with direct enumeration on 500 small Boolean
column problems. On 240 queries from random full
prefixes at widths two through five, every exclusion
agrees with exhaustive matching completion. The test
also keeps feasible full and partial shapes taken from
verified seventeen- and eighteen-wire sorters.

### Excluding a partial first matching

The same rank path can be tested before the first
remaining matching is fixed. For each chosen comparison,
put its minimum and maximum columns into the formula's
leaf set. For every free wire, put in its unchanged column
and all minimum and maximum columns from possible
comparisons with other free wires. A wire known to be idle
contributes only its unchanged column.

This set contains all actual columns after any extension
of the partial matching. Formula queries on a superset of
leaves can only be easier. Comparisons preserve weight,
so the queries use the rank buckets of the original image.
An exclusion with these leaves proves that none of the
extensions can reach a valid last two layers.

On the 720-state cut-four image of
[`n18-r0169/4667`](r0381-third-cover.md#five-layer-exclusions-on-twelve-and-thirteen-wires),
the [checker](rank_formula_bound.py) fixes just
`6–10 7–9 8–11 13–14 15–16` in layer five.
It permits all comparisons among the eight free wires
and still rules out the five-layer suffix. The certificate
covers 513 active extensions of this partial fifth. The
checker accepted 44 partial matchings taken from known
sorting continuations.

For reuse, keep only the rows needed by the failed formula
queries. Their union gives a
[223-state support](results/r0169-4667-partial-fifth-rank-support.json)
that the full rank path test also excludes. Any cut-four
image containing these rows inherits the same obstruction
for the specified five comparisons. Three recorded fourth
images of this fixed third contain the support and admit
the trigger, giving 1,539 active extensions in aggregate.
The earlier replay proofs already close all three fourths.

~~~sh
PYTHONPATH=d18-search:thin-layers python3 - <<'PY'
import json
from pathlib import Path
from rank_formula_bound import partial_first_rank_shape

record = json.loads(Path(
    'd18-search/results/r0169-4667-partial-fifth-rank-support.json'
).read_text())
assert partial_first_rank_shape(
    record['width'],
    record['support'],
    record['remaining_depth'],
    record['required_fifth'],
) is None
PY
~~~

The same leaf relaxation works for complementary
patterns. In the first saved cut-five control, remove
comparisons $0\mathbin{-}5$ and $12\mathbin{-}17$ from the
specified fifth, leaving six required comparisons.
The effective edge graph on the six free wires is
$K_{2,4}$ with parts $\{0,17\}$ and $\{4,5,12,13\}$.
It gives $1+8+12=21$ active extensions, according to
whether they add zero, one, or two comparisons. The
single-row rank path permits the partial matching.
The whole-bucket test excludes all 21 extensions
with one leaf set, and the fixed cut-five test
independently excludes each of their distinct images.

~~~sh
PYTHONPATH=d18-search:thin-layers python3 - <<'PY'
import json
from pathlib import Path
from fastcore import outputs
from rank_formula_bound import partial_first_rank_shape, two_layer_rank_shape

rows = [json.loads(line) for line in Path(
    'd18-search/prefixes/symbeam_pb_d5.jsonl'
).read_text().splitlines()]
images = [outputs(row['n'], row['layers']) for row in rows]
assert sum(two_layer_rank_shape(18, image, 5) is None for image in images) == 30
assert all(two_layer_rank_shape(18, image, 5, joint_middle=True) is None for image in images)
prefix = rows[0]['layers']
partial = [edge for edge in prefix[4] if edge not in ([0, 5], [12, 17])]
image = outputs(18, prefix[:4])
assert partial_first_rank_shape(18, image, 6, partial) is not None
assert partial_first_rank_shape(18, image, 6, partial, joint_middle=True) is None
PY
~~~

### Joining mate domains to one final matching

A fifth-layer catalogue can supply the possible mates of each
wire before listing any fifth matching. Build the leaf set
from these domains. A wire can supply its original column
when idleness is allowed, and an edge with reciprocal mate
options supplies its minimum and maximum columns. Any
matching consistent with the domains uses columns from this
set. An exclusion for the set therefore applies to the
whole family.

The earlier rank activity test supplies candidate final
matchings for the same domains. Each block chosen by the
formula path recursion intersects that candidate set with
the matchings that contain the block. The state carries this
intersection forward, so all blocks of an accepted path
can occur in one candidate final matching. The family
check tests the penultimate conditions on that path.

When whole-bucket enumeration reaches its work limit, every
label pattern it has already found still witnesses a valid
formula. Their union supplies the middle rows that can be
one, and the complement of their intersection supplies the
rows that can be zero. The checker calls the single-row
formula routine only for labels still missing. Any labels
left over when the family probe limit is exhausted keep the
path eligible.

On a sample of 64 projected fourths from partition `11067`
of `n18-r0169/8033`, the existing rank activity test leaves
final matchings on eight. The [formula-family archive](results/r0169-8033-mate-formulas.json)
excludes four of these fourths before enumerating fifths.
All four have the same nine final candidates in the rank
activity test.
The [partition replay](proof-reuse-review.md#replaying-fourteen-more-partitions-of-target-8033)
also covers these fourths using the standard suffix proof.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand python3 d18-search/rank_layer_projection.py \
  --formula-families d18-search/results/r0169-8033-mate-formulas.json
~~~

### Projecting formulas through two earlier matchings

The forward rank check can merge several histories into the
same second-layer event if they give the same output columns.
After the third-layer rank checks, recover the earlier
activities of each surviving second-layer event. For each
candidate final matching, pass the retained histories to the
first-two-matching covering test. An idle second-layer activity
requires its recorded first mate. A second-layer comparison
requires both recorded first mates. A true completion gives
covering matchings using these records, so this pass can
exclude a candidate and remove unsupported first mates.

Keep each output column of a surviving second-layer event
only for final matchings that also support the event's first
mates. These pools contain the columns at the second cut of
any real completion. The penultimate rank test can use them
as formula leaves, saving one level of formula construction
compared with using first-layer leaves. Finals with the same
pool share a formula test. The rank path choices still have
to belong to one final matching in that group.

With at least five layers remaining, the last two layers
can be saturated while leaving the first three matchings
unchanged. Adding a final comparison between adjacent idle
wires preserves sorted output. If the penultimate matching
already compares those two wires, remove its duplicate.
The remaining penultimate comparisons still join neighboring
final blocks. Two neighboring blocks cannot both retain an
idle penultimate port after saturation. Those ports would
already be ordered on every row, because each final block
keeps its values within the block, so their comparison
could be added without changing the image.
[Normalization proof](three-layer-endings.md#an-inversion-bound-with-three-layers-remaining)

The earlier rank activity test leaves 140 candidate pairs
of a fourth family and a final matching across the eight
surviving families in the partition `11067` sample.
The covering step reduces this to 32 pairs and excludes
five families. Saturation and the projected second-layer
formulas reduce it to seven pairs, all in one family.
The existing joint first-three-matching check rules out
those seven. The replay excludes all eight families
before listing fifth matchings. The test retains verified
sorting continuations on 17 and 18 wires and 72 small
sortable controls. [Eight replayable exclusions](results/r0169-8033-second-formula-families.json)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand python3 d18-search/rank_layer_projection.py \
  --formula-families d18-search/results/r0169-8033-second-formula-families.json
~~~

## Finite checks

At cut six of the following width-18 prefixes, the indicated
threshold needs at least five more layers. The output rank is
$18-k$ with zero-based wire numbering. The checker uses no
seventh-layer matching and no SAT solver.

| Saved network | Cut image size | Threshold $k$ |
| --- | ---: | ---: |
| dobbelaere18-78-11 | 243 | 7 |
| profile-probe18 | 192 | 9 |
| output-count-probe18 | 203 | 9 |
| combined-prefix-probe18 | 240 | 8 |
| cube-free-prefix-probe18 | 185 | 9 |
| pair-graph-probe | 177 | 10 |
| pair-graph-probe-vary-l2 | 192 | 9 |
| budget-counterexample18 | 202 | 10 |

These are fixed six-layer prefixes, with no additional exclusion
of a complete two-layer start. The depth recursion was also checked
against direct Boolean formula closure on 800 small instances.
