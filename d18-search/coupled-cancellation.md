# Joint cancellation deadlines for binary inputs of different weights

Two rows being able to reach their sorted ranks separately does
not account for how their differences disappear. A comparison
can erase discrepancies only in opposite-sign pairs. The two
origins of each erased pair have to reach an entire common band
of output ranks. This gives a condition on the suffix without
fixing any of its matchings.

## Tracking differences between two rows

Take rows $x,y$ at a cut and suppose $|x|\le |y|$. Let $A=y\setminus x$
and $B=x\setminus y$. Write $q=|B|$, $\delta=|y|-|x|$, and let
$l=n-|y|$ and $h=n-|x|$ be their sorted zero counts.

Label every difference by its origin wire at the cut. A comparison
with one difference sends it to one output. With two differences
of the same sign, both survive. With opposite differences, the two
input pairs are $01$ and $10$, so both differences disappear.
No comparison creates differences. Once the rows sort, the
remaining $\delta$ differences all have origins in $A$ and land
one per rank in $[l,h)$. Exactly $q$ origins from each sign have
disappeared.

At a cancellation, the minimum output is zero in the heavier
row and the maximum output is one in the lighter row. They
respectively have a path to a rank below $l$ and to a rank at least
$h$. Both comparator inputs can structurally reach both ranks.
Remove redundant comparisons from a standard full sorter.
Its structural forward rank sets are then intervals by the
[rank-gap lemma](three-layer-endings.md#closing-gaps-between-reachable-output-ranks).
Hence every cancelled origin can reach every rank in $[l-1,h]$,
with both endpoints included.

Let $K$ be the set of cut wires that can reach this entire band.
All wires in $B$ must belong to $K$. Match the wires of $A$ to
$q$ cancellation slots and the $\delta$ distinct ranks in $[l,h)$.
A cancellation slot accepts any wire of $A\cap K$. A rank accepts
a wire that can reach it. This matching must exist. In particular,
counting the suitable forward origins in isolation can overstate
the capacity, since a survivor cannot also fill a cancellation slot.

For example, consider a four-wire ending whose penultimate pairs
are $(0,1),(2,3)$ and whose last pair is $(1,2)$. The row with a
one on wire 3 and the row with ones on wires 0 and 1 both satisfy
the separate rank-interval tests. Their sole wrong-direction
origin, wire 3, can reach the required band $[1,3]$. Neither
of the two forward origins can reach rank 3, so there is no
partner for that cancellation.

## Deadlines without fixing a suffix

With $t$ layers remaining, each structural cone contains at most
$2^t$ wires. If $q>0$, the rank band of each cancelled origin has
length $\delta+2$, which must be at most $2^t$. At every rank in
the band, its backward cone includes all $2q$ cancelled origins.
When $\delta>0$, each interior rank in $[l,h)$ also has the origin
of its surviving difference. Thus

$$
2q+\mathbf{1}_{\delta>0}\le 2^t.
$$

For two different weights, at most one cancellation can remain
with two layers left and none can remain with one layer left.
With three layers left, a gap of seven or more already forces
the two rows to be coordinatewise ordered. For equal weights
the corresponding one- and two-layer caps are one and two.

The [rank-cone subdivision rule](rank-cone-subdivision.md#layer-six-deadlines-on-the-d18-cover)
uses gaps of 14 and 15 to constrain layer six, and identifies
the last two layers' shape when both outer bands remain.

There is a common reference row on all two-layer D(18) starts.
Place $01$ on each first-layer pair and follow that row through
the second layer. At layer one, every admissible row is specified
by putting a plus on some minimum ports and a minus on some
maximum ports, using disjoint sets of first-pair indices. Along
the reference trace, each pure sign sorts on its own nine
logical tracks. Gates where the reference bits agree are the
comparisons in the corresponding nine-wire network. Gates where
they differ route the tracks and can cancel one mark of each
sign in a mixed row. The same cross comparisons must meet the
deadlines on every row of the full two-layer image.

For each normalized start, take the largest cancellation quota
over all rows of weight different from nine, relative to its
reference row at cut two. The quota counts cancellations that
must occur after layer two and by the listed layer in a depth-ten
completion. The maximizing row may change between deadlines.

| Deadline | Largest quota | Starts |
| --- | ---: | ---: |
| Layer 7 | 0 | 4 |
| Layer 7 | 1 | 407 |
| Layer 8 | 2 | 4 |
| Layer 8 | 3 | 407 |
| Layer 9 | 3 | 10 |
| Layer 9 | 4 | 401 |

The replay checks 5,007 accepting pairs from the last one, two
and three layers of the eleven-layer control, and verifies the
four-wire separation above. It computes the quotas directly
from all 411 two-layer images. These are simultaneous necessary
conditions on a completion. A contradiction that uses them to
exclude a complete start remains open.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3.12 d18-search/coupled_cancellation.py
~~~
