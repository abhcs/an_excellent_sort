# Five-layer merger bounds from smaller restrictions

Any comparator network that merges three nonempty sorted runs of
total length at least seventeen needs at least six layers. The
proof reuses the hand merger bounds at five and nine reals. The
remaining finite checks use matchings and rank intervals without
SAT.

## Restricting a run and descending one layer

Keep a contiguous interval in each run. Put low sentinels before
it and high sentinels after it. The suffix restricted to those
intervals must merge the retained runs. This proves upward
closure in the run lengths. It also shows that a merger of more
than three runs inherits the bound whenever its runs can be
grouped into three nonempty ones. A sorted list on a group gives
sorted lists on its individual runs.

The same restriction can be made with the first merging layer
still unknown. All nine-real intervals meeting all three runs
must retain at least one comparator of this layer between
different runs. Otherwise its four-layer suffix would merge
three nine-real runs, contrary to the [nine-real hand proof](three-component-obstruction.md).
Across all seventeen reals, the first matching must already
connect the three runs. If they remained disconnected, the
four-layer suffix would have to merge two sorted groups on more
than sixteen reals, contrary to the [two-run bound](two-run-connectivity.md).

Each restriction gives a set of comparator edges of which the
first matching must use at least one. The checker chooses an
unmet restriction and tries only its still-available edges,
removing incident edges and marking all other restrictions
satisfied by the same choice. A memoized state consists of the
remaining requirements and available edges. The rank-interval
bound can also make a source wire mandatory or rule out an edge
before the matching check. These conditions alone close eleven of
the twenty-four unordered shapes at total width seventeen.

## Replacing a middle interval

Let $X$ be the image entering an interval $T$. A shorter
network $R$ can replace the interval whenever $R(X)$ is
contained in $X$ and $T$ fixes every word of $R(X)$.
Then $R(X)\subseteq T(X)$, so the unchanged suffix still
sorts. Several disjoint replacements compose by image
inclusion, using their checks on the original incoming
images.

In particular, partition the wires into blocks so that
all comparisons of $T$ are internal to a block and
respect its order. If sorting the blocks preserves
membership in $X$, their sorted words are fixed by $T$.
Parallel block sorters can then replace the interval.
Only the incoming order constraints need to be
preserved. For example, if $X$ consists of the words
satisfying specified order inequalities, a cross-block
inequality from a block minimum coordinate to a block
maximum coordinate survives sorting those blocks.

Here is a depth-ten D(18) prefix excluded by this
rule. Use the perfect first layer

```text
0–7 1–2 3–13 4–11 5–14 6–15 8–12 9–16 10–17
```

and five layers that run the following pattern
simultaneously with offsets $0,4,8$. Wire 12 is idle
in those layers.

```text
0–1
1–2
0–1 2–3
1–2
0–1
```

Fix positive sentinels on inputs 13 through 17.
The first restricted layer imposes $x_0\le x_7$,
$x_1\le x_2$, $x_4\le x_{11}$, and $x_8\le x_{12}$.
Sorting the three four-wire blocks preserves these
inequalities. Replace the five-layer interval by
three layers sorting its blocks. The unchanged four
suffix layers would give a sorter on thirteen inputs
in $1+3+4=8$ layers, contradicting $D(13)=9$.
The full effective prefix has one thirteen-wire
component of height six on this restriction.

### Replacement using the ending

Let $Y$ be the words sorted by a fixed suffix $Q$. Suppose the
comparisons of an earlier interval $T$ stay within disjoint
blocks and $S$ sorts those blocks in parallel. If $S(Y)\subseteq Y$,
then $S$ can replace $T$. For every incoming word $x$ that
completes through $T$ and $Q$, the word $T(x)$ belongs to $Y$.
The block multisets are unchanged by $T$, so
$S(x)=S(T(x))\in Y$. The condition on $Y$ works for correlated
incoming blocks and for any choices of comparisons inside the
blocks.

For contiguous blocks, every adjacent-only suffix has this
property. Let $P_c(x)$ count ones on the wires strictly left of
cut $c$. An adjacent compare at that cut changes only $P_c$,
to $\max(P_{c-1},P_{c+1}-1)$. It preserves the pointwise order
on the prefix counts. Therefore, among words of a given weight,
if $y\in Y$ and $P_c(x)\le P_c(y)$ for every cut, then $x\in Y$.
Sorting contiguous blocks only decreases those counts.

For a normalized two-layer suffix, full closure under this order
holds exactly when the penultimate comparisons are also adjacent.
If a nonadjacent penultimate edge crosses a boundary between final
blocks, choose the sorted word whose zeros end at that boundary.
The last layer has just one preimage of that word. The two-layer
preimages are obtained by reversing subsets of the disjoint
penultimate edges crossing the boundary. Reverse the nonadjacent
edge and then move one of its two displaced bits one position
toward the boundary, staying on the same side. This lowers the
prefix counts and leaves a displaced pair that cannot come from
any subset of those edges. Closure for one specified block sort
is weaker. Of the 1,655 normalized eight-wire endings, 577 have
full closure and 1,352 preserve sorting the two four-wire halves.

The same order can compare a proposed replacement $R$ with every
unknown matching $F$ following a fixed interval $T_0$. For
$z=T_0(x)$ and a cut $c$, retain the allowed edges of $F$ connecting
a left one to a right zero. Over all matchings on the allowed
graph, the smallest possible $P_c(F(z))$ is $P_c(z)$ minus the
maximum matching size of those retained edges. If $P_c(R(x))$ is
at most this minimum for every incoming word and cut, any
completion through $T_0,F$ and a downward-closed ending also
completes through $R$. The proof needs no list of full matchings.
It also applies when further matching restrictions are known.

For example, on five wires start with `01 24 | 23`, take
$T_0=\texttt{13}$ and allow $F$ to use either `01` or `02`.
The one-layer replacement `02 13` has no greater prefix-one
counts than either choice on all 15 incoming words. If `01`
acts after `13`, wire 2 is zero, so `02` moves the same one
farther right. With wire 0 the low bit, the replacement maps
row 3 to row 12, which is absent from the image after
`13 | 01`. The adjacent suffix `12 34 | 01 23 | 12` sorts the
result for both choices and the replacement. The dominance
check also passes for idle $F$, whose original image contains
an unsorted row after this suffix.

On a one-sentinel restriction of a putative ten-layer sorter
on eighteen wires, saving a layer this way contradicts
$D(17)=10$. The five-wire example and ending census check the
rule. Its coverage on the open eighteen-wire frontier remains
unmeasured.

### A pointwise shortcut on a signed restriction

Pointwise equality suffices without choosing an ending.
After fixing a sentinel, write each real wire as a Boolean
column on the original real inputs. Compare the multiset of
real columns after a two-layer interval with the multiset
produced by a proposed single matching from the incoming
columns. Equality gives a fixed output permutation, so the
interval can be shortened even when the later layers are unknown.
To find a matching, each idle activity emits its input column
and each paired activity emits the minimum and maximum columns.
Require disjoint activities that use exactly the output
multiplicities. A column absent from all allowed activities
immediately certifies that this shortcut fails.

This test found no shortcut across 1,728 single-sentinel
intervals. The sample uses layers three onward of the two
saved fifths under `n18-r0169/4667` and eight other saved
eighteen-wire prefixes, including the known eleven-layer sorter.
All tested intervals retained depth two. This measures the
pointwise equality condition. The previous suffix-side rule
can also replace intervals with different output columns.

### Extreme ranks of a shorter preparation

An image that contains the result of a three-layer preparation
on 17 wires contains two three-dimensional Boolean cubes. One
varies three coordinates starting from the all-zero word. The
other varies three coordinates starting from the all-one word.
Their varying coordinates can be chosen to overlap in at most
one wire.

In a depth-$t$ preparation, each output that can carry the lone
one is reached from at most $2^t$ inputs. Choose one such input
for each of a set of output positions. Setting any subset of
those inputs to one gives exactly the corresponding output
subset, by monotonicity and weight conservation. The dual
argument applies to a lone zero. A wire used by a comparison
cannot carry both extrema at the end. Its last comparison
permits only the lone one at its maximum output or only the
lone zero at its minimum output. If $u$ wires stay idle, each
extremum therefore has at least $\lceil(17-u)/8\rceil$ positions
on the active wires, and those two sets are disjoint. Complete
each set to three using idle wires. The number of idle places
needed in each set is at most $\lceil u/8\rceil$, so the two sets
can share at most one place.

The test examines the two cubes inside a signed cut-four view
before attempting a depth-three replacement. All 5,306 views
from a seed-527731 sample of 512 saved `n18-r0169/4047` fourths
pass, as do the eight views of the saved `4667` fourth. The
test gives no new exclusion on those branches.

### Convex intervals in the comparison dependencies

Order the retained comparisons by their order on each logical
track. For comparable gates $p\le q$, take the interval of
gates $I=\{g:p\le g\le q\}$. Let $A$ be the ancestors of
$q$ outside $I$, and $B$ the remaining gates. Executing
$A,I,B$ in that order, with the relative order inside each
part preserved, gives the original prefix map. Every
predecessor of a gate in $I$ lies in $A$ or $I$. A predecessor
of a gate in $A$ cannot be in $I$, since it would put that
gate between $p$ and $q$. Therefore the reordered gates
preserve the order on every track.

Check a replacement $R$ on the signed image $X_A$ after $A$.
If $R(X_A)\subseteq I(X_A)$, the revised prefix $A,R,B$
gives a subset at the original cut, with the same track names.
The replacement can involve only a few tracks even when the
union of the physical layers is connected. Several such checks
can be composed and the result scheduled by dependency height.

A partial reduction also gives a next-layer requirement.
Let $t$ be the old prefix length and let $H$ be the tracks
of height $t$ in the revised prefix, scheduled within $t$
layers. On a single-sentinel restriction of a depth-ten
18-wire candidate, the next matching must compare an unordered
real pair touching $H$. Otherwise that matching and the revised
prefix fit in $t$ layers, so the 17-wire restriction fits
in nine. Test the two orders on the revised image to obtain
the exact scope for that rewrite. Testing on the original cut
image also gives a necessary scope, since a fixed order still
holds on a subset. Requirements from different verified
replacements apply to the same next matching.

For a four-track example take inputs $a\le b$ on tracks 0
and 1, and free inputs $c,d$ on tracks 2 and 3. The interval
`(2,3) | (1,2) | (0,1)` can be replaced by
`(3,2) | (0,3) (1,2)`, with the first listed endpoint of
each comparison receiving the minimum. Put $u=\min(c,d)$ and
$v=\max(c,d)$. Write the replacement output as
$(z_0,z_1,z_2,z_3)$, where $(z_0,z_3)$ sorts $(a,u)$ and
$(z_1,z_2)$ sorts $(b,v)$. The input $(z_1,z_2,z_0,z_3)$
respects the incoming order and produces the same output under
the original interval, since $z_0\le z_1\le z_2$ and $z_0\le z_3$.

The [checker](convex_prefix_rewrite.py) applies this rewrite
to four copies in an eighteen-wire prefix. Fixing input 17 high
leaves a two-layer preparation of the other seventeen wires.
There is a fourth matching that satisfies every original
single-sentinel scope. After the four rewrites the scope from
input 17 is empty, excluding the entire fixed third.

On nine saved fixed thirds, a bounded search of convex
intervals on at most four tracks found 114 depth-preserving
rewrites and three scopes beyond the original requirements.
These excluded none of the 26,199 tested fourths. The same
experiment found no extra scope for one fixed fourth with
12,800 saved fifths. An earlier whole-window pilot on 84
saved four-layer prefixes found no two-layer window that
shortened the prefix. In the three-layer windows, each
restriction had a critical component wider than the six-track
search limit.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand python3 d18-search/convex_prefix_rewrite.py
~~~

### A limit on replacing components at both ends

After pruning signed sentinels and deterministic comparisons,
let $g_1,\ldots,g_h$ be a longest path in the dependency graph.
A cut into an initial gate ideal, a middle segment and a
terminal gate filter splits the path into lengths $a$, $h-a-c$
and $c$. For $a>0$, let $A$ be the union of tracks of $g_a$ and
its ancestors. For $c>0$, let $Z$ be the union of tracks of
$g_{h-c+1}$ and its descendants. The initial component containing
$g_a$ contains $A$ and has height at least $a$. The terminal
component containing $g_{h-c+1}$ contains $Z$ and has height at
least $c$.

Schedule the three segments in sequence. In each end segment,
charge each component the lesser of its dependency height and
a nondecreasing full-sorter depth bound $U$ for its width.
Even allowing all such replacements, the depth charged is at
least

$$
\min(a,U(|A|))+(h-a-c)+\min(c,U(|Z|)),
$$

with zero for an empty end. The middle term holds under any
schedule that preserves its dependencies. A path whose bound
reaches the known smaller-width depth for every split certifies
that this test cannot save enough layers to contradict that bound.

On the ten-layer [comparison-budget witness](results/budget-counterexample18.json),
exact Boolean-column pruning followed by this path test
certifies all 27,322 signed placements at widths 13 through
18, normalized by swaps within first-layer pairs. The counts
from width 18 down to 13 are 1, 18, 171, 1,104, 5,364 and
20,664. The test uses exact depths up to 17 and the depth-11
upper bound at 18. Twelve width-13 placements have height
nine. All others have height ten. The witness fails to sort,
so this establishes a limit of the two-end replacement test
even with arbitrary gate cuts. The test uses one pass of exact
pruning and schedules the three segments in sequence.

### A limit on serial replacements through the middle

The same witness survives cutting the retained gate graph into
arbitrarily many consecutive segments in any topological ordering.
Give each segment the maximum over its connected components of
$\min(h(C),U(|C|))$, where $h(C)$ is the dependency height and
$U$ is the nondecreasing full-sorter depth table. Sum these costs
over the segments. This numerical test grants a full-sorter
replacement to middle components as well as to the two ends.
The prefix-image or suffix-correctness justification for a
specific middle replacement is a separate condition.

Fix any directed dependency path $g_1,\ldots,g_q$. If one
segment meets the path in gates $g_i,\ldots,g_j$, it contains
every gate on every directed path from $g_i$ to $g_j$.
Each such gate is connected to $g_i$ within the same segment.
Let $W(i,j)$ be the union of their tracks, including both
endpoints. The segment therefore costs at least
$\min(j-i+1,U(|W(i,j)|))$. Its components outside this one
can only increase the cost.

The least total charge over every splitting of this path is
computed by

$$
P(0)=0,\qquad
P(j)=\min_{1\le i\le j}
  \bigl(P(i-1)+\min(j-i+1,U(|W(i,j)|))\bigr).
$$

Every serial gate partition induces one of these splittings
after omitting segments disjoint from the path. Thus $P(q)$
is a lower bound on the cost of every gate partition. A
shorter path can give a better bound than a longest path
when its intervals involve more tracks relative to their length.

If no path certifies the required depth, an exact recurrence
uses the gate ideals themselves. An ideal is a set containing
every predecessor of each of its gates. For an ideal $B$,
minimize $F(A)+c(B\setminus A)$ over strict subideals $A$,
where $F(\varnothing)=0$ and $c$ is the segment cost above.
Each chain of ideals gives a legal serial partition, and
every legal serial partition has such a chain. The checker
computes each ideal cost once and caches segment costs by
the gate set.

On the same ten-layer witness, the test certifies all
**1,352,592** normalized restrictions to 9 through 18 wires.

| Real wires | Path certificate | Exact gate ideals |
| ---: | ---: | ---: |
| 12–18 | 92,422 | 0 |
| 11 | 170,916 | 12 |
| 10 | 378,414 | 0 |
| 9 | 709,996 | 832 |

Among the 13-wire restrictions, 44 of height ten need a
nine-gate path for this certificate. Independent explicit
ideal enumeration agrees with the recurrence on all 1,000
three-layer networks on four wires and with every path
certificate in the same controls.

This extends the obstruction from two ends to any number of
serial segments on one nonsorting network. Any uniform
layer-saving argument using the correctness of a sorter,
repeated pruning after a rewrite, replacement by a
specialized network, or interleaved segment schedules
requires further analysis.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/component_segment_barrier.py --last-width 9
~~~

### Weight constraints on middle replacements

Let $X$ be the incoming image for a middle window, on the
fixed logical tracks of a signed restriction. To replace the
window by a shorter network $S$, require $S(X)\subseteq Y$,
where $Y$ is the original window's output image. Alternatively,
take $Y$ to be the set of words the unchanged suffix sorts.
To test this second condition on a nonsorter, retain in $X$
only rows the original window and suffix sort.

For each weight $k$, a coordinate that is fixed in $Y$ at
weight $k$ must have that value on every weight-$k$ row after
$S$. In a one-layer replacement, an activity is idleness or
either orientation of a comparison. The allowed activities
must satisfy the required columns at their endpoints and form
a disjoint cover of the tracks. For two layers, consider an
output coordinate and the one or two first-layer columns
feeding it. If there are two, their comparator activities must
be disjoint or equal. Take the corresponding minimum or
maximum to test the required column. If some coordinate has
no allowed expression, no two-layer replacement exists.

On the 18 normalized one-sentinel restrictions of the
[comparison-budget witness](results/budget-counterexample18.json),
the weight constraints exclude all 144 two-to-one-layer
replacements by output-image inclusion for windows starting
at layers 2 through 9. They also exclude all 126 three-to-two
replacements by output-image inclusion for windows starting
at layers 2 through 8.

Using the suffix preimage, the single-coordinate constraints
exclude 122 of the 144 two-to-one-layer replacements. Checking
two-coordinate projections at each weight and replaying any
remaining matching directly excludes the other 22, with at
most 55 matching-search nodes each. The audit allows either
comparator orientation on the fixed tracks.

#### Allowing an arbitrary output permutation

In a signed restriction, a replacement may emit its columns in
any order. Assign the outputs bijectively to the logical tracks
of the original window, then carry that assignment into the
unchanged suffix. This relabeling uses no comparator layer. For
a restriction that sorts the full cube, standardize the
comparators by carrying each orientation swap as another
track relabeling. The final label order is then forced by
the sorted inputs of all weights, which a standard network
fixes.

For one replacement layer, an idle input produces one column
and a comparator produces a minimum and maximum column. Give
the columns one or two distinct target tracks, respectively.
The assignment must obey their single-coordinate weight
requirements. A comparator's two output bits must also occur
together at that weight in the target image. A genuine layer
uses each input and target track once. A track with no surviving
activity already excludes the replacement.

For two replacement layers, an output is a first-layer column
or the minimum or maximum of two first-layer columns. If their
inputs overlap, the first-layer activities must be the same.
In that case the two columns are already ordered, so there is
no new expression. Combine only expressions on disjoint
first-layer activities. Each target track must admit at least
one expression that satisfies all its required weights. The
same test applies whichever wire will supply that track.

For a strict example, take the three-wire image of the
oriented comparison `2→1`, with the minimum sent to wire 2.
The two-layer window `1→0 | 0→2` can be replaced by
`0→1` followed by exchanging wires 1 and 2. Both yield the
same output image. The two incoming weight-one rows put their
one on wire 0 or 1. Both must end on wire 2, which no single
matching can accomplish with the output tracks held fixed.

On the budget witness these checks exclude all 144 two-to-one
and all 126 three-to-two replacements by output-image inclusion,
even with free output labels. Using the suffix preimage, they
exclude 86 of the 144 and 72 of the 126. A separate exact
one-layer pilot enumerates disjoint input and output assignments,
checks their two-coordinate projections, and replays any
complete assignment. It excludes another 30 suffix-preimage
cases, leaving 28 open under a 300-node limit. All 28 start
at layer 2 or 3.

On the three saved five-layer prefixes from `4667` and `23761`,
image inclusion rules out all 54 two-to-one windows in each
prefix. Among the three-to-two windows, the two `4667`
prefixes retain 26 and 22 out of 36, and `23761` retains zero.

For a replacement internal to the window's interaction
components, it is possible to condition on more than the
total weight. Fix a component $C$ and group the incoming and
target rows by their vector of weights on the other components.
Each vector is preserved by any componentwise replacement,
including its within-component relabelings. Project each
group onto $C$ and collect the required values at each local
weight. The same local output column must meet the
requirements from every group. On the two `4667` prefixes,
this rules out componentwise replacements in 22 and 14 more
windows, respectively. For a component of at most five wires,
enumerate both matchings and the output assignments that pass
the weight constraints. Replay each remaining assignment on
every projected group. The same four five-wire checks exclude
four more windows in each prefix. This excludes every window
for the first prefix under componentwise replacement. For the
second, four windows with a single seventeen-wire component
remain in the componentwise test.
[Weight and output-assignment checker](middle_rank_cones.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/middle_rank_cones.py d18-search/results/budget-counterexample18.json
~~~

#### Joining both replacement layers across components

Each first-layer activity is an idle input or a comparator.
It exposes one or two output slots on the same physical
tracks. A second-layer activity consumes one slot by idling
or two slots by comparing them. The first activities that
provide those slots must be compatible. Outputs of the same
first comparison are ordered, and comparing any two columns
already ordered on the incoming image is equivalent to idling
and assigning their labels in the corresponding order.

Assign each idle output or pair of compared outputs to its
target tracks. The two outputs of a comparator must pass the
weight requirements together. Thus a target track can fail
this test even if some individual depth-two expression gives
its required values. Choose disjoint second activities that
use each target track once. Also require that an input track
uses one first activity and that each slot it produces is
consumed exactly once.

For a partial assignment, project the target image onto the
assigned tracks at each weight. Every incoming row must have
its assigned output bits in that projection at the same
weight. This condition is exact when all tracks have been
assigned. The checker retains compact row masks for each
projected word and reuses the target projection for repeated
sets of tracks. For an incoming product of equally oriented
sorted pairs, it also exchanges untouched input pairs. A
search branch that pins an input keeps its pair fixed.

An exclusion transfers if the incoming image is relabeled
and the target image is independently relabeled. The input
permutation carries the replacement network to the new
tracks. Its resulting output order and the target permutation
are both absorbed by the free output assignment. The bank
checks both image equalities before using a saved exclusion.

This closes all 48 three-to-two windows that survive the
individual output test on the two `4667` prefixes, including
replacements that mix components. With the bank disabled,
eight windows fail the paired-output check, and forty are
excluded by the shared matching and projection search,
using at most 32 nodes per window. With the bank enabled,
12 checks suffice because 36 exclusions transfer. Independent
exhaustive enumeration agrees on 96 small controls, including
27 excluded cases that also replay under separate input and
target permutations.

In a separate sample of twelve projected `8033` fourths
from four unchecked partitions, the checker excludes a
three-to-two rewrite on all 216 signed windows beginning at
layer 2. The individual output test excludes 199 of them,
and the paired checker excludes the other 17. No sample
fourth closes by this compression method.
[Paired-output checker](middle_pair_cover.py)

~~~sh
PYTHONPATH=d18-search:thin-layers:thin-layers/hand python3 - <<'PY'
import json
from pathlib import Path
from middle_pair_cover import PairCoverBank
from middle_rank_cones import audit

results = Path('d18-search/results')
prefix = json.loads((results / 'r0169-fixed-size-nine-rep4667.json').read_text())
bank = PairCoverBank()
for name in ('first', 'second'):
    tail = json.loads((results / f'r0169-4667-{name}-fifth-slice.json').read_text())['layers']
    assert tail[0] == prefix[-1]
    print(name, audit(18, prefix + tail[1:], pair_bank=bank))
PY
~~~

## Descending across the same second matching

After a possible first matching, route the sentinels through it
and join the real groups touched by its retained comparisons.
Four layers remain. With three layers left, a restriction to
nine reals must be connected, and a restriction to five reals
must have at most two components. Thus the second matching must
connect the remaining groups on every nine-real restriction,
and must join at least two whenever a five-real restriction
still has three. These group demands refer to the same physical
second matching. On three groups, requiring that each group has
an incident comparison is equivalent to connectivity. With two,
one crossing comparison suffices.

Calculate the rank intervals on the full run product as well.
An idle wire at the second layer may attain at most eight ranks.
For a second comparator, its minimum and maximum must each
attain at most eight. The optional whole-matching check uses
[rank activity](rank_activity.py) to test whether these second
activities can share one third matching and a possible final
layer. The arguments allow an oriented merger suffix. The
orientation of a fixed layer can be normalized by routing its
outputs before the next layer, and the rank reachability bounds
refer to sorted output ranks.

## Backward rank cones

Let $d$ layers remain at a cut and choose a block $B$ of a
normalized final matching. A block is a pair of neighboring
ranks or one idle rank. Let $S_B$ be the cut wires that can hold
a rank from $B$. Just after the first remaining layer, at most
$K=|B|2^{d-2}$ wires can reach $B$. Every first-layer block
meeting $S_B$ must send a wire to those $K$ positions, and the
first-layer blocks are disjoint. Consequently the first matching
needs at least $|S_B|-K$ comparisons entirely within $S_B$.
Each comparison inside $S_B$ is the one way to cover two of its
wires with a single first-layer block.

If $|S_B|=2K$, all wires of $S_B$ must be paired internally.
Two such saturated sets must have an even intersection since
both are unions of edges of the same matching. This is the
backward counterpart of the [forward cone parity rule](rank-parity-feedback.md).
The [checker](backward_rank.py) scans the final rank positions
for adjacent pairings allowed by these bounds. It can also
require that any pair in the first matching have the same
membership in all saturated sets.

For example, the first matching
$(0,16),(1,7),(2,12),(3,8),(4,14),(6,13),(9,15),(10,11)$
on consecutively placed runs of lengths $5,6,6$ passes the
initial restriction test. At the next cut, ranks 8 and 9 each
have sixteen possible source wires. Their union has size
seventeen, so neither can be idle and they cannot be paired
together. This forces the final pairs $(7,8)$ and $(9,10)$.
Their backward source sets omit wires 15 and 6 respectively.
The two sets have an odd intersection of size fifteen, ruling
out this first matching before choosing the second.

### Joint backward rank quotas

For a source set $S$ with an internal comparison quota $k$,
at most $|S|-2k$ of its wires can be idle or paired outside
$S$. Call this the budget of $S$. Label each wire by its
membership bits in the source sets. An edge spends one unit
in each coordinate where its endpoints differ, and an idle
wire spends one in each coordinate of its own profile.

With all comparisons and idles available, the joint budget
test can keep only the nonzero profiles of odd multiplicity.
In a proposed matching, contract each profile class to a
vertex and give an idle wire an edge to the zero profile.
Loops have zero cost. The remaining edges decompose into
trails joining odd classes or ending at zero, and cycles.
Shortcutting each trail to its endpoints cannot increase
the cost in any coordinate. Conversely, assign a paired or
idle representative in each odd class and pair the other
wires within their classes. This realizes any matching of
the odd profiles and any idles at zero cost within the
classes. With a restricted comparison graph, the same
calculation gives a necessary test for every partial matching.

A short consequence uses the partition into membership
classes of the saturated sets. Each matching edge stays
inside one such class. If $S$ meets a class in an odd
number of wires, it must spend at least one unit of its
budget there.

The six-layer [pair-graph control](results/pair-graph-probe.json)
provides a separating rank check. With final pairs
$5$–$6$, $7$–$8$ and $9$–$10$, the source sets for ranks
3 and 11 are saturated. The source set for rank 2 has
seven wires and a budget of one.

| Rank | Source wires | Budget |
| --- | --- | ---: |
| 2 | 0, 1, 2, 3, 4, 5, 9 | 1 |
| 3 | 0, 2, 3, 4, 5, 6, 9, 10 | 0 |
| 11 | 5, 7, 8, 10, 11, 12, 13, 15 | 0 |

The rank-2 set meets three classes in odd sizes 1, 5
and 1. It needs three units. This test reduces the backward
final matching count from 337 to 311 on each of two saved
pair-graph cuts. Their forward rank check also excludes
those 26 endings. On 64 one-layer changes to the
[known eleven-layer sorter](results/dobbelaere18-78-11.json),
[checking forward edge support and backward quotas on the
same matching](backward_rank.py) reduces the aggregate final
count from 7,668 to 6,890. All 30 changed cases retain a
final matching. The known sorter retains its actual ending.

## Exact finite replay

| Test | Shapes excluded |
| --- | ---: |
| First-matching scopes | 11 |
| Two-layer scopes and backward quotas | 11 |
| Two-layer scopes with shared rank activities | 2 |
| Total | 24 |

The second-matching replay examines 84,144 first matchings on
the shape $1+6+10$ and 192 on $5+6+6$. The shared-rank check is
needed in this replay only for $1+1+15$ and $1+2+14$. It examines
42 and 140 first matchings respectively. All calculations use
the same scope generator.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/merger_interval_descent.py --verify-seventeen
~~~

The matching subroutine also agrees with exhaustive enumeration
on 224 small scope graphs. An independent calculation checks
576 backward quota families. The known eleven-layer eighteen-wire
sorter satisfies the backward quotas at every cut from two
through nine, with its actual first and final matchings.

## Consequence for D(18)

In a depth-ten sorter on eighteen inputs, at cut five the full
prefix and every one-sentinel restriction have at most two
interaction components. Their cut images contain a product of
independently sorted lists by the [component transfer](three-component-obstruction.md#seven-merger-shapes-suffice).
If there are three or more components, group them into three
and truncate to seventeen reals. The remaining five layers
would merge that seventeen-real family, which the descent
excludes. At cut four, a restriction with $c$ components needs
at least $c-2$ comparisons between components in the fifth
layer. The existing [scope checker](merger_rank_capacity.py)
collects these demands before any fifth matching is chosen.

The same truncation argument lifts the earlier nine-real
obstruction to every restriction with at least nine reals and
four layers left. The cut-five result excludes a planted
five-layer prefix with three components of sizes 16, 1 and 1
that passes the component replacement bound on all its near-full
restrictions. It leaves the eight named cut-five prefixes in the
[formula-bound controls](rank-formula-bound.md#finite-checks) open,
and adds no complete two-layer closure.

The planted control leaves wires 16 and 17 idle throughout.
Its five layers on 0 through 15 are below.

~~~text
0–9  1–15 2–6  3–13 4–7  5–10 8–11 12–14
0–15 1–12 2–13 3–4  5–6  7–8  9–14 10–11
0–4  1–11 2–10 3–9  5–15 6–12 7–13 8–14
0–14 1–9  2–6  3–10 4–15 5–11 7–13 8–12
0–1  2–3  4–12 5–13 6–7  8–10 9–15 11–14
~~~

## Four runs on thirteen inputs

Merging four nonempty sorted runs on thirteen or more inputs
also needs six layers. If every run has length at most four,
prepare the four sorted runs in three layers. A five-layer
merger would then contradict the established bound $D(13)\ge9$.
This disposes of three of the eighteen shapes at width thirteen.

For the other fifteen shapes, use the same contiguous
restrictions. The first matching must reduce every nine-real
restriction to at most two groups, and the second must satisfy
the nine-real connectivity and five-real two-group bounds.
For an arbitrary number of current groups, the rule is exact
at the level of group connectivity. The retained matching
leaves at most $b$ components exactly when it crosses every
partition of the current groups into $b+1$ nonempty parts.
The requirement for each partition is a single hitting scope.
The checker therefore reuses the same matching search when
the smaller restriction meets four groups.

The local rank activity test and the signed scopes exclude
14 shapes. The remaining shape $1+1+1+10$ needs the shared
rank activity test. Of its 180 first matchings, 132 fail the
initial rank checks and 48 fail the shared check. Across the
fifteen shapes the checker processes 18,366 first matchings.
The group partition rule agrees with direct component counts
on 4,306 small graph and bound pairs.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/merger_interval_descent.py --verify-thirteen
~~~

Grouping and truncation extend this to any restriction with
at least thirteen reals. At cut five of a depth-ten sorter,
such a restriction can have at most three components. At cut
four, a restriction with $c$ components needs at least $c-3$
cross-component comparisons in the fifth layer. The earlier
bound of two components continues to apply to seventeen or
more reals.

### Replay on D(18) frontiers

The [component collector](merge_component_states.cpp) tests
thirteen-reals with the arguments `four all 13` after the
input file. On 65 saved fourth matchings from six fixed-third
replays, 18 fourths have one or more of the new requirements.
On the [rank-only fifth control](results/r0381-23761-rank-only-fifth.json)
from representative 23761, the first four layers give 28
normalized placements and five distinct cut component sets
with four or more groups. One places low sentinels on inputs
4 and 5 and high sentinels on 3, 7 and 17. The real groups
at cut four are $\{3\}$, $\{2,4,5\}$, $\{6\}$ and
$\{8,9,10,11,12,13,14,15\}$ with zero-based wires.

On that cut, one requirement excludes 893,588 of 112,098,138
matchings on the active fifth-edge graph before its nine-wire
catalogue join. The counts use a matching recurrence on the
unassigned wires, with a counter for how many required edges
have been used. Taking one scoped requirement per fourth,
the nineteen cuts with a requirement exclude 24,719,223 of
2,844,840,218 such pre-join matchings. The usual projected
join leaves 69,114 fifth matchings across these cuts. All of
those satisfy the new requirements, including the group
partition scopes, so this sample gives no extra pruning after
the join.

## Sparse preparation before the fourth matching

The [D(17) descent](../thin-layers/d17-residual-cover.md#assembling-the-descent)
proves $T_3(r,k)\ge10$ for $(r,k)=(11,2),(12,3),(13,4),(14,5)$.
On a signed restriction to $r$ reals, the cut image contains
the product of sorted runs indexed by the interaction components.
If those runs can be prepared in three layers with at most $k$
comparisons per layer, a six-layer merger would contradict the
corresponding $T_3$ bound. Thus this rule applies at cut four
of a proposed depth-ten sorter.

For components of size at most four, let $a,b,c$ count the
components of size four, three, and two. The four-wire sorter
uses $(2,2,1)$ comparisons, the three-wire sorter uses $(1,1,1)$,
and each pair can use any slot. These sorters fit together
exactly when

$$
2a+b\le k,\qquad 5a+3b+c\le3k.
$$

Before choosing the fourth matching, coarsen the components
of each restriction into blocks that still satisfy these
preparation inequalities. The fourth must cross every such
partition. Otherwise, after routing sentinels through that
layer, each new interaction component would stay inside a block.
The cut image would still contain the product of the block runs.
Only the maximal preparable partitions are needed. A refinement
of a preparable partition remains preparable because splitting
a run of size at most four cannot increase either left-hand
side. Any fourth whose induced component partition is preparable
therefore fails a scope of one of its maximal coarsenings.
The [scope generator](sparse_merger_scopes.py) caches those
coarsenings by component sizes and cap. Each signed placement
supplies the physical wires for the same calculation.

The same partitions can be prepared once at cut two. If a third
comparison crosses a partition, it has already satisfied its
requirement. Otherwise the groups remain within its blocks and
sentinel routing gives the physical wires for the fourth-layer
scope. Following the real tracks back through the third takes
every preparable coarsening at cut three to a coarsening of the
cut-two components. This gives the same scopes as computing
them afresh for each third. A comparison between two different
components is effective because they vary independently and
each wire can be zero or one. Removing deterministic real
comparisons therefore preserves the routed component masks.
The transport agrees with direct reconstruction on 286 signed
placements across 119 thirds. The scope test also agrees with
directly merging the components on 238,976 small quotient graphs.

On the third layers of the 411 [comparison-bound controls](nine-wire-two-layer.md#application-to-the-d18-cover),
the test finds a placement giving a fourth requirement in 287
starts. For the complete `n18-r0169` frontier, the calculation
reuses one bank of 13,466 signed partition placements. An index
by crossing edge removes the placements whose requirements the
third already meets. These counts refer to thirds for which the
bank supplies at least one fourth requirement.

| Third comparisons | Normalized thirds | Thirds with a sparse preparation requirement |
| ---: | ---: | ---: |
| 7 | 2,648 | 2,647 |
| 8 | 23,325 | 18,160 |
| 9 | 4,917 | 1,916 |

For the four `n18-r0169` thirds below, the replay keeps all
existing fourth count rules, symmetries and cut-three scopes
from the D(17) bank. It then adds the subset-minimal sparse
preparation scopes beyond those already required. The [record](results/r0169-sparse-merger-scopes.json)
gives the expected counts and one signed transport control for
each third.

| Size-seven representative | Additional scopes | Fourths before | Fourths after |
| ---: | ---: | ---: | ---: |
| 5 | 23 | 16,620,151 | 16,619,261 |
| 8 | 34 | 10,557,846 | 10,537,852 |
| 23 | 31 | 22,181,640 | 22,155,837 |
| 75 | 27 | 16,261,722 | 16,254,761 |

The scopes exclude 53,648 canonical fourths before the
projected fifth test. All 26,371 archived fourths surviving
the existing projection filters in six fixed-third samples
from `n18-r0169` and `n18-r0381` also satisfy the transported
scopes. So do all 422,978 projected fourths from 140 saved
partitions of `23761` and 49 saved partitions of `9560`.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/sparse_merger_scope_replay.py \
    --narrow-replay-cache /tmp/d18-fixed-thirds/narrow-replays
~~~

### Reusing a sparse deadline proof at cut four

The [deadline rule from D(17)](../thin-layers/late-layer-rules.md)
also applies directly to a D(18) fourth matching. For a signed
restriction, schedule the first three layers' effective gates
into three slots of capacity $k$. Each effective comparison of
the fourth must follow the last gate on each of its two tracks.
These comparisons are disjoint, so the available capacity from
each slot onward suffices exactly when it can accommodate all
fourth comparisons released that late. A successful schedule
on $r$ reals contradicts $T_3(r,k)\ge10$ with the six-layer
suffix still in place. The [screen](sparse_deadline_cuts.py)
uses the same deadline and matching index as the D(17) replay.

The screen excludes four of the 24,807 archived projected
fourths for target `4047`, whose first two layers are
`n18-r0169`. Set inputs 0 and 14 low and inputs 5, 7, 9 and
17 high. All four matchings give the same 520-state image on
twelve wires after a fixed relabelling. Its preparation is

~~~text
1–2  6–7   8–9
0–1  5–7  10–11
1–3  2–4   9–11
~~~

The [certificate](results/r0169-4047-sparse-deadlines.json)
checks all four transfers into this single sparse-start lemma.
The prepared image also contains archived eleven-wire D(17)
reference 41. Fix local wire 0 low, complement the reference,
and place its wires on `11, 8, 9, 3, 10, 4, 2, 7, 5, 1, 6` in
order. The four fourths were therefore already covered by the
existing eleven-wire cut bank.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand python3 d18-search/sparse_deadline_cuts.py
~~~
