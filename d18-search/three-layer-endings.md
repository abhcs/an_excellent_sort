# Reducing a three-layer ending to a covering matching

Fix a full Boolean comparator-prefix image $X$ and ask whether
three more layers $F,P,N$ can sort it. The
[last-two-layer normal form](d13_feedback_round9_data_ending.md)
allows the final layer $N$ to be adjacent and requires each
penultimate edge to join adjacent blocks of $N$. The blocks are
the final pairs and idle wires. Redundant comparators can be
deleted without changing the prefix image.

For a chosen $N$, precompute the required zero and one rows on
each wire immediately before $N$. These are the sorted bits
except that a final pair $(a,a+1)$ has no requirement on its two
wires for cut states with $a+1$ zeros. All other wires are correct
on such a state. Weight conservation leaves one zero and one one
on the exempt pair, so $N$ sorts it.

An activity of $F$ is a comparator partner or idleness. Its
Boolean output column on $X$ is known. Store the following
conditions using those columns.

* A wire may be idle in $P$ when its column meets both required
  row masks.
* An allowed $P$ edge $(a,b)$ is present when the columns of
  its endpoints, combined by AND at $a$ and OR at $b$, meet
  both endpoints' requirements. It depends on just two activities
  of $F$. Incompatible first-layer activities can be discarded
  before making this test.

For fixed $F$, the uncovered requirements are precisely the
wires that cannot be idle. One matching in the allowed $P$ graph
must cover them. This condition is necessary and sufficient and
requires no enumeration of the possible matchings $P$.

During the search for $F$, allow any $P$ edge supported by at
least one pair of currently allowed $F$ activities. Require a
wire to be covered whenever none of its allowed activities permits
idleness in $P$. This relaxed graph contains every possible
middle matching. If it has no covering matching, the branch is
impossible. Apply the same check after pinning individual
activities and remove any activity for which it fails. Remaining
choices are resolved as necessary, reusing the existing
[whole-matching propagation](rank_activity.py). The
[implementation](three_layer_endings.py) also uses the rank cones
of the first-layer columns to remove impossible activities before
forming the middle graph.

## Checks

Take the first eight layers of [profile-probe18](results/profile-probe18.json)
and replace $(2,4)$ by $(2,3)$ in layer eight, with zero-based
wire indices. Its image has 52 rows. The rank-only test allows a
three-layer continuation. The exact test excludes all 287 final
matchings left by the initial rank cones. Only 15 require a
whole-matching check. The [single-threshold formula
test](rank-formula-bound.md) at depth three gives no exclusion on
this image, so agreement between the activities matters here.

On the unmodified profile-probe18 and the known eleven-layer
sorter at the same cut, the checker finds three-layer witnesses
and verifies them by applying all three layers to the image.
An independent exhaustive enumeration of unconstrained suffix
matchings agrees on all 216 small-prefix images checked at widths
two through five.

## Reusing suffix proofs on contiguous rank intervals

Suppose a full prefix image $X$ has a normalized completion in
$d\ge4$ layers. For an interval $I=[a,b)$ of output ranks, retain
the rows of $X$ with zero on every wire before $a$ and one on
every wire from $b$ onward. Project these rows onto $I$ to obtain
$X_I$. Each comparison touching either exterior is ordered, so
the exterior values stay fixed and the completion restricts to
$I$. Its final pairs remain adjacent. A final pair that meets
the boundary leaves an idle wire in $I$, and every retained
penultimate edge still joins neighboring final blocks.

Let $E_I$ be the set of pairs that are inverted in some row
of $X_I$. The next wide matching must intersect $E_I$ in a
local matching $M$ for which $M(X_I)$ has a normalized
$(d-1)$-layer completion. A catalogue can retain undecided
choices when a local check reaches its limit. The requirement
holds for every interval and refers to the same wide matching.
If their catalogues cannot agree or would use a wire twice,
the wide prefix is excluded before enumerating its next
matching. The checker builds catalogues where the local
image already excludes an idle first layer.

At depth three, the row-mask and covering-matching test above
works on $X_I$ with the full-prefix rank cone screen disabled.
It checks the guards for the chosen normalized ending
directly. The slice contains every sorted local word because
the full prefix fixes every sorted word. At greater depths,
apply the same check recursively to the child of each local
first matching. An exact obstruction on a subset transfers
to every containing image at the same depth. It also transfers
to a wider image containing the subset on a contiguous interval
with the prescribed exterior values. The bank stores these
proved subsets and reuses identical images, including their
reflected and complemented forms.

The join processes intervals in order of their left endpoints.
Each table choice selects its matching, rules out the other
edges in its scope, and rules out edges competing for its used
wires. Before moving on, discard selected and ruled-out edges
that appear in no remaining scope. Their effect on future choices
has already been recorded on edges that do appear. With interval
width bounded, the part of the matching that the join must
remember lies in a bounded number of consecutive ranks.

The interval checker excludes all eight saved eighteen-wire
cut-six controls with four layers left, using widths at most
seven. Existing rank proofs also exclude these controls. For
the cube-free control, two nonempty tables on $[5,11)$ and
$[7,13)$ suffice. Their eight and seven choices have no common
wide matching. Reusing proofs by inclusion reduces the number
of three-layer checks across the eight controls from 3,840 to
2,460. An independent join agrees on 1,000 small random table
families, and exhaustive enumeration of normalized endings
agrees on 320 row subsets at widths three through six. At cuts
with four and five layers left, the genuine thirteen-,
seventeen-, and eighteen-wire sorter controls retain their
actual next matching. [Interval checker](interval_suffix_catalogues.py)

With five layers left, intervals of width at most seven give
no closure on the 48 saved depth-five beam prefixes. Extending
the maximum width to eight gives no closure on eight sampled
beam prefixes.

The interval restriction also preserves a fixed final
matching, by clipping only its edges that leave the interval.
The penultimate normalization still holds, even when a clipped
final pair leaves a singleton. If some edges of the next
matching are fixed, apply them before taking the slice. They
commute with every other edge of that matching. An exterior
inversion corrected by a fixed edge can contribute new rows
to the slice, and the remaining edges cannot use a fixed
endpoint. An empty local catalogue therefore rules out the
fixed choices for the given final matching.

The four beam prefixes that reach the stronger shared rank
check each have one last matching left by the earlier rank
test. Conditioning the width-seven catalogues on that matching
leaves a compatible next matching in all four. Testing every
rank-admissible edge of the next matching separately, with the
slice taken after applying that edge, also retains them all.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/interval_suffix_catalogues.py --cut 6 --remaining 4 \
  d18-search/results/{dobbelaere18-78-11,profile-probe18,output-count-probe18,combined-prefix-probe18,cube-free-prefix-probe18,pair-graph-probe,pair-graph-probe-vary-l2,budget-counterexample18}.json
~~~

## Closing gaps between reachable output ranks

In a standard sorting network, a comparison that receives one zero
and one one on every input at two distinct weights is redundant.
The sum of its two input bits is one throughout the intermediate
weights, by monotonicity. Across an inclusion edge between two of
these weights both bits are monotone and their sum is constant, so
neither changes. The input subsets on two adjacent weight levels
form a connected graph under inclusion. The two bits therefore have
fixed, opposite values on these levels. The sorted input fixes their
order. Monotonicity extends that order to every input at a smaller
or larger weight.

Take a comparison $(a,b)$ with $a<b$ and write $R_a,R_b$ for the
output positions structurally reachable from its minimum and maximum
outputs through the later suffix. If $\min R_b > 1+\max R_a$, at
least two distinct sorted zero counts place all of $R_a$ among the
zeros and all of $R_b$ among the ones. Thus the comparison is
redundant. Consequently, after redundant comparisons are removed,
each individual backward reach set is an interval. It starts as a
singleton and can only merge with an overlapping or adjacent
interval. With $t$ layers left its length is at most $2^t$.

This sharpens the same-or-adjacent-block condition, even inside a
single connected block of the remaining layers. For example, use
final pairs `0–1 2–3 4–5` and penultimate comparisons `1–2 3–4`.
All six wires are in one block. The reach sets of wires 0 and 5
are $\{0,1\}$ and $\{4,5\}$, so their proposed comparison is
redundant. [Sorting Networks: To the End and Back Again, Theorem 2](https://arxiv.org/pdf/1507.01428#page=10)

The census groups co-saturated endings by the number of penultimate
comparisons across each adjacent pair of final blocks. Within each
group, permutations of the ports give the multiplicity and preserve
the edge counts. The baseline permits edges in one connected block
or between adjacent connected blocks of the two-layer ending. Counts
refer to pairs of an ending and a proposed third-to-last comparison.

| Width | Two-layer endings | Baseline choices | Excluded by the gap | Excluded inside one block |
| ---: | ---: | ---: | ---: | ---: |
| 13 | 2,892 | 183,224 | 67,040 | 10,880 |
| 17 | 45,664 | 4,337,920 | 1,820,480 | 282,048 |
| 18 | 90,976 | 9,353,552 | 4,004,480 | 618,016 |

### An inversion bound with three layers remaining

At any boundary of a binary word in a sortable prefix image,
count the ones on its left and the zeros on its right. With three
layers remaining, if both counts are positive their sum is at most
eight. For instance, `000111110100000111` on 18 wires meets the
individual seven-position displacement bounds around its sorted
boundary. Its middle cut has five ones on the left and five zeros
on the right, so three layers cannot finish a prefix containing it.

For the finite verification at arbitrary width, let the sorted
boundary be after $z$ zeros. The reach-interval bound forces the
input word to agree with the sorted word outside the seven positions
on either side of that boundary. Any third-to-last comparison that
swaps on this row lies in that window. Its two reach intervals
through the last two layers extend at most three positions from
their starting wires. Keep ten positions on either side, truncating
at the ends and adding leading zeros or trailing ones to reach
twenty positions. All comparisons with exterior values are ordered
on the row. The reach intervals used by its swaps are contained in
the retained window.

Inside the window the last two layers still have adjacent final
pairs and penultimate edges across adjacent final blocks. Fill in
adjacent idle final wires and delete any penultimate comparison
duplicated by a new final comparison. The duplicate only sorts
the same pair twice. Next fill in disjoint comparisons between
idle penultimate wires in consecutive final blocks. Such wires are
ordered because the final layer sorts the row while keeping each
value in its own block. These operations preserve the row's sorted
result and can only enlarge its retained reach intervals. The
two conditions on idle wires follow by adding edges until neither
operation applies. This argument keeps each swapping third-to-last
edge within the allowed rank gaps.

On the twenty-wire window with ten ones, reverse the last two
layers over all endings satisfying those conditions. For each
preceding word, reversing the third layer selects disjoint swaps
from a zero to a one along allowed rank gaps. The checker shares
that swap calculation whenever both the word and its swap graph
agree. Across 580,240 endings it checks 5,754 distinct swap
domains. The union consists of exactly 1,430 words. They have
three leading zeros and three trailing ones. In the central
fourteen positions the first $p$ bits contain at most
$\lceil p/2\rceil$ ones. At a cut after $c$ bits of the twenty-wire
word, the total of left ones and right zeros is $2a+10-c$ where
$a$ is the number of left ones. The verified prefix-count bound
makes this total at most eight throughout the central window.
Outside that window one of the two counts is zero. Removing the
padding preserves the two counts at all corresponding cuts.

~~~sh
c++ -std=c++20 -O3 d18-search/three_layer_rank_envelope.cpp -o /tmp/rank-envelope
PYTHONPATH=thin-layers python3 d18-search/suffix_rank_gaps.py 20 --emit-endings \
  | /tmp/rank-envelope
~~~

### Quotas on the first of four remaining layers

If a cut row has $a$ ones on the left and $b$ zeros on the right,
each comparison that moves a one across the cut reduces both counts
by one. With four layers remaining the first matching must include
at least

$$
\min\{a,b,\max(0,\lceil(a+b-8)/2\rceil)\}
$$

comparisons between these specified ones and zeros. The same matching
must meet the quotas from every row and boundary. The checker counts
matchings by their free wires and unmet quotas, sharing that state
across different partial matchings.

Across the eight saved eighteen-wire cut-six controls in the
[single-rank study](rank-formula-bound.md#finite-checks), the rule
reduces 15,859,175 labelled matchings made of nonredundant
comparisons to 7,303,927. Seven controls gain a restriction. Each
retains at least one matching. These counts measure the new filter
alone and refer to controls already excluded by other rank proofs.

For five remaining layers, each possible activity of the second
matching specifies the first activity at each of its endpoints.
This determines its two output columns on the cut image. At a
boundary $c$ in a row of weight $n-z$, the three-layer envelope
is equivalent to a budget of
$\max\{0,c-z,\lfloor(8+c-z)/2\rfloor\}$ ones in the first $c$
columns. Each second-layer activity spends the units contributed
by its own columns. A covering matching must respect every budget
and use compatible first-layer activities. A row and boundary
already within budget can be omitted because every comparison
weakly decreases its prefix-one count.

A pilot used the current native journal for fixed third `8033` of
`n18-r0169`. On 64 fourths outside its previously audited partitions,
the signed catalogue join retained 717 fifths, of
which 97 passed the native rank-family screen. The existing rank
tests excluded all 97 before the new budgets could reduce the
domains further. Both five-layer `4667` controls retained the same
relaxed final matchings with the budgets.

### Compressing several weights with one matching

After the first of three remaining layers, every weight bucket
must contain at most five distinct rows. For two chosen rows $x,y$
of a bucket to coalesce in that layer, each wire where they differ
must be matched to a wire with the opposite bit change. This is
necessary and sufficient. A comparator's output depends only on
the sum of its two bits, while an idle bit remains unchanged.
Several desired equalities intersect the eligible edges and take
the union of the required wires. A matching covering these wires
realizes all the equalities, even when they involve different
weights.

The [checker](rank_bucket_collisions.py) assigns each row to one
of at most five representatives of its weight. Joining an existing
representative adds one equality, tested as a covering matching.
Once a whole weight has been processed, only the eligible edges
and required wires carry over to the next weight. The proof uses
the last-two-layer [capacity of five](two-layer-capacity-proofs.md#exact-capacity-profiles-of-an-ending)
and the gap bound. With three layers left, the endpoint indices
of each eligible comparison differ by at most seven.

Four of the eight cut-seven images from the single-rank controls
fail this test. They are `dobbelaere18-78-11`,
`output-count-probe18`, `combined-prefix-probe18` and
`budget-counterexample18`. Each passes the single-row inversion
envelope. When the weights are tested independently,
`output-count-probe18` still permits a matching for each weight.
The known eleven-layer sorter passes at cut eight, where its last
three layers remain. The compression checker also agreed with
exhaustive matching enumeration in 240 controls at widths four
through eight.

### Using one exact two-layer capacity profile

The five-row bound treats each rank as if it could be an interior
final pair. The same ending must instead provide one capacity
profile across all ranks. Its comparison components are paths or
four-cycles. Reading the capacities between component boundaries,
a singleton has the empty sequence and a lone final pair has
capacity 2. A path using both layers has an optional initial 3,
then 2, then any number of copies of 5 followed by 2, then an
optional terminal 3. A four-cycle has capacities 4, 4, 4. Each
component ends at a cut of capacity 1. Each transition also records
whether the final matching crosses its cut. These sequences give
a six-state calculation that accepts a proposed lower bound on
the profile in time linear in width. Given a set of admissible
final matchings, each state carries their bit mask and intersects
it with the final crossing flag at the current cut.

A singleton bucket after the first matching forces a component
boundary in the last two layers. A full standard prefix contains
the sorted row at each weight. If the bucket contains only that
row, monotonicity makes every later comparison across its cut
redundant. Conversely, a component boundary permits just one
accepted row at its weight. Thus a bucket with several groups in
the compression search must actually retain at least two rows.
Choose its first original row as reference. Some other row must
differ from it after the matching. This requires either a selected
edge that violates one of the reference equalities, or an idle
wire where the two rows differ. The covering-matching search
checks these requirements together with the within-group
equalities. Extra coincidences among two or more groups are
allowed because the capacities are upper bounds.

The row-group search carries the same profile and matching domains
across all weights. It returns the supported subset of the final
matchings in one traversal. On the eight cut-seven images above,
the profile excludes all eight, including the four that pass the
uniform cap of five. An exhaustive check of normalized endings at
widths two through seven agreed on 7,228 capacity queries and 270
full prefix images, including the exact subsets of admissible final
matchings under the profile test.

With four layers left, the test can be joined directly to the
existing rank checks by passing their common final mask from the
preceding matching. On the known width-18 sorter with four layers
left, the existing tests retain 49 pairs of the first and last
remaining matchings. The profile reduces these to nine, with the
same four possible first matchings. At widths 13 and 17 the
corresponding positive controls go from two to one and three to
three pairs. The bounded 48-beam pilot reached 86 cut-six images
whose existing local rank check already excluded every continuation
with four layers left. It supplied no new exclusion at that earlier
cut.

## Three-layer capacity profiles

### Capacity at one weight and at neighboring weights

A full comparator-prefix image sortable in three more
layers has at most **32 rows of any one weight**. If the
normalized final matching has no pair across the cut at
that weight, the bound is **25**. Two neighboring weights
have the following joint bounds. Their two counts must
be coordinatewise at most one of the displayed pairs.

| Final pair across the two cuts | Maximal allowed count pairs |
| --- | --- |
| Neither cut | $(5,2),(4,4),(2,5)$ |
| First cut | $(32,16),(28,20),(20,25)$ |
| Second cut | $(25,20),(20,28),(16,32)$ |

The last layer is chosen with no two adjacent idle wires.
In every pair of neighboring final blocks, at least one
has every port used in the penultimate layer. These choices
follow from the [local envelope normalization](#an-inversion-bound-with-three-layers-remaining).
In particular, the two counts must use the same last
matching throughout the profile. Two consecutive counts
of six or more force a pair across one of their cuts.
Two consecutive counts greater than 25 are impossible.
To test for any final matching, write a bit at each cut
indicating whether it has a final pair. Add zero bits at
both exterior cuts. Consecutive ones mean overlapping
pairs, and three consecutive zeros mean adjacent idle
wires. Exclude both patterns and read the capacity
table as a constraint on consecutive bits. A scan keeping
the last two bits tests feasibility in linear time.

For a single weight, keep ten positions on each side of
its cut, truncating at the network's ends and padding
with low zeros or high ones. For adjacent weights keep
the union of their windows, of width 21. The three-layer
reach intervals have length at most eight. Every accepted
row already agrees with the sorted row outside seven
positions on either side of its weight cut. The edges of
the first of the three layers that can swap on either
weight are entirely in those windows. The output-rank
intervals of their endpoints through the last two layers
extend by at most three more positions. Truncating
irrelevant comparisons and saturating the two last
matchings inside the padded window preserves every
accepted row under consideration. The saturation adds
no final comparison across the two internal cuts, since
their adjacent wires came from an already saturated
final layer.

For a fixed penultimate and final pair of matchings, let
$Y_z$ be the at most five predecessors of the sorted
row at zero count $z$ under those two layers. A proposed
first matching $M$ contributes this many preimages for
each $y\in Y_z$:

$$
\prod_{(i,j)\in M}
\begin{cases}
0 & (y_i,y_j)=(1,0),\\
2 & (y_i,y_j)=(0,1),\\
1 & y_i=y_j.
\end{cases}
$$

Preimages from different $y$ are disjoint. The verifier
therefore sums these products over the rows at each weight
and enumerates *one common matching* for the two sums.
It can omit any edge that never supplies a factor of two
on either weight. Different endings that have the same
eligible edges and identical row effects on them share
one calculation. The single-weight verification reduces
580,240 endings to 1,975 matching domains. The two-weight
verification reduces 1,183,088 endings to 3,055 domains.
The single-weight maximum of 32 has a witnessed ending.
These maxima refer to the local normalized ending
capacity.

~~~sh
c++ -std=c++20 -O3 d18-search/three_layer_capacity.cpp -o /tmp/three-layer-capacity
PYTHONPATH=thin-layers:thin-layers/hand python3 d18-search/suffix_rank_gaps.py 20 --emit-endings \
  | /tmp/three-layer-capacity
PYTHONPATH=thin-layers:thin-layers/hand python3 d18-search/suffix_rank_gaps.py 21 --emit-endings \
  | /tmp/three-layer-capacity --adjacent
~~~

### A hand proof for two unpaired cuts

The first line of the table has a short proof independent
of the finite check. If neither cut at $z,z+1$ has a final
pair, the shared wire $z$ is idle in the final layer. The
last blocks on either side of this singleton are pairs
by saturation. Neither sorted row at these weights has a
second predecessor through the final matching.

If the penultimate matching leaves the singleton idle,
no first comparison can join a wire strictly to its left
to one strictly to its right. The last-two reach intervals
on opposite sides have a gap at the singleton. The only
reversible first comparison across either cut can involve
the singleton, so there are at most two accepted rows per
weight.

Otherwise assume the penultimate matching compares $z$
with a port $l$ of the neighboring left pair. Reflection
and complementation handle the other side. At zero count
$z+1$, the last two layers have only the sorted predecessor.
At zero count $z$ they have the sorted predecessor and
its variant with $l$ and $z$ exchanged. Within the wires
through $z$, only $l$ and $z$ have last-two reach intervals
extending to $z$. For every wire to the right of $z$, the
interval starts at $z+1$ or later. By the rank-gap condition,
any first comparison across the cut at $z+1$ must use
$l$ or $z$.

If the first matching uses both ports across that cut,
there are at most four predecessors at zero count $z+1$.
In each of the two rows at zero count $z$, exactly one
of $l,z$ is one, so only one of the two crossing
comparisons can be reversed. No other comparison can
reverse on those rows, since the only one among the
wires through $z$ is already paired. This gives the
bound $(4,4)$.
If the first matching uses one port across the cut,
the count at $z+1$ is at most two. Of the two rows
at $z$, one has zero on the chosen port and permits
at most one other reversal using the remaining one
through $z$. The other has one on the chosen port and
permits no reversal. Thus the count at $z$ is at most
$4+1=5$. If neither port crosses, the count at $z+1$
is one and each row at $z$ admits at most one reversal.
Reflection gives the remaining bound $(2,5)$.

### Projecting weight counts before the seventh matching

With four layers remaining, restrict the first matching
to edges allowed by rank reachability. For any two rows
of the same weight, test whether one matching in that
graph could identify them. Every differing wire must
pair with a wire whose bit changes in the opposite
direction. This is the same covering-matching condition
as in the [row-count check](#compressing-several-weights-with-one-matching).
Any family of pairwise nonidentifiable rows gives a
lower bound on the bucket size *after* that first
matching. Greedy cliques supply these lower bounds
without choosing the matching.

Apply the three-layer profile to these lower bounds and
keep only final matchings compatible with every adjacent
pair of weights. The retained final matchings narrow the
allowed first edges and can force more first-layer wires
to compare. Repeat until stable. One can then test each
surviving final matching separately. Tests with the same
first-layer edge graph and compulsory wires share the
same row-separation calculation.

For the first six layers of the known eleven-layer
eighteen-wire sorter, saturated final matchings and the
direct four-layer rank cones retain 114 final choices.
The common profile projection leaves thirteen. All
thirteen fail the projection with their own first-layer
rank graphs, so four layers cannot complete this prefix.
The first six layers of `combined-prefix-probe18` fail
even the shared projection. At cut seven of the known
sorter, where a four-layer completion exists, the
individual test retains 69 final choices. These checks
choose no seventh matching. The cited negative prefixes
also have independent higher-depth proofs. The projection
gives the same results on these controls using only the
hand bound for two unpaired cuts.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand python3 d18-search/three_layer_capacity.py \
  d18-search/results/dobbelaere18-78-11.json --cut 6 --remaining 4 \
  --individual-finals --unpaired-only
~~~

## Repeating the rank test at the next cut

For a fixed comparator-prefix image, choose a sorting
completion whose first remaining layer has as many
nonredundant comparisons as possible. Every nonredundant
comparison of the next layer must then meet a used wire.
Otherwise it can move one layer earlier by commuting
disjoint comparisons. The rank activities at the cut
therefore constrain the first matching and its possible
final matchings.

Enumerate first matchings with their common final-layer
mask. Intersect the mask as each comparison or idle wire
is chosen. Apply the first matching to the image and repeat
the shared rank check one layer closer to the end. The same
final matching must satisfy both cuts. The checker also
combines the resulting activity graph with all its
[backward rank quotas](merger-interval-descent.md#joint-backward-rank-quotas).
It can reject a first matching without enumerating the
second matching.

The [rank replay](rank_tail_replay.py) gives another proof
for the two fifths of `n18-r0169/4667` used to construct
the [signed families](r0381-third-cover.md#five-layer-exclusions-on-twelve-and-thirteen-wires).
The same two-cut calculation applies to the narrower
reference images. Every first matching that survives the
initial rank test fails the repeated test at the next cut.

| Cut image | Wires | Rows | First matchings with a common final layer | Rechecked at the next cut |
| --- | ---: | ---: | ---: | ---: |
| First fifth | 18 | 385 | 1,954 | 1 |
| Second fifth | 18 | 405 | 2,099 | 40 |
| First reference | 12 | 156 | 35,254 | 30,110 |
| Second reference | 13 | 195 | 120,450 | 91,916 |

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand python3 d18-search/rank_tail_replay.py
PYTHONPATH=thin-layers:thin-layers/hand python3 d18-search/rank_tail_replay.py --references
~~~

## Rank constraints before choosing the first matching

Suppose $X$ has $d\ge4$ layers remaining. At each wire, keep
a set of possible mates in the first layer, including idleness
when allowed. An activity gives an exact output column on
$X$ and a set of possible final matchings. This data can be
prepared with a feasibility test for each single activity.

For a possible comparison in the second layer, choose a
compatible first-layer activity at each endpoint. Take the
AND and OR of their columns. Attach the final matchings that
support both columns and both first-layer activities. A wire
idle in the second layer retains its first-layer column.
An actual second-layer comparison contributes the same
pair of columns at both endpoints.

An event can keep a given final matching only if each of
its columns can either idle in layer three or meet a column
from a compatible second-layer event. In the latter case,
check the rank bounds on their AND and OR. Use the same final
matching in both events. Delete unsupported possibilities and
repeat, intersecting the sets of final matchings available
at every wire. For each retained final matching, the
second and third layers must also each have a matching that
covers all wires with no idle option in that layer.

Every actual completion contributes the same final matching
to every activity it uses. Its activities therefore survive
all the deletions and its layers witness the covering tests.
The relaxation allows some combinations of events whose
first-layer mates cannot all coexist. An empty final set
excludes the entire first-matching domain without choosing a
first matching. The argument works at any width. With the
left-shift normalization, two wires idle in a layer cannot
be compared in the next layer, which gives an additional
compatibility test.

On `n18-r0169/4047`, use the signed nine-wire catalogue
join for each possible fifth mate or idle wire, then apply
these rank tests at cut four. The existing cut-four rank
test alone retained thousands of final matchings on the
18 previously closed adaptive-repair controls. The new
checker closes four of those controls independently, using
only the catalogue mate domains and the rank constraints.

In a separate sample of 64 projected fourths, the first
rank pass closes eleven. Repeating the activity and
covering tests on 46 other cases with at most 75 supported
mate or idle choices closes 38 more. Eight of the tested
cases retain a final matching, and seven sampled cases were
outside the second-pass limit. This gives
49 additional complete normalized fourth exclusions, without
the shared-track screen, hard-image repairs, SAT, or a list
of their fifth matchings. A separate count confirms that the
signed catalogues allow 535 fifths across those 49 fourths.
Forty-one of the fourths have more than one such fifth.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/rank_layer_projection.py \
  --fourth-checkpoints /tmp/d18-fixed-thirds
~~~

### Reusing each catalogue join across mate queries

The catalogue state for a fourth now builds once. If no
remaining row of a view permits an edge, delete it. If every
remaining row requires that edge, select it and delete its
conflicts. Repeat these implications before querying the
remaining activities. Each query pins one edge or excludes
all incident edges of one wire, then rewinds the same state.
A failed edge query removes that edge from the base state
for subsequent queries. For discovery with a mate-domain
limit, the query can stop as soon as the supported activities
already exceed the limit. The proof replay computes the
complete domains.

On 32 fourths with the same signed views, the mate queries
took 1.60 seconds with the shared state and 13.17 seconds
with separate joins. The returned domains agreed exactly.

On two disjoint batches from the archived projected fourths
of `n18-r0169/4047`, this gives 1,357 further exclusions
before choosing a fifth matching. The batches omit the
previously recorded fourth exclusions for this start.

| Fourths scanned | Maximum mate and idle options checked by ranks | Closed by ranks | Retain a final matching | Above the option limit |
| ---: | ---: | ---: | ---: | ---: |
| 512 | 45 | 327 | 11 | 174 |
| 2,048 | 32 | 1,030 | 6 | 1,012 |

These are normalized fourth branches of one fixed third.
The [archive](results/r0169-4047-rank-mate-frontier.json.gz)
records the 1,357 branches and their mate-domain sizes. On
959 of the branches, some wire has more than one possible
fifth-layer activity.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/rank_layer_projection.py --frontier \
  --fourth-checkpoints /tmp/d18-fixed-thirds
~~~

### Requiring the rank activities to agree on earlier matchings

The column at either endpoint of a third-layer activity has
a witness consisting of the two earlier layers' local choices.
Keep the selected and forbidden edges of these partial
matchings along with the column. An idle wire forbids all
incident edges in its layer. A prescribed comparison forbids
the other edges incident to its endpoints.

For one final matching, take the third-layer rank activities
that survive the earlier test. A comparison uses two witnesses
with compatible choices. An idle wire uses one. Choose a
matching of these activities, including idles, that covers every
wire. Each time an activity is chosen, take the union of its
earlier selected and forbidden edges with those already chosen.
Reject whenever an edge is both selected and forbidden in one
of the first two layers. Each comparison uses the same witness
at its two endpoints. A state consists of the unassigned wires
and the two partial matchings with their forbidden edges, so
different activity orders can reuse a failed state.

When the join has no separate catalogue query, only earlier
edge choices that can conflict with a remaining activity
affect the answer. For a fixed set of unassigned wires, take
the union of the selected edges and the union of the forbidden
edges appearing in activities wholly on those wires. In each
earlier layer, keep a prior selected edge only if the remaining
union can forbid it, and a prior forbidden edge only if the
remaining union can select it. As wires are assigned, these
unions only shrink. Two states with the same remaining wires,
budgets and retained edges therefore have identical continuations.
With a catalogue query, the join retains the full assignments
so the catalogue can still test them. [Matching join](rank_activity_join.py)

Every actual completion provides compatible witnesses for all
its activities. Conversely, a successful join gives three
consistent matchings satisfying the checked rank restrictions.
The test therefore checks consistency of those local rank
requirements across whole matchings, before enumerating the
first matching or its image. Its rule applies at any width
and with any depth supported by the earlier rank test.

For `n18-r0169/4047`, the join excludes all eight branches
that survived the earlier rank test in the 64-branch sample.
It also excludes all 17 branches that reached the earlier rank
test and remained open in the two larger batches. In an
80-branch sample from the wider cases left in those batches,
it excludes all 51 branches within the new limit of 75
mate and idle choices. The other 29 exceed that limit.

For wider domains, split on all possible activities at one
fifth-layer wire. A paired branch fixes its edge in the
catalogue join. An idle branch removes all edges incident
to that wire. Recompute the permitted mate domains and use
the same rank check or split again. This excludes a branch
with 103 options using 12 leaves, and one with 130 options
using 30 leaves. A 246-option branch still has a child with
more than 100 options after two splits.

The [certificate](results/r0169-4047-joint-rank-fourths.json.gz)
replays all 78 additional exclusions without SAT or
enumerating fifth matchings.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/rank_layer_projection.py --joint \
  --fourth-checkpoints /tmp/d18-fixed-thirds
~~~

### Joining D(17) requirements before querying mates

The shared-track rule from a checked D(17) slice supplies
a set of fifth comparisons of which at least one must occur.
The set consists of pairs on the routed real tracks that touch
a track used by an effective fourth comparison. If a checked
nine-wire image needs six further layers and already embeds
at the cut, its unordered pairs supply another such set.
A fifth missing that set only routes the image unchanged
up to a signed placement, leaving it with five layers.

The native catalogue join checks these requirements while
answering mate and idle queries. If a required set has no
selected edge, branch on its first selected edge in a fixed
order, or on a smaller outstanding catalogue view. When all
sets have an edge, the regular catalogue join completes the
query. A requirement containing another required set can be
discarded. The ranks then use the mate domains of this
combined problem. The same scopes apply in each branch of
a mate split, intersected with that branch's allowed edges.

The pilot uses the 29 fourths that exceeded the earlier
75-option limit and the separate 246-option fourth. The
checked scopes lower 14 of the 30 to at most 75 options.
The joined rank test closes all 14. Three more fourths close
by splitting on a single wire. Their 107, 119 and 148 options
reduce to eight, nine and thirteen rank subcases, respectively.
The [archive](results/r0169-4047-scoped-rank-fourths.json.gz)
records all 17 exclusions.

The 246-option fourth retains all its individual mate and idle
options after these scope queries. Its ordinary signed catalogue
admits 236,927 fifth matchings. Counting with the shared-track
requirements leaves 107,874, and adding the nine-wire hard-image
requirements leaves 45,113. Its largest thirteen-real fibre
contains 418 rows. The smallest checked D(13) two-layer reference
has 432 rows, so that cut-four inclusion cannot apply there.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/rank_layer_projection.py --scoped \
  --fourth-checkpoints /tmp/d18-fixed-thirds
~~~

### Reusing nine-wire proofs on projected fifth comparisons

Fix a signed nine-wire fibre of the cut-four image, and
consider only fifth edges whose endpoints both lie in that
fibre and take both relative orders there. Every other edge
in a fifth matching acts on the fibre by a fixed permutation
of tracks. After applying a projected matching on the nine
wires, check whether its image contains a D(17) reference
that requires at least six more layers. If it does, ban that
projection for every ambient fifth matching. The positive
catalogue consists of all projections left by this test.
Identical narrow images and legal scopes reuse the same
catalogue.

For each of thirteen open fourths of `n18-r0169/4047`, add 64
checked nine-wire projection catalogues to the ordinary signed
catalogue, then join the one-hit requirements. The five-layer
rank replay checks every remaining fifth and excludes all thirteen
normalized fourths without SAT. Together with the seventeen
earlier exclusions, this finishes the thirty-branch pilot.

| Prior mate and idle options | Ordinary fifths | After nine-wire projections | After one-hit rules | Sixth matchings inspected by ranks |
| ---: | ---: | ---: | ---: | ---: |
| 246 | 236,927 | 24,107 | 12,800 | 1,492 |
| 176 | 874 | 147 | 66 | 0 |
| 210 | 11,545 | 1,798 | 792 | 0 |
| 216 | 4,531 | 348 | 170 | 0 |
| 76–171, nine branches | 1,696 | 473 | 296 | 0 |

The 12,800 fifths of the 246-option branch give distinct
cut-five images. The other twelve branches close without enumerating
any sixth matching. On three of them, no fifth reaches the rank replay.
[Stored fibre placements and census](results/r0169-4047-dense-fourths-rank.json)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/fifth_fiber_rank_replay.py \
  --fourth-checkpoints /tmp/d18-fixed-thirds
~~~

### Checking projected choices and rank quotas in the same matching

An activity witness can fix a fifth comparison or idle wire even
when the full fifth is still unknown. When combining two witnesses,
check that every signed view has a catalogue row containing the
selected local comparisons and avoiding the forbidden ones. Each
one-hit scope must also contain a selected or still-available edge.
Apply the same tests to the union of choices as the activity cover
grows. Every true fifth supplies a row for each view throughout the
cover, so a failed check excludes the partial choice and all of its
extensions.

The same cover can enforce backward source quotas. With $r$ layers
remaining and final block $B$, at most $|B|2^{r-1}$ wires can reach
$B$. The last matching stays within its own blocks, and each of the
other $r-1$ layers at most doubles the backward cone. Charge an
activity one unit for each of its output columns whose attainable
rank interval intersects $B$. An idle charges at most one unit and a
comparison at most two. A cover uses every wire once, so the total
charge must fit every block's quota simultaneously. This condition
applies at any cut with a normalized final layer, and here it is
checked at the outputs of the third unknown matching.

The early replay excludes eight of the thirteen archived fourths.
Three have empty mate domains. For the other five, the merged
tests exclude all final matchings with 20, 30, 72, 80 and 81
fifth mate and idle options. Their ordinary rank replay checked
150 residual fifths. The merged proof uses no fifth list.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/fifth_fiber_rank_replay.py --early-ranks \
  --fourth-checkpoints /tmp/d18-fixed-thirds
~~~

### Transporting an entire catalogue from cut three

Let a seed fourth $Q_0$ produce a signed fibre $Y$ on nine
tracks. For each row of $Y$, choose one preimage in the
cut-three image, and let $S$ be the resulting support. Let
$U(S)$ contain the pairs that occur in both strict orders on
$S$. Any fourth $Q$ satisfying $Q\cap U(S)=Q_0\cap U(S)$
produces $Y$ up to a fixed permutation. On $S$, each compared
pair outside $U(S)$ acts as the identity or a fixed swap. The
swaps are disjoint from the common effective matching. Routing
the nine tracks through the two sets of swaps therefore gives
the destination of every wire in the seed catalogue.

Use the full nine-wire catalogue for the seed. Its entries
cover every local fifth projection independently of the
legal ambient edges of $Q_0$. After transport, the checker
uses the view with the legal edges of $Q$. Reversing
the physical order of two transported tracks changes only
the output permutation of their fifth comparison, so it
preserves the narrower exclusion.

Any smaller support that still maps onto $Y$ can only shrink
$U(S)$. Every previously applicable fourth still satisfies
the projection test, and further fourths may satisfy it.
The replay chooses a nearest preimage of each row, breaking
ties by the integer encoding of the row.

No cut-four images are needed on the receiving branches.
Pack the Boolean columns of the cut-three image once. For
each fourth, take the AND and OR of the columns at each
compared pair. A fifth edge is nonredundant exactly when the
lower-index column has a one in some position where the
higher-index column has a zero. Keeping repeated rows in the
column calculation leaves this existence condition unchanged.
The replay joins the transported tables with the ordinary
signed views already available from cut three.

On 23,342 saved fourths of `n18-r0169/4047`, the 832 seed
fibres yield 562 distinct transported tables. Full preimages
give at least one view on 1,636 fourths. Choosing just one
preimage per row raises coverage to 14,577. Adding these
views makes the fifth join infeasible on 3,959 fourths that
pass the ordinary cut-three join. The new certificate omits
17 fourths with earlier archived proofs and closes the
other 3,942 without choosing a fifth matching. The branch
archives now cover 5,478 of the 24,807 fourths in this saved frontier.
[Transport certificate](results/r0169-4047-transported-fourths.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/fifth_catalogue_transport.py \
  --fourth-checkpoints /tmp/d18-fixed-thirds
~~~

#### Learning supports and transporting them under signed relabelling

A seed can come from an open fourth. Its catalogue is checked
using the narrower cut-five proof bank. The only facts needed
about the wide seed are that the support lies in its cut-three
image and maps to the recorded fibre after the seed fourth.
If a different cut-three image contains that support, the
same catalogue and fourth projection condition apply there.

A signed symmetry of the cut-three image takes each support
to another checked support in that image. To transport its
catalogue, relabel the effective fourth projection. A pair's
orientation reverses when its endpoints reverse order under
the permutation, with this test toggled under complementation.
For the effective comparisons in the seed projection, route
those reversed outputs by swapping the transported tracks.
On the fixed-order pairs, use the same orientation test to
determine which comparisons act as fixed swaps. The catalogue
rows themselves are reused, since the relabelled fibre has the
same image on its routed tracks up to complementation.

For `n18-r0169/4047`, take fibres at cut three and from 28
probe fourths. The scout retains 758 placements that reach
at least one receiving fourth. These placements supply 583
additional catalogue tables. All 28 probe fourths are outside
the 19,301 receiving branches. The new tables reach 9,109 of
those branches and make the fifth join infeasible on 1,468
that passed the previous joined catalogue.

The three nonidentity symmetries supply additional views to
12,926 of the remaining 17,833 receiving branches. The enlarged
join excludes 1,527 more using the same tables. Together these
two passes add 2,995 excluded fourths and bring the archived
coverage to 8,473 of the 24,807 saved fourths of `4047`.

For a cross-third control on the already resolved `n18-r0169/4045`,
check support inclusion directly in its cut-three image. The same
seeds reach 380 fourths and close 82 of them at the fifth catalogue
join. The archived replay checks both the additional `4047` proofs
and the 82 exclusions on `4045`.
[Adaptive transport certificate](results/r0169-adaptive-transported-fourths.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/fifth_catalogue_transport.py \
  --proof d18-search/results/r0169-adaptive-transported-fourths.json.gz \
  --fourth-checkpoints /tmp/d18-fixed-thirds
~~~

The receiving image can also determine which preimage to keep
for each seed row. A shared support exists exactly when
$Y\subseteq Q_0(X_3\cap X'_3)$. For a batch of receiving thirds,
take the union of the containing thirds over each row's
preimages, then intersect across the rows of $Y$. A census on
`n18-r0169` uses the 512 thirds with the fewest differing
comparisons and 512 sampled from the rest. Shared supports reach
151 thirds in the first group and one in the second. The previously
chosen supports reach 76 thirds in the first group.

#### Fixing seed comparison directions across all preimages

For each output row of a seed fibre, every preimage permits
a set of reversal assignments on the seed fourth. At a
comparator with equal bits both assignments are permitted.
At a comparator with unequal bits the preimage fixes its
direction. Take the union over the row's preimages and the
intersection across all seed rows. A surviving assignment
allows one preimage per row with fixed directions throughout
the support, so no seed comparison is unordered there.

If the intersection is empty, leave one or more comparison
directions free. In each row's set of assignments, allow
either value on those coordinates before intersecting. A
resulting support can have unordered seed comparisons only
among the freed comparisons. Every reconstructed support is
checked against the original seed fibre, so all of these
choices share its already checked fifth catalogue. For a
different receiving third, restrict the preimages to the
intersection of the two cut-three images before making the
same choices.

On the remaining 16,334 saved branches of `n18-r0169/4047`,
try fully fixed directions, or one free direction if the
fully fixed test fails. This gives additional placed views
on 11,180 branches using the same 1,145 catalogue tables.
The new placements exclude 1,117 fourths that passed the
previous join. Twelve further fourths in this scan already
fail that join. The archived total rises to 9,602 of 24,807
saved fourths. On the resolved `4045` control, choosing
preimages in the receiving image and allowing one unfixed
comparison raises the count from 82 to 85 early exclusions.

Among the remaining `4047` branches, 826 fourths miss all
unordered pairs of some checked eleven-wire slice. That
fourth only routes the slice, which the D(17) proof already
rules out in six layers. These direct exclusions use 108
distinct scopes from the cut-three image and raise the
archived total to 10,428 of 24,807 saved fourths.
[Oriented preimage certificate](results/r0169-oriented-transported-fourths.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/fifth_catalogue_transport.py \
  --proof d18-search/results/r0169-oriented-transported-fourths.json.gz \
  --fourth-checkpoints /tmp/d18-fixed-thirds
~~~

#### Joining effective eleven-wire scopes with the transported catalogues

A checked eleven-wire reference at cut three must have a
shared track between its effective fourth and fifth
comparisons. Comparators whose order is fixed on the
restricted image act by fixed routes. If the two effective
matchings use disjoint tracks, they fit into one layer, and
the remaining five layers would give the reference a
six-layer completion.

For each reference, tabulate which pairs of columns take both
orders. The table uses its eleven original columns and the
AND and OR columns for each pair. Every column after the
fourth is already in this table. The checker routes the
sentinels, marks the tracks of its effective fourth
comparisons and looks up which fifth edges can reuse a
marked track effectively. Each resulting set must contain
a comparison of the same fifth matching that satisfies
the transported nine-wire catalogues.

On 256 sampled fourths of `n18-r0169/4047`, the transported
catalogues and the original shared-track requirements each
admit a fifth on all 256 when applied separately. Joining
them excludes 58 fourths. Looking up effective fifth edges
on the restricted images gives nine more exclusions. The
native replay reproduces the set of 67 excluded fourths
from the separate Python scope calculation.

On the 14,379 saved fourths outside the earlier archives,
the joint test rules out 3,929 before listing fifth matchings.
Of those, 3,926 pass the nine-wire join by itself. This brings
the archived coverage to 14,357 of 24,807 saved fourths for
this fixed third. [Shared-track certificate](results/r0169-shared-track-fourths.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/fifth_catalogue_transport.py \
  --proof d18-search/results/r0169-shared-track-fourths.json.gz \
  --fourth-checkpoints /tmp/d18-fixed-thirds
~~~

#### Replaying bounded fifth lists by rank

The same joint test can list the fifth matchings that pass
all its checked requirements. Request one more matching than
the limit to distinguish a complete list from a truncated one.
For a complete list, apply each fifth to the full cut-four
image and check the remaining five layers by rank. An exclusion
for every listed fifth closes the fourth.

The rank check packs the cut-five rows once. A comparison
transforms the two wire columns by AND and OR while preserving
row weights. Repeated output rows give the same rank extrema
and nonredundancy tests as the deduplicated image, so rank
activities and backward quotas can use the transformed columns
at cut six.

Among 256 sampled fourths outside the earlier archives for
`n18-r0169/4047`, 234 have complete lists under the limit of
128 fifths. Rank replay excludes all 3,665 listed fifths,
including the fifths of all 138 fourths with at most eight.
The other 22 sampled fourths exceed the limit.

A pass with a limit of eight checks the remaining 10,216
saved fourths. It excludes all 19,338 fifths in the 5,976
complete lists. The other 4,240 fourths exceed the limit.
The archive combines the two passes, giving 23,003 fifth
exclusions in 6,210 fourth branches. Together with the
earlier archives this covers 20,567 of 24,807 saved fourths.
[Bounded rank replay certificate](results/r0169-shared-track-rank-fourths.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/fifth_catalogue_transport.py \
  --proof d18-search/results/r0169-shared-track-rank-fourths.json.gz \
  --fourth-checkpoints /tmp/d18-fixed-thirds
~~~

#### Rank isolation on families of fifth matchings

A family gives a set of possible fifth activities at each
wire. Each activity supplies one Boolean column on the
cut-four rows. Construct a sixth activity from its endpoints'
possible columns and keep the fifth activities that were used
to construct it. They must be consistent with a matching.
A sixth comparison still gives one event shared by both of
its endpoints.

Label each event by the families that admit its fifth
activities. To support a seventh comparison, intersect the
labels of its two sixth activities, check that their fifth
assignments can coexist, and apply the rank interval bound to
the two output columns. The same label must support both
endpoints of a sixth comparison. Also require every paired
fifth activity still used at one endpoint to have support in
some sixth activity at the other endpoint, within that family.
Iterate these deletions. A family missing all sixth activities
at one wire has no completion.

Any putative completion supplies consistent fifth activities
in its family. After its fifth, choose a maximal sixth
matching, so a seventh pair cannot join two sixth-idle wires.
The actual sixth and seventh activities keep the family label
at both endpoints in every round. The argument uses a single
ordinary rank bound for all labels and applies at any width.

The [checker](rank_family_isolation.cpp) represents up to
64 labels in one mask. The initial domains can come from
the checked catalogue and shared-track requirements. If
these domains remain too loose, assign each activity at one
wire in its own family and delete incompatible activities
on the other wires. The children cover every possible fifth
matching.

#### Sharing support across the first matching and its splits

For a graph of possible mates, a wire is required when its
domain lacks idleness. Retain an edge only if the graph with
both endpoints removed has a matching covering its remaining
required wires. Retain idleness only if that wire is allowed
idle and the graph with it removed has such a cover. These
tests give exactly the activities that occur in a matching
of the domain graph.

The covering computation depends only on the subset of free
wires. When a split fixes a wire's mate or idleness, delete
the occupied vertices and use the same table to project the
child's domains. This avoids starting a fresh matching search
for each possible mate. The native rank check also shares its
columns between the parent and the first split, giving each
one a separate label. These are necessary conditions for the
wide suffix because its fifth matching obeys the domain graph.
The verifier checked the parent and all single-wire splits on
1,400 small mate graphs against exhaustive matching enumeration.
[Domain projection](rank_activity.py)

In partition `11035` of `n18-r0169/8033`, apply the
early rank-family test when the signed mate projection has
at most 64 options. The standard suffix proof handles
larger domains and any families that survive. Of the
1,654 projected fourths, 52 have no matching of their
mate domains, 693 fail the unsplit rank test, and 84 fail
after a split. The alternate proof therefore excludes
829 fourths before listing fifths. Its suffix replay
checks 46,803 fifths, compared with 50,008 in the standard
proof of the same partition. The early pass took longer
overall in this comparison, so the standard replay is
the default. The archive supports the alternate proof
through the `--rank-families` option.
[Partition archive](results/r0381-8033-checked-partitions.json)

When a complete fifth list is available, give each matching
its own label. Then the isolation check agrees with the
scalar two-layer rank activity test. All 480 checked
matchings of one hard fourth and 1,092 varied controls
agreed, including widths through nineteen. A feasible tail
of the known eleven-layer eighteen-wire sorter also passed.
On the 480-match control, checking groups of 64 took
about 0.08 seconds instead of about 4 seconds in the
scalar implementation.

On the 4,240 saved fourths of `n18-r0169/4047` left by
the eight-fifth pass, the joined mate domains close 20
fourths directly and another five after a one-wire split.
A trial using only catalogue and shared-track propagation
produced domains above the 75-activity limit in every
remaining case checked in that pass.

Of the fourths sent to enumeration, 3,462 have complete
lists under a limit of 128 fifths. The lists contain
118,285 fifths. Rank isolation excludes 109,175 and the
remaining rank checks exclude all 9,110 others. The
combined archives now cover 24,054 of 24,807 saved
fourths. The remaining 753 exceed the new enumeration limit.
[Rank-family certificate](results/r0169-rank-family-fourths.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/fifth_catalogue_transport.py \
  --proof d18-search/results/r0169-rank-family-fourths.json.gz \
  --fourth-checkpoints /tmp/d18-fixed-thirds
~~~

#### Sharing the remaining rank replays by cut-five image

After rank isolation, two fifth matchings can give equal
cut-five images up to a signed wire permutation. A completion
of either image transports to the other by relabelling and
untangling the suffix. Complementation exchanges minima with
maxima and reverses the output ranks. Each prefix image
contains every sorted binary word, which forces the final
output routing of the untangled sorter. Thus one checked
five-layer exclusion serves the entire class.

The rank replay uses an invariant to select possible
references and checks the full signed image equality before
reusing a result. For eight fourths from the large-fifth
frontier, this gives 134 available transfers among 856
fifths left by activity isolation. On three of those
fourths the grouped replay reuses 84 of 185 rank checks.

The same equality can also share a proof across different
fourth matchings. On 48 sampled fourths with complete fifth
lists under the 512 cap, activity isolation left 1,599 fifths.
The verifier found 416 equivalences within a fourth and
70 more between fourths, reducing the distinct checks from
1,183 to 1,113 in this sample. A larger image also inherits an
exclusion from a strictly contained hard image. Taking the
remaining images in increasing order of size, exact labelled
inclusions account for 182 more reuses within a fourth and
five across fourths. This leaves 926 representative checks
in the sample.

Four successive caps close the last 753 saved fourths.
The caps of 512, 4,096, 32,768, and 131,072 close 525,
203, 24, and one respectively. Together their complete
lists contain 625,112 fifths. Rank activity isolation leaves
42,544 fifths for the remaining rank checks. The last
fourth has 37,948 fifths and 3,832 pass activity isolation.
Sharing rank replays by image equivalence saves 324 of those
last checks.
[Final rank certificate](results/r0169-rank-family-tail-fourths.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/fifth_catalogue_transport.py \
  --proof d18-search/results/r0169-rank-family-tail-fourths.json.gz \
  --fourth-checkpoints /tmp/d18-fixed-thirds
~~~

#### Scope of the fixed-third fourth frontier

The 24,807 saved fourths for `n18-r0169/4047` are the
full residual of its original fixed-third screen. That
run counted 10,633,292 normalized fourths, retained 25,451
after the projected test, and retained 24,807 after the
additional cut-four views. The structural count has been
reproduced independently with 126 legal fourth edges,
66 scopes, and three nonidentity cut-three symmetries.
The [manifest](results/r0169-4047-fourth-frontier.json)
records the counts and an order-independent digest of the
residual. The union of the fourths in the proof archives now
matches that digest exactly.

The following command reproduces the structural census.
Omit `--structural-only` to also replay the projected and
cut-four screens and check the residual digest. The latter
run rebuilds the original frontier before the subsequent
fifth-layer proof archives apply.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/replay_fourth_frontier.py \
  d18-search/results/r0169-4047-fourth-frontier.json \
  --structural-only --fourth-checkpoints /tmp/d18-fixed-thirds
~~~

Use `--archives-only` to check the union of the archived
fourth exclusions against the residual digest and replay the
recorded image transfers.

#### Reusing exclusions before the cut-four check

The checked eleven-wire D(17) images give 1,574 additional
requirements at cut three for `4047`. Each image has no
six-layer completion. Its fourth matching must therefore
compare at least one unordered pair of real tracks. The
requirements reduce the structural count from 10,633,292 to
6,442,182 while retaining the same cut-three symmetry test.

Use `--d17-scopes` on the frontier replay to enforce these
requirements before the projected fifth test. A projected
survivor with an archived fourth exclusion can use that
proof immediately. The expensive cut-four views only need
to exclude projected survivors outside the archive. This
mode checks archive coverage against the manifest and
rebuilds the projected cover. The archive replayers above
check the suffix exclusions themselves.

The complete direct-scope replay checked all 374 fourth-search
partitions and left 23,332 projected fourth matchings. Of these,
22,740 have archived suffix exclusions. The cut-four views
excluded the other 592. The reduced replay therefore covers
every fourth using the checked D(17) premises, the signed
screens and the archived suffix proofs.

For a fresh request, `--project-cut-two` also carries D(17)
images through the third, reusing the signed fibers of the
common two-layer prefix. On `4047` this gives 398 additional
requirements after filtering and reduces the structural count
to 5,690,457. The equivalent `--occupancy-join` can use
completed partitions of a request made by the ordinary join.
On two completed `4047` partitions with 82,190 structural
fourths, it reproduced all 522 projected survivors.

#### Reusing the fixed cut-three image

The [archive replay](archived_fixed_third.py) checks the actual suffix
proofs and verifies that their union covers the saved frontier before
replaying the reduced fourth search. It records a receipt for each
completed proof group. The transported proof groups share their
verified narrow catalogues and preimages when they use the same
seed data, receiving image and transport options.

All five groups have been replayed. Their checked union has
24,807 fourth exclusions, including the 23,271 checked by the
transported-catalogue replay. The top-level verifier then checked
the reduced fourth frontier and recorded the fixed-third proof
for `n18-r0169/4047`. A repeat invocation reuses that proof
and checks the image placements again.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/archived_fixed_third.py \
  --fourth-checkpoints /tmp/d18-fixed-thirds \
  --third-scopes /tmp/r0169-4047-third-scopes.json
~~~

There are [27 verified cut-two placements](results/r0169-cut-two-proof-placements.json)
of the 2,359-row cut-three image of `4047` in 23 starts. Each requires the third
matching to compare one of its 126 unordered pairs. If a candidate
third misses those pairs, it carries the hard image forward by a
wire permutation and would have only seven layers left to sort it.

The first fourteen placements have 1,950 labelled third matchings of
size at least five that miss their scope and pass the single-sentinel
constraints. Actual-image augmentation and the checked cut-two
symmetries reduce these to nine candidates. Eight give
[strict cut-three inclusions](results/r0381-fixed-image-inclusions.json)
in five starts.

A second search requires every ordered pair of the receiving image
to be ordered in the placement of the hard image. It enumerates wire
bijections subject to those inequalities and checks each proposed
inclusion on the full images. It found the other nine cut-two
placements. Their scopes exclude 775 labelled third matchings of
size at least five that pass the single-sentinel constraints. The
actual-image augmentation rule also eliminates all 775.

A broader search on these 23 starts found 302 distinct scopes.
It checked the union of 29,878 labelled matchings that avoid
at least one of those scopes and pass the sentinel requirements.
Of these, 213 passed the augmentation and local exchange checks.
Quotienting by the checked start symmetries and comparing with
the earlier transfers gave four further strict inclusions. All
four have eight third comparisons, one in `n18-r0381` and three
in `n18-r0382`. The archive retains the four placements used
in these proofs.

In the 12,322-target standalone cover of `n18-r0381`, the
new source third points to target `9388`. Its 2,359-row image
equals the `4047` image up to a wire permutation. Both source
thirds assigned to that target therefore inherit the proof.
Composing the existing cover map gives a fifth additional
strict inclusion, bringing the archive to thirteen. Applying
the verified receipt to the cover closes both source thirds
and reduces its referenced open targets from 12,303 to 12,302.

## Joining dependency paths across a signed cut

Delete one signed sentinel and carry fixed routes as wire
permutations. At a cut after layer $t$, let $h(w)$ be the
longest retained comparison chain reaching real track $w$
from the prefix. Let $g(w)$ be the longest such chain
starting on $w$ in the suffix. The restricted network can
be scheduled in exactly
$\max_w(h(w)+g(w))$ layers under the dependency order.
A chain crossing the cut splits at a real track. Conversely,
a longest incoming and outgoing chain on the same track
concatenate. Chains on either side alone are also bounded
by this maximum.

In a hypothetical depth-ten sorter on eighteen wires, each
single-sentinel restriction leaves seventeen reals and
must retain depth ten. Thus some track must satisfy both
$h(w)=t$ and $g(w)=10-t$. For a necessary check one may
retain ordered real comparisons in the suffix, which
only gives more tracks with an outgoing chain.

For a fixed adjacent final matching and a partial
penultimate matching, try each permitted activity of the
sentinel in the penultimate layer. Its landing identifies
the final comparison to delete. A critical penultimate
comparison must meet both a forward track of height $t$
and an endpoint of a remaining final comparison. This
gives a necessary scope on the allowed penultimate mates.

For example, on six wires fix $+\infty$ on wire 5 in
the five layers

```text
0–3
3–4
0–3
1–2 3–4
0–1 4–5
```

At cut three the height-three tracks are $\{0,3\}$ and
the suffix's height-two tracks are $\{1,2\}$. Both sides
individually need their full heights. Their dependency
chains combine to height four on the restricted network.
The rule has no measured additional exclusion on the four
saved cut-eight controls tried so far.
