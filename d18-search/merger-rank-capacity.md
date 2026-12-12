# Rank-capacity bounds for merging sorted runs

For every integer $d\ge2$, merging three or more nonempty sorted
runs of total length $2^d-1$ or $2^d$ takes at least $d+1$
comparator layers. The proof uses the same rank-capacity inequality
for all run lengths.

## First-layer rank capacity

Let $r$ be the total length and $t=2^{d-1}$. After the first
layer, one wire can reach at most $t$ output positions. An entry
from a run of length $a$ can attain $r-a+1$ ranks at the input,
so it must be compared in the first layer if $a\le r-t$.

Suppose a first comparator joins entry $i$ of a run of length
$a$ to entry $j$ of a run of length $b$, with indices and ranks
starting at zero. Write $c=r-a-b$. Its minimum attains ranks
from $\min(i,j)$ through $i+j+c$. Its maximum attains ranks
from $i+j+1$ through $\max(i+r-a,j+r-b)$.
Put all other runs before both compared entries to attain the
greatest minimum rank, or after both to attain the least maximum
rank. The other two endpoints come from putting a whole run
first, or all but the chosen run first. Adjacent exchanges between
runs connect the interleavings and change an output rank by at
most one, giving all intermediate ranks.

Both intervals must have length at most $t$. In particular,
entry $i$ can compare with the run of length $b$ only if

$$
r-b-t\le i\le t-c-1.
$$

## The uniform obstruction

Write $r=2t-q$, where $q\in\{0,1\}$. If all runs have size
at most $r-t$, every wire needs a comparison. For $q=1$, the
total number of wires is odd. For $q=0$, the first entry of a
largest run needs another run of size at least $t$. The largest
run would then also have size at least $t$, leaving no room for
a third run.

Otherwise, a largest run $A$ has size at least $t$. Write $s$
for the sum of the other run lengths. Every entry outside $A$
must compare in the first layer. A comparison between two runs
outside $A$ would have $c\ge t$, making the minimum's rank
interval too long. All $s$ entries must therefore compare into
$A$.

The possible partner intervals in $A$ are nested as the other
run's length increases. Their union is the interval for the largest
other run, of length $b\le s-1$. Its size is at most
$\max(0,q-s+2b)$, even before clipping to $A$.
This is at most $s-1$. A matching needs $s$ distinct partners
and therefore cannot be the first layer.

At these same widths, if exactly two runs remain, every entry in
the shorter run must compare into the larger one. The common
eligible interval in the larger contains exactly $b$ positions
at $r=2^d$, where $b$ is the shorter length. All those positions
must be used. At $r=2^d-1$ there is at most one spare position.
For other widths, the same nested intervals give a Hall inequality
for each group of shorter runs with length at most $b$, whenever
the largest run has length at least $t$.

## Nested rank intervals for many runs

Put $\ell=r-t$. The two rank bounds for comparing entries $i,j$
of runs of lengths $a,b$ reduce to

$$
\max(i,j)\le a+b-\ell-1,\qquad
i\ge\ell-b,\qquad j\ge\ell-a.
$$

After clipping to the runs, the legal pairs are exactly the
product of two intervals. The interval in the run of length
$a$ is obtained by trimming $\max(0,\ell-b)$ entries from each
end. The intervals are nested by the size of the partner run.
Thus the first-layer rank conditions can be expressed just in
terms of the number of comparisons between each pair of runs.
For each run and each bound $b$, the comparisons to runs of
size at most $b$ must fit in the interval for partner size $b$.
Every run of length at most $\ell$ must use all its entries.
These conditions suffice for realizing the chosen counts in
the rank graph. Assign distinct endpoints within each run
starting with its smallest partner interval, then pair the
assigned endpoints between runs. Each such pair is legal
by the product property.

The [checker](merger_rank_capacity.py) uses a cheaper Hall
consequence before any such assignment. For each group of
mandatory runs of size at most $b$, count its possible distinct
partners. In each destination run the largest other run in the
group gives the whole union of eligible positions, provided
both intervals are nonempty. It also checks that each
mandatory run can compare its endpoints. The first-layer
graph in [the interval descent](merger_interval_descent.py)
now uses the same intervals. Its edges and required wires
agree with direct rank calculations on 305 run families.

### A wider parameter range

Write $r=2t-q$ with $q\ge0$ and let $g\ge3$ be the number
of runs. Put $h=\max(0,q-g+2)$. If

$$
\ell\ge2,\qquad q<2(g-2),\qquad
h\le\ell-2,\qquad 3h\le\ell+1,
$$

then the first-layer rank conditions are impossible. In
particular, for $t+2\le r\le2t$, at least
$\max(3,2t-r+2)$ runs require $d+1$ layers. The wider
conditions also exclude seven runs on 24 wires in five
layers.

Call a run long if its length is at least $\ell$.
Three long runs would use at least $3\ell+g-3$ wires,
more than $r=2\ell+q$. If there are two long runs then
each has length at most $\ell+h\le2\ell-2$. The other
$g-2$ runs have at most $q<2(g-2)$ wires between them,
so one is a singleton. Its only possible partners are in
long runs, where its interval trims $\ell-1$ entries off
each end and is empty. With zero long runs an endpoint of
any mandatory run has no partner of sufficient length.
If the unique long run has length $\ell$, its own endpoints
have the same problem. Thus there is exactly one long run
and its length is at least $\ell+1$.

Take two runs outside it, of sizes $a,b<\ell$. The long run
and the other $g-3$ nonempty runs leave $a+b\le\ell+h$.
For both partner intervals to be nonempty we need
$a+b+\min(a,b)\ge2\ell+1$. In fact,
$a+b+\min(a,b)\le3(\ell+h)/2<2\ell+1$.
All $s$ outside entries therefore need partners in the
long run. The largest outside size $b$ is at most $s-g+2$.
The union of partner intervals has at most
$\max(0,q-s+2b)<s$ entries. This proves the obstruction
by the matching requirement.

## Crossing quotas from two layers

Consider merging two sorted runs of lengths $a\ge b$ in
$d+1$ layers. Put $t=2^{d-1}$ and $q=a+b-2t>0$. A value
leaving the first layer can reach at most $2t$ output ranks.
A value leaving the second can reach at most $t$. If
$a\ge2t$, every entry in the shorter run requires a crossing
in the first layer by the first-layer rank bound.

For $a<2t$, the first matching needs at least

$$
\max\left(\left\lceil\frac q2\right\rceil,
           q-\max(0,b-2(a-t+1))\right)
$$

crossings. When $b\ge t$, it also needs at least
$\lceil2q/3\rceil$ crossings. In particular, **an 18-value
merger of two runs of size at least two needs at least two
crossings in its first layer when five layers suffice**.
For $t=8$ and $q=2$, the shorter lengths up to seven make
$b-2(a-t+1)\le0$. The two larger shapes have $b\ge t$.

### Which first-crossing outputs can help

Write $A_i,B_j$ for the two entries of a first crossing,
with indices starting at zero. Comparisons within either
run in the first matching are deterministic on the sorted
run product. A run entry that misses every crossing keeps
its original local rank. In the second matching a pair of
unchanged entries from opposite runs can send each output
to at most $t$ ranks only when its $A$ index lies in
$[a-t,t-1]$ and its $B$ index in $[b-t,t-1]$, by the
[two-run intervals](two-run-connectivity.md#first-comparison-in-a-two-run-merger).

Consider the minimum of $A_i,B_j$ comparing in the second
layer to an unchanged $B_k$. It can help $B_k$ only for
$k<j$. Otherwise the comparison leaves the $B_k$ value on
one output, with its full $a+1>t$ ranks. For $k<j$, the two
outputs are $\min(A_i,B_k)$ and
$\max(B_k,\min(A_i,B_j))$. The minimum can finish with
rank at most $k$ or with rank $i+k$, forcing $i\le t-1$.
The other output can finish with ranks $a+k$, $i+k+1$,
and $j$. Put all of $A$ before $B_k$ for the first.
Put the first $i$ entries of $A$ and first $k+1$
entries of $B$ before $A_i$, and $B_j$ after it, for the
second. Put the whole of $B$ before $A_i$ for the third.
Interleavings give every rank between the attained endpoints.
The same $t$-rank capacity now forces $i\ge a-t$ and
$j-k\ge a-t+1$.

Reversing both run orders gives the dual for the maximum.
It can help an unchanged $B_k$ only for
$k-j\ge a-t+1$, and again requires $i\in[a-t,t-1]$.
Thus either output can help the shorter run only if its
original $A$ endpoint was in the ordinary partner interval.
Both outputs can help only if the original $B$ endpoint
was at least $a-t+1$ places from either end.

### Counting the second-layer partners

Let $g$ be the number of first crossings. The $b-g$
unchanged shorter-run entries each need a second-layer
comparison. An unchanged partner from $A$ needs one of
the $2t-a=b-q$ ordinary partner positions. A first
crossing can instead supply one or two partners through
its outputs, but it consumes an ordinary partner position
whenever either output helps $B$. Thus only crossings
whose two outputs both help can increase the supply above
$b-q$. At most $\min(g,\max(0,b-2(a-t+1)))$ crossings
can do this. Comparing supply with demand gives the two
claimed bounds.

If $b\ge t$, all unchanged entries of both runs require
second-layer comparisons. The two ordinary partner
intervals exclude a total of $2q$ original positions.
Any unchanged entry at an excluded position needs one
of the first-crossing outputs. A first crossing can
consume zero, one or two excluded positions. If it
consumes two, neither output can help an unchanged
entry from either run, by the endpoint condition in
both directions. If it consumes at most one, it can
help at most two more entries. Each first crossing thus
accounts for at most three excluded positions in total,
giving $2q\le3g$.

### Consequences for connected cut images

At cut five in D(18), restrict the inputs to be sorted
within each of two interaction components. Their cut image
contains an independent sorted run from each component,
regardless of the internal sorting already done. Layer six
must compare across the two components at least twice
if both sizes are at least two. This excludes a cut-six
prefix connected by just one such comparison. The same
rule applies when the sole bridge can be put last by
commuting disjoint comparisons in the prefix.

More generally, the four-layer suffix is impossible
whenever a cut-six image contains a copy of the product
of the two sorted runs after one crossing. The
[transport of row supports](stationary-rank-prefix.md#rank-tests-on-subsets-and-relabelled-images)
permits an arbitrary fixed placement. This gives a family
of hard connected supports, since the cross comparison
between the independent runs is effective.

For each bipartition of the components of a two-layer start,
place the two sorted runs in the two groups. The
[effective trace](effective-rank-prefix.py) follows that
placement through later comparisons. If it has seen at most
one comparison that changes its rows by cut five, layer six
must supply the rest of the quota of two. The two-run
certificate only needs the total effective count. The first
effective comparison is the one bridge, and a later
effective comparison may be within either original group.
The full interaction graph can already be connected.

The 411-start cover gives 794 such placements across 324
starts. As a connected control, take `n18-r0000` and the
split of labels 0 through 5 from labels 6 through 17.
Append the following three layers. The last two use the
same matching.

~~~text
0–1 3–11 4–5 6–7 8–13 9–12 10–14 15–16
0–1 2–11 3–12 4–5 6–7 8–9 10–14 15–16
0–1 2–11 3–12 4–5 6–7 8–9 10–14 15–16
~~~

The full interaction graph is connected at cut five.
Only $(3,11)$ changes the placed sorted product. The next
layer must still change it before the four-layer suffix.
On the 48 archived cut-five controls every placed two-run
support had already received at least two effective
comparisons.

The [checker](merger_rank_capacity.py) adds the full-width
quota to the next matching's crossing requirements or tests
the last comparison layer of a supplied prefix. The same
quota can be generated on selected signed widths by passing
them to `first_crossing_cuts`. A finite control checked
3,285 first matchings below their quotas by building the
second-layer rank graph, with no following matching in that
graph. A six-wire positive control merges a singleton
with a sorted five in three layers and uses one first
crossing, attaining its quota.

### Sorting a mixed triple can still leave too much work

Put $t=2^{d-1}$ and suppose $d$ layers remain. Start with
two sorted runs on $2t+2$ wires. Sort any triple containing
entries of both runs, leaving all other values in place.
For lengths $(t+1,t+1)$, the resulting image still needs
more than $d$ layers. For lengths $(t+2,t)$, the same holds
unless the triple has two entries from the shorter run and
the longer entry has local rank $1$ or $t$.

Every unchanged entry in either shape needs a comparison in
the first remaining layer, since its attainable ranks number
more than $t$. An unchanged entry outside its ordinary
partner interval $[a-t,t-1]$ or $[b-t,t-1]$ can only
compare with a triple output. Write the three sorted outputs
as $z_0,z_1,z_2$.

For the equal shape, let the triple contain $A_i,A_l,B_j$,
where $i<l$. Placing all of $B$ before $A$ makes the
triple $(B_j,A_i,A_l)$. Placing $A$ before $B$ makes it
$(A_i,A_l,B_j)$. From these two interleavings, an
unchanged $A_0$ needs $z_0$ and an unchanged $A_t$
needs $z_2$. Otherwise their comparison has a minimum
attaining both rank $0$ and a rank at least $t$, or a
maximum attaining both rank $2t+1$ and a rank at most
$t+1$, respectively. Similarly, an unchanged $B_0$ can
only use $z_0$ or $z_1$, and an unchanged $B_t$ can
only use $z_1$ or $z_2$.

If $B_j$ is extreme, neither $z_0=\min(A_i,B_j)$ nor
$z_2=\max(A_l,B_j)$ can help an unchanged extreme of
$A$, by the [first-crossing endpoint condition](#which-first-crossing-outputs-can-help)
with the run names exchanged. Both $A$ extremes must then
be selected. In that case $z_1$ cannot help the remaining
$B$ extreme in the two interleavings above, and the
corresponding $z_0$ or $z_2$ has an extreme $A$ pivot.
If $B_j$ is interior, both $B$ extremes remain. Selecting
neither $A$ extreme leaves four demands for three outputs.
Selecting both leaves $B_0$ and $B_t$ with no partners,
since $z_1$ fails in the extremal interleavings and
$z_0,z_2$ use extreme $A$ pivots. If only $A_0$ is
selected, $A_t$ needs $z_2$, $B_0$ cannot use $z_0$,
and both $B$ extremes need $z_1$. Reflecting the ranks
covers selection of $A_t$ alone.

For the unequal shape, let $A$ be the longer run. Four of
its positions lie outside the ordinary partner interval
$[2,t-1]$. If the triple selects two $A$ entries, let $s$
count how many of those two are outside the interval.
There are $4-s$ unchanged outsiders in $A$ and $t-1$
unchanged entries in $B$. Only $t-4+s$ ordinary partners
in $A$ remain. The triple outputs must therefore
serve at least $(4-s)+(3-s)$ distinct unchanged entries,
forcing $s=2$. Both $z_0$ and $z_2$ use outside $A$
pivots, so neither can help $B$. To help the two unchanged
$A$ outsiders, $z_0$ needs one below the lower selected
$A$ pivot and $z_2$ needs one above the higher one. The
selected $A$ entries must thus be $A_1,A_t$. The middle
output clamps $B_j$ to $[A_1,A_t]$. For $k<j$, its
comparison with $B_k$ has minimum $\min(A_t,B_k)$.
For $k>j$, the maximum is $\max(A_1,B_k)$. Both
violate the ordinary $A$ partner interval. This leaves
no triple output for $B$.

If the unequal triple selects only one $A$ entry, it
must select an outsider to leave at most three unchanged
outsiders. All three triple outputs must help $A$.
The minimum needs an $A$ entry below the selected one,
and the maximum needs one above it. The only outside
$A$ ranks satisfying both requirements are $1$ and $t$.

On a placed two-run product, any two effective comparisons
sharing a label and using only three labels fully sort
those three values. Two of the selected labels are
already ordered within their run. The singleton is at
one end of the three canonical labels. Comparing it with
either member of the ordered pair leaves just one effective
comparison on the three labels, and that comparison
finishes the triple. Thus on a forbidden triple the
preparation needs an effective comparison reaching another
label before the $d$-layer suffix. The checker can require
this at the next matching as soon as the trace is confined
to the triple, including when the actual interaction graph
is connected.

At width eighteen this adds a rule for the $10+8$ placements
of 175 starts and for any $9+9$ support. The perfect first
matching prevents a $9+9$ component bipartition of the
stored two-layer starts. For example, append the following
three layers to `n18-r0000`.

~~~text
0–10 3–8 12–15
1–10 4–9 13–16
3–8 12–15
~~~

The full cut-five graph is connected. Every two-run
placement meets the earlier two-effective-comparison count.
On the $10+8$ split of wires 0 through 9 from the others,
the only two effective comparisons are $(0,10)$ and
$(1,10)$. Layer six must reach outside those three labels.
Direct rank graphs for the first remaining layer verify
all 2,130 forbidden triples at widths six, ten and eighteen.

## Partner requirements for entries that survived preparation

Start with sorted runs $A,B$ of lengths $a,b$. Apply an
arbitrary preparation to them, tracking labels and effective
comparisons as in the [support trace](effective-rank-prefix.py).
Suppose a particular entry $B_k$ survives on one wire, with
its original value on every input of this support. If it
can reach at most $t$ ranks after the next comparison layer
and $a\ge t$, it must compare in that layer. Its original
rank span is $a+1$. The following test constrains the partner
even when the prepared support is connected.

### Two rows identify the possible partners

Use the threshold rows with $i$ zeros in $A$ and $k$ zeros
in $B$. In these rows $B_k=1$. Changing to $k+1$ zeros
in $B$ changes only $B_k$ at the input. At the prepared cut,
monotonicity and conservation of weight allow only one bit
to change, and it is on the unchanged entry's wire.

As $i$ increases, any other prepared wire switches from one
to zero at most once. If it never switches, its value has
the same order relative to $B_k$ in every real interleaving.
Indeed the threshold just below and just above $B_k$ gives
the two rows with $k$ and $k+1$ zeros in $B$ for the same
$i$. A comparison would then keep $B_k$ on one output
throughout and leave that output with too many ranks.

Otherwise let the switch be from $i$ to $i+1$ zeros in
$A$. The comparator minimum can attain a rank at least
$i+k$, using the row with $i+k$ zeros where both entries
are one. It also attains a rank at most $k$, since
$B_k$ can be the first entry of $B$ following only its
own predecessors. The comparator maximum can attain a
rank at least $a+k$, from putting all of $A$ first.
It can also attain a rank at most $i+k+1$, using the row
with $i+1$ zeros in $A$ and $k+1$ in $B$, where both
entries are zero. The two rank spans can fit in $t$
positions only when

$$
a-t\le i\le t-1.
$$

Thus any partner wire must differ between just two prepared
rows, with $a-t$ and $t$ zeros in $A$, both with $k$ zeros
in $B$. These rows suffice to test the necessary condition.
The partner set is empty when $a\ge2t$. Otherwise it has
exactly $s=2t-a$ wires, because the two rows are comparable
and preserve their input weight difference. Apply the dual
argument with the roles of the two runs exchanged.

### Consecutive unchanged ranks share their partners

Moving from $k$ to $k+1$ changes one input bit in each
of the two rows. Each corresponding prepared row can
change at only one wire. The possible partner set can
therefore exchange at most one wire. If $B_k$ is unchanged,
both changes are on its own wire and the possible partner
set stays exactly the same.

In a consecutive interval of the shorter run, let $u$
entries be unchanged and $v$ entries have participated in
effective comparisons. All $u$ require distinct partners.
The union of their partner sets has at most $s+v$ wires.
Consequently $u-v\le s$, with $s=\max(0,2t-a)$. In
particular, every interval of $s+1$ labels needs an effective
comparison before the suffix cut. At width eighteen and
$t=8$, this requires using both short-run labels on every
$16+2$ placement. On a $15+3$ placement, each consecutive
pair of short-run ranks needs an effective comparison.
This requirement applies also when earlier effective
comparisons have connected the support.

A second constraint uses forward reachability. The pair
of original rows differs only on the central band
$[a-t,t-1]$ of $A$. Deterministic comparisons simply
transport labels. An effective comparison touching the
reachable set can add its other endpoint to the set.
No tag can appear outside that reach, in any of the
probes. Thus the reachable set must have at least as
many wires as the unchanged entries requiring partners.
With one preparation matching still to choose, each
effective edge can reduce the deficit by touching a
required entry or extending the reachable set by one.
This yields a crossing requirement before the matching
is chosen.

For example, take zero-based row 2 of the
[saved four-layer prefixes](prefixes/symbeam_pb_d4.jsonl).
Its $12+6$ support is unchanged at cut four. Append
$(8,16)$ in layer five and $(8,15)$ in layer six.
The preparation has two effective comparisons and
touches both required rank windows, but five unchanged
short-run ranks still need partners. The comparisons
leave the partner reach confined to the four central
long-run ranks, ruling out all seventh matchings.

### Testing one matching before choosing the next

The [projection checker](two_run_rank_projection.py)
caches the two rows for each surviving label. A possible
first activity determines whether the label still
survives and, if so, its new position. At every possible
partner, the partner's own first activity determines its
bit in both rows. Reject a first activity if its surviving
label has no next partner that distinguishes **all** the
required row pairs under one compatible first activity.
Iterate until stable. Given a complete first matching,
intersect the resulting domains and require one common
matching covering the compulsory entries.

This strengthens the effective count on some images
with two disjoint comparisons. For example, a $10+8$
run product after $(A_0,B_0),(A_2,B_1)$ satisfies the
rank windows and the forward supply counts. The shared
partner test excludes it. A placement that has reached
this image by cut five needs another effective comparison
before the four-layer suffix. The same test excludes
1,608 of 2,520 two-crossing matchings at $10+8$ and
1,414 of 2,592 at $9+9$, without enumerating the next
matching. It accepts the actual layers of prepared
two-run mergers at widths six, ten and eighteen.

On the 48 archived cut-five controls, the test supplied
partner requirements but gave no exclusion in the pilot
of 14,399 sixth matchings. The archived controls also
already meet the new effective comparison scopes at
cut five. Eight archived cut-four prefixes still have
the two $12+6$ rank windows to meet across layers five
and six.

## Two components at power-of-two width

Suppose an arbitrary-input prefix leaves two independent
components of sizes $a\ge b$ with $a+b=2^d$, and $d\ge2$
layers remain. Put $t=2^{d-1}$. In the first suffix layer,
every wire of the shorter component must compare with a wire
of the larger component. Those $b$ partners are exactly the
larger component's wires at indices $a-t,\ldots,t-1$ in
its sorted output. Moreover, on **every** output of its
prefix, those wires carry exactly the local ranks
$a-t,\ldots,t-1$. Ranks may otherwise vary within this block.

Use the sorted output of each component as the reference
placement. The component transfer allows these placements
simultaneously. On the product of the two sorted runs, a
shorter-run value can end in $a+1>t$ positions, so it needs a
crossing comparison. An internal comparison routes the
two sorted-run values deterministically and leaves the same
rank demand on its outputs. The eligible partner interval in the
larger run is $[a-t,t-1]$ by first-layer rank capacity.
It contains exactly $b$ positions.

Now fix one comparison to a shorter-run wire of local rank
$j$ on sorted outputs, and use any attainable local rank
$i$ of its longer-run partner. We can realize the latter
component output and a sorted shorter component independently,
then interleave their ranks arbitrarily by order-preserving
changes to the input values. The minimum of the comparison
attains both $\min(i,j)$ and $i+j$. The maximum attains
both $i+j+1$ and at least $j+a$. Each of their attainable-rank
intervals is attained by interleaving the two local orders,
as in the [two-run rank bound](two-run-connectivity.md#first-comparison-in-a-two-run-merger),
and has length at most $t$. Thus
$i\le t-1$ and $i\ge a-t$. Since there are $b$ partner
wires and exactly $b$ possible ranks for them, they hold
the entire claimed rank block on every input.

For a singleton shorter component, its partner must carry the
median of the other $2^d-1$ inputs. The
[strict formula bound](rank-formula-bound.md#strict-leaf-bound-at-power-of-two-rank-parameters)
requires at least $2d-1$ layers to produce that median.
Consequently, **on $2^d$ reals with $d$ layers left, an
earlier cut than $2d-1$ cannot have a singleton interaction
component**. Three or more components are already excluded
by the uniform merger bound. This holds after any signed
restriction because the two components still have independent
arbitrary real inputs.

### Reducing a small component to a singleton

Consider two independent components of sizes $a\ge b$ on
$2^d+q$ wires just before a matching, with $d$ layers
remaining after that matching. Suppose the cut after the
matching is earlier than layer $2d-1$ and $b\le q+1$.
**Every wire of the shorter component needs a comparison
with the larger component in this matching.** Each longer
partner must avoid the lowest and highest $q-b+1$ local
ranks on every input of its component.

Choose any output position of the shorter component and
take a distinct-valued input. Replace its lower input
values by low sentinels and its higher ones by high
sentinels. Min and max commute with this monotone collapse,
so the chosen position is the only real in that component.
This uses $b-1$ sentinels. Use another $q-b+1$ in the
larger component, leaving $2^d$ reals. If the chosen wire
does not compare outside its group, the singleton survives
the matching. This contradicts the saturated singleton
deadline. If its larger partner can attain an excluded
rank, choose a realization and collapse the lowest or
highest $q-b+1$ inputs to sentinels. That partner becomes
a sentinel and again the singleton survives.

For D(18) at cut five this requires three crossings on a
$15+3$ split. The partners in a $16+2$ split must avoid
the local minimum and maximum. The lone partner on a
$17+1$ split must avoid the lowest two and highest two
local ranks. The checker computes these rank exclusions by
routing sentinels in the larger component, without
enumerating its real inputs.

### Two new contacts after a delayed pair crossing

Let $t=2^d$ with $d\ge2$. Take a sorting network on $2t+1$ wires
whose first $h\le2d-1$ layers leave a sorted pair isolated and
whose suffix has $d+2$ layers. In the first suffix matching each
port of the pair must compare with an ordinary wire. In the
second suffix matching, **each of those two crossing comparisons
must send at least one output into a comparison with a wire
outside their four outputs**.

Write $x\le y$ for the pair and $p,q$ for their first ordinary
partners. Fixing one of the pair's inputs to the appropriate
extreme leaves a singleton among $2t$ reals. If the surviving
wire misses the first suffix matching, it stays isolated with
$d+1$ layers left. That would require the median of $2t-1$
ordinary inputs after at most $h+1\le2d$ layers. The strict
median bound requires $2d+1$. This proves the two first crossings.

Write $P_-,P_+$ for the minimum and maximum of $x,p$, and
$Q_-,Q_+$ for those of $y,q$. In a singleton restriction, a
first-crossing output that does not compare with a new real
in the second matching can carry the singleton to at most $t$
final ranks. This includes comparing with a sentinel or comparing
the two already ordered outputs of its own crossing. For an
unbranched minimum output this requires the ordinary pivot always
to have local rank at most $t-1$. For an unbranched maximum output
its pivot must always have local rank at least $t-1$. Indeed, for
pivot rank $j$ the singleton can take ranks $0,\ldots,j$ at the
minimum output and $j+1,\ldots,2t-1$ at the maximum output.
Both outputs cannot go unbranched, as that would require an
exact median after $h$ layers.

Suppose neither output of the $q$ crossing compares with a wire
outside the four. Fix $x$ low. Then $P_-$ is a sentinel and the
only available new real partner for the $q$ crossing is $P_+$.
It must compare with one of $Q_-,Q_+$.

* If it compares with $Q_-$, the $Q_+$ branch is unbranched, so
  $q$ always has local rank at least $t-1$. In the full network
  the minimum of $P_+,Q_-$ has rank $1$ when both pair values
  are below the ordinary inputs. When both are above them, the
  same output is $q$ at its ordinary rank. All intermediate ranks
  are attainable by adjacent-rank exchanges. Its rank span is at
  most $t$, so $q$'s local rank is at most $t$.
* If it compares with $Q_+$, the $Q_-$ branch is unbranched, so
  $q$ has local rank at most $t-1$. Fixing $y$ high makes $Q_+$ a
  sentinel, so the $P_+$ branch is also unbranched and $p$ has
  local rank at least $t-1$. In particular $q<p$ on distinct
  inputs. In the full network the minimum of $P_+,Q_+$ has rank
  $j+2$ when both pair values are below the ordinary inputs and
  $q$ has local rank $j$. It has rank $2t-1$ when both pair values
  are above. The rank-span bound forces $j\ge t-2$.

Either case confines $q$ to a two-rank band next to the median.
The [leaf product bound](rank-formula-bound.md#a-leaf-bound-for-rank-bands)
requires $t(t-1)>2^{2d-1}$ leaves for either band on $2t-1$
inputs. The pivot is produced by the first $h$ layers without
the pair, so it has at most $2^h$ leaves. This contradiction
proves the condition for $Q$. Reflection and complementation
give the condition for $P$. The two required comparisons in
the second suffix matching use distinct new ordinary wires.

For the seventeen-wire projection of a depth-ten candidate,
take $t=8$ and $h=5$. If the isolated pair has waited through
layer five, layer six must make both first crossings. Layer
seven then has two disjoint requirements, each to compare an
output of one crossing with a wire outside the four. The rule
applies to every delayed branch of the isolated-pair descent.
An independent check enumerates the full pair interleavings
and both singleton restrictions for all 4,200 local patterns
at this width, and 840 patterns at width nine.
[Rank replay](check_late_pair_contacts.py)

### Accepted chains of a five-layer pair merger

Fix a proposed five-layer suffix $M$ after a cut with fifteen
ordinary wires and an isolated sorted pair. Let $Y$ consist of
the ordinary binary words that $M$ sorts with each of the three
pair states `00`, `01` and `11`. The ordinary preparation image
must be contained in $Y$. It must in fact be contained in the
subset $C(Y)$ of words on a full increasing chain in $Y$.

To see this, take any input preimage of a preparation output.
Extend the input to a chain from all zero to all one, flipping
one bit per step. The preparation preserves order and weight, so
the output is an increasing chain with one word of each weight.
The chosen output lies on this chain. More generally, for any
comparator preparation $R$,

$$
C(R^{-1}(Y))=C(R^{-1}(C(Y))).
$$

Every input chain on the left maps to a full output chain in
$Y$. The reverse inclusion follows from $C(Y)\subseteq Y$.
This permits repeated backward preparation tests to discard
the words outside $C(Y)$ before taking a preimage.

A full chain is also the list of threshold rows of one distinct
rank assignment of the ordinary inputs. It lies in $Y$ exactly
when $M$ merges the ordinary run in that placement with the
independent sorted pair. Thus the rank interval read from $C(Y)$
is the exact interval over ordinary run placements compatible
with the merger. If any interval $[l,u]$ has
$(15-u)(l+1)>32$, the five-layer ordinary preparation is impossible.
[Rank-band leaf bound](rank-formula-bound.md#a-leaf-bound-for-rank-bands)

The saved control is a valid five-layer merger on the 48 words
of the sorted-run product and satisfies both outside-contact
requirements. It accepts 232 ordinary words with all pair states.
Its raw intervals give a largest leaf bound of 21. No three-layer
suffix sorts all 232 words, as checked over every adjacent final
matching using the arbitrary-row-set mode. Keeping only the 124
words on full chains fixes ordinary rank six on wire six and raises
the leaf bound to 63. Forward Boolean evaluation and backward
preimages agree on the accepted set, and a direct walk on its
word graph agrees on the retained chains.

Two bounded searches changed one comparison or switched two
comparisons in a layer, retaining valid mergers that meet the
outside-contact rule. The first prioritized broad raw intervals.
It checked 23,553 distinct mergers, of which 3,996 passed the raw
leaf bound. The second prioritized broad chain-trimmed intervals.
It checked 101,183 distinct mergers, of which 512 passed the raw
bound. Every merger checked in both searches fails the
chain-trimmed test. The smallest resulting leaf bounds were
39 and 35. These searches leave the other merger families open.
[Acceptance checker and bounded search](late_pair_acceptance.py)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/late_pair_acceptance.py --order raw
python3 d18-search/late_pair_acceptance.py --order chain --rounds 12 --beam 48
~~~

#### The component of the sorted reference chain

Join two full chains in $Y$ when their sequences of flips differ by
one exchange of consecutive flips. The two chains then differ in
exactly one row. All distinct-rank outputs of an ordinary
preparation lie in the component of its sorted reference chain.
Indeed, exchanging two consecutive values at the input either
leaves the output unchanged or exchanges those values there.
A comparison seeing both values puts them in the same order in both
runs. A comparison seeing only one sees the same order relative to
its other value. Adjacent rank exchanges connect all input
permutations, so their images are connected inside $Y$.

We can put the sorted pair at the two endpoints for this test.
Keep the ordinary wires in their relative order. The ordinary
reference chain with the three pair states contains every full
sorted binary word in that layout. The
[untangling argument](stationary-rank-prefix.md#rank-tests-on-subsets-and-relabelled-images)
then makes the suffix standard in these coordinates. The reference
chain is still attainable, and a fixed wire relabelling preserves
adjacency of rank orders.

Two consequences constrain the reference component. First, if
an ordinary wire's ranks there range from $l$ to $u$, starting at
zero, the actual preparation needs certificate sizes at least
$15-u$ and $l+1$. The
[rounded certificate bound](rank-formula-bound.md#rounding-the-two-certificate-bounds-separately)
requires depth at least
$\lceil\log_2(15-u)\rceil+\lceil\log_2(l+1)\rceil$.
Second, a five-layer preparation uses at most 35 comparisons.
Each comparison gives at most two preimages to a distinct-rank
output. Thus the component must contain at least
$\lceil 15! / 2^{35}\rceil=39$ maximal chains.

A further test uses the eight rank boundaries from 4 through 11.
The scalar recurrence in [the boundary checker](rank_boundary_cuts.py)
gives at least $1,2,3,5,6,7,8$ zero-capable wires on inputs with
$1,2,3,4,5,6,7$ zeros, respectively. At each size from 4 through 7,
some output therefore places a low rank outside the first wires
of that size. Reflection gives the corresponding result at cuts
8 through 11. The preparation must exhibit an adjacent rank
exchange across each cut along a path from the reference chain.
For a first such exchange at cut $c$, the row with $c$ zeros is
still the reference row $S$ just before the exchange. If the
moving ranks are on $i<c\le j$, the two chains contain the rows
$S\setminus\{j\}$, $(S\setminus\{j\})\cup\{i\}$ and
$S\cup\{i\}$ in addition to $S$. This makes a square with both
chains in the reference component.

The component can be computed without listing the full chains.
At each word $x$ in increasing weight order, group partial paths
by their last flip $i$ and their component at $x\setminus\{i\}$.
Each group is connected. The only exchange between two such
groups swaps the last two flips $i,j$. For each component at
$x\setminus\{i,j\}$, join the two groups obtained by extending
its paths in the two orders. These joins give all the components
at $x$. Record the resulting components and path counts, then
trace the sorted reference component backward to collect its
ranks, exchange boundaries and neighbouring rows.

**An impossible reference component gives a constraint on every
candidate suffix in the same layout.** Collect the missing rows
obtained by changing one flip order on a chain in that component.
Any valid preparation, for any candidate suffix, must contain a
chain outside the impossible component. Follow a path of actual
preparation outputs from the reference chain to such a chain.
At the first exit, the exchanged chain differs by one row. That
row was absent from $Y$, since otherwise the exchange would stay
inside the old component. The new suffix must therefore sort
at least one of these missing rows with all three pair states.
The disjunction can be reused across different ordinary
preparations and proposed endings.

A bounded SAT pilot generated 300 distinct five-layer endings.
It imposed the two late contact rules, six of the anchored
square conditions, and every previously learned frontier
disjunction. Direct replay verifies a rank depth of six for nine
reference components and seven for the other 291. The rounded
rank bound on all accepted chains also excludes these 300
endings. The component yields the reusable frontier cuts. Fifty also
have fewer than 39 chains. Of the 108 endings with global
square witnesses for all eight boundaries, 96 miss a required
exchange in the reference component. The saved example at step
seven has 48 reference chains and misses cuts 4, 10 and 11.
The 300 checked disjunctions use 486 distinct rows. The replay
uses no SAT solver. The pilot leaves the delayed branch open,
so it closes no two-layer D(18) start. This branch is part of
the [isolated-pair reduction for 298 starts](extreme-wire-lift.md).

[Chain-component replay](pair_chain_components.py) ·
[Refinement trace](results/late-pair-chain-refinements.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand python3 d18-search/pair_chain_components.py
~~~

#### Projecting a rank exchange to a four-wire merger

Suppose the prefix leaves a sorted pair isolated. Take a true
ordinary output permutation in which some wire has local rank
$r$. Two consecutive threshold rows differ only at that wire
and are both accepted with the three states of the pair. Fix
the other ordinary coordinates to their common bits. Interpret
their zeros and ones as low and high sentinels around the three
free values. The proposed suffix must merge the sorted pair
with this one ordinary value and deliver the three values to
the consecutive ranks starting at $r$.

Now take an adjacent exchange in the true ordinary output
permutations. The two changed wires hold ordinary ranks $r$
and $r+1$. The two threshold chains contain all four settings
on these wires with the same remaining coordinates. Lifting
each setting with the three pair states gives a four-real
problem. **The same suffix must merge one sorted pair and two
arbitrary values into the four ranks starting at $r$.** This
uses all 12 miniature Boolean rows together. Separate routes
for the exchanged values at ranks $r$, $r+1$ and $r+2$ give a
weaker check, even if the values must meet on each route.
An adjacent exchange leaves the comparison order with all other
values unchanged, so only a comparison between the two values
can make their exchanged inputs have the same sorted output.

For either projection, keep the occupied real positions and
the image of the six or twelve miniature rows. A comparator
with both inputs occupied acts on the miniature image. If
just one is occupied, permit either continuation of that real
track, using the same choice for every row. A fixed sentinel
would always make one such choice. Permitting both ignores
consistency among sentinel signs, so every genuine projection
is still included. At the end the reals must occupy the
specified consecutive block and all miniature rows must be
sorted. Repeated states with the same layer, occupancy and
miniature image have the same possible output blocks. The
replay stores their rank masks once and never needs the full
seventeen-wire Boolean image for the depth bound.

A three-real projection gives a rank domain for each ordinary
wire. A four-real projection gives the possible rank boundaries
for exchanging a pair of ordinary wires. For an exchange across
a boundary, both wires need both of its adjacent ranks in their
domains. If a pair has no possible exchange, its relative
order is fixed by the reference chain. Take the transitive
closure of these fixed orders. A wire cannot attain a rank
below its number of fixed predecessors, or a rank closer to
the top than its number of fixed successors permits. It also
cannot pass any boundary for which none of its prospective
partners can exchange with it. Apply these restrictions
until the rank domains stop shrinking. The argument uses only
the isolation of the pair and no choice of the ordinary
preparation matchings.

For example, the three-real test on the saved delayed merger
confines ordinary wire 8 to ranks 4 through 8 in the interval
containing its reference rank. The rounded certificate demands
are $(7,5)$, requiring six preparation layers. More generally,
any compatible five-layer ending must allow the three-real
merger from wire 8 into a block starting at rank 3 or 9.
A genuine ordinary preparation must leave the forbidden band
$[4,8]$ and its first exit across either boundary visits one of
those ranks. Moreover, the wire visits every rank between its
reference rank and that exit, so the same three-real projection
must succeed throughout the chosen range. Each alternative
requires a family of small projected mergers, which can be
imposed before the preparation is chosen.

On the same saved ending, the two separate meeting tests allow
five preparation layers even with the rank exchange restriction.
Using the four-real tests instead confines ordinary wire 6 to
ranks 5 through 9, requiring six layers independently of the
three-real result. In the earlier 300-ending archive, the
four-real bound increases the three-real depth bound from six
to seven on 13 endings. This gives structural exclusions and
finer constraints on candidate matchings. The census is bounded
and the isolated-pair branch remains open.

A second ending meets the five-layer rank bound using genuine
three-real cubes throughout the necessary rank corridors. Its
reference component has 4,480 chains and supports exchanges
across all eight required boundaries. Even without propagating
rank domains, the four-real test forbids ordinary wire 7 from
exchanging across either boundary of the band $[6,7]$. This
gives certificate demands $(8,7)$ and forces six preparation
layers. Any valid five-layer ending must allow a four-real
merger for this wire and some ordinary partner into the block
starting at rank 5 or rank 7. This is a shared disjunction over
the possible partners that does not use the earlier matchings.

The four-real test also applies directly to the 100 aligned
complete hosts reaching 208 starts. Each contains an ordinary
square on physical wires 1 and 16 with ten ones on the fixed
ordinary wires. With the sorted pair on wires 14 and 15, this
requires a four-real merger into ranks 3 through 6. Both
recorded eight-layer endings allow the three separate meetings
of wires 1 and 16 and fail this same four-real requirement.
Both endings already fail other common-host tests. The new
constraint is shared across the entire aligned cover.

[Projection replay](pair_merger_projections.py) ·
[Five-layer witness](results/late-pair-projection-witness.json) ·
[Corridor witness](results/late-pair-corridor-witness.json)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand python3 d18-search/pair_merger_projections.py --trace --hosts
~~~

#### The first crossing must be reachable on both sides

Take a rank cut $c$ with reference ordinary row $S$. Its
zeros are on wires below $c$. Follow the actual output rank
orders from the reference order to the first exchange across
this cut. Until that exchange, the ranks on each side stay on
that side. The only ranks that can first cross are $c-1$ and
$c$. Their starting carriers are wires $c-1$ and $c$.

Before the crossing, rank $c-1$ changes carriers only by
exchanging with rank $c-2$. If it moves between wires $i,j<c$,
the two rank chains include all four rows obtained by varying
$i,j$ with the rest of $S$ fixed. Those rows have ordinary one
sets $S$, $S\cup\{i\}$, $S\cup\{j\}$ and $S\cup\{i,j\}$.
Make an edge between $i$ and $j$ only when the suffix accepts
all four rows with every pair state. For rank $c$ the dual
graph uses two removals from $S$ on the right. Its carrier
can move only in the component starting at wire $c$.

The first crossing needs an accepted square across these
two rooted components. This is stronger than finding any
square at $S$ across the cut. It uses no choice of the unknown
ordinary preparation. The same argument applies without an
isolated pair when acceptance is tested on the full-width
rows alone.

If the two components have no crossing, a later candidate
suffix must accept a square that extends one component or
joins the two. Follow the carriers of its own preparation
until the first departure from the old components or the
first crossing, whichever comes first. At that step one
of the boundary squares is present. For each such square
record the conjunction of its rows missing from the old
accepted set. The disjunction of these conjunctions is a
necessary condition for any valid later candidate. Inclusion
allows us to discard a term if another term requires a
subset of the same rows.

#### Closing the sets of rows at each weight

Another check keeps the rank exchange conditions across
all weights without listing the components of full rank
chains. At a fixed weight, join two rows that differ by
moving one bit when the rows of weight one lower and one
higher complete their square. Keep the component of the
sorted row at this weight. Any actual preparation's rank
orders project to walks in these graphs. The exchange of
consecutive ranks either fixes the row at the chosen weight
or moves along a square, so every actual row survives.

Then remove rows outside full threshold chains and repeat.
Both operations preserve the full image of any preparation
contained in the initial accepted set. The fixed point can
therefore be tested by the rounded certificate bounds.
The algorithm uses bit sets of ordinary rows and alternating
reachability tests at adjacent weights. It avoids enumerating
distinct-rank orders.

An impossible fixed point also gives a frontier disjunction.
Take all full chains within the fixed point and consider an
exchange that changes one row of a chain. If the new row is
in the original accepted set, it already belongs to the
fixed point. Indeed, adjoining it to the fixed point keeps
it on a full chain and connects it to the reference row by
the exchange square. The enlarged set would survive both
operations, contrary to maximality of the fixed point.
Consequently a valid future preparation must accept at least
one originally missing row that can be added by such an
exchange. These rows can be found by intersecting the
bit sets for the three retained vertices of each square.

A bounded pilot imposed genuine four-real exchanges along
at least one escape route from each forbidden rank band.
Individual moves on one route could use different partners
and different assignments to the fixed ordinary values.
The first candidate also had global squares across all
eight required cuts. At cut five its reachable carrier
sets are $\{0,3,4\}$ and $\{5,6\}$. At cut seven they are
$\{5,6\}$ and $\{7,8,10\}$. Neither pair of sets has an
accepted crossing square. The weight and chain closure
reduces this candidate from 408 accepted ordinary rows to
45 and raises the preparation depth bound from five to
seven.

The pilot checked 24 distinct endings with the new
disjunctions imposed incrementally. All 24 independently
pass the earlier 300 frontier disjunctions. Four failed
the rooted checks and yielded nine local disjunctions.
The other 20 passed those checks and failed the full
reference component. The weight and chain closure suffices
for all 24. On 19 it raises the bound from five to six and
on three it raises five to seven. The other two already
have bound seven. One ending passing every rooted check
shrinks from 572 accepted rows to 120 and then 73. The
replay verifies the finite exclusions without a SAT solver.
The delayed branch remains open.

[Local crossing and row closure replay](reference_row_components.py) ·
[Refinement trace](results/rooted-rank-corridors.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand python3 d18-search/reference_row_components.py
~~~

### Cut capacity from simultaneous rank assignments

At any cut of a sorter on $n$ wires, let $A_v$ be the
possible input origins of the value on wire $v$, and let
$B_v$ be its reachable output ranks. For a set $U$ of cut
wires, write $A_U=\bigcup_{v\in U} A_v$ and
$B_U=\bigcup_{v\in U} B_v$. Then

$$
|A_U|+|B_U|\ \ge\ n+|U|.
$$

To see this, assign ranks to input positions so that as few
ranks of $B_U$ as possible are on inputs from $A_U$. Their
intersection can have size $\max(0,|A_U|+|B_U|-n)$.
The $|U|$ distinct values on the cut wires must all belong to
that intersection. The argument allows structural cones or
exact semantic input support. If an input can be the value
on a wire for a distinct-valued input, thresholding just
below and above that value changes the wire's Boolean
output while changing only that input bit.

With $s$ layers left, a single wire has at most $2^s$ reachable
output ranks. Its input support therefore has size at least
$n+1-2^s$. In particular, **any $2^s$ input values collectively
reach every wire at that cut**. Before the last matching two
chosen inputs reach every wire. Before the last two matchings
four chosen inputs reach every wire. This strengthens the
descendant count obtained from the opposite sentinel deletions.

In the normalized eighteen-wire cover, the support of any
cut wire consists of whole first-layer pairs. Even for
semantic support, exchanging those two input values never
changes the ordered outputs of their first comparison.
The cutoff bounds for layers six through nine are therefore

| Cut | Layers left | Minimum supported inputs per wire |
| --- | ---: | ---: |
| 6 | 4 | 4 |
| 7 | 3 | 12 |
| 8 | 2 | 16 |
| 9 | 1 | 18 |

All nine first-layer pairs reach every wire at cut nine.
At cut eight the sets of wires missed by any two different
first-layer pairs are disjoint. These statements apply to
all 411 two-layer starts.

The bounds also constrain a matching before it is chosen.
For example, at cut seven a wire missing two or three first
pairs must compare in layer eight. Its partner's missing
set must intersect its own in at most one first pair.
At cut eight every incomplete wire must compare in layer
nine with a wire missing a different first pair or with a
wire that already sees all pairs. A matching must meet these
requirements simultaneously. With $s$ layers remaining,
either endpoint of a comparison has at most $2^{s-1}$ output
descendants after it. Under the usual ending normal form,
the union of those reach sets is an interval containing both
endpoints, so their distance is at most $2^s-1$. Given Boolean
columns, the replay can also check the exact supports of
each prospective minimum and maximum.
[Ending normal form](https://arxiv.org/abs/1507.01428)

#### Tight cut bounds force order statistics

Suppose a wire can depend only on a set $A$ of $m$ inputs,
and its reachable output ranks lie in the interval $[l,u]$.
Fix the input values on $A$. The selected value is then fixed.
If it has local rank $r$ within $A$, the other $n-m$ inputs
can be placed around it independently. Its global rank can
take every value from $r$ through $r+n-m$. Consequently

$$
l\le r\le u-(n-m).
$$

At equality in the cut bound, $u-l+1=n-m+1$, the wire must
compute the exact local order statistic $l$ on $A$. This
holds for a structural support or for the essential inputs
of the Boolean column. In the latter case, thresholding shows
that changing an inessential input cannot change the real
value on the wire.

Two wires cannot be forced to select the same input. For
supports $A,C$ and local ranks $r,s$, a shared input can
occupy both ranks exactly when the interval

$$
[0,|A\cap C|-1]\ \cap[r-|A\setminus C|,r]\ \cap[s-|C\setminus A|,s]
$$

is nonempty. Choose that many common inputs below the shared
input and supply the remaining lower ranks from the two
exclusive sets. In particular, overlapping supports of the
same size cannot both compute the same local rank.

The same argument counts simultaneous values in a short
band. Suppose several wires have supports of the same size
$m$ and share $[l,u]$, and the allowed local band has size
$q=u-l+1-(n-m)$. If their common support is $I$, reserve
$q$ common inputs for the whole band. When $l\le |I|-q$,
put all inputs outside $I$ above the reserved values. When
$l\ge m-|I|$, put all of them below. In either case the
reserved values can occupy the same local band in every
support. More than $q$ wires would require a repeated value.

#### Two large supports before the last three layers

In the eighteen-wire cover, supports come in whole first
pairs. At cut eight a support therefore has size sixteen
or eighteen. A size-sixteen support on a wire with three
reachable output ranks forces an exact statistic of sixteen
inputs. If a penultimate comparison joins a final singleton
and a final pair, both of its inputs have the same triple
of reachable output ranks. At least one of those inputs
must have full support. Otherwise both would have the same
local rank on overlapping sixteen-input sets.

If two penultimate comparisons connect the same two final
pairs, all four wires share four possible output ranks.
At most two of them can have size-sixteen supports. Three
such supports share at least twelve inputs, and the local
band for each has size two. For every band position the
band argument above can synchronize the same two values
across all three wires.

These constraints imply **at least two full eighteen-input
supports at cut eight**. If the last layer has an idle
wire, it has at least two because the width is even. Each
idle final wire requires a distinct full support at cut
eight. It either stays idle through the penultimate layer,
joins another singleton so that both inputs need full
support, or joins a final pair and charges the full support
on that penultimate comparison. Penultimate comparisons
are disjoint. If the last layer is perfect, it consists of
nine pairs, and effective penultimate comparisons join
consecutive pairs. The five odd blocks have ten wires and
the four even blocks have eight. At least two wires miss
the penultimate matching and need full support.

There is also a requirement at cut seven. At least two
cut-eight wires reach at most three final ranks. Final
singletons give two such wires if there are any. Otherwise
the two penultimate idle wires give them. Follow the two
wires one layer backward. If they belong to the same eighth
comparison, both of its inputs have at most six reachable
ranks and need at least fourteen inputs. If they belong to
different comparisons, each of those comparisons has a
common output reach set of size at most seven. If it is
seven, the two inputs cannot both have size-twelve support.
They would compute the same exact order statistic on
overlapping twelve-input sets. If it is smaller, both
need at least fourteen inputs by the cut capacity bound.
An idle eighth-layer wire with at most three reachable
ranks already has at least sixteen inputs. Thus **at least
two wires at cut seven have supports of size at least
fourteen**. Both quotas apply to all 411 starts.

Each connected component of the last two matchings with
more than one wire needs at least two full supports at cut
eight. In the graph of final blocks, a double connection
between two pairs uses up both ports of both blocks and
requires two full supports by the band argument. A path
with only single connections has a charge at each endpoint.
A paired endpoint leaves one penultimate wire idle and a
singleton endpoint uses the singleton-to-pair rule. A path
consisting of two singleton blocks requires both inputs
full directly. A lone final pair needs two full supports,
and a completely idle wire needs one. In particular, if
exactly two full supports exist, the ending must be connected.
One full support lies in the first three ranks and the other
in the last three.

The matching check uses the quotas one layer before the
cut. To make at least two large outputs, a matching must
use one activity that supplies two or two disjoint
activities that each supply one. Once these activities are
fixed, the same matching-cover calculation checks all other
required wires. For two remaining layers, the checker
builds the final matching from left to right. Its state
keeps the current final block and which of its ports
were used by the preceding block. It tests the local
saturation conditions when assigning the next interface.
This avoids enumerating complete penultimate matchings.

The replay has a cut-eight prefix with sixteen-input
supports everywhere. The previous extent bounds admit a
normal ending for it, but the two-saturation condition
excludes every ending. A constructed cut-seven prefix
also passes the earlier next-matching bound. The eighth
comparison span prevents it from making even one full
support, ruling out all three remaining layers. In a
sample of 3,630 extensions of 363 stored cut-five prefixes,
the ending test additionally excludes one cut-eight
continuation of $\texttt{n18-r0063}$. The archive records
that continuation. The sample contains 2,514 continuations
that already have full support on every wire, so this rule
does not constrain their endings by support size alone.
No full start is closed.

[Saturation replay](saturated_cut_capacity.py) ·
[Checked prefixes](results/saturated-cut-capacity-witnesses.json)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand python3 d18-search/saturated_cut_capacity.py
~~~

#### One matching must satisfy every signed cut

Fix both inputs of either two or four first-layer pairs to
signed infinities. Each deleted pair has three possible ordered
signs, so there are 324 fourteen-wire views and 10,206 ten-wire
views. Reversing unlike signs gives the same state after the
first comparison. The surviving inputs still have a perfect
first matching, so their Boolean supports have even size.
With three layers left, the cut bound forces every real wire
to support at least eight inputs on fourteen reals and at
least four inputs on ten reals. With two layers left, the
respective bounds are twelve and eight.

At a fixed six-layer prefix, evaluate the restricted Boolean
function on each real wire. For each view, record which real
wires are below its support bound and must compare in layer
seven. An edge is allowed in a view exactly when all of its
real outputs meet that bound. A real-real edge takes the
minimum and maximum of its functions, a real-sentinel edge
routes one real function unchanged, and a sentinel-sentinel
edge has no real outputs to test. Use the ambient span bound
of fifteen for layer seven after removing redundant suffix
comparisons. Every feasible layer seven covers the union of
the required wires using the intersection of the allowed
edges. If that graph has no matching covering the required
wires, the prefix has no four-layer ending.

The same three- and four-rank arguments above give two
supports of size at least ten before the last three layers
on fourteen reals, and two full supports before the last two
layers on either signed width. Thus a view can also require
two large outputs from the next matching within the common
graph. The replay exercises the two-full-output condition on
a constructed seven-layer prefix. The six-layer exclusions
below use only the local edge and idle-wire conditions.

The sample uses one fixed sixth matching for each of the
first 115 archived five-layer prefixes of the [extremal image
barrier](results/extreme-image-barrier.json.gz). Fourteen-wire
views exclude 26 of the 115 extensions. Adding a sample of
ten-wire views excludes another 40. For each of the remaining
49, find a matching that meets the current requirements and
test it against the other views. On failure, add that view's
edge and idle-wire conditions and repeat. Each added view
excludes the offered matching, and refinement stops when the
combined graph has no covering matching.

The replay verifies all 115 exclusions without SAT. Each
saved proof contains five to twenty views and becomes feasible
if any one is removed. Each view on its own admits a matching
under the local support conditions, and the full-width
support and quota test also admits a seventh matching on all
115 prefixes. The 115 extensions represent distinct two-layer
starts, with one sixth-layer continuation checked per start.
The sample gives no complete two-layer exclusion.

[Signed cut replay](signed_cut_capacity.py) ·
[115 obstruction cores](results/signed-cut-capacity-witnesses.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand python3 d18-search/signed_cut_capacity.py
~~~

#### The two values of an isolated pair must get there together

The two distinct values of a sorted isolated pair can take
any two ranks $r<t$. Track their **ordered** positions.
At a comparison meeting one value, allow it to use either
output. At a comparison meeting both, the smaller value
goes to the lower output. This propagation deliberately
relaxes the comparisons with ordinary values. It retains
every actual pair of paths while recording when two paths
can occur together.

For a proposed final matching, regard each adjacent pair
and each idle wire as a block. Just before that matching,
the position relation must supply an internal placement
in every size-two block. It must also supply a placement
with the lower value in the earlier block and the higher
value in the later block for every two different blocks.
These demands refer to the same final matching. If the
matching has $m$ comparisons on $n$ wires, the relation
therefore has at least
$\binom{n-m}{2}+m$ ordered positions. At width seventeen
the minimum is 44, and two layers from the end the minimum
is 11 since a placement branches at most four ways per layer.

The same blocks must serve both opposite singleton deletions.
Every real block in a view must meet that view's footprint,
and each sentinel has to leave through its proper extreme
block. The checker scans final blocks from left to right
and stops as soon as a block cannot share one matching with
those already placed. It can enforce the known penultimate
matching by the neighboring-block rule. Marginal support
checks each value's reachable ranks separately. The joint
test keeps the relative order and the simultaneous placement
each rank pair needs.

The four saved prefixes begin their first outside contacts
in layers three, four, five and six. Each passes the earlier
opposite-sentinel footprint bounds, has all seventeen wires
in the joint footprint, meets the pair position count, and
has a normal final matching for the separate views and
marginals. The joint test eliminates every normal final
matching for each prefix. The layer-six example also meets
both required outside contacts in layer seven. Any ordinary
comparisons before first contact leave this calculation
unchanged, so these exclusions transfer through the
isolated-pair descent without selecting those matchings.
Other continuations at all four contact timings remain open.

#### Routing through the last two matchings

The same requirement can be imposed before choosing either
of the last two layers. For a fixed candidate final matching,
the normal form only allows penultimate comparisons between
consecutive final blocks. Build those comparisons along the
path of blocks. Once both interfaces of a block are assigned,
each wire in it can receive a value from itself or its
penultimate mate.

For two different blocks, require an ordered placement in
the union of those predecessors on each side. If the two
sources meet in the penultimate layer, the comparison sends
the smaller value into the earlier block. Otherwise they can
take their routes independently in the relaxation. For two
values to end in a single final pair, require two sources
that can reach its two distinct input positions in either
order. Those two predecessor sets are disjoint since the
penultimate matching has no edge internal to the block.
The signed footprint requirements use the same predecessor
sets, skipping the fixed sentinel endpoint.

The check rejects three saved prefixes already at cut eight.
Their first pair contacts are in layer four, five and six.
Each meets the cone and pair counts, and the separate signed
and marginal checks admit a common two-layer ending. The
joint test exhausts the normalized choices for both ending
matchings on each prefix. This leaves other cut-eight prefixes
and all complete two-layer starts open.

[Routing replay](paired_routing.py) ·
[Last-layer witnesses](results/paired-routing-witnesses.json) ·
[Two-layer witnesses](results/paired-two-layer-witnesses.json)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand python3 d18-search/paired_routing.py
~~~

### Three cubes and their facets at the isolated-pair start

At layer two of the isolated-pair descent, the ordinary fifteen
wires have seven first-layer pairs and one singleton. In all the
checked projections, the singleton compares in layer two. Let
$P$ be the possible cut positions of a lone maximum and $N$ the
positions of a lone minimum on the ordinary wires. The two sets
are disjoint. A wire touched by a comparison can carry a lone
minimum only at its last minimum output, and a lone maximum only
at its last maximum output.

The ordinary image contains the cube on $P$ with zeros elsewhere.
For each selected destination, choose an input whose lone one
lands there. These inputs are distinct. Set them all to one.
Monotonicity forces the selected destinations, and conservation
of weight rules out additional ones. The dual cube varies $N$
with ones elsewhere. The image also contains the **entire cube
with $P$ fixed high and $N$ fixed low**.

To prove the third cube, form a bipartite multigraph on $P$ and
$N$. Each first-layer pair gives an edge between the destinations
of its lone maximum and its lone minimum. Its two inputs have the
same destinations. The first-layer singleton gives one edge of
its own. Each vertex has degree at most two, since at most two
first-layer ports can reach an extreme output of the second
matching. The singleton's edge meets a pair edge because its
second-layer comparator merges one kind of extreme with that
pair. Thus every path component has a first-pair edge.

Mark each vertex with one input that lands there as the specified
sentinel. On a cycle, use one mark per edge in cyclic order. On a
path, choose a first-pair edge and mark both ends using its two
inputs. Mark along both sides out toward the endpoints, using
one input of each other edge. Each first-layer pair receives at
least one sentinel, and the singleton is fixed. No comparison of
layer two retains two reals. Two same-role ports merge at one
extremum vertex, so at least one port must supply its mark.
Opposite-role ports from first-layer pairs each supply a different
degree-one extremum, so both are marked. A comparator using the
singleton already meets a sentinel. The free tracks therefore pass
through both layers without real-real comparisons and their image
is the claimed cube.

For any degree-one vertex, omit its mark and orient its path
away from that endpoint. Each edge of the path now provides one
mark, which again leaves no real comparison in either layer.
A same-role comparator still has its mark at a degree-two
vertex, and opposite-role comparisons have lost at most one
mark. **The middle cube can therefore be enlarged by freeing
any one degree-one extremum position.** Call these the facets
required by the extremal destinations.

The two-layer profile records a wire's smallest one and zero
certificate sizes $(a,b)$. The first layer gives $(2,1)$ and
$(1,2)$ at the paired ports and $(1,1)$ at the singleton. Every
second comparison combines disjoint first-layer inputs. Its
minimum adds the one-certificate sizes and takes the smaller
zero size. Its maximum uses the dual rule. A maximum destination
has $a=1$ and a minimum destination has $b=1$. A destination
from merging two ordinary extremum ports has type $(1,4)$ or
$(4,1)$. The singleton's one merge gives type $(1,3)$ or
$(3,1)$. Consequently the facets are mandatory for types
$(1,2)$ and $(2,1)$, and for types $(1,3)$ and $(3,1)$ with at
most one exception in total.

Against an eight-layer suffix, compute the ordinary accepted
chain set as before. Require an assignment of the cut-two
profile to its coordinates that meets the rank bounds and
admits the three cubes and the required facets. The cover has
20 oriented profiles, or 13 up to reflection. The verifier
checks the exact Boolean profiles and signed cube constructions
on all 1,710 projections. **220 starts have a projection with
at least 12 extremal destinations.** Proving that no eight-layer
merger meets these requirements for those profiles would close
all 220 starts, including continuations that contact the pair
before layer six.

Deleting two layers and relabeling the two saved seventeen-wire
controls gives 56 eight-layer mergers of the sorted pair and a
sorted fifteen-wire run. Their one-step neighborhoods contain
24,168 valid mergers. Of these, 1,227 pass the scalar bound,
525 also pass the two separate cube dimensions, and 161 pass
the profile assignment with disjoint extreme supports. Each of
the 525 contacts the pair in the first suffix layer. None
of the 161 contains the required middle cube at a compatible
assignment. A further explicit merger passes all three cubes
for four profiles in the 220-start target. All four fail the
required facets. These checks leave unrestricted eight-layer
mergers open.
[Cover checker and bounded merger probe](two_layer_pair_acceptance.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/two_layer_pair_acceptance.py --probe
~~~

### Releasing several path endpoints together

Use the bipartite graph of the two-layer preparation above.
Let $E$ be its degree-one vertices and $F$ the ordinary wires
belonging to neither extremal set. There are two matchings on
$E$. The first, $K$, pairs the endpoints of each path. The
second, $R$, consists of the second-layer comparisons of
opposite-role first-layer ports. Such a comparison pairs a
negative endpoint of type $(3,1)$ with a positive endpoint of
type $(1,3)$. These are exactly the degree-one ports of those
types. The merge involving the first-layer singleton is a
degree-two port.

Select one endpoint on each path. Omit its mark and orient the
whole path away from it, marking the other endpoint of each
edge. Mark each cycle in cyclic order. This uses one sentinel
per first-layer pair and fixes the first-layer singleton.
Exactly seven ordinary reals remain. The only real comparisons
left in the preparation are the edges of $R$ whose two
endpoints were selected. Same-role gates still have a sentinel
at their degree-two extremum, and an opposite-role gate can
lose both its sentinels only if both its endpoints were chosen.
The image has the selected endpoints and $F$ free, with the
order constraints on those retained comparisons.

Taking the union over all endpoint choices gives one exact
description of this family. Start from the middle cube, where
$P$ is high, $N$ is low, and $F$ is free. The changed extreme
positions must be endpoints and must contain no edge of
$K\cup R$. The condition on $K$ allows the changed positions
to extend to one choice per path. The condition on $R$ says
that no retained comparison sees its low endpoint flipped to
one and its high endpoint flipped to zero. Thus every word
with such an independent change set and any assignment to
$F$ is forced into the ordinary preparation image.

For a fixed eight-layer merger, any change set whose slice
contains a row outside the accepted chain image must contain
an edge of $K$ or $R$. Only inclusion-minimal such sets are needed. This
gives a joint matching test on the endpoint coordinates.
It can exclude every assignment of the two matchings even
when all single- and double-release conditions can be met.

The layout can be normalized before asking for any merger.
Order the ordinary coordinate groups as $N,F,P$ and put the
sorted pair in any fixed two positions. Every full sorted
binary word is then among the required three cubes with the
pair states. Relabel a putative merger to this layout and
untangle each reversed comparison by exchanging its later
labels. The final permutation has to fix each sorted word,
since the normalized comparisons fix it and the original
merger returns it. Hence the terminal permutation is the
identity. The same argument permits ordering equal-role
coordinates within each of the three ordinary groups.

The release construction is verified on all **50,672**
maximal choices in the **1,091 projections** reaching at
least twelve extremal destinations. These reach the same
220 starts. Only 200 have an acyclic projection in this
set, so cycle cases are needed for majority coverage. With
at most three nonextremal positions a cycle can only consist
of two parallel edges. A longer cycle would need four
degree-two ordinary extrema, each with a distinct
nonextremal sibling in the second matching. There are 11
normalized profiles when the cycle count is retained.

An explicit normalized eight-layer merger for the $7+6$
extremal profile passes the rank profile and the single
releases. Of the 22,680 ways to choose the two matchings,
2,520 pass the two-endpoint check. All fail the full test.
The minimal missing sets comprise one pair, 28 triples,
18 quadruples, and two sets of size five. This establishes a
strict strengthening of the pair test. The remaining
obligation is to refute unrestricted eight-layer mergers
for the majority-covering profiles.
[Endpoint release verifier](endpoint_cube_descent.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/endpoint_cube_descent.py
~~~

### One merger row family shared by a majority of starts

Keep six positive and six negative extremal positions
in the ordinary fifteen-wire preparation from an
isolated-pair projection. Place the negative positions
first, the three remaining ordinary coordinates next,
and the positive positions last. Each extreme cube
contains any six-coordinate subcube of its own polarity.
When there are extra extrema, free them along with the
three-coordinate middle cube by releasing endpoint
marks. The freed extrema must be independent in
$K\cup R$. Removing their marks still allows any
other endpoint not adjacent to a freed one to change.

Mark three positive and three negative extrema among
the retained twelve. In 210 starts, one projection
permits all changes of these six positions that avoid
the edges of a fixed bipartite graph. The graph consists
of a four-cycle and a separate edge. It suffices for
the actual endpoint conflicts on the chosen positions
to lie in this graph. The corresponding ordinary row
set is the two six-coordinate extreme cubes together
with the middle cube and its allowed flips. Each
ordinary row is paired with all three states of the
isolated sorted pair.

The checker also frees one additional positive
extremum in the middle cube. It may change by itself
or with either of two specified marked positions.
The known eight-layer endpoint control sorts all 302
ordinary rows of this construction in 48 placements.
A further row of weight four, with ones on the
marked negative corner and three marked positives,
eliminates all 48 placements of that control.

Adding 13 checked rows to the 302-row construction
gives one fixed **945-row** problem on seventeen wires.
A signed projection at **208 distinct D(18) starts**
contains this problem after a common relabelling. The
13 additions preserve all 72 symmetries of the smaller
strengthened problem. A larger **1,122-row** problem
from the same construction is present at **206 starts**.
It has no nontrivial symmetry. Each containment is
checked directly against the full ordinary cut-two
image of the projected preparation. Both target row sets
include the full sorted chain, so a relabelled sorting
suffix can be standardized without a terminal
permutation of the output ranks.

Both common subimages admit eight-layer completions.
Direct replay verifies one merger on all 945 rows and
another on all 1,122 rows. Thus proving the individual
common subimages impossible cannot settle the starts
that contain them. The recorded mergers are positive
controls for the reductions below.
[Sorting witnesses](results/common-endpoint-merger-sorters.json)

For the smaller common subimage, a maximum-size first matching
can assume that any edge on two idle wires would send
some row out of the original family. Otherwise the
comparison can be added and it commutes with the first
matching. This gives 45 safe additions out of 91
active comparisons. The 72 symmetries preserve the
ability to sort each relabelled first matching because
the original row family contains every sorted row. A
maximum-size first matching has a representative
satisfying the safe-addition requirements.

| First matching size | Labelled choices | After symmetry |
| --- | ---: | ---: |
| 6 | 12,402 | 317 |
| 7 | 1,070,775 | 30,499 |
| 8 | 932,454 | 31,841 |

[Majority target checker](common_endpoint_merger.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/common_endpoint_merger.py --first
~~~

#### One strengthened row family for 206 starts

The earlier host cover chose a single placement per projected
shape. With those placements fixed, an ordinary row in any
majority-covering family must occur in projections of at
least 206 starts. There are 334 such ordinary rows in the
945-row alignment and 374 in the 1,122-row alignment.
The known 1,122-row merger sorts all those rows with all
three pair states. Consequently extending the row family
within either fixed alignment cannot give a majority exclusion.

For a stronger target, allow the six marked extrema and the
extra release to change placements. Also permute the unmarked
coordinates within the high, low and middle groups. A row is
eligible for addition only if at least 206 starts still have
a placement containing the **entire enlarged family**. Testing
each added row separately would allow incompatible placements
of the same start.

This yields one family of 483 ordinary rows, each with all
three states of the sorted pair, for **1,449 rows**. It contains
the 1,122-row family and excludes both saved mergers. The
certificate checks the whole family against a relabelled
cut-two image in each of 99 projected shapes. Their signed
projections cover **206 of the 411 distinct D(18) starts**.
The family still contains the full sorted chain, so it uses
the same suffix standardization as above.

An eight-layer merger sorts all 1,449 rows. After deleting
two redundant comparisons and moving comparisons as early
as their dependencies allow, every wire still reaches an
interval of ranks at every cut. The row family and the
rank-interval requirement therefore admit a common witness.
The [ordered rank requirements of the complete projections](#ordered-routes-for-three-consecutive-ranks)
exclude this merger. A separate merger also passes those
requirements and the rank-interval checks. The complete
images yield further row disjunctions.

[Majority placement replay](common_merger_majority.py) ·
[Row family and checked placements](results/common-merger-majority-1449.json) ·
[Eight-layer merger](results/common-merger-majority-1449-sorter.json)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand python3 -X faulthandler d18-search/common_merger_majority.py --fixed-alignments
~~~

### Replaying the complete projected images

Keep the entire cut-two image of each isolated-pair
projection that contains a common row family. Relabel
it by one checked placement of that family. The same
relabelled suffix argument applies to its complete
image, so each host exclusion would discard all starts
with that signed projection, independently of their
third and fourth matchings.

| Common row family | Starts covered | Selected complete hosts | Rows shared by all hosts | Distinct rows in their union |
| --- | ---: | ---: | ---: | ---: |
| 945 rows | 208 | 100 | 966 | 27,888 |
| 1,122 rows | 206 | 99 | 1,122 | 26,913 |

The cover selection gives priority to a host that
reaches the most remaining starts. Ties favor fewer
new rows in the union. The checker verifies inclusion
of the common rows and retains the full image of every
chosen projection. Each stored control fails at least
one row of every complete aligned host. This test fixes
one alignment per host.

The complete images can share a single sorting-search
instance. Use one family of comparator variables and
one selector per host. At least one selector must be
true. A row's circuit is required when any selected
host contains it. Rows common to all hosts need no
selector. Encoding a witness row once can therefore
reject a candidate suffix simultaneously for many
hosts. The program tests each candidate on every host
in parallel on packed rows and chooses counterexamples
to cover as many hosts as possible. It checks a
positive result against the complete host image.

The first matching for a selected host can be chosen
nonredundant and maximal under safe additions for
that host. Among witnesses with a nonredundant first
matching, first maximize its size, then minimize the
total number of comparisons, then maximize the sequence
of layer sizes lexicographically. This precludes a
repeated comparison in consecutive layers. A later
comparison with idle endpoints in the preceding layer
can commute one layer earlier, or be deleted if it
would be redundant in the first layer. Either operation
improves the chosen witness. The unrestricted conditional
encoding agreed with direct enumeration on 120
disjunctions at widths three and four.

### Transporting reachable rank intervals into the shared search

Start with the full seventeen-wire sorter that would result
from a signed singleton deletion. Delete redundant comparisons
from its suffix. The [rank-gap lemma](three-layer-endings.md#closing-gaps-between-reachable-output-ranks)
makes the structurally reachable output ranks of each suffix
wire an interval. With $s$ layers left the interval has at most
$2^s$ ranks.

Untangle the suffix in the aligned host's layout. A swap of
labels at a comparison renames the two output ports. Each of
its inputs can structurally reach both outputs, so each
reach set transfers to the terminally relabelled set. Every
aligned host contains the whole sorted binary chain. The
untangled suffix fixes that chain and the original suffix sorts
it by weight. Thus the terminal relabelling fixes the chain
pointwise and is the identity. All output-rank intervals,
including their sizes, survive transport.

In particular, the last comparator spans at most one rank and
the penultimate comparator joins wires within the same or
consecutive last-layer blocks. Before a third-to-last comparison,
the union of the two endpoints' reach intervals through the
last two layers must cover every rank between the endpoints.
Its span is at most seven. A misplaced one or zero before the
penultimate layer must respectively reach rank $z$ or $z-1$,
where $z$ is the number of zeros and ranks start at zero.
Indeed a misplaced bit must be routed to the correct side of
the boundary, and its interval contains its starting wire.

These conditions survive the search normalizations. Moving a
comparison earlier across idle endpoints preserves each reach
set except at the crossed cut. There it replaces the two
copies of the union by the two old intervals. Deleting the
later of two adjacent copies of a comparison has the same
effect on the intervening cut. Editing the first matching by
removing redundant edges or adding safe edges leaves all cuts
of the last three layers unchanged.

The same transport works with the isolated pair placed at the
two ends. For an ordinary row of weight $k$ on $m$ ordinary
wires, the pair state `01` keeps both extremes fixed. Each of
`00` and `11` differs from this baseline at one position at
every cut, by monotonicity and weight preservation. The
negative difference must finish $k$ ranks from the high port
and the positive difference $m-k$ ranks from the low port.
If either distance is at least $2^s$, that difference must
already have left its port with $s$ layers remaining. For
$m=15$, all ordinary rows of weights four through eleven
require both captures before the last two layers.

With the rank constraints, the same 223 initial rows of the
100-host search use 340,889 clauses instead of 407,721.
Direct enumeration agrees with the conditional encoding on
108 disjunctions at widths three through five. A 45-second
run reaches 814 encoded rows and remains inconclusive.
An independent certificate replay is required before a
negative solver result can close starts.

[Complete host cover checker](common_merger_host_cover.py) ·
[Shared search](common_merger_host_search.py)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 -X faulthandler d18-search/common_merger_host_cover.py
python3 -X faulthandler d18-search/check_common_merger_endgame.py
python3 -X faulthandler d18-search/common_merger_host_search.py --core 945 --endgame --seconds 45
~~~

### Two changed bits require disjoint routes

Suppose a host contains $x$ and $x\cup\{a,b\}$, with $a,b$
zero in $x$. Their outputs after every layer are comparable
by monotonicity and their weights differ by two. Mark the
two wires on which they differ. Each comparator preserves
the number of marks on its two endpoints. A single mark
must continue at one of its outputs, and two marks must
continue at separate outputs. A sorting suffix therefore
has two wire-disjoint routes through its layers, from
$\{a,b\}$ to $\{z-2,z-1\}$, where $z$ counts the zeros in
$x$. The destination order of the marks is free. The
one-mark version forces an individual wire-to-rank path.

At any cut, intersect the wires reachable from the input
pair with the wires that can reach the output pair. This
intersection must contain at least two wires. The condition
over all cuts is also sufficient for two structural routes.
Give each wire occurrence unit vertex capacity in the
layered reachability graph. With fewer than two disjoint
paths there is a separator of at most one vertex. If one
vertex separates all paths, its cut has intersection size
one. If there is no path, the intersection is empty.

These constraints can be shared even when each host supplies
a different witnessing row pair. The following counts
intersect the requirements of the complete aligned images.
They count each wire or pair and destination once.

| Common row family | Starts covered | Shared single routes | Shared two-route requirements |
| --- | ---: | ---: | ---: |
| 945 rows | 208 | 246 | 1,507 |
| 1,122 rows | 206 | 248 | 1,528 |

Both recorded eight-layer mergers pass every single-route
requirement in either cover. Across the two mergers, there
are three first-cut failures, each witnessed by every host
in both covers.

| Recorded merger | Starting pair | Output ranks | Only available wire after layer one |
| --- | --- | --- | ---: |
| 945 rows | 10, 12 | 5, 6 | 10 |
| 945 rows | 15, 16 | 5, 6 | 15 |
| 1,122 rows | 9, 13 | 5, 6 | 9 |

In each test the first matching compares the starting pair.
When a first-layer comparison joins any required input
pair, both of its outputs need a path into the required
output pair. The search imposes this on every shared
requirement using its existing wire-to-rank path variables.
It checks the full two-route condition by backward replay
on candidate networks and adds explicit disjoint paths
only for a violated requirement. This avoids storing
separate path circuits for all 1,507 demands.

The replay and Boolean encoding were checked against
exhaustive swap choices on 80 pinned two-route requests.
The combined conditional encoding also agrees with direct
enumeration on 108 small host disjunctions. The 45-second
run began with 369,537 clauses on 223 rows. It reached 813
encoded rows and added one explicit two-route circuit. The
full eight-layer host obligation remains open.
[Route replay](paired_rank_paths.py) · [Checks](check_common_merger_endgame.py)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 -X faulthandler d18-search/common_merger_host_search.py \
  --core 945 --endgame --paired-rank-paths --seconds 45
~~~

### Ordered routes for three consecutive ranks

Take four rows $x_0\subset x_1\subset x_2\subset x_3$,
with one new bit in each step. A comparator preserves
their coordinatewise order and the weight of each row.
Each consecutive pair therefore differs at exactly one
wire after every layer. The three changes occupy distinct
wires because a coordinate can change only once along the
chain. When two changes reach the same comparison, AND
takes the later change and OR takes the earlier change.
The change added last must finish at the lowest of three
consecutive output ranks, and the other changes must
finish at the next two ranks in reverse addition order.

For a fixed sequence of matchings, trace the three labelled
changes backward from those ranks. If just one change
occupies a comparison, it may come from either endpoint.
If both endpoints carry a change, the output labels must be
in the specified order and both input placements are possible.
This relaxes interactions with other wires. An absent ordered
route rules out the whole threshold chain. A four-wire control
has each of the three ordered pair routes separately and can
route the three marks with unrestricted labels. It cannot
route them together in the required order.

The 1,449 common rows witness 18,958 ordered three-route
requirements. Intersecting the requirements of the 99
complete projected images gives **24,311**. The witnessing
chain can vary among images. All 206 starts in this cover
must meet every one of those demands. The 1,122-row
merger passes every two-route check on the 1,449 rows and
fails their three-route test. The new 1,449-row merger
passes the demands from the common rows and fails 54
of the ordered demands from the complete images.

The search requires the common rows and the shared routes
in a single eight-layer model. It keeps first comparisons
active in any complete image, so comparisons that happen to
be redundant on the common rows are still available. It
checks ordered triples by backward replay and adds a route
circuit only for a violated requirement. Each route circuit
uses the same eight matchings as the common row constraints.
The exact interval check propagates the union of the two
endpoint reach sets at each comparison. Reaching a rank
forces reachability of every rank between it and the wire's
own rank. This applies at every cut after the first matching.

One merger of the common rows passes all the shared route
tests and has a reach gap four layers from the end. A
further merger passes both the shared routes and every
rank-interval check. These conditions, even in combination,
leave the eight-layer obligation open.

[Ordered route replay](ordered_rank_paths.py) ·
[Exhaustive small checks](check_common_merger_endgame.py) ·
[Merger with a reach gap](results/common-merger-majority-1449-routed.json) ·
[Merger meeting the combined conditions](results/common-merger-majority-1449-shared.json)

#### Ordered ranks forced by part of the first matching

Fix the first-layer activities of three marked wires, including
idleness where appropriate. Apply only the comparisons in
those activities to a complete image. Suppose the resulting
image contains four nested rows whose three changes are on
the marked wires. The other comparisons in the first
matching avoid these wires and their fixed mates. Their
inputs are identical in the four rows, so their outputs
remain identical across the rows. Every completion of the
fixed activities therefore preserves the three marked
changes and the weights of the four rows. The remaining
seven layers must provide the ordered routes for that chain.

For example, keep $(6,9)$ and $(11,12)$ in the first layer.
Applying just those comparisons gives a witnessing chain in
each of the 99 complete projected images. Its three changes
start at wires $(11,12,9)$ in increasing rank order and
must reach ranks $(8,9,10)$. The merger that passed the
earlier common rows, rank routes and interval checks has
both comparisons. Its last seven layers cannot route the
three changes in the required order. The condition depends
on two comparisons and allows every other first-layer
activity to vary.

The replay checks all 13 saved rank requirements against
all 99 complete images. In each case, fixing at most three
activities is enough to make the requirement apply to all
206 starts. The search checks a proposed first matching by
transporting its complete images forward and routing the
marks backward from the required ranks. On failure it
saves a guard only after confirming the chain with the
guarded comparisons alone. [Saved first-cut requirements](results/common-merger-majority-1449-first-cut-routes.json)

#### A disjunction from the complete images

Suppose row $x$ belongs to 96 of the 99 complete images,
row $y$ belongs to 91, and together they occur in all 99.
Any merger for any of the images must sort at least one
of $x,y$. The replay checks this with $x=124032$ and
$y=124160$. The merger that passes the shared route and
interval conditions fails both rows. Thus the two-row
disjunction gives a separate obligation common to all
206 starts.

Group the rows outside the common family by the set of
complete images containing them. If two groups' membership
sets cover all 99 images, every image contains all rows of
at least one group. Thus the cross-product of pairwise
row conditions is equivalent to one disjunction requiring
all of either group's rows to sort. The complete images
intersect in exactly the 1,449 common rows. The replay
counts 117,720 covering row pairs outside this intersection,
factored into 334 disjunctions involving 2,205 distinct rows.

The pair disjunctions permit inconsistent image choices.
The same problem occurs with all three-bundle disjunctions.
The bundles containing rows 80584, 79436, 13456 and 14996
together meet every image. Each triple misses some image.
Declaring just these four bundles unsorted passes the pair
and triple conditions, while no image is eligible.

Require one consistent image on all 173 of the covering
bundles. Each image determines a profile, namely the set of
bundles it contains. A profile containing a second profile
can be dropped from the disjunction, since sorting the
larger profile also sorts the smaller. The 99 images give
93 distinct profiles and **78 inclusion-minimal profiles**.
Any completion of any of the 206 starts must sort the common
rows and every bundle of at least one of these profiles.
This is a condition on the same eight matchings throughout.

The search chooses one profile with Boolean selectors, then
checks all its row obligations by packed replay. It adds a
row simulation when that row witnesses failure of a still
eligible profile. A probe keeps the same activation flag
even when several profiles need its bundle. The eager check
started with about 3.64 million clauses. Starting with four
probes reduced this to about 380,000, with the same projected
acceptance criterion. The bounded lazy run reached 26 probes
and was inconclusive. The follow-up reached 40 probes, all
[saved](results/common-merger-majority-1449-bundle-probes.json)
for replay. A restart with these probes and the saved row
disjunctions starts with about 420,000 clauses. First-layer
outputs share an exact switch flag whenever they depend on
the same set of possible comparisons.

More generally, if a candidate merger fails every complete
image, choose a set of its failing rows that meets every
image. A candidate completing any of those images must
sort at least one of the chosen rows. A row's sorting
circuit is shared by every disjunction that uses it. This
lets the eight matchings remain free under all the learned
disjunctions. Checking the candidate against the full
images either supplies a further disjunction or verifies a
full image merger. An independently verified refutation of
the shared constraints would close all 206 starts. The
bounded runs remain inconclusive. Learning disjunctions
from rows outside the common intersection increased the
saved set from seven clauses to 23. The
[saved clauses](results/common-merger-majority-1449-host-clauses.json)
are checked against all 99 images and loaded into later runs.

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/common_merger_majority.py --ordered-rank-paths
python3 d18-search/common_merger_majority.py --interval-cuts --host-clauses --bundle-cover --search-seconds 42
~~~

#### Choosing the complete projected image in one search

The complete-image model uses one selector for each of the
99 projections and one family of eight comparison matchings.
The selected image supplies the first matching's allowed
nonredundant comparisons, its maximality conditions and the
rank intervals after each possible first activity. Exact
reach intervals reduce the latter check to its two endpoints.
Rows belonging to the same projections share one activation
flag. The model adds row circuits only after finding a
counterexample and verifies positive candidates on every
row of the corresponding complete image.

A bounded complete-image run started with 278 row circuits,
reached 487 and learned eleven additional guarded rank
requirements. It remained inconclusive. An independently
checked refutation would cover the 206 starts with all
eight matchings free.

~~~sh
python3 d18-search/common_merger_majority.py --complete-images --guarded-first-routes --search-seconds 60
~~~

### Ranks forced after the first matching

Fix a wire and its first-layer activity, either idle or
compared to a specified mate. The output column for that
wire is determined by the activity alone. A comparator
gives an AND at its lower endpoint and an OR at its higher
endpoint. All other first-layer comparisons are disjoint.

From the column, a zero on a row with $z$ zeros witnesses
an attainable real rank at most $z-1$. A one witnesses a
rank at least $z$. The extremal Boolean witnesses give the
exact endpoints of the attained rank interval for a full
projected image. Thresholding a permutation that attains
an extremal rank recovers the corresponding witness, and
the [adjacent-rank exchange argument](stationary-rank-prefix.md#rank-tests-on-subsets-and-relabelled-images)
fills every rank between the endpoints. These intermediate
ranks are required even if the proposed tail has a hole in
its structural reach set.

Intersect the required intervals across hosts separately
for each wire and mate. The resulting interval is required
whenever the activity is chosen, for every host in the
cover. Intersect once more over a wire's activities to
obtain ranks it needs regardless of its first mate. For a
fixed tail, discard an edge if either output cannot reach
its required interval. Wires whose idle activity fails
must be covered by one matching in the remaining graph.

On both covers the rule excludes the last seven layers of
both recorded mergers, independently of the first matching.
The failures use just one wire each.

| Seven-layer tail | Wire at its input | Ranks required after every first activity | Missing structural ranks |
| --- | ---: | --- | --- |
| 945-row merger | 12 | Includes 5 and 6 | 5 and 6 |
| 1,122-row merger | 13 | Includes 6 | 6 |

The same rank certificates transfer to any tail with the
corresponding missing paths. The first witness depends on
an interior hole. Its two missing ranks lie between the
smallest and largest ranks structurally reachable from
wire 12, so a test using only the endpoints of that cone
would miss this exclusion.

Exact rank support for any fixed tail can also be computed
without enumerating real permutations. Reverse the tail
on sorted Boolean words to obtain its accepted inputs.
Within those inputs, compute reachability upward from the
all-zero word and downward from the all-one word through
single-bit steps. An edge adding wire $w$ to a word of
weight $k$ puts rank $n-1-k$ on $w$ exactly when the lower
word is reachable from the bottom and the upper word can
continue to the top. Such a chain specifies a real
permutation whose every threshold the tail sorts. This
removes fourteen additional wire-to-rank possibilities
from the 945-row merger's seven-layer tail, leaving 265
of its 279 structural possibilities.

The rank interval and chain computations agree with direct
real-permutation enumeration on four wires. Using the whole
interval for each first activity adds 1,058 clauses to the
223-row shared model. The 45-second run reaches 854
encoded rows. The unrestricted eight-layer obligation
remains open.
[First-activity checker](common_merger_first_ranks.py)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 -X faulthandler d18-search/common_merger_first_ranks.py --core 945
python3 -X faulthandler d18-search/common_merger_host_search.py \
  --core 945 --endgame --paired-rank-paths --first-rank-paths --seconds 45
~~~

### Limits of combining rank intervals one comparison at a time

Let $A,B$ be the two attainable input-rank intervals of a
comparison, and $L,U$ its attainable minimum and maximum
intervals. Their unions satisfy $A\cup B=L\cup U$.
Both endpoints of $L$ are strictly below the corresponding
endpoints of $U$. More strongly, form the table of all
distinct $x\in A$, $y\in B$ for which
$\min(x,y)\in L$ and $\max(x,y)\in U$. Every rank in each of
the four intervals must occur in its own projection of this
table. Actual input permutations provide the witnesses.

At a fixed cut, further require that every claimed wire/rank
incidence belong to a full permutation compatible with the
intervals. For intervals containing their wire indices, this
condition has an exact block test. Draw an arc $w\to r$ for
each incidence. The diagonal is available. A permutation
can realize an arc precisely when the arc lies on a cycle,
because the cycle extends by fixed points. If $w\to r$ has
no return path, the set reachable from $r$ is a closed
consecutive block containing $r$ and omitting $w$. It is
consecutive because each newly reached wire has an interval
containing that wire. Thus every incidence can extend
precisely when every consecutive block with no outgoing arc
also has no incoming arc.

All 100 projected images in the 208-start cover admit
**six-layer assignments** satisfying these tests. The
assignments also have the exact host intervals at cut zero
and after their first matching, the rank-band formula
bound at each cut, the normalized last three layers, and
singleton final intervals. Each comparator sequence fails
on an explicit host row. The [archive](results/merger-rank-marginal-controls.json.gz)
contains the intervals, layers, and failing row for each host.
The replay checks the assignments without SAT.

Every recorded assignment already disagrees with the true
host intervals after its second layer. For example, in
shape 106 the first matching leaves wire 3 idle and compares
6 with 11. Its second matching compares 3 with 6. The
resulting bit at wire 3 is $x_3\land x_6\land x_{11}$.
The host word with ones on $\{3,6,7,11,13\}$ makes this
output one with twelve zeros, so rank 12 is attainable.
The locally supported interval assignment gives this wire
an upper rank of 3. Every host in the cover provides a word
with those three input bits one and at most seven ones
in total. Thus this same two-layer pattern forces upper
rank at least 10 throughout the cover.

More generally, the exact upper endpoint for a pure AND
of input wires $S$ is $n$ minus the smallest weight of a
host row containing $S$. The dual rule for OR uses the
smallest number of zeros on a row avoiding all of $S$.
These are reusable witness queries on at most four wires
for the first two layers. They keep the co-occurrence
information missing from separate intervals. A bounded
refinement pilot learned 18,944 local interval facts in
45 seconds. It left the eight-layer obligation open.
[Independent replay](check_merger_rank_marginals.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/check_merger_rank_marginals.py
~~~

### Joint Boolean states in the last two layers

Before a normalized two-layer ending, the
[fourteen-state lemma](two-layer-capacity-proofs.md#fourteen-possible-local-states-with-a-one-run-obstruction)
limits each weight to a six-wire window. In the shared
search, a flag for each state requires the same ending
to sort that state. Fix the state and the zero count $z$.
Every penultimate activity has a known output bit.
Forbid an activity with a wrong output bit, except at
wires $z-1,z$ when the final matching pairs those wires.
Weight preservation then gives exactly one zero and one
one on that pair. These clauses test a state's acceptance
without constructing a separate two-layer circuit for it.

Small sets of states also give reusable incompatibility
clauses. For each row, mark every boundary strictly between
its first one and its last zero. If no row marks a boundary,
each row has the correct number of ones on either side.
Comparisons crossing that boundary can be removed because
internal sorting preserves the order across it. The marked
boundaries split the problem into independent consecutive
components. Within a component, every internal boundary
needs a crossing comparator on some row. The normalized
ending therefore has a connected graph there, so the
[path and four-cycle test](two-layer-capacity-proofs.md#only-paths-and-four-cycles-remain)
applies to the selected rows. This argument uses inversion
windows to find components and also works on row subsets
that are not full comparator images.

At width seventeen the 178 possible non-sorted states
give **4,571 incompatible pairs** and **1,950 incompatible
triples** within a weight span of two whose pairs all fit.
The same clauses apply to every host in the cover. The
ending model starts with 333,790 clauses for the same
223 input rows that use 370,595 clauses in the direct
model. The 45-second search left the cover open.

The catalogue gives a shorter rule for two nested rows
that differ in one bit. If both rows satisfy the
fourteen-state lemma, the pair fails precisely when
clipping to the union of their inversion windows gives
one of these patterns in wire order.

| Lower-weight row | Higher-weight row |
| --- | --- |
| `10010` | `10110` |
| `10010` | `11010` |
| `10100` | `10110` |

The clipping leaves at most seven wires because the two
zero counts are consecutive. For three nested rows at
consecutive weights it leaves at most eight. The finite
path test checks the displayed classification and shows
that in the three-row case, pairwise compatibility suffices.
The separate exhaustive check of normalized six-wire
endings verifies the pair and triple catalogue on that
width. [Catalogue](ending_state_conflicts.py) ·
[Replay](check_common_merger_endgame.py)

### Small interval proofs for the first four layers of the controls

Apply a fixed merger prefix to each complete projected
host and intersect the resulting images at the cut.
Different hosts can produce the same state from different
input rows. A proof on the shared states therefore excludes
that prefix at every host, including states that would be
lost by intersecting the input images before going forward.

For the two saved merger prefixes, just four fixed merger
layers suffice. There are four unknown merger layers left.
The certificate reuses the
[narrow ending catalogues](three-layer-endings.md#reusing-suffix-proofs-on-contiguous-rank-intervals):
a slice fixes all exterior bits to their sorted values,
lists the local first matchings that still admit three
more layers, and joins the lists against the same wide
matching. The 945-row control has an empty catalogue in
one seven-wire slice. The 1,122-row control has five
nonempty six-wire catalogues with no common wide choice.

| Fixed merger prefix | Shared states after four layers | Intervals, right endpoint excluded | Local catalogue sizes |
| --- | ---: | --- | --- |
| 945-row control | 137 | $[6,13)$ | 0 |
| 1,122-row control | 144 | $[2,8),[3,9),[5,11),[6,12),[9,15)$ | 25, 17, 11, 12, 17 |

The common images after five fixed merger layers also
give reusable three-layer obstructions. Five non-sorted
witness rows on nine wires exclude every final matching
for the first control. Eight such rows on eight wires
do the same for the second. Both five-layer replays use only the
rank-activity test, without branching on the next matching.
The four-layer exclusions hold at all 100 hosts covering
208 starts for the two specified prefixes.
[Prefix replay](check_common_merger_prefixes.py)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 -X faulthandler d18-search/check_common_merger_prefixes.py
python3 -X faulthandler d18-search/check_common_merger_endgame.py
python3 -X faulthandler d18-search/common_merger_host_search.py \
  --core 945 --endgame --paired-rank-paths --first-rank-paths --shared-ending --seconds 45
~~~

### Three-layer prefix families from shared swap witnesses

Start with the rows that have ones on the last two wires
of each aligned host. These ones remain in place in every
standard comparator layer. They allow the remaining
fifteen wires to be tested as an interval, irrespective of
what comparisons touch the two exterior wires. Clipping
preserves the adjacent final pairs and the penultimate
adjacent-block rule.

For each recorded merger, apply its first three clipped
matchings to these slices separately and intersect the
resulting row sets. A subset of 55 rows for the 945-row
control and 53 for the 1,122-row control suffices to refute
five more layers. The comparator CNFs use just matchings,
the normalized last-two-layer restrictions, and exact
Boolean trajectories. The archive contains an independently
checked LRAT proof for each formula. The checker regenerates
the CNFs from the listed rows and checks that every host
supplies every row.

The first three matchings can also vary. For each proof
row and host, choose one input trajectory that produces
the row. Require every comparison that swaps on any of
these chosen trajectories. An additional comparator may
be used whenever its two values are ordered in every
witness row **after** the required comparisons in that
layer. Its endpoints are disjoint from the required
comparisons, so these same values are present before it
and it cannot change them. Induction over the layers
preserves all proof rows. This gives the same refutation
regardless of which such extra comparisons are chosen.

The required swaps in the two families conflict in the
first matching. Their counts are therefore disjoint.
The matching recurrence counts all labelled choices
independently in each of the three layers.

| Witness family | Required comparisons by layer | Labelled three-layer prefixes | All three matchings have size eight |
| --- | --- | ---: | ---: |
| 945 | 7, 3, 3 | 335,846,016 | 7,929,900 |
| 1,122 | 6, 7, 3 | 897,984 | 72,090 |

Every one of these prefixes is excluded on the 100
projected images covering 208 starts. Both families require
the third-layer comparisons $(5,7),(6,10),(8,9)$ and impose
different requirements on the first two matchings. These
counts are for labelled prefixes of the aligned merger,
with no symmetry quotient.

After just two fixed merger layers there are 360 and 355
common states, respectively. Both entire common state
sets have verified six-layer sorters. Thus the common
intersection alone cannot exclude those two-layer prefixes.
The searches retaining the disjunction of complete hosts
after the two fixed layers are addressed below.
[Replay and matching counts](check_common_merger_three.py) ·
[Certificate rows](results/common-merger-three-certs.json)

The LRAT replays used `lrat-check` from
[drat-trim](https://github.com/marijnheule/drat-trim/tree/2e3b2dc0ecf938addbd779d42877b6ed69d9a985).

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/check_common_merger_three.py --checker /path/to/lrat-check
~~~

### Host-specific supports after two fixed merger layers

For the first two matchings of the 945 control, the 360
rows common to the entire cover have a six-layer sorter.
Partitioning the hosts lets a single proof use additional
rows shared by its group. The method starts from a sorter
of the common rows and selects a failing row that stays
present in a large group. It then tests all the rows
shared by that group in one six-layer formula.

| Host group | Projected images | Common non-sorted proof rows | Starts reached |
| --- | ---: | ---: | ---: |
| Main group | 97 | 346 | 202 |
| Remaining group | 3 | 672 | 10 |

The 346-row support adds just four rows to the 342
non-sorted states common to all hosts. The three remaining
images share a second obstruction. The two start sets
overlap in four starts, and their union is all 208.
Both exact comparator formulas have independently checked
LRAT proofs. The replay reconstructs each formula and
checks every proof row in the image of every listed host.
The constraints use adjacent final pairs, penultimate
adjacent blocks, and the usual co-saturation of the last
two layers, all among the six free layers.

Thus the specific first two matchings of the 945 merger
are excluded uniformly on the full projected cover.
[Host-specific replay](check_common_merger_two.py) ·
[Proof row supports](results/common-merger-two-945-certs.json)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/check_common_merger_two.py --checker /path/to/lrat-check
~~~

### Leaving three wires free in the second matching

Suppose the image after two partial matchings contains
a row set that cannot sort in six layers. If its rows
are ordered on the wires idle in the second matching,
every comparator between these wires fixes those rows.
The extra comparisons commute with the specified edges
in that layer. Thus the same obstruction works for every
completion of the second matching on the idle wires.
This argument only requires the proof rows to be ordered.

The 945 common rows also let us change the whole prefix
by a signed relabelling. Relabel the host, then carry the
wire labels through each layer of a hypothetical sorter.
When the labels reverse a comparison's orientation, swap
its output labels. For a complemented input, the desired
orientation reverses at every comparison. Both operations
produce standard matchings, and the original labels can
be recovered by the inverse signed relabelling. The
relabeled host contains all sorted input rows because
the common row set does. The standardized network fixes
those rows, and the original suffix sorts them at every
weight. The two outputs therefore agree after the
terminal relabelling, which must fix the whole sorted
chain. An obstruction for the standardized prefix
therefore also excludes its inverse image.

Use all eight comparisons of the original first layer
and remove $(8,13)$ from the second. The three free
wires are $0,8,13$. A proof support present at this
cut and ordered on these three wires excludes all four
ways to complete the second matching. The 72 signed
symmetries give 36 distinct partial prefixes with
disjoint sets of completions.

Five further six-layer LRAT certificates suffice. Four
refute supports found among the relabelled images with
the original second matching. Their supports are ordered
on $0,8,13$ and can be reused wherever they are also
present with $(8,13)$ removed. The fifth uses 363
non-sorted rows shared by the 19 images needed for the
remaining 20 partial-prefix and host pairs. Those rows
are already ordered on the three free wires.

The replay checks all 3,600 partial-prefix and host
pairs. For every pair there is a relabelled projection
whose cut contains an ordered proof support. This
excludes **144 two-layer merger prefixes** on each of the
100 complete projected images covering 208 distinct
starts. Other choices for the first two merger layers
remain open at these starts.
[Proof row supports](results/common-merger-two-orbit-certs.json)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/check_common_merger_two.py --checker /path/to/lrat-check --orbit
~~~

### Forbidden cut patterns constrain the tail before choosing early matchings

Work backward from a fixed six-layer tail $T$. Let
$A_w(T)$ be the weight-$w$ binary rows that $T$ sorts.
A pattern specifies bits on a subset of wires. If no
row of $A_w(T)$ has that pattern, the first two merger
matchings must avoid the pattern on every host input
row of weight $w$.

Encode only the first two matchings and the needed row
trajectories up to that cut. Each obstruction consists
of an input row and a forbidden pattern on its output.
One selector chooses a complete host. Every selector
implies the constraints for the proof rows it contains.
Other matchings at the front remain open. A comparison
repeated in both can be deleted from the first layer,
since the two copies commute past the disjoint edges
between them and have the effect of a single copy.

If this formula is unsatisfiable, **every** feasible
six-layer tail for a host in the disjunction must accept
at least one row in the union of the certified
weight-specific patterns. The same prefix refutation
therefore applies to any other tail that avoids the
union. Testing another tail needs only its backwards
Boolean image, with no new prefix search.

| Six-layer tail of the control | Pattern bans in the checked proof | Edited tails that avoid the same patterns |
| --- | ---: | ---: |
| 945 | 82 | 163 of 464 |
| 1,122 | 656 | 148 of 496 |

Both proofs cover the same 100 complete projected
images reaching 208 starts. They exclude every choice
of the first two merger matchings for the listed
tails. The edited tails delete one edge or re-pair
one or two edges in one of the first five tail layers.
Each edited tail is checked against its entire
accepted row set. Exact reverse replay validates all
pattern bans, and independent LRAT replay checks the
two early-matching refutations. The conditional
encoding agrees with exhaustive enumeration on 120
width-four host disjunctions with one or two open
matchings.

The same search left three and four open matchings
inconclusive in bounded runs. Ruling out the full set
of six-layer tails remains open.
[Tail replay](check_common_merger_tails.py) ·
[Pattern supports](results/common-merger-tail-certs.json)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/check_common_merger_tails.py --checker /path/to/lrat-check --variants
~~~

### Full threshold chains constrain both early matchings

Every word in a complete preparation image belongs to a
full threshold chain in that image. Extend a Boolean
preimage to a chain on the original inputs. A comparator
network preserves inclusion and weight, so its image is
still a chain with one word of each weight. The same
argument applies to the two open merger matchings. Hence
the earlier proof remains valid when its pattern union
avoids the words on full chains of the tail's acceptance
set. Boolean words accepted in isolation cannot help.

Full chains also give the exact possible ranks of each
wire at the tail input. A wire can have rank $n-1-w$
when two accepted chain words of weights $w$ and $w+1$
differ only at that wire. The lower word can be reached
from zero and the upper word can reach the all-one word,
so concatenating these paths realizes the rank even
when the two words were found on different chains.

Each activity of the second matching is either idleness
or a comparison. Only the first-layer activities at
its ports can affect the corresponding output columns.
Compute their minimum and maximum by AND and OR on the
host rows. The [rank interval argument](#ranks-forced-after-the-first-matching)
then gives an interval for each column, and intersecting
the host intervals gives ranks required at every host.
Discard a local combination if either interval includes
a rank absent from the tail's accepted chains.

For each second-layer activity, keep only compatible
first-layer activities that meet these interval tests.
An activity must have such support on each of its ports.
Project the two resulting domain graphs to activities
that occur in a matching, using a shared covering table
for each graph, and repeat. An empty domain excludes
every choice of the two open matchings. The normalization
moves a second comparison earlier if both ports are idle
in the first layer and drops repeated comparisons. Both
changes preserve the image at the tail input. A first
comparison that never swaps on the host can be dropped.

| Tail family | Tails tested | Forbidden patterns | Added by full chains | Added by rank matching | Total excluded |
| --- | ---: | ---: | ---: | ---: | ---: |
| 945 | 465 | 164 | 25 | 55 | 244 |
| 1,122 | 497 | 149 | 51 | 37 | 237 |

The matching tests use the full images on the same
100-host cover. They replay without SAT, and the two
pattern certificates need only be checked once. The
chain and rank calculations agree with direct
enumeration on width-four controls.

The unrestricted search can also impose each certified
pattern union as an existential witness at the tail
input. The circuit asks the entire suffix to sort that
witness while respecting its weight and pattern. This
applies while all eight matchings are open. A bounded
run on the complete projected host family remained
inconclusive.
[Matching replay](two_matching_tail_ranks.py) ·
[Unrestricted search](common_merger_host_search.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/common_merger_host_search.py \
  --core 945 --endgame --paired-rank-paths --first-rank-paths --tail-patterns --seconds 75
~~~

### Certificate sizes propagate through three and four open matchings

Write $(a,b)$ for bounds on the fewest fixed ones and
fixed zeros that force a wire's Boolean value on the
original inputs. The full projected two-layer image
gives the exact initial sizes. If the input bounds of
a comparison are $(a,b)$ and $(c,d)$, valid bounds for
its minimum and maximum are

$$
(a+c,min(b,d)),qquad (min(a,c),b+d).
$$

The minimum can be forced to one by the union of two
one-certificates, and to zero by either zero-certificate.
The maximum obeys the dual rule. Capping a size at the
width preserves the bound. Sharing input variables can
make these bounds less tight.

Use the tail's accepted full chains to find the
consecutive rank band $[l,u]$ containing each wire's
own rank. That band is required because actual ranks
attained at a wire form an interval and the sorted
chain is present. The prefix therefore needs at least
$(n-u,l+1)$ in its certificate profile on that wire.
The [rounded certificate depth bound](rank-formula-bound.md#rounding-the-two-certificate-bounds-separately)
requires $\lceil\log_2(n-u)\rceil+\lceil\log_2(l+1)\rceil\le h$
for a prefix of depth $h$.

For the remaining tails, propagate the two certificate
sizes together. Start with one profile entry per wire
and allow every local comparison or idle activity in
each open layer. At the tail input remove pairs below
the required sizes. Then work backward from that cut.
For a comparison on two wires, keep only the
transitions whose two input and two output profiles
are all still possible. Project the supported
activities to one matching and keep the profiles
that occur on its supported activities. Repeat
through all open layers. Any actual prefix produces a
sequence of upper profiles that survives every step.
An empty domain for every starting profile rules out
the tail without choosing any early matching.

| Tail family | Open merger matchings | Tails tested | Certificate depth | Added by profile matching |
| --- | ---: | ---: | ---: | ---: |
| 945 | 3 | 353 | 15 | 3 |
| 1,122 | 3 | 385 | 8 | 5 |
| 945 | 4 | 273 | 1 | 0 |
| 1,122 | 4 | 305 | 1 | 2 |

The matching replay reuses the 65 distinct initial
profiles of the 100 complete projected images that
cover 208 starts. The certificate-depth exclusions apply
to any seventeen-wire preparation of the indicated
depth. Each rejection also applies if any comparisons
are deleted from the tail's last matching. A word
sorted after those deletions is still sorted when the
deleted disjoint comparisons are restored, so the
tail's acceptance set can only shrink when deleting them.

Both recorded five-layer control tails survive this
profile test. The bounded exact search with three
open matchings also remains inconclusive for the 945
control. The larger exclusion families concern edited
tails.
[Certificate profile replay](tail_certificate_profiles.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/check_common_merger_tails.py --checker /path/to/lrat-check --profile-variants
~~~

#### Reusing a tail on contiguous rank intervals

Fix a proposed tail and start with singleton rank
domains at its output. Work backward through its
comparisons, taking unions at their input ports.
Before taking a union, the lower output can keep
only ranks strictly below the upper output's maximum
possible rank. The upper output can keep only ranks
strictly above the lower output's minimum possible
rank. At the same cut an assignment of rank $r$ to
wire $v$ needs a directed cycle through the arc
$v\to r$ in the domain graph. Indeed any actual
assignment is a permutation and its arcs decompose
into cycles. Iterate these two deletions before
rewinding each matching. Every rank in a permutation
that the tail can sort survives the deletions.

The resulting domains give certificate demands at
every cut of the known tail. If the unknown preparation
has depth $h$, start with available depth $h$ at
each wire. An idle wire retains its available depth.
Each comparison gives both ports one plus the
larger of their two available depths. Comparing
the demands to these depths can rule out a tail even
when the first cut of the tail passes the test.

For a contiguous interval $[l,u)$, fix the exterior
inputs below $l$ to a common low sentinel and those
at or above $u$ to a common high sentinel. Exterior
comparisons are then ordered whenever they touch the
interval. The network restricted to comparisons
inside the interval must sort its $u-l$ free inputs.
The same backward check applies to this narrower
tail. One such contradiction excludes the wide tail
for every preparation.

For example, in the last five layers of the
[second eleven-layer control](results/e18_4_d11.json),
replace $(0,9),(7,11)$ in the first of those layers
by $(0,7),(9,11)$. The modified tail passes the
full-width check with a five-layer preparation. On
the interval $[1,18)$, wire 7 at cut five needs
certificate sizes at least six and five. Their
rounded depth bound is six, so this tail cannot
complete any depth-ten candidate.

| Tail source | Tail layers | Candidates | Structural rank bounds at first cut | Added at full width | Added on proper intervals |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dobbelaere | 3 | 397 | 2 | 2 | 0 |
| Dobbelaere | 4 | 501 | 139 | 10 | 0 |
| Dobbelaere | 5 | 605 | 223 | 31 | 0 |
| Second control | 3 | 229 | 0 | 0 | 0 |
| Second control | 4 | 376 | 2 | 3 | 0 |
| Second control | 5 | 523 | 50 | 27 | 59 |

Each family contains the control tail and the
same single-layer edits used for the earlier
tests. Both unedited controls pass at their
actual total depth of eleven. All excluded
candidates are ruled out for all 411 starts.
The tail families tested here leave unrestricted
completions open.
[Tail rank-depth replay](tail_rank_depth.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/tail_rank_depth.py
~~~

#### A rank-band obstruction for the original eighteen-wire cover

The profile calculation also runs directly on the
411 normalized eighteen-wire starts. The first
matching forms disjoint pairs. Two ports compared in
the second matching therefore depend on disjoint
input sets unless they were already compared to each
other. On disjoint sets the certificate-size formula
is exact. A repeated comparison leaves the profile
unchanged. This computes the original preparation
profiles without generating the full Boolean images.

For a five-layer tail, the connected rank band of
each wire in its **structural** reach set is an
upper bound on the wire's attainable interval.
Every value follows a structural path. In the
unfolding of the last five layers of the Dobbelaere
control, these bands include rank zero alone on
wire zero and rank seventeen alone on wire seventeen.
Using all eighteen bands together yields the
following exclusions with layers three through five
unrestricted.

| Source of the structural rank bands | Original starts excluded |
| --- | ---: |
| [78-comparator eleven-layer sorter](results/dobbelaere18-78-11.json) | 361 of 411 |
| [Second eleven-layer control](results/e18_4_d11.json) | 55 of 411 |

The conditions concern rank bands. They exclude any
five-layer tail whose bands lie inside the listed
source bands on every wire. A smaller band raises
the required certificate sizes, so no profile
eliminated by the larger bands can become feasible.
For the Dobbelaere bands, the outer wires with a
certificate demand of at least nine can each drop
their other demand. This keeps 26 of the 34
inequalities and still excludes 297 starts.
This rule leaves starts open when other tail bands
remain possible. The full-cover replay verifies the
cover digest and both saved sorters.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/check_common_merger_tails.py --full-cover
~~~

### Crossings required across rank boundaries

A rank boundary $c$ separates the first $c$ wires
from the rest. If the suffix never compares across
it, then every input with exactly $c$ zeros must have
all its zeros on the first $c$ wires before the suffix.
Thus at most $c$ wires can carry a zero on any such
input. It suffices to bound how many wires have
zero-certificate size at most $c$. A minimum
zero-certificate can always be extended to exactly
$c$ zeros when it uses at most $c$ inputs.

For zero-certificate sizes, a comparison with input
bounds $p,q$ gives output bounds $\min(p,q)$ and
$p+q$. To count the entries at most $c$, replace
every larger bound by $c+1$ and set those entries
aside. A comparison involving an entry above $c$
preserves the multiset at most $c$. Among the
remaining entries, an additional comparison on two
idle wires can only increase the sorted bounds
coordinatewise. Since future matchings are free in
this relaxation, we can pair as many remaining
entries as possible in each layer. For a pair, keep
its smaller entry and keep the sum if it is at most
$c$. This gives a recursion indexed by a multiset
and the number of layers remaining.

After one layer from independent inputs, a
maximum-size matching gives an upper multiset of
ones and twos. Applying the recursion for four
further layers gives the following lower bounds on
the number of wires that can carry a zero. The
one-certificate version follows by reflection and
complementation.

| Width | 2 zeros | 3 zeros | 4 zeros | 5 zeros | 6 zeros | 7 zeros | 8 zeros | 9 zeros |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 16 | | | 5 | 6 | 7 | 8 | 9 | |
| 17 | 3 | 4 | 6 | 7 | 8 | 9 | 10 | |
| 18 | 3 | 4 | 6 | 7 | 9 | 10 | 11 | 11 |

At width eighteen, every boundary $2$ through $16$
therefore needs a comparison after layer five, for
every possible prefix. After removing redundant
comparisons, [tail components are consecutive rank
intervals](stationary-rank-prefix.md#rank-tests-on-subsets-and-relabelled-images).
Consequently the last five layers of a depth-ten
sorter must have one component containing wires
1 through 16. Using the exact first-two-layer
profiles adds boundary 1 in 48 of the 411 starts
and boundary 17 in 15. In 15 starts the last five
layers must be connected on all eighteen wires.

At the middle boundary the table gives at least
eleven positions that can carry one of the lowest
nine values after layer five. There are also at
least eleven positions that can carry one of the
highest nine. Thus at least four positions need
tail paths to both halves. There must be at least
two positions in each half that can reach the other
half. If the middle boundary has only one late
crossing, it cannot be in layer six. A sole crossing
in layer seven would need a layer-six comparison
feeding each of its two input ports.

The same recurrence with four open matchings after
the original two layers gives later deadlines on
the full cover. For a threshold $k+1$, give each
size $a$ a weight $f_j(a)$ when $j$ layers remain.
Use $f_0(a)=1$ for $a\le k$ and $f_j(k+1)=0$.
An idle wire requires $f_j(a)\le f_{j-1}(a)$.
A pair with $a\le b$ requires

$$
f_j(a)+f_j(b)\le f_{j-1}(a)+f_{j-1}(\min(a+b,k+1)).
$$

Summing over the pairs and idle wires and iterating
shows that the current total weight is a lower
bound on the final count of sizes at most $k$.
A total above $k$ rules out the current multiset.
The replay checks each inequality with integers
after scaling the [stored weights](results/rank-boundary-potentials.json).
It uses the weights to prune the exact recurrence.

| Boundary | Starts needing a crossing after layer six |
| ---: | ---: |
| 1 | 0 |
| 2 | 48 |
| 3 | 48 |
| 4 | 369 |
| 5 | 293 |
| 6 | 369 |
| 7 | 293 |
| 8 | 219 |
| 9 | 48 |
| 10 | 199 |
| 11 | 200 |
| 12 | 352 |
| 13 | 216 |
| 14 | 352 |
| 15 | 15 |
| 16 | 15 |
| 17 | 0 |

In 369 starts, at least two distinct boundaries
must be crossed in layers seven through ten. In
352 starts, those layers must cross every boundary
in $\{4,6,12,14\}$. A single comparison can cross
several boundaries. With five open matchings, the
scalar recurrence gives zero crossing deadlines
after layer seven. These deadlines constrain
possible tails and leave all 411 starts open
under this argument.

#### Rank intervals that must have exits

Number wires and ranks from zero. If a wire is always
confined to ranks in $[l,u)$, its certificate sizes are
at least $18-u+1$ and $l+1$. Thus no wire at depth $h$
can be confined to that interval if

$$
\lceil\log_2(18-u+1)\rceil+\lceil\log_2(l+1)\rceil>h.
$$

Each of the wires in such an interval must have a
path to an exterior rank through the suffix. In
particular no two boundaries in $\{l,\ldots,u\}$ can
both be uncrossed. Otherwise the smaller interval
they enclose would confine the ranks on every wire
it contains.

At cut six this applies to $[4,10)$ and $[8,14)$,
with certificate demands $(9,5)$ and $(5,9)$.
At most one boundary in each of $\{4,\ldots,10\}$
and $\{8,\ldots,14\}$ can go uncrossed. Hence at
least **nine of boundaries 4 through 14** still
need a crossing in the last four layers of any
depth-ten eighteen-wire sorter.

At cut seven it applies to $[8,10)$, with demands
$(9,9)$. Thus at least **two of boundaries 8, 9
and 10** still need a crossing in the last three
layers. Both central wires must have paths out of
the central pair. The conclusions hold for every
preparation, including all 411 starts.

More generally, each comparison that connects the
interval to its exterior in the $j$th suffix layer
can be the first exit for at most $2^{j-1}$ of the
initial interval wires. Trace the comparison's
interior port backward for $j-1$ layers to see the
bound. The sum of these capacities over the exits
must be at least the interval length. In particular,
a sole exit from either six-wire interval after
layer six would have to be in the last layer.

In fact the two six-wire intervals together need
at least three distinct effective comparisons
connecting one or both to their exteriors after
cut six. If both intervals have a sole exit, the
first three suffix layers preserve membership in
both. Then wires 4 through 7 and wires 8 through
9 cannot all reach the same sole exit of $[4,10)$.
If just one interval has a sole exit and there are
two comparisons in total, this last-layer exit
would have to serve both intervals. An adjacent
last-layer comparison cannot do so since their
boundaries are distinct.

The remaining two-comparison possibility has both
comparisons serving both intervals. Wires 8 and 9
need a route out, so one comparison must connect
this middle pair to the exterior of both intervals.
The other must connect $[4,8)$ to $[10,14)$, since
wires in either group need an exit and can only
leave their group through this comparison. All four wires in
each group must reach this comparison's port in
their group, so it cannot occur before the
penultimate layer. It also cannot occur in either
of the last two layers. Its endpoints are neither
adjacent nor in neighboring final blocks, since
wires 8 and 9 lie between the groups and no final
comparison crosses both intervals.

#### Keeping both certificate sizes at the middle boundary

At cut six, write $(a,b)$ for the upper bounds on
the one- and zero-certificate sizes of a wire,
each clipped at ten. A comparison of $(a,b)$
with $(c,d)$ gives the two types

$$
(\min(10,a+c),\min(b,d)),\qquad
(\min(a,c),\min(10,b+d)).
$$

If no comparator crosses the middle boundary after
layer six, an input with nine zeros must already put
every zero in the left half at that cut. Thus a wire
on the left must have $a=10$, and a wire on the right
must have $b=10$. A terminal type with both entries
below ten is forbidden. At most nine wires can be
eligible only for the left half, and at most nine
can be eligible only for the right half.

For each of the four free matchings, count the
comparisons of each unordered pair of types and
the idle wires of each type. These counts are
nonnegative integers. Each matching must consume
exactly what the previous matching produced.
The first matching consumes the given two-layer
profile, and the final matching is subject to
the terminal conditions above. This relaxes
wire positions and reuses the same calculation
for every start with the same multiset of types.

The proof files establish infeasibility for eight
profiles shared by 161 starts. Every one of these
starts needs a comparison across boundary nine
in layers seven through ten. This adds 113 starts
to the 48 already covered by the scalar test.
The [replayer](rank_boundary_joint.py)
rebuilds the integer flow from the original cover
and checks its equality with each certificate's
input constraints before invoking the independent
[VIPR checker](https://github.com/scipopt/vipr/tree/35f6fbf69e2765ebb8a195cf53c04d0d24f7f10c).
The proof files were generated with SCIP in exact
LP mode, with presolving, separation and conflict
analysis disabled. Replay uses neither SCIP nor SAT.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/rank_boundary_joint.py --checker /path/to/viprchk
~~~

#### Deleting the only late crossing

Suppose just one comparison crosses boundary $c$
after layer five on eighteen wires. For
$3\le c\le16$, its lower port cannot carry the
global minimum. If it could, fix the input that
sends the minimum there to a low sentinel. This
sentinel has stayed in the left block since layer
five, because no earlier late comparison crosses
the boundary. It stays there at the crossing.
Deleting its track leaves a seventeen-wire sorting
network with no late real comparison across its
boundary $c-1$, contrary to the width-seventeen
bound. For $2\le c\le15$, the dual argument excludes
the global maximum at the upper port.

There is a two-crossing version for $5\le c\le13$.
Suppose a low sentinel starts in the left block at
cut five and stays on the lower port at one
crossing. Suppose a high sentinel starts in the
right block and stays on the upper port at the
other. These paths stay in their respective blocks
through the tail. In a normalized start the
perfect first matching gives each sentinel's path
two possible original inputs, so they can be chosen
distinctly. Removing both paths leaves a late
boundary between groups of sizes $c-1$ and $17-c$,
both at least four. The width-sixteen bound
excludes it.
[Boundary replay](rank_boundary_cuts.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/rank_boundary_cuts.py --layer-six --layer-seven
~~~

### Coupling the eight-wire preparations of an endpoint release

Let $C_5(r)$ be the minimum number of preparation comparisons
before five sorting layers on $r$ wires. The
[seven-wire first-layer bound](../depth-hand-proofs/h9.md#75-a-proof-of-p7)
gives $C_5(7)\ge2$. A preparation with at most one comparison
fits into a single layer and leaves a six-layer network with
at most one first-layer comparison.

Consequently $C_5(8)=3$, and an eight-wire preparation at
equality consists of three disjoint comparisons after
removing deterministic gates and tracking their fixed
permutations. If a preparation with at most two comparisons
has a gate, a signed singleton through its first gate leaves
at most one comparison on seven wires. With three comparisons,
if a track is reused, take the earliest reuse. Pin the input of
that track with the sign that keeps the singleton on the track
through its first comparator. This erases both comparisons
and again leaves at most one on seven wires. The
[six-layer eight-wire sorter](../depth-hand-proofs/results/eight-wire-first-layer-profile.json)
attains the bound. With five layers left, any preparation at
equality needs four effective comparisons in its next layer.
Three would leave at most six comparisons before the final
four layers, below the [bound $C_4(8)=7$](proof-reuse-review.md#a-sharp-four-layer-preparation-bound).

An endpoint release retains nine real inputs, including the
isolated pair. Make two further restrictions. In one, pin the
lower input of the pair to a low sentinel. In the other, pin
the upper input to a high sentinel. Use sentinels inside the
two outer sentinel bands so that the new sentinel travels
with the original nine real slots. The low and high paths
are on distinct slots after the comparison of the pair. A
matching keeps them distinct. If a gate compares both of their
current slots, the low path takes the low output and the high
path takes the high output. Therefore the two eight-wire
supports at cut five intersect in seven slots.

If both preparations have three effective comparisons at cut
five, the sixth matching must pair each eight-wire support
internally. Their intersection would then also be a union of
matching edges, which is impossible with seven slots. At
least one of the two preparations needs four comparisons by
cut five.

This gives a requirement on the fifth matching before any
sixth matching is chosen. At cut four, let $g_-,g_+$ be the
two counts and $E_-,E_+$ their effective comparison sets.
For a fifth matching $M$, set $q_i=g_i+|M\cap E_i|$.
Require both $q_i\ge3$ and at least one $q_i\ge4$.
Every view with $q_i=3$ must also have disjoint preparation
comparisons. In particular, any reused track already
present at cut four raises its view's fifth-layer quota
from $3-g_i$ to $4-g_i$.

The checker tests one archived five-layer prefix per start.
Among the 220 starts represented by this reduction, there
are 47,128 distinct signed releases when the surviving pair
is included in the key. The eight-wire count excludes 46
release views. The equality shape excludes 407, and the
common sixth matching excludes 109. The paired obstruction
acts alone among the three eight-wire tests on 42 releases.
In 35 releases across 15 starts an eight-wire test fails
while that release meets the nine-wire cut-five count.
Other normalized nine-wire restrictions already reject
each of those archived prefixes. The audit gives no new
exclusion beyond all the previous count checks on this
sample and no fully excluded two-layer start.
[Preparation budget checker](endpoint_preparation_budgets.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/endpoint_preparation_budgets.py
~~~

### Projecting the singleton deadline across two matchings

Take a signed cut two layers before the deadline. Store the
current signs and the physical positions of all real
singleton components. Different restrictions with the same
signs can share one entry marked with the union of their
singleton positions.

Given the first matching, discharge a marked position if it
compares with a real. Otherwise route the singleton past its
sentinel partner, or keep it on its idle wire. Its new
position must compare with a real in the second matching.
Intersect the possible partners at that position across
the restrictions and require one matching satisfying the
domains. The cached cut data therefore apply to all
candidate first matchings without rerunning the prefix.
The projection agrees with recomputing the interaction
components after the first matching on randomized controls.
In a pilot of 1,200 proposed fifth matchings from 20
archived cut-four prefixes with singleton witnesses, the
projection supplied requirements on 900. The join with
the first-layer rank-capacity check gave no new exclusion
on that pilot.

There is a direct consequence before either matching is
chosen for the full small-component split above. Take a
cut one layer earlier than in the preceding theorem and
let $c_1,c_2$ count the full-width crossings in the two
pending matchings. On the shorter component, let $E_1$
and $E_2$ be their crossing positions. Use sorted signed
inputs in that component to leave a single real at any
chosen position $y$. If $y\notin E_1$, it stays on
that wire through the first matching. The only shorter
positions that can then contain a real other than $y$
are in $E_1$. In the second matching $y$ must therefore
be in $E_2$ or compare to a position of $E_1$. One
second-layer matching can use each of those positions at
most once. It follows that $b\le2c_1+c_2$. Thus on a
$15+3$ split at cut four, one fifth-layer crossing
followed by a wholly internal sixth layer is impossible.

### Rank ranges and a matching shared by the restrictions

Let the two component sizes be $a\ge b$, with $a\ge t$ and
$a+b\le 2t$. At the first suffix matching every wire of the
shorter component must compare into the larger one. This
also applies at $2t-1$ real wires, where a partner position
can remain unused.

Let the local rank ranges of the two endpoints be $[l,h]$ and
$[u,v]$. The ranges of their minimum and maximum are

$$
[\min(l,u),\ h+v],\qquad
[l+u+1,\ \max(h+b,v+a)].
$$

Fix any pair of attainable local ranks. Independence realizes
both at once, and interleavings give the endpoints from the
two-run rank bound. The displayed extrema use the two lower
endpoints or the two upper endpoints. These rank sets are
intervals by the
[adjacent-rank exchange argument](stationary-rank-prefix.md#rank-tests-on-subsets-and-relabelled-images)
on the entire restricted prefix, including the comparison.

Write $s=v-u$ for a shorter-component wire's rank spread.
Requiring both destination intervals to have at most $t$
ranks gives

$$
a-t+s\le l\le h\le t-1-s.
$$

Thus its partner must be in the central interval trimmed by
$s$ positions on each side, even when the larger component
is sorted. Put $q=2t-a-b$. Wires whose spread is at least
$j$ fit into at most $\max(0,b+q-2j)$ distinct partner
positions. For $j\ge1$, the shorter component must therefore
have at least $\min(b,\max(0,2j-q))$ wires with spread less
than $j$. At saturation at least two wires of a shorter
component of size at least two have a fixed local rank.
The same holds in both components when they have equal size.
A shorter component of size two or three is already sorted
up to a fixed placement, since fixing all but one rank also
fixes the last. One below saturation, at least one local rank
is fixed.

The [checker](merger_rank_capacity.py) uses the two exact
intervals to compute a partner domain for each mandatory
wire. The restrictions all see the same physical first suffix
matching. Intersect the domains of a wire across the
restrictions, discard edges forbidden at either endpoint,
and test whether the graph has a matching covering the
mandatory wires. This can reject a prefix before choosing
the next layer. Connected restrictions need only component
routing. Boolean columns are computed only on two-component
restrictions. The column's global lower rank equals its local
lower rank, and its global upper rank is its local upper rank
plus the opposite component size. Full input weights give the
two global endpoints exactly by thresholding.

For example, consider a prepared sorted run of length four
and a singleton, with two layers remaining. Fixing a low
sentinel in the run forces the singleton to compare to the
third original run position. Fixing a high sentinel forces it
to compare to the second. Each restricted partner graph is
feasible, and their requirements cannot be met by one matching.

### Requiring a crossing one layer earlier

Suppose the cut one layer earlier already leaves two
components. As long as the next matching stays within the
components on the real tracks, the same sizes persist. Its
within-component gates must produce the required central-band
columns and fixed-rank columns by the new cut. Computing the
best attainable count of each kind gives a necessary test for
leaving the components separate.

Use the current number of acceptable columns as the baseline.
Each internal edge contributes its change in that number,
computed from the conjunction and disjunction of its two
columns. The sum is exact on a matching. Zero and negative
gains may be omitted when maximizing a single count.
The checker memoizes the optimum over remaining wire sets.
It checks for $b$ columns in the larger component whose
entire local rank interval is within $[a-t,t-1]$. It also
checks for the required fixed-rank columns in the shorter
component, or in both at equal sizes. A failed count requires
a real comparison between the two components in the next
layer. Passing all the counts leaves a joint obligation.

## Consequences for sorting prefixes

Fix signed infinities outside the real wires and track the
components of the retained real comparisons. The cut image contains
the product of independently sorted runs from those components
by the [component transfer](three-component-obstruction.md#seven-merger-shapes-suffice).
Consequently, at cut six of a depth-ten sorter on 18 wires,
**every restriction to 15 or 16 real wires must have at most two
components**. This strengthens the existing [connectivity rule
for 17 and 18 reals](two-run-connectivity.md) by covering two and
three deleted wires. With one layer to go before the cut, a
restriction with $k$ components requires at least $k-2$
comparisons between different components in that layer.

At sixteen reals, a $15+1$ split at cut six would have produced
the median of fifteen inputs in six layers. The strict bound
requires seven. Thus **every two-sentinel restriction has
no singleton at cut six**. Any real track isolated at cut five
in such a restriction must compare to another real track in
layer six. The checker adds this required set of edges before
the sixth matching is chosen. When two components of other
sizes remain, the rank ranges constrain layer seven. If a
15- or 16-real restriction at cut five has two components
that cannot prepare the required columns in one internal
matching, it must join them in layer six.

[The checker](merger_rank_capacity.py) computes these requirements
from the signed track components before choosing the next matching.
It normalizes the first-layer sentinel placements because exchanging
the two inputs of a first-layer comparator preserves its output
image up to renaming the real inputs. The same rule applies at any
width and with any $d\ge2$ remaining.

The nine saved six-layer prefixes in the component controls,
including the three alternate sixth layers, are connected under
all 7,140 restrictions to 15 or 16 reals. The known eleven-layer
sorter also passes those restrictions at cut seven with four
layers left. With three layers left, the same seven-layer prefix
would pass nine-real connectivity on all 710,828 normalized
placements and fail the seven-real test. Put low sentinels on wires
0, 1, 2, 6, and 10 and high sentinels on wires 8, 9, 11, 13,
16, and 17. The components at cut seven are the singletons
on wires 8 and 9 and the five-wire component
\(\{3,4,7,10,13\}\). The rule has yet to exclude a two-layer D18
start.

The following control is connected under all 37 restrictions
with zero or one sentinel. Fixing wire 0 low and wire 17 high
leaves three components of sizes 5, 5, and 6, so this prefix
needs at least five more layers.

~~~text
0–5  1–4  2–3  6–8   7–17  9–10  11–15  12–16  13–14
0–10 2–4  3–5  6–8   7–9   11–13 14–17  15–16
0–13 1–4  2–17 3–5   6–7   8–10  11–16  14–15
0–5  1–2  3–4  6–10  7–9   8–17  11–16  12–13  14–15
0–6  1–3  2–5  7–8   9–10  11–16 13–17  14–15
0–12 1–3  2–5  4–17  7–10  8–9   11–14  15–16
~~~

### A prefix distinguished by the singleton rule

Take the first six layers of the
[known eleven-layer sorter](results/dobbelaere18-78-11.json)
and remove $(6,9)$ from layer three, $(6,16)$ from layer five,
and $(5,6)$ from layer six. It is connected under every
restriction with zero or one sentinel. Every restriction to
15 or 16 reals also passes the sorted-run rank-capacity test.
Fixing input 0 low and input 14 high leaves wire 6 isolated
from the other 15 reals at cut six. The singleton rule excludes
four-layer completion. At cut five it requires wire 6 to
compare with a real partner in layer six on the same restriction.

The original eleven-layer sorter passes the checker at cut
seven with four layers remaining. At width four, three layers
sorting a triple followed by two layers inserting a singleton
give a positive control at the preparation depth where the
deadline permits a singleton.

### A prefix distinguished by the central-band rule

Take the first six layers of the same eleven-layer sorter and
remove $(1,4),(9,10)$ from layer two, $(1,13)$ from layer three,
$(0,1),(14,15)$ from layer four, and $(1,11),(15,17)$ from
layer five. It passes the component-count and singleton
tests. Fixing inputs 2 and 15 low leaves two components of
sizes 14 and 2, with the pair on output wires 8 and 15. The
pair is sorted. None of the 14 other outputs has its local
rank interval contained in $[6,7]$. This already rules out
every first suffix matching on that restriction. The
one-layer test also shows that the two components at cut five
cannot produce the needed columns with any internal sixth
matching. Thus layer six must join them on that restriction.

The exact crossing intervals agree with direct replay of all
real input orders through width seven on small independent
component controls. An eight-wire sorter that prepares two
sorted fours and then merges them in three layers passes the
partner-domain check. The one-layer count agrees with direct
matching enumeration on small column controls.

Among the [48 archived cut-five controls](prefixes/symbeam_pb_d5.jsonl),
the one-layer test adds a sixth-matching crossing requirement
on zero-based rows 15, 18, 37, 38, 39, and 40. The prior
15- and 16-real component tests give no sixth requirement on
those controls. Joining the new scopes with the full-image
rank-capacity graph and the 17- and 18-real connectivity
requirements still leaves a sixth matching for each of the
six controls. They have separate
[suffix exclusion certificates](sixth-matching-compatibility.md).
