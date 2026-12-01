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
