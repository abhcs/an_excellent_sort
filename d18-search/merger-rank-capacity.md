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
