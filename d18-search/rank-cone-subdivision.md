# Subdividing full rank cones

A cut with $t$ layers left can use the multiplicities and wire
positions of its full rank intervals to rule out every ending.
The rule recursively halves the intervals and checks their
capacity at each cut. It does not choose any ending matchings.

## The subdivision rule

Remove redundant comparisons from a standard full sorter. Its
structural forward rank sets are intervals by the
[rank-gap lemma](three-layer-endings.md#closing-gaps-between-reachable-output-ranks).
A wire that is known to attain $2^t$ ranks must therefore reach
exactly its known interval $I$. It must compare in the next layer.
Both inputs of that comparison have the same structural cone.
The two outputs reach at most $2^{t-1}$ ranks apiece, so their
intervals are the disjoint lower and upper halves of $I$.

Suppose $m(I)$ wires at the cut need this same full interval.
Let $m_L(I)$ and $m_R(I)$ count the required wires whose physical
positions are known in its left and right halves. A wire's cone
contains its own index via the straight path. Each comparison
creating $I$ must therefore use one physical port in each half.
The number of such comparisons is at least

$$
g(I)=\max\bigl(\lceil m(I)/2\rceil, m_L(I), m_R(I)\bigr).
$$

Each comparison contributes one distinct wire to each child
interval in the next cut. Sum these contributions when different
parents have the same child. A known location remains known and
belongs to the child interval containing that wire. Apply the same
rule to the child multiplicities with one fewer remaining layer.
At every cut, each final rank can be reached from at most $2^t$
current wires when $t$ layers remain. Overloading any rank gives
a contradiction. At the output cut, two demands for the same
singleton rank already contradict its one available wire.

The ten-wire control in the replay has five layers and passes
the separate interval-width, rank-degree, and odd-intersection
tests with three layers left. Wire 5 needs $[0,7]$ and wires 6
and 7 both need $[2,9]$. The latter wires are on the same side of
their midpoint, so they need two comparisons. One subdivision
requires at least one copy of $[4,7]$ and two of $[6,9]$.
Subdividing again gives three demands for $[6,7]$ and one layer
left. No output at rank 6 can have three origins in one layer.

## Cancellations that force a mate

With $t$ layers left, take two unequal-weight rows whose weight
gap is $2^t-2$. Every cancellation between them spans all $2^t$
ranks of its band. It must therefore happen in the next matching.
Each wrong-direction wire in this row pair must have a mate
with a forward difference in the opposite half of the band.
The mate's known rank interval must fit inside the band, since
the two inputs of a comparison reach the same ranks. Intersect
these allowed mate sets over all pairs requiring a cancellation
at the same wire. The resulting graph must admit one matching
covering every required wire.

The six-wire control passes subdivision with two layers left.
The rows with one-sets $\{3,5\}$ and $\{0,2,4,5\}$ force wire 3
to compare with wire 2. The rows with one-sets $\{4,5\}$ and
$\{0,2,3,5\}$ force wire 4 to compare with wire 2. In each case,
the band is $[1,4]$, and only wire 2 among the forward differences
is in the opposite half. No first matching can serve both rows.

## Layer-six deadlines on the D(18) cover

For two cut rows of weights $k$ and $k+\delta$, a wrong-direction
difference is a wire that is one in the lighter row and zero in
the heavier. The [cancellation lemma](coupled-cancellation.md)
requires each cancelled origin to reach the entire interval
$[18-k-\delta-1,18-k]$. This interval has $\delta+2$ ranks.
With four layers left at cut six, a difference across a gap of
15 is already too wide. All those row pairs must be comparable
by cut six in any depth-ten completion.

A gap of 14 gives an interval of size 16. An unresolved
wrong-direction difference at cut six forces this exact full
cone. The three possible weight pairs $(1,15)$, $(2,16)$,
$(3,17)$ give $[2,17]$, $[1,16]$, $[0,15]$ respectively. The
middle interval overlaps either outer interval in 15 ranks.
Subdivision forces each interval to be tiled by adjacent final
pairs, so the middle interval cannot coexist with either outer
one. By cut six, either every $(2,16)$ row pair is comparable
or every row pair in both outer families is comparable.

If both outer intervals are still needed, subdivision fixes the
ending's shape. The final matching pairs all 18 wires in the
standard adjacent tiling. At cut eight the required length-four
intervals start at $0,2,4,6,8,10,12,14$. Each needs one
penultimate comparison between its two final blocks. The eight
bridges therefore make the penultimate and final matchings one
alternating path. This deduction leaves the bridge ports free.

These premises can be detected from the two-layer certificate
sizes alone. If a wire needs at least $a$ ones to be one and at
least $b$ zeros to be zero, the row family at weights $k,m$
has a wrong-direction difference on that wire exactly when
$a\le k$ and $b\le18-m$. Monotonicity lets a minimum witness be
extended to the specified weight. The first matching is perfect.
Every wire it prepares has $a+b=3$. A second comparison joins
independent first-pair inputs and produces $a+b\ge4$ at both
outputs, so a gap of 15 appears exactly when a second-layer
wire is idle.

The verified cover has **298 starts** with a gap of 15 and
**403 starts** with all three gap-14 families. The remaining
eight have both outer families and an empty middle family.
These conditions hold before any of the eight later matchings
are chosen. Complete D(18) exclusions remain open.

## A common extension meets the wide deadlines

On six wires, apply $(0,5),(1,3),(2,4)$, then $(1,2),(3,4)$,
then $(0,3),(2,5)$. All six attainable-rank intervals have
length three, so each wire has $a+b=6+2-3=5$ on the full
six-wire input cube. Use three independent copies of this
preparation in layers three through five. Each copy's local
certificate sizes are also valid on the full eighteen-wire
cube, since its wire values are independent of the other
two blocks. Restricting its inputs to any two-layer image can
only increase the minimum certificate sizes.

This common extension resolves all gaps of 14 and 15 by
layer five on every start. The deadline alone therefore
leaves all starts open. A contradiction using this deadline
needs to couple it with another requirement of the suffix.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3.12 d18-search/rank_cone_subdivision.py
~~~
