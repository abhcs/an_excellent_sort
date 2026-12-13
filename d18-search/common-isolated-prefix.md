# One seventeen-wire prefix condition for a D(18) majority

Any depth-ten completion of one of **206 of the 411** normalized
eighteen-wire starts would give a seventeen-wire sorter of depth at
most ten with these conditions, using zero-based wire indices.

| Layer | Required comparisons |
| --- | --- |
| 1, entire layer | `0–1  3–4  5–6  7–8  9–10  11–12  13–14` |
| 2, four of its eight comparisons | `0–2  8–9  12–14  15–16` |

The other four layer-two comparisons form a matching on
`1 3 4 5 6 7 10 11 13`. It avoids the ten edges below and any
layer-one comparison. Layers three through ten are unrestricted.

~~~text
1–3  1–4  1–13  4–13  5–13  6–7  6–10  6–11  7–10  10–11
~~~

Equivalently, consider the single binary image of seven sorted pairs
and three independent values after the specified first layer. It has
$3^7 2^3=17{,}496$ rows. Proving that it needs more than nine
layers under the indicated first-matching conditions would close all
206 starts at once. The lower bound is open.

## Transfer from the eighteen-wire starts

Use the [isolated-pair restriction](proof-reuse-review.md#descending-a-nonperfect-second-layer-to-an-isolated-pair)
on a start whose second layer has eight comparisons. A signed
singleton deletion leaves eight first-layer comparisons, seven
second-layer comparisons, and a first-layer pair that is idle in the
second layer. Defer that pair to the second layer. Its position can
be fixed to `15–16`, since it is disjoint from every other
second-layer comparison. Write $s$ for the unique singleton of the
projected first layer before deferring the pair.

The replay looks for these three comparisons in the projected second
layer outside the deferred pair.

- A comparison between $s$ and the minimum port of a first-layer pair.
- A comparison between the maximum port of another first-layer pair
  and the minimum port of a third first-layer pair.
- A comparison between the maximum ports of two further first-layer pairs.

The five first-layer pairs are distinct. A global dual allows the
first comparison to use a maximum port instead, with the last
comparison then joining two minimum ports. The three comparisons
can be labelled `0–2`, `8–9`, and `12–14` respectively. In an
embedding of the stronger pattern, the two unused ports of the
mixed-role comparison's first-layer pairs do not compare with each
other. That excludes `7–10`.

The wire relabelling respects the first-layer roles after any
global dual. In layer two, if a comparison's new orientation
is reversed, exchange the outgoing labels of its two wires and
transport the exchange through subsequent layers. Since layer
two is a matching, this does not alter its pairs. Continue
standardizing the suffix in this way. Its terminal permutation
fixes every sorted word, because the standardized network fixes
sorted input. It is therefore the identity.

Of the 267 starts with eight second-layer comparisons, 232 have
a signed deletion and placement of all four required comparisons.
Of those, 206 have a placement that omits `7–10`.
The same 206 admit placements that avoid all ten listed edges.
The replay allows independent exchanges of the two unmarked
first-layer pairs and the two first-layer pairs linked by
`12–14`. Both exchanges preserve the prescribed part of the
start and keep `7–10` absent. The census uses the two original
matchings and verifies the wire map directly for each accepted
placement.

This transfer cannot prescribe a fourth comparison outside the
deferred pair on a majority of starts. Across all 298 starts admitting
this kind of descent, there are 156 such partial prefixes up to
relabeling and duality. Any one reaches at most 157 starts. A larger
partial matching would contain four of these comparisons and obey the
same coverage bound.

### The limit of one complete projected image

One possible uniform reduction is to place the complete output image
of a fixed two-layer preparation on seventeen wires inside a signed
singleton projection of each start. A lower bound of nine layers for
merging that image would exclude every start it reaches. The source
preparation may use any two layers. In particular, its comparisons
can differ from those of every projected start.

Fixing a minimum or maximum within an original first-layer pair is
equivalent to putting it on the port where that comparison leaves
it. Either choice of its input port gives the same projected image.
The two signs per pair therefore give all singleton projections.
The 411 starts produce 1,749 shapes up to wire relabelling and duality.
The isolated-pair restriction produces 231 shapes from 298 starts.

To test the source, complete its first layer to eight disjoint pairs
if needed. The added comparisons can run before the original first
layer and only shrink the final image. This leaves 5,469 first-two-layer
shapes up to output relabelling and duality, allowing unsaturated
second layers. For an inclusion, the source must have at most as many
rows of each weight as the target. Each source coordinate must also
map to a distinct target coordinate with at least as many zero rows
and one rows of each weight. A bipartite matching checks the second
condition. The replay uses both target orientations and counts each
original start once.

For the isolated-pair projections, these necessary tests cap the reach
of one complete source at **184 of 411 starts**. They allow arbitrary
wire permutations, including maps that move the isolated pair's ports.
For all singleton projections, the count tests give a ceiling of 258
and leave 27 possible source shapes that could reach 206 starts.
Exact containment rules out majority coverage for each of the 27.
Thus no single complete two-layer image on seventeen wires reaches a
majority through these projections. The open partial-prefix reduction
still reaches 206. Its condition applies to the whole completions
of those starts.
[Projection ceiling replay](two_layer_projection_ceiling.py)

~~~sh
export PYTHONPATH=d18-search:thin-layers:thin-layers/hand
python3.12 -X faulthandler d18-search/two_layer_projection_ceiling.py --isolated-only
python3.12 -X faulthandler d18-search/two_layer_projection_ceiling.py --exact
~~~

## A uniform two-row requirement

Every completing suffix must sort at least one of the two rows
with one-sets $\{6,9\}$ and $\{2,13\}$. To see this,
temporarily apply just the four prescribed second-layer
comparisons. The resulting image includes the row with ones at
6 and 9, which comes from input ones at 6 and 8. It also includes
the row with ones at 2 and 6, which is unchanged from the
input with ones at 2 and 6.

The available mates of wire 6 are 1, 3, 4 and 13. If the
remaining matching omits `6–13`, a one at 6 stays at 6,
even if 6 compares with a lower wire. Wire 9 is already used
by a prescribed comparison. The row with ones at 6 and 9
therefore remains in the image. If the matching uses `6–13`,
it sends the one at 6 to 13 in the row with ones at 2 and 6.
Wire 2 stays fixed, so the image includes the row with ones
at 2 and 13. The same suffix must handle whichever row is
present.

The same argument couples whole row sets. Take all rows of
the fixed preparation with no inversion on any allowed edge
except `6–13`. This gives 378 rows. If the remaining
matching omits `6–13`, it fixes all these rows. Otherwise it
acts on them exactly as `6–13` alone, giving 354 rows. A
completing suffix must sort one of the two entire sets.

The exact common image across the allowed second matchings
has 342 rows, all present in both sets. A verified seven-layer
suffix sorts all 342 and fails both rows of the disjunction.
The conditional requirement holds even though neither row
belongs to the intersection.

The construction applies to any allowed edge. Keep rows whose
only possible inversion in the free part of the second layer
lies on that edge. They are fixed or compared as one set,
depending on whether the edge occurs. The 24 choices of edge
produce 660 rows in the union of both sides of all these
disjunctions. One verified eight-layer suffix sorts the entire
union. A proof using this construction must couple the effects
of several edges or impose another condition on the suffix.

Allow a guard to contain all the edges incident to one free
port. Keep every row whose possible inversions share that
port, then let the port's mate determine the action on
the whole row set. The union over the ports gives 2,058
rows before the optional comparisons. One legal second
matching sends them to 1,299 rows, and one eight-layer
suffix sorts that entire image. This meets all one-port
conditions with a common second matching and a common
suffix.

The [joint exchange-capacity bound](exchange-contact-capacity.md)
gives a different way to couple the suffix. It follows where
opposite bit changes must meet and bounds how many of their
origin groups can use the same layer. It excludes every
ending of one legal layer-eight preparation even though
that preparation passes the individual exchange-degree
tests. The stronger form excludes two legal layer-seven
preparations through different conflicts. At cut two,
every option already requires early exchange losses at
two or more distinct weights. A contradiction starting
from the common two-layer prefix remains open.

## Comparison and depth bounds alone

The [forced-order graph bound](eight-layer-preparation.md#the-forced-order-graph-limits-a-direct-signed-projection)
also applies to the shared cut-two image. For each retained set of
$r$ wires, all signed output slices inherit its fixed orders. Any
preparation whose image fits inside such a slice needs at least
$r-c$ comparisons, where $c$ is the number of connected components
of the inherited order graph. The replay minimizes this bound over
the retained sets and over all allowed second matchings.

| Retained width | Minimum comparison count required to fit a slice | Verified upper bound on $C_8(r)$ |
| ---: | ---: | ---: |
| 13 | 4 | 4 |
| 14 | 6 | 5 |
| 15 | 8 | 7 |
| 16 | 10 | 8 |
| 17 | 13 | 16 |

Here $C_8(r)$ is the minimum number of preparation comparisons
with which some image on $r$ wires can be sorted in eight more
layers. The small witnesses come from rescheduling depth-nine
sorters and their signed projections. The replay sorts every
Boolean input for each witness. The width-17 upper bound uses the
two initial layers of the saved depth-ten sorter. At widths 13
through 16, **even the exact value of $C_8(r)$ would be insufficient
for a proof using one signed slice and its preparation count**.
A test sensitive to the smaller preparation's comparison pattern
or to several slices sharing a suffix can still give an exclusion.
[Small witnesses](results/common-isolated-slice-scalar-controls.json) ·
[Depth-nine source sorters](https://bertdobbelaere.github.io/sorting_networks.html#N15L57D9) ·
[Depth-ten witness](../thin-layers/results/controls/sorter17_depth10.json)

A four-layer prefix that meets all ten absences still meets
the independent six-layer preparation budgets on every signed
restriction to widths 9 through 17. The replay checks all
727,467 normalized restrictions, removing ordered comparisons
and propagating any fixed swaps. For each width it compares the
effective comparison count and dependency height with a
[verified sorter budget](proof-reuse-review.md#even-sharp-scalar-preparation-bounds-allow-the-omitted-pair).
This gives a control against any test using just those two
numbers independently on each signed view. It leaves the
shared suffix obligation open.

~~~sh
PYTHONPATH=d18-search:thin-layers:thin-layers/hand \
  python3.12 -X faulthandler d18-search/common_isolated_prefix_limits.py --scalar
~~~

## Joint captures by the highest two wires

Delete wires 15 and 16 and retain the scheduled comparisons on
the ordinary 15 wires. Call this program $B$. With the upper
pair initialized to `11`, every comparison to it leaves the
ordinary values alone. Thus $B$ must sort every ordinary input
of the shared start. On the same ordinary input, changing the
upper pair to `01` or `00` can only remove ordinary ones. Each
successful crossing captures one such bit. In `01` at most one
bit is captured, and in `00` at most two are captured.

Fix an ordinary input with $k$ ones and put $j=15-k$. A capture
has a *solitary destination* obtained by making just its deletion
on the trace of $B$ and following the missing bit to the ordinary
output. It takes the minimum output of an ordinary comparison
when the other reference input is one and the maximum when it
is zero. The `01` capture must have destination $j$ when $k>0$.

For `00` and $k\ge2$, consider the two successful captures.
Each has a solitary destination in $\{j,j+1\}$. To see this,
impose both deletions at their successful slots on the ordinary
trace. The resulting output is coordinatewise below the output
from either deletion alone. It must therefore be missing each
solitary destination. If the destinations are distinct, these
two missing ranks suffice, because each successful capture
removes exactly one bit. If the destinations coincide, the two
individual paths must meet at an ordinary comparison. They were
distinct at the second capture, whose ordinary input still held
a one. At their first meeting both reference inputs hold ones.
The joint trace sends a hole along each output, including the
maximum output that neither solitary path takes. The two holes
must still finish at $j$ and $j+1$.

This also couples the two different initial states. Suppose
the first `00` capture is by wire 16 no later than the `01`
capture by wire 15. If that first capture has solitary
destination $j+1$, the `00` trace must make its second capture
at the same slot as the `01` capture. Until that slot, neither
trace can fill wire 15, since the `00` ordinary bits are below
those in `01`. At the slot itself the `01` trace sees a one.
An existing hole there would give both solitary captures the
same destination, contrary to $j+1$ and $j$. The two distinct
destinations then give the required ordinary output. The argument
also covers simultaneous first and second captures.

A five-wire control sorts the `11` and `01` slices and fails
only the all-ones ordinary word in the `00` slice. On the failing
word, each of the two captures alone removes the lowest ordinary
one, and the joint trace removes ranks zero and two. Moving the
higher wire's first contact gives another control with the same
two solitary destinations on that word. Its joint trace removes
ranks zero and one and sorts every word. Both controls are
checked exhaustively. The capture rule applies to the entire
206-start reduction. A contradiction from it at the common
start remains open.

~~~sh
PYTHONPATH=d18-search:thin-layers:thin-layers/hand \
  python3.12 -X faulthandler d18-search/common_isolated_prefix_limits.py --root
~~~

## The deferred values must meet before the last layer

Put ordered values $1,2$ on wires 15 and 16 at the cut after
layer two. Represent each ordinary Boolean row by values $0,3$.
A valid suffix sorts these four-valued inputs. Thresholding at
the three gaps gives the three Boolean slices with pair states
`11`, `01` and `00`.

### Two successive splits for each ordinary bit change

Take two ordinary rows at the cut that differ by increasing one
bit. At each wire record the two values, lower context first.
Whenever they differ, the pair gives an interval of changed
thresholds. Initially there is one interval $[0,3]$. At the
sorted outputs there are three intervals $[0,1]$, $[1,2]$,
$[2,3]$, on three successive wires.

The intervals never overlap in their interiors. At every
threshold, monotonicity and conservation give exactly one wire
whose Boolean bit differs between the contexts. A comparison
between two changed intervals therefore preserves both intervals,
possibly exchanging their wires. A comparison between a changed
interval $[a,b]$ and a common value $c$ splits the interval exactly
when $a<c<b$. The first split uses one of the tags $1,2$. The
second split creates $[1,2]$. If the first tag was $1$, the
second split compares the tags in the lower-weight context. If
the first tag was $2$, it compares them in the higher-weight
context. These two splitting comparisons take place in distinct
layers.

The contexts with a tag meeting must therefore cover the edges
of the ordinary image's Hamming graph. The replay constructs
disjoint edges saturating its smaller parity class for every
allowed second matching. This forces **at least 612 distinct
ordinary contexts with a tag meeting** for every completion of
the shared start. The bound ranges from 612 to 822 over the
cut-two images. If the last matching omits both destination edges
for weights seven and eight, at least 184 of those contexts
already need a meeting before the last layer. Along one maximal
chain, the meeting bound is eight contexts. Two saved mergers
of a fully sorted ordinary run and a sorted pair attain eight,
with all their meetings in the last layer.

### An ordinary pivot would need a seventh preparation layer

For the shared start, suppose all tag meetings after the first
outside contact are in layer ten. Any redundant comparisons
between the isolated pair before that first contact can be
removed. Use the adjacent last-matching normal form. In a
context with $k$ ordinary ones the tags finish at ranks
$15-k,16-k$. Thus they can meet in layer ten exactly when that
adjacent edge is present. Every pair of consecutive weights
must have a meeting at one of its endpoints, by the two-split
rule on any maximal chain. The matching cannot select
consecutive weights, so its meeting weights are one of the two
alternating parities. For the first split at the boundary between
$k=p-1$ and $k=p$, tag $1$ needs the lower weight in that
parity and tag $2$ needs the higher weight in it. The two tags
therefore have opposite required split parities for $p$.

Fix any order of the 15 ordinary inputs and take its maximal
chain of thresholds, numbered by the ordinary weight $k$.
Each wire value is monotone along this chain. The contexts in
which it carries a given tag form an interval. A comparator that
splits such an interval must compare the tag to a wire that
switches from $0$ to $3$ inside the interval, since prior tag
meetings are forbidden by assumption. Monotonicity then makes
that mate a pure $0$-to-$3$ threshold $p$ along the entire chain.
The adjacent contexts at this threshold still differ on one
wire by the full interval $[0,3]$, so this split is their first.
It must have the parity of the tag making it.

In the `11` slice both top wires stay at one and all their
comparisons leave the ordinary wires unchanged. A pure mate
therefore comes from the ordinary program with the two upper
wires deleted. For each input order the pure mate has local
rank $15-p$ in that program. Its attainable ranks form an
interval, since exchanging adjacent ranks at the input changes
any output rank by at most one. In particular, a required parity
on a pivot threshold over all input orders forces an exact rank.

Apply this to the tag with even split parity. Its first contact
uses the same wire in every chain. Until then the tag is on its
original wire in all contexts. Its first mate ranges from $0$
to $3$ across every chain and splits the full 16 contexts at
an even threshold. The [rounded certificate depth bound](rank-formula-bound.md#rounding-the-two-certificate-bounds-separately)
requires depth at least
$\lceil\log_2 p\rceil+\lceil\log_2(16-p)\rceil$ for an exact
ordinary threshold $p$. The [strict median bound](rank-formula-bound.md#strict-leaf-bound-at-power-of-two-rank-parameters)
requires seven layers at $p=8$. This tag cannot first split
by layer five. A first split in layer seven would have to
split $16$ ranks into two groups of $8$ with three layers
remaining, requiring the median by layer six. A later first
split has insufficient reach. Thus it first splits in layer
six, at even threshold $2$ or $14$, the only even thresholds
available to a five-layer ordinary program.

The larger branch carries the tag over 14 contexts on one
fixed wire. It must split again in layer seven into intervals
of size at most eight. This requires a pure mate with even
threshold in $\{8,10\}$ when $p=2$, or in $\{6,8\}$ when
$p=14$. In either case the attainable-rank interval forces one
exact threshold over all input orders. Each of $6,8,10$ needs
seven ordinary layers, although the mate is already present at
cut six. This contradiction forces **an actual tag comparison
after outside contact and by layer nine** on some ordinary
context.

The deadline uses only the isolation of the pair through layer
two and its placement at the highest ports. It thus applies to
all 298 starts with an isolated-pair descent. Keep the ordinary
wires in their relative order, put the isolated pair at 15 and
16, and untangle the later comparators as in the transfer above.
The first two layers have no crossing between the pair and the
ordinary wires, so the relabelling preserves their directions.
The count of 612 meeting contexts uses the more constrained
206-start image. Completions with earlier meetings remain open.
[Isolated-pair descent](proof-reuse-review.md#descending-a-nonperfect-second-layer-to-an-isolated-pair)

~~~sh
PYTHONPATH=d18-search:thin-layers:thin-layers/hand \
  python3.12 -X faulthandler d18-search/pair_meeting_cover.py
~~~

### A gap bound for any proposed meeting deadline

Suppose the pair has had no meeting after outside contact through
cut $c$. Remove any redundant meetings while the pair was still
isolated. Draw the graph of the comparisons after the cut on the
17 physical wires. Let $G$ contain weight $k$ when the adjacent
output ranks $15-k$ and $16-k$ are in the same connected
component of this graph. Any later meeting at weight $k$
requires $k\in G$. The two-split rule also means that $G$ must
contain at least one of every two consecutive weights.

Keep an interval $[l,u)$ of ordinary weights at which the same
tag is on the same physical wire for every ordinary input order.
Both tags start with $[0,16)$. Before the cut, the tag's mate in
a comparison is an ordinary value throughout this interval,
since there are no meetings. Its threshold agrees there with
the ordinary program obtained by setting both upper values high.
A mate on a permanently high port gives a deterministic route.
An ordinary mate has a contiguous interval $[a,b]$ of attainable
thresholds as the input order varies. It needs at least
$\lceil\log_2 a\rceil+\lceil\log_2(16-b)\rceil$ preparation
layers, with the strict seven-layer bound when $a=b=8$.

For any attainable $p$ strictly between $l$ and $u$, the mate
switches from $0$ to $3$ between weights $p-1$ and $p$. These
two contexts therefore have the whole unsplit interval $[0,3]$
on its wire before the comparison. This comparison makes the
first split for that boundary. It requires $p-1\in G$ for tag
$1$ or $p\in G$ for tag $2$. After the comparison the two
output wires are guaranteed the subintervals
$[l,\min(u,a))$ and $[\max(l,b),u)$. Allowing the weights
between them to take any route gives a necessary condition.

At cut $c$, every guaranteed interval must fit inside one
component of the remaining graph, and its size is at most
$2^{10-c}$. For tag $1$, two consecutive weights $k,k+1$ in
that interval give adjacent destination ranks with gap index
$k+1$ in $G$. For tag $2$ the gap index is $k$. These tests
give the base of the recursion. In each earlier layer, keep the
interval or choose a permitted pivot band and check both
guaranteed subintervals recursively. The state is just the
layer and the two interval endpoints. No prefix or suffix
matching is chosen by the recursion.

| Cut with no meeting yet | Minimum number of gap weights in the remaining comparison graph |
| ---: | ---: |
| 4 | 14 |
| 5 | 14 |
| 6 | 12 |
| 7 | 12 |
| 8 | 10 |

At cut four the graph must contain every gap from weight 1 to
weight 14. At cut eight, if it has exactly ten gap weights they
include both 7 and 8. In the last-two-layer normal form each
gap comes from a final comparison or from a penultimate
comparison bridging adjoining final blocks. Thus any ending
with fewer than ten such gaps forces a meeting by layer eight.
The last layer alone cannot supply a surviving mask at cut nine,
which gives an independent replay of the last-layer obstruction.
The same recursion applies to all 298 isolated-pair starts.
Endings with denser terminal graphs can still pass the test.
[Gap recurrence and minimal covers](pair_pivot_intervals.py)

~~~sh
python3.12 d18-search/pair_pivot_intervals.py
~~~

### Both tags must fit the same terminal matching

On one maximal chain of ordinary contexts, a wire has at most
one interval carrying tag $1$ and one carrying tag $2$. Before
any tag meeting, it carries at most one of the two tags. To see
this, consider a comparison between two wires carrying tags in
disjoint context intervals. During the earlier interval the
other wire carries $0$, and during the later interval the other
wire carries $3$. The tags therefore remain on separate output
wires. Overlapping intervals of different tags would give a
meeting. A comparison with an untagged wire can split one tag
interval and still leaves each output carrying one type of tag.

Use a wire's threshold for the predicate “value at least 2” as
its key. The 17 keys are $0,\dots,16$ in some order throughout,
since comparisons apply minimum and maximum to their threshold
columns. Mark a key on the left if its wire carries tag $1$ and
on the right if it carries tag $2$. A left-marked key $q$ carries
its tag from the preceding left mark through weight $q-1$.
A right-marked key $p$ carries its tag from weight $p$ up to the
following right mark. Use 0 and 16 as the outer interval ends.
Before any meeting the two mark sets are disjoint. The final
left marks are $1,\dots,16$ and the final right marks are
$0,\dots,15$.

A comparison of keys $p<q$ preserves all existing marks. It can
add a left mark at $p$ only if $q$ is the next left-marked key
above $p$. It can add a right mark at $q$ only if $p$ is the
previous right-marked key below $q$. The statement follows by
taking componentwise minimum and maximum of the three threshold
columns. It also shows that a split on the reference chain
leaves a permanent mark. If the guaranteed interval recursion
proposes a split, its reference-chain threshold must be an
existing cut-eight mark, and the two resulting intervals must
each have enough reachable wires for their marked groups.
This lets both tag recursions use the same disjoint mark sets.

The last comparison on adjacent keys $k,k+1$ can gain only the
left mark at $k$ and the right mark at $k+1$. All other marks
required at the output must already exist after the penultimate
layer. Each missing required mark at cut eight has a unique
possible mate there, given by the preceding or following
marked key. These required mates must form one matching, using
ports of adjoining final blocks. The check reserves one bridge
for every other present interface and checks the port counts.
It uses the block interfaces directly, without choosing a
penultimate matching.

If the two tags have yet to meet at cut eight and the remaining
graph has exactly ten gap weights, the joint test leaves six
of the 38 gap masks from the interval bound. Every survivor
includes weights $1,7,8,14$ and omits both $0$ and $15$.

There is a stronger count once the ending is co-saturated. Add
a final comparison between consecutive idle wires while any
exist. Then add a penultimate comparison between unused wires
of adjoining final blocks wherever possible. Both additions
are redundant on the current image and preserve the first
eight layers. The final matching is maximal, and one of every
two adjoining final blocks must use all its ports in the
penultimate layer. For a given bridge graph, two comparisons
can use the same interface only between two paired blocks
with no other incident bridge. The replay includes all such
available doublings in the port bound. With these conditions,
the ten-gap masks are all excluded, and exactly eight profiles
with eleven gaps pass the joint test. The restriction holds
for the 298 isolated-pair starts. Completions with earlier
meetings or denser endings remain open.
[Terminal mark replay](pair_terminal_marks.py)

~~~sh
PYTHONPATH=d18-search:thin-layers:thin-layers/hand \
  python3.12 -X faulthandler d18-search/pair_terminal_marks.py
~~~

### The dense ending passes the adjacent-exchange test

At cut eight, a four-valued chain is recorded by its three
threshold columns $\ell,m,u$. Their sorted output values are
known. Under a comparison, each column sends the larger
threshold to the minimum-value port. Consequently the
predecessor columns of a fixed ending can be formed by reversing
its comparisons and taking either order at each gate where its
outputs are ordered. Retain the states satisfying
$\ell\le m\le u$ at each wire. A state with no earlier tag
meeting must also have $\ell=m$ or $m=u$ on every wire, by the
single-type interval argument above. In the $\ell$ column the
top rails stay high, so its ordinary orders are exactly the
preimages of sorted order for the last two layers of $B$.

Swapping consecutive values in the ordinary input changes the
four-valued chain at only one weight $k$. Each threshold column
at the cut can therefore only exchange entries $k,k+1$, or
stay fixed. Build a graph of valid pure states with precisely
these possible steps. Any actual preparation yields a walk in
this graph from one of the states with sorted ordinary ranks.
The walk length is at most the number of adjacent value swaps
used in the input. In particular, the minimum number of steps
to reach an ordinary order is bounded below by the inversion
count of that order.

If all sixteen gap weights are present in the last two layers,
there are eight final pairs and one adjacent-block bridge per
interface. The singleton final block is an endpoint, since an
interior singleton could not carry both incident bridges.
Permuting ports inside the paired blocks gives representatives
with alternating adjacent matchings. The even final matching
has a third representative, with the bridge ports of block
`14–15` exchanged. Wire 14 is ordinary and wire 15 is an upper
rail, so that port exchange does not preserve the high-rail
condition. All other port exchanges preserve it within their
blocks.

On these three representatives, the replay reaches all
**16,384, 8,192 and 16,384** ordinary orders respectively. It
uses only steps that increase the ordinary inversion count by
one, starting with every valid pure state whose ordinary order
is sorted. Thus each ordinary order admitted by the dense
ending has a pure lift reachable at its inversion distance.
This checks individual shortest paths. A completion would
still have to choose states for all the input orders using a
single earlier comparator program, with the prescribed first
two layers and the same pivot bands across its chains.

There is already an obstruction at distance two when the
reference state is shared. Take all one-step ordinary
predecessors obtained by reversing a comparison on two
ordinary wires in the last two layers. Also take the
two-step orders that first reverse a penultimate bridge and
then exchange the two ordinary labels of one final pair.
The second exchange keeps the labels within their final
block, so the resulting ordinary order still sorts. A common
pure reference state must allow every first step. For each
bridge it must then choose one state that allows every
required second step from that bridge's order.

There are respectively four, two and six reference states
that pass the first-step test. **None passes the simultaneous
second-step test.** Thus the full two-step family cannot be
lifted from one reference state into a dense ending. The
obstruction applies when the ordinary preparation realizes
that family with the indicated adjacent input exchanges.
A candidate preparation can collapse some exchanges already,
and the two-step test alone leaves those candidates open.
[Dense ending replay](pair_dense_terminal.cpp)

~~~sh
c++ -std=c++17 -O3 d18-search/pair_dense_terminal.cpp -o /tmp/d18-dense-ending
/tmp/d18-dense-ending
~~~

### Exact chain dynamics with one ordinal permutation

The three threshold columns of a chain are determined by the
middle keys and the two persistent mark sets from the terminal
test. For key $p$, its left threshold equals $p$ if it is
unmarked on the left, and otherwise equals the preceding left
mark, with default zero. Its upper threshold equals $p$ if it
is unmarked on the right, and otherwise equals the following
right mark, with default 16. This representation holds both
before and after meetings.

A comparison of keys $p<q$ sends $q$ to the minimum-value port
and $p$ to the maximum-value port. It can add a left mark at
$p$ if the left threshold of $q$ is below $p$, and a right
mark at $q$ if the upper threshold of $p$ is above $q$. The
other marks persist. The meeting weights at this comparison
are the intersection of the right interval of $p$ and the
left interval of $q$. These updates are exact, so a full chain
can be propagated with one middle-key permutation and two bit
sets rather than three separate threshold columns. The same
physical layer drives the updates on every chain. The replay
compares the recurrence with direct evaluations on 424 traces
of the shared start and on the five-layer merger control.
[Ordinal recurrence and replay](pair_ordinal_marks.py)

~~~sh
PYTHONPATH=d18-search:thin-layers:thin-layers/hand \
  python3.12 -X faulthandler d18-search/pair_ordinal_marks.py
~~~

## Known-network controls

The replay also tests the last nine layers of the two saved
depth-ten seventeen-wire sorters and the last nine layers of every
one-sentinel projection of two saved depth-eleven eighteen-wire
sorters. It verifies that each projected tail sorts its original
prefix image. The 74 tails give 56 distinct sets of accepted inputs.
None contains the seven-pair image under any wire permutation or
global duality, even with the first-matching conditions dropped.
Already the weight counts and simultaneous one-coordinate counts
exclude these controls. These checks leave the common depth bound open.

~~~sh
PYTHONPATH=d18-search:thin-layers:thin-layers/hand \
  python3.12 -X faulthandler d18-search/common_isolated_prefix.py --controls
~~~
