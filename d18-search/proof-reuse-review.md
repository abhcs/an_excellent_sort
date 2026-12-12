# Reusing smaller proofs in the D(18) search

The D(13) proof first reduced each surviving class to a narrower image,
then chose a shared pool of residuals to prove. The independent check
settled 315,619 of 315,835 classes through 4,561 refuted ten-wire
images. It searched the other 216 classes directly. D(17) used the
same arrangement and added a second kind of reuse. When a narrow
image still admitted a completion, its surviving fourth matchings
constrained the wider fourth. Combining these constraints closed
7,044 wider parents without individual fourth-matching replays.
[D(13) residual descent](../thin-layers/efficient-prefixes.md#91-the-proof-by-a-descent-prefix-by-prefix-about-15-cpu-hours) · [D(17) matching compatibility](../thin-layers/d17-residual-cover.md#compatibility-of-the-fourth-matching-closes-width-14)

For D(18), a reusable proof concerns a binary image on a given number
of free wires and a given remaining depth. A signed restriction can
embed that image in a wider one. The available suffix must be at least
as constrained as the suffix ruled out by the proof. Two images that
have identical states after a checked relabelling can share a proof.
An inclusion in the right direction is enough. A proof about a capped
suffix also needs the relevant cap on the wider restriction.

## Correction to the sparse cut-three results

The D(17) premise is $T_3(r,r-9)\ge10$ for $11\le r\le14$.
It excludes **six** remaining layers after three capped preparation
layers. Two capped layers, an empty third, and seven suffix layers
total ten. A seven-layer exclusion does not follow. The repository's
eight-layer eleven-wire sorter with first matching size three gives
a counterexample. Split that matching into two capped layers of
sizes one and two, and its seven-layer suffix still sorts the
resulting signed-image template. It also proves $C_7(11)=3$.
A matching on eleven wires adds at most five comparisons, so
$C_6(11)=8$ gives the matching lower bound of three.

More generally, an eleven-wire witness with three disjoint
ordered pairs embeds into the positive sorter's first-layer
image. Relabel those pairs to the sorter's three pairs and apply
its seven-layer suffix. Direct binary replay using this rule
sorts 3,107 of the 3,129 eleven-wire placements in the
`n18-r0410` size-eight archive. It also sorts 4,776 of the
6,538 eleven-wire placements in that start's size-six archive.

The cut-three image placements remain usable as evidence about
the **fourth matching**. The reported third-layer exclusions from
these placements are withdrawn. This includes the claimed closure
of all size-six thirds of `n18-r0410`, the size-seven through size-nine
frontier reductions by these families, and the cross-start exclusion
counts from `79f2930`. The corresponding historical census JSON files
are retained as records of the prior runs. They do not certify any
seven-layer exclusion. The 194 separate exact projected-join records
at `n18-r0410` use a different proof and can be replayed individually.
The six-layer cut-four uses of the D(17) premise remain valid.

The fixed-third receipt schema was changed to keep these historical
registrations out of subsequent proofs. Any frontier generated using
the withdrawn third filters needs to be regenerated.

## Audit of reuse across searches

### Coverage at the two-layer starts

The [exact nine-wire cover](nine-wire-prefix-cover.md) reduces
every two-layer image to copies of five smaller images, with
placement and output-rank data. The joint completion
conditions apply before the third matching is fixed.

The cover contains 411 starts. The proof excludes third
matchings of size five or smaller across all 411. Each start
still has an open obligation for some larger third matching.
The verified count of complete starts is zero.
[Cover and size-five proof](README.md)

The labelled census after static augmentation and one-layer
replacements gives the following scale. These are counts
before symmetry, transfers, and later filters.

| Third comparisons | Labelled matchings |
| ---: | ---: |
| 6 | 101,508,597 |
| 7 | 5,519,667,383 |
| 8 | 30,903,471,868 |
| 9 | 4,838,237,579 |
| Total | 41,362,885,427 |

Sizes eight and nine account for 86.4% of this census. Every
perfect third survives the single-sentinel depth scopes on
every start. The per-start perfect counts range from 9,389,344
to 13,745,325, with a median of 12,044,852. The standalone
cover of `n18-r0381` shows how much symmetry and transfers
can change the scale on one start. Its 13,894 augmented
third orbits supply a separate normalization baseline.
A partition under one fixed third measures only work within that target.
[Labelled census](r0381-third-cover.md#augmentation-across-the-full-d18-cover) ·
[Standalone obligation cover](three-layer-endings.md#reusing-the-fixed-cut-three-image)

The labelled census measures the size of the third-layer
branching problem. Later partition closures measure progress
within their own fixed third. A new lemma aimed at reducing
the whole search needs a bound on the dense third families,
a proof that transfers before a third is fixed, or an
independent reduction to a smaller-width statement. For
layer-saving arguments, the [serial component counterexample](merger-interval-descent.md#a-limit-on-serial-replacements-through-the-middle)
shows that even arbitrary gate cuts and full-sorter
replacements in every segment can leave all the relevant
near-full restrictions above their depth bounds.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/dense_third_census.py --size 9 --jobs 1
~~~

The [reverse extreme-wire restriction](extreme-wire-lift.md)
starts from an optimal seventeen-wire sorter. A single output rank
can exclude every restoration of the deleted wire across all
schedules of the ordinary gate order. The same binary word certifies
failure for both known control orders in both orientations. The image
frontier and shared rank checks extend these exclusions to every
submatching of the first two ordinary templates, all extra-wire
comparisons through cut five, and an unrestricted five-layer suffix.
The remaining obligation is to constrain every seventeen-wire order
that could arise by deletion.

The [stationary rank proof](stationary-rank-prefix.md) uses a hard
row set before choosing the remaining preparation matchings. An
18-wire depth-ten sorter must compare incomparable labels of the
checked order by layer five. A placement survives the first two
layers at each of the 411 starts, so the condition reaches the
complete cover.

The signed restriction to D(13) has a uniform limit at this
cut. For a perfect first matching on $n$ wires, suppose $m$
sentinels leave the two restricted layers schedulable in one
layer after deleting deterministic comparisons. At least
$n/2-m$ first pairs retain both real inputs. Each port of such
a pair that is compared in the second matching must meet a
sentinel. A second comparison to a real from another first
pair is effective, since their independent Boolean values
are both nonconstant. There are at most $n-2|L_2|$ second-idle
ports. Each sentinel protects at most one remaining port,
so $3m\ge 2|L_2|$.

The exact minimum follows by contracting the first pairs.
Each pair has four possible sets of real output ports after
the first comparison. A second edge is forbidden when both
its incident ports are real and either of their first pairs
retains both reals. The contracted graph is a union of paths
and cycles, allowing parallel edges. A four-state calculation
along each component minimizes the number of deleted ports.
For 399 of the 411 starts the minimum is at least six. The
other 12 starts have 48 eligible normalized thirteen-real
restrictions in total. Their third-layer requirements exclude
40 perfect thirds of `n18-r0402` and 152 of `n18-r0404`.
The other ten starts lose no perfect third. The bound concerns
dependency scheduling of the signed prefix. A semantic
replacement of the two-layer image can have different
dependencies. [Signed-depth checker](early_signed_depth.py)

For the later search, putting the existing D(17) shared-track
scopes into individual fifth catalogue rows removes 41 of
1,484 fifth candidates in a 64-fourth `8033` control. It costs
more than the ordinary join and its shared-track filter.
A batched rank-isolation run on the whole `11448` partition
verifies 10,691 of 12,024 fifths by the early rank test and
replays the other 1,333. It takes 49.43 seconds after setup,
within the scale of the ordinary replay of that partition.
These controls give no evidence of a useful speedup or of a
reduction of the open dense third families.

### Descending a nonperfect second layer to an isolated pair

There is a whole-start reduction to a specific
seventeen-wire question.

> Can a depth-ten sorter on seventeen wires have eight
> first-layer comparisons and leave both ports of one
> first-layer pair idle in the second layer?

If the answer is no, **298 of the 411 two-layer starts
for D(18) are excluded**. It would already suffice to
exclude the subfamily with exactly seven comparisons
in the second layer. That would close 267 starts.
The known proof of $D(17)=10$ addresses depth nine.
[Published depth bound](https://arxiv.org/abs/1507.01428)

#### The deletion argument

Use any even width of at least four and a perfect first matching.
If the second matching is nonperfect, the union
of the two layers has an alternating path component.
Its endpoints are idle in the second layer.

If the path is a single first-layer pair, fix any
input outside that pair. Otherwise write the first
three vertices of the path as $a,b,c$. The first
layer compares $a,b$ and the second compares $b,c$.
Fix $c$ to an extreme value whose sign keeps it on
port $c$ after its first comparison. This is low at a
minimum port and high at a maximum port. The
restriction removes one first-layer comparison and
the second comparison incident to $c$. The real
pair $a,b$ now has no second-layer comparison.
With a two-wire path as a component,
the already isolated pair survives deletion elsewhere.

After layer two, route the sentinel through the
remaining layers and retain the comparisons between
real tracks. Fixed routing can be absorbed into the
track labels. Any reversed real comparison can be
standardized by exchanging its outgoing labels and
transporting the later comparisons. The projected
first two layers are already standard after
compacting the labels. Their image contains every
sorted word. The standardized continuation fixes
each such word, so the terminal relabelling must
fix every sorted word and is the identity. Thus a
depth-ten completion descends to a standard
seventeen-wire sorter with the displayed two-layer
prefix and at most eight more layers.

If the original second layer is perfect, each
surviving first pair starts with both ports used
in layer two, and this kind of deletion removes at
most one of their second comparisons.

#### Complete cover census

| Second-layer comparisons on 18 wires | Starts | Starts with the isolated-pair descent | Signed deletions giving it |
| ---: | ---: | ---: | ---: |
| 6 | 1 | 1 | 6 |
| 7 | 30 | 30 | 120 |
| 8 | 267 | 267 | 1,584 |
| 9 | 113 | 0 | 0 |

The 1,710 deletions give 231 seventeen-wire component
signatures after relabelling and global reflection.
The 267 starts in the size-eight row give 180
such signatures. Each of those projected starts
consists of an isolated pair and a fifteen-wire
preparation with seven comparisons in each
of its first two layers. One exclusion can be
transported back to every start with that signed
projection. The census records all these dependencies.
[Checker](isolated_pair_descent.py) · [Cover census](results/isolated-pair-descent-census.json.gz)

The [three-cube rule](merger-rank-capacity.md#three-cubes-and-their-facets-at-the-isolated-pair-start)
gives a narrower sufficient goal that still reaches a majority.
For 220 starts, one projection gives at least twelve extremal
destinations at cut two. Its ordinary image contains both
extreme cubes, their intervening cube, and the facets from path
endpoints. The rank-profile assignment and these cubes jointly
constrain any eight-layer merger for that projection.

The [joint endpoint releases](merger-rank-capacity.md#releasing-several-path-endpoints-together)
descend each majority-target projection to a family of seven-real
preparations. The two path endpoints and every opposite-role
second comparison define forbidden pairs of simultaneous value
changes. A suffix has to accommodate all the allowed changes
using one choice of both matchings.

#### What a continuation must do with the pair

The existing saturated rank-interval lemma gives
a deadline for the pair's first outside comparison.
If it remains isolated at cut six on seventeen wires,
its lower entry can finish at every rank in $[0,15]$
and its upper entry at every rank in $[1,16]$.
The other fifteen independent inputs can take any
positions relative to the pair. Four layers remain,
so both forward cones would be saturated. They
would be unions of edges of the same last matching,
but their intersection has odd size 15. Therefore
every isolated-pair projection must compare a
surviving pair port with another real wire in one
of layers three through six.
[Forward cone parity](rank-parity-feedback.md#the-hand-lemma)

If the pair is still isolated at cut five, both ports
must compare outside in layer six. Otherwise fix the
other member of the pair to an extreme, leaving the
untouched port as a singleton through cut six on
sixteen reals. This would violate the existing
median-of-fifteen bound. More generally, if only
one comparison crosses the pair boundary through
layer six, that comparison must send the appropriate
low or high sentinel out of the pair. It must then
be followed by a comparison between the original
pair ports by layer six. Without both events, fixing
the contacted member to the corresponding extreme
leaves the uncontacted member a singleton.
[No singleton on sixteen reals](merger-rank-capacity.md#consequences-for-sorting-prefixes)

If the pair does wait until layer six, each of its two first
outside comparisons must reach another ordinary wire in layer
seven. The two new wires are distinct and lie outside the four
outputs of the first crossings. The [late pair rule](merger-rank-capacity.md#two-new-contacts-after-a-delayed-pair-crossing)
uses the rank spans in both signed singleton restrictions and in
the full seventeen-wire network. It constrains the two matchings
together without fixing the ordinary order.

A [maximal-chain test](merger-rank-capacity.md#accepted-chains-of-a-five-layer-pair-merger)
works backward from a proposed five-layer suffix in the delayed
case. It restricts the ordinary accepted rows to those on full
chains and then applies the five-layer rank-band leaf bound.
It excluded all suffixes from two bounded merger searches.

The five-layer lower bound is sharp on a fully prepared
two-run image. The checker verifies an explicit five-layer
merger of a sorted fifteen-wire run and a sorted
pair on all 48 Boolean interleavings. Only one
comparison crosses the runs in the first layer. The
two-comparison requirement above uses the six-layer
limit on preparing the other fifteen values.

A separate check probes the new question using
two known depth-ten seventeen-wire networks.
For each first-layer pair, remove its two second
comparisons and add at most one comparison among
the other idle wires. This gives 32 second layers
per control. Keep layers four through ten fixed
and allow an arbitrary third matching. For every
saved output word of each modified prefix, the
possible rows just before the fixed suffix must
agree with the values determined by the third
matching's chosen activities. The matching check
intersects those accepted-row sets when it fixes
a comparator or idleness. Each available wire
must receive exactly one such activity. A branch
fails whenever some input word loses all possible
accepted rows.

The 64 fixed-suffix obligations are all excluded.
The checker first verifies both original networks
as positive controls, then checks every witness
row in the modified prefix image and exhausts the
shared matching choices. The 231 projected
prefixes still need an unrestricted eight-layer
obstruction.
[Fixed-suffix witness data](results/isolated-pair-suffix-controls.json.gz)

Deleting both ports instead gives a fifteen-wire sorter.
The [paired restoration test](extreme-wire-lift.md#restoring-an-isolated-first-pair-through-a-common-order)
excludes an entire ordinary comparator order at once when
its safe contacts for the low and high ports cannot share
one schedule. Its checked control families leave the
general fifteen-wire restriction open.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/isolated_pair_descent.py --controls
~~~

#### Joint rank windows for an isolated pair

The 267 starts with a seven-comparison second layer after
deletion admit a common test without choosing any of the
eight remaining matchings. The two-layer preparation
factors into a sorted pair and a comparator prefix on
fifteen ordinary inputs.

For a comparator prefix on $m$ wires, choose $k$ output
coordinates with pairwise disjoint input supports. For
coordinate $i$, let $a_i$ be the fewest ones that make it
one, and let $b_i$ be the fewest zeros that make it zero.
A full Boolean face on the chosen coordinates occurs
with exactly $r$ fixed zeros if and only if

$$
\sum_i (b_i-1) \le r \le m-\sum_i a_i .
$$

The lower and upper corners give the two inequalities.
The lower corner has $r+k$ zeros, with at least $b_i$
in each support of any preimage. The upper corner has
$m-r$ ones, with at least $a_i$ in each support.
Disjointness lets us add these bounds.

For sufficiency, let $s_i$ be the size of support $i$.
In the Boolean cube on that support, the coordinate has
an increasing edge from zero to one at each lower weight
$j$ between $a_i-1$ and $s_i-b_i$. There is a zero at
weight $j$ and a one at weight $j+1$. The incidence graph
of those two levels is connected. If there were no edge
from zero to one, monotonicity would make the coordinate
constant on this graph.

Choose one such edge independently on each support.
Together they form a face of original inputs. Flipping the
input of one edge changes its chosen output from zero to
one regardless of the other flips. Monotonicity and
weight conservation force all other outputs to stay fixed
on that edge. Thus the entire input face maps to the
desired output face. Its base has $s_i-j-1$ fixed zeros
from support $i$, and the unused inputs can supply any
number of additional fixed zeros.

Apply this to the ordinary preparation, then include all
three possible Boolean states of the sorted pair. Any
eight-layer completion must merge the pair with the $k$
free ordinary values at every required window of $k+2$
consecutive ranks. For a given choice of axes and rank,
the same spectator assignment serves all the pair and
ordinary states in that face.

For a candidate merger, keep the ordinary words it sorts
with all three pair states. The ordinary preparation image
lies on full increasing chains of this accepted set, so
discard words outside such chains. Check whether one
assignment of the ordinary wires simultaneously fits all
rank windows for faces with up to three ordinary axes.
The two- and three-axis demands can also be computed
directly from the Boolean image, including overlapping
supports.

The replay checks 1,584 signed deletions and 355 distinct
ordinary prefix forms. It confirms the formula for all
single-wire windows and for 26,232 two-wire and 47,008
three-wire faces on disjoint supports. On the 57 saved
eight-layer control mergers, keep the designated pair
ports and allow every relabeling of the ordinary ports.
The single-wire test admits 41 merger/profile pairs,
spanning all 14 profiles. The joint two-wire test admits
81 ordinary prefix forms. **The joint three-wire test
rejects all 57 control mergers for every ordinary prefix
in this cover.** The unrestricted eight-layer obstruction
remains open.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3.12 d18-search/isolated_pair_rank_windows.py
~~~

#### The limit of using one set of six free wires

Every one of the 267 starts has a projection with six
ordinary axes free for each of the rank windows starting
at ranks three, four and five. The axes are the same for
those three windows.

The replay also checks **every** six-axis choice with
at least one admissible spectator assignment, over all
355 ordinary prefixes. Across all spectator assignments
for any one choice, at most four of the nine ordinary
spectators vary.

| Varying ordinary spectators | Prefix and axis choices |
| ---: | ---: |
| 0 | 13,476 |
| 1 | 30,472 |
| 2 | 22,218 |
| 3 | 4,826 |
| 4 | 498 |

In a fixed layout with the constant low and high values
at the ends, the sorted pair, the six free ordinary
values and the at most four varying spectators occupy
at most twelve wires. A verified eight-layer sorter on
twelve wires therefore sorts the union of all faces on
any one such axis set, after fixing additional extremes
and pruning them if needed. This gives a constructive
limit for proofs that keep only one six-axis family up
to relabeling. The joint test above keeps rank windows
on several different sets of axes.
[Verified twelve-wire sorter](results/twelve-wire-six-layer-preparation.json)

#### Aligning two or three rank-window views

Collect six ordinary free wires and choose spectator
assignments for the three windows starting at ranks
three, four and five. Keep the isolated sorted pair.
When the three spectator assignments form a nested
chain, their two varying wires form a second sorted
pair. This gives a view on ten real wires with three
fixed lows and four fixed highs.

For several views, label each physical wire by its
tuple of roles, with roles low, real and high in that
order. A comparison replaces two tuples by their
coordinatewise minimum and maximum. A comparison
aligns its two output wires across all views exactly
when its two input roles form the same unordered pair
in every view. Consequently one matching aligns all
views if every disagreeing role tuple uses two roles
and occurs as often as its complement, formed by
exchanging those roles. Tuples with three different
roles cannot align in one comparison. Already agreed
wires can stay idle.

For two views, if that matching aligns ten real wires,
a verified seven-layer ten-wire sorter completes the
union in eight layers. The replay takes two six-wire
faces with at most two axes in common, selecting one
spectator assignment at each of the three ranks for
each face. Of 280 distinct families on at least thirteen
active wires in the 267-start cover, 132 have explicit
sorters from this construction. This includes three
concrete families on 13, 14 and 16 active wires whose
combined start sets contain 213 starts. Only 151 starts
have any family in this test outside the construction.

There is also a two-layer construction. Use one
matching to obtain at least eight wires which are
already real in every view. A second matching aligns
the remaining wires. It can simultaneously compare
three disjoint pairs among the six already-common
real wires outside the isolated pair. The aligned
views then have four common sorted pairs on ten
real wires. The tail of the verified ten-wire sorter
with four first-layer pairs sorts those inputs in
six more layers.

For three different role assignments on at least
thirteen active wires, the replay finds 388 joint
profiles that resist the single matching. In 361
of those profiles, comparisons of disagreeing wires
can create enough common real wires in the first
layer and allow the second alignment. Only 134 starts
have a three-view profile outside this construction.
Two concrete three-view controls also pass direct
evaluation of their complete eight-layer networks.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3.12 d18-search/paired_rank_contexts.py
PYTHONPATH=thin-layers:thin-layers/hand \
  python3.12 d18-search/three_rank_contexts.py
~~~

#### Four joint views for 208 starts

There are **208 starts** with four different nested
views meeting both of these conditions.

* After any first matching, at most seven tracks are
  real in every view.
* Their combined row family has too few disjoint
  ordered pairs for the eight-layer tail after the
  perfect first matching of the sixteen-wire
  sorter.

For the first condition, a comparison involving an
already-common real wire cannot increase the count.
A comparison of two other wires adds at most one.
Join two disagreeing wires in a graph when their
coordinatewise minimum or maximum is real in all
views. The maximum possible increase is exactly the
maximum matching size of this graph. A matching
attains it while leaving all already-common wires
idle.

For the second condition, let $m$ be the number of
wires that vary anywhere in the combined domain.
If $m$ is at most sixteen, padding with $16-m$
fixed extremes can prepare all sixteen inputs in one
perfect matching exactly when the comparison order
common to all rows contains $m-8$ disjoint pairs
among the active wires. Each padding wire can
supply at most one mate for an unpaired active wire.
Include the isolated pair when counting these pairs.

The replay verifies each selected face directly in
its ordinary two-layer image. It also verifies an
eight-layer counterexample to the seven-common-wire
condition alone, by taking four views in the first
matching image of the sixteen-wire sorter and using
its eight-layer tail. The combined conditions rule
out the two constructions above.

Each of the four views separately needs effective
comparison depth at least seven. A depth of six
would complete the ten-wire image from just its two
prepared comparisons, whereas $C_6(10)=4$.
This applies after pruning fixed extremes and
rescheduling the real comparisons by their
dependencies. Thus one eight-layer schedule must
supply a seven-comparison dependency path in every
view. Excluding depth-eight networks for a
majority of the joint families remains open.
[Ten-wire preparation bound](#counting-preparation-comparisons-before-a-six-layer-suffix)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3.12 d18-search/four_rank_contexts.py
~~~

#### Robust effective depth and its limit

In each ten-real view, either of the two prepared
pairs can lose its lower port to a minimum or its
upper port to a maximum. Either sign is possible
on each of the six unpaired inputs. These sixteen
restrictions have nine reals and at most two
prepared comparisons. Since $C_6(9)=3$, each still
needs effective depth at least seven in the eight
layers after cut two. This supplies 68 simultaneous
requirements from the four original views, with no
choice of later matchings.

There are also comparison counts at common cuts.
Including the preparation, ten-real views need at
least 4, 9, 13 and 29 effective comparisons by
suffix layers 2, 3, 4 and 8. The corresponding
nine-real counts are 3, 7, 11 and 25. These follow
from the six-, five- and four-layer preparation
bounds and the minimum total sizes.

A [structural control](results/four-robust-depth-control.json)
has seven-layer paths, meets all the comparison
counts when every real-real gate is counted and
places the fixed extremes correctly in all 68
restrictions. Only 17 of the restrictions pass
the same tests when comparisons whose outcome is
already determined are removed. Direct evaluation
finds 517 sorting failures, counting a row once
per view in which it fails. The joint path and
count conditions need information about order
within the views.

A [sortable control](results/compact-four-sortable-control.json)
has four views in an actual two-layer image and
satisfies both original exclusions. Its first two
layers align the roles and prepare four ordered
pairs among the ten remaining reals, using some
order relations already present in the rows. The
known six-layer tail for four prepared pairs then
sorts all 1,698 distinct rows. The two original
conditions therefore cannot imply a contradiction
for every qualifying family.

#### Transferring bounds on exact four-view families

Discard wires fixed to the same extreme in all
four views. Permute wires and views and allow the
global order dual. The four-view row set depends
only on the resulting multiset of columns and the
isolated ordered pair. A lower bound on this row
set applies to every start admitting the family.

The reduced row set contains a chain with one row
of each occurring weight. Choose a single view
and order its ten reals consistently with the two
prepared pairs. With its fixed zeros first and
fixed ones last, this chain consists of sorted
rows. Untangling any generalized network sorting
the row set gives ascending comparators followed
by a fixed permutation. The ascending comparators
fix each chain row, so the permutation fixes each
sorted row of an occurring weight. The ascending
network alone sorts the row set. Padding with
fixed maxima is equivalent, since the maxima can
be pruned and the real wires relabeled. The
last-layer adjacency rule for full sorters can
fail for these restricted row sets.

The [coverage archive](results/compact-four-contexts.json)
records 26 distinct families witnessed at 206 starts.
It omits families for which the alignment
construction found an eight-layer sorter. The
replay verifies every recorded placement and the
reference chains. A uniform depth bound on these
families would transfer to the recorded majority.
The archive certifies coverage and closes zero
starts.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3.12 d18-search/compact_four_contexts.py
PYTHONPATH=thin-layers:thin-layers/hand \
  python3.12 d18-search/four_robust_depth.py
~~~

### Coupling descendant counts under opposite deletions

The [cross-weight cancellation lemma](coupled-cancellation.md)
uses two ordinary binary rows instead of two sentinel views.
It couples erased and surviving differences through a common
rank band. The whole-cover replay finds a deadline by layer
seven on 407 starts, with no later matchings fixed.

Consider a sorter on $N$ wires and two disjoint
groups $L,H$ of $k$ input wires each. Fix $L$ to
low sentinels in one restriction and trace the
descendants of the free inputs in $H$. In the other
restriction fix $H$ high and trace $L$. Use
structural reachability in each projected network.
A real comparison gives both outputs the union of
its input dependencies. A sentinel comparison just
reroutes the real track.

In the low-deletion restriction, the paths taken
by the high sentinels in the other restriction
are among the traced paths. Set the free inputs
in $H$ to the $k$ largest real values in the same
relative order as their sentinels. The low
sentinels cannot affect the routes of
these largest values. The dual argument applies
to the low sentinel paths.

Let $r=N-k$. Just before the final matching, let
$A,B$ be the two reachable sets, with sizes $a,b$.
Every real output belongs to the corresponding
final set, since a free traced input can take
any real output rank. Thus $r-a$ wires in $A$
must gain an outside real partner in the final
matching, with $r-b$ wires in $B$ having the
dual requirement. The total number of incidences
that fail to gain such a partner is $2(a+b-r)$.

The shared wires in $A\cap B$ and the $2k$
opposite sentinel positions give $|A\cap B|+2k$
distinct wires that need special treatment.
The complement of $A\cup B$ has
$N-a-b+|A\cap B|$ positions. Each special wire
that fails to pair into that complement accounts
for a failed incidence by the following rule.

- A shared wire fails in a view whose reachable
  set contains its partner.
- An opposite sentinel position is real and
  reachable in one view. If it gains an outside
  partner in that view and that partner is in
  the other reachable set, the partner fails in
  the other view since it meets a sentinel.
- An idle special wire fails in every view in
  which it is reachable.

Count a direct failure on the special wire when
available. Otherwise count the failure on its
partner, which is outside the special set.
These charges use distinct incidences. An idle
wire outside the sentinel positions contributes
at least one extra failure. Outside $A\cup B$
it removes a possible partner. In $A\cap B$
it fails twice. In just one set it fails without
being a special wire or anyone's partner.

Writing $z$ for the number of such idle wires,
we obtain

$$
2(a+b-r)\ \ge\ a+b-r+k+z,
\qquad a+b\ \ge\ N+z.
$$

At a cut with $s\ge1$ layers remaining the two
reachable sets therefore have total size at least
$\lceil(N+z)/2^{s-1}\rceil$. Each separately has
size at least $\lceil r/2^s\rceil$. If the union
of the wide structural descendants of $L\cup H$
has size $u$, each projected set has size at most
$u-k$, because all $k$ fixed sentinel positions
are in the wide union. In particular,

$$
u\ \ge\ k+\lceil(N+z)/2^s\rceil.
$$

The test can be applied before selecting the next
matching. In either view a comparison adds one
reachable wire if it joins a reachable real to
an unreachable real. Precompute the two sets of
such edges. The next matching must meet both
individual growth quotas and their strengthened
sum quota. One comparison can count in both.
The inequality also bounds the number of idle
final ranks outside the first and last $k$
ranks using only the current prefix.

For the isolated-pair descent at width seventeen,
take $k=1$. In a depth-ten candidate the pair's
wide descendants must occupy at least six wires
at cut eight and ten at cut nine. In particular,
four real descendants in each view at cut eight
are impossible even though each view meets its
own doubling bound. The replay constructs this
joint obstruction on all 231 projected start
shapes and transports it through the 1,710
signed descents. The examples already have a
connected interaction graph at cut six. The
contradiction comes from the number of wires
the pair can reach by cut eight.

There is also a direct eighteen-wire rule. Take
$k=2$ and choose any two original first-layer
pairs for $L$ and $H$. Their four inputs must
collectively reach at least seven wires at cut
eight and eleven at cut nine. If their two
projected counts at cut eight sum to nine, the
last matching must cover every rank from 2
through 15, using one of the two adjacent
pairings across that interval.

In every normalized two-layer start there is a
second-layer edge joining distinct first-layer
pairs. The four source wires of those pairs
reach at most six wires at cut two. They must
recruit more wires by cut eight. Among all
choices of two first-layer pairs in the 411
starts, there are 242 four-wire sets, 510
five-wire sets and 3,072 six-wire sets after
removing duplicates within each start. These
are shared restrictions on later matchings.
The complete starts remain open.
[Cone and control replay](opposite_sentinel_cones.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/opposite_sentinel_cones.py
~~~

### A cut-four fan-in reduction for 388 starts

A stronger sufficient property would exclude **388 of
the 411 normalized starts**.

> In every ten-layer sorter on seventeen wires, some
> wire at cut four depends on at least sixteen inputs.

It suffices to prove this for structural dependence,
where a comparator gives both outputs the union of
the two input cones. This is an open property about
depth-ten sorters. The deduction below is independent
of the suffix and holds for every choice of the third
and fourth matchings.

Contract the nine first-layer pairs of an eighteen-wire
start to vertices. Each second-layer comparison is an
edge between the corresponding vertices. The contracted
multigraph has degree at most two. Fix an extreme input
on one port of a first pair, of the sign that keeps it
at that port in the first layer. The residual on
seventeen wires then has eight first-layer pairs and
one singleton.

After two more layers, a wire can reach at most four
distinct cut-two wires backward. Each cut-two wire has
an input cone of size at most four. Reaching sixteen
requires four disjoint cones of size four. Any cut-two
wire reached from the first-layer singleton has a cone
of size at most three. Thus all four full cones must
come from comparisons between the eight surviving first
pairs. Their disjoint input cones say exactly that the
four corresponding second-layer edges form a perfect
matching after deleting the chosen vertex of the
contracted graph.

Conversely, if that matching exists, pick one output
of each of its four comparisons. Two further matchings
can join these four wires into one cone of size sixteen.
The constituent input groups are independent, and both
AND and OR preserve dependence on all variables when
combining nonconstant functions on disjoint inputs.
The maximum structural fan-in over unrestricted third
and fourth layers is exactly the largest union of four
cut-two cones.

For a start to allow a sixteen-input cone on every
deletion, removing any vertex of its contracted graph
must leave a perfect matching. In the odd-order graph,
a deletion can only occur in its sole odd component,
since every untouched component must have even size.
As every vertex can be deleted, the graph must be
connected. An odd path fails when its second vertex
is deleted, leaving the first vertex isolated. An odd
cycle passes, and is the only possibility. This argument
works at even ambient width $2^d+2$ for a cut-$d$
cone of size $2^d$, with $d\ge2$.

| Lowest possible fan-in ceiling among singleton deletions | D(18) starts |
| ---: | ---: |
| 13 | 12 |
| 14 | 84 |
| 15 | 292 |
| 16 | 23 |

The 23 remaining starts all have one alternating
eighteen-wire cycle. The shared-matchings test is sharp
for this condition. In their cyclic order of second
edges, the four usable blocks for any deletion are
every other edge along the remaining path. Reindex the
nine blocks by stepping two places at a time, so that
the four usable blocks are consecutive in the new
order. Use the third matching to compare one port of
block $i$ with one of block $i+1$, using opposite ports
for the two contacts of each block. The fourth joins
opposite ports of third edges $i$ and $i+2$. Each
four-block window then produces a sixteen-input cone,
with the same two physical matchings for every
deletion. The checker verifies actual Boolean dependence
on sixteen variables for all 414 projections of these
23 continuations.

Both saved depth-ten seventeen-wire sorters have
sixteen-input columns at cut four, with 16 and 10
such columns respectively. The pattern does not
generalize to every depth-optimal width $2^d+1$.
The checker verifies a seven-layer nine-wire sorter
whose first layer has four comparisons, whose second
leaves an isolated pair, and whose maximum cut-three
structural fan-in is six. The seventeen-wire property
still needs a depth-ten proof.
[Fan-in checker](early_fanin_descent.py) · [Complete census](results/early-fanin-descent-census.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/early_fanin_descent.py
~~~

### A weaker fan-in premise for the same 388 starts

The following statement about depth-ten seventeen-wire sorters would
also exclude all 388 starts in the cut-four reduction.

> After layer four, at least one wire has structural fan-in sixteen,
> or at least ten wires have structural fan-in at least fifteen.

To see the transfer, take a putative depth-ten eighteen-wire sorter
with a perfect first layer. Fix a first-layer pair $P$. Compare the
two restrictions that delete its minimum port with a low sentinel or
its maximum port with a high sentinel. In each restriction the
sentinel stays on the deleted port through layer one. Removing its
fixed routes and relabelling the real tracks preserves the cone sizes
of the projected network.

Every wide cut-four cone is a union of whole first-layer pairs.
Its size is even and at most sixteen. A projected cone of size at
least fifteen must therefore come from a wide cone of size sixteen.
Such a cone uses eight distinct cut-one ports, one from each of
eight distinct first-layer pairs. This follows from equality at each
of the four doubling steps.

If the wide cone omits $P$, both projections preserve its sixteen
inputs. If it includes $P$, one projection deletes the cut-one port
it uses from $P$. The whole contribution of $P$ then disappears
from the cone, leaving at most fourteen inputs. The other projection
deletes the unused port of $P$. The surviving member of $P$ reaches
the cone's used port at cut one, and the sentinel stays outside its
dependency tree. This leaves fifteen inputs.

If no wide sixteen-input cone omits $P$, neither projection has a
sixteen-input cone. The two projections' sets of wires with fan-in
at least fifteen are disjoint subsets of the eighteen physical wires.
At most one set can contain ten wires. Both projections would be
depth-ten seventeen-wire sorters, so the proposed premise requires
ten in both. This contradiction forces a wide cone omitting $P$ for
every first-layer pair. The contracted-graph argument then applies
without choosing any third or fourth matching.

The transfer is proved. The seventeen-wire premise is open. The
[joint checker](joint_fanin_coverage.py) checks the signed cone count
on one constructed four-layer prefix for each of the 411 starts.

### Diversity of large cut-four supports reaches 302 starts

The following open property of depth-ten seventeen-wire sorters
would exclude **302 of the 411 normalized eighteen-wire starts**.

> After layer four, the union of the structural input supports of
> size at least fifteen contains at least sixteen inputs.

Equivalently, for every pair of inputs there is a support of size at
least fifteen that contains one of them. One support of size sixteen
or two different supports of size fifteen suffice.

For each first-layer port $d$, fix an extreme that keeps it at $d$
through layer one. Compute the structural supports of the seventeen
remaining wires at cut two. A cut-four support is the union of at
most four such supports. Adding cut-two wires can only enlarge the
union, and every union of four is realizable by two layers of a
binary comparison tree. Thus the union of the four-wire unions of
size at least fifteen is an exact upper bound on the inputs that
can occur in large supports. Its computation uses only the two
given matchings. The bound applies even when different unions would
need different trees.

The contracted graph explains the bound for every nonperfect
second layer. It has a path component since its degrees are at most
two. When several components have odd order, no four-edge matching
can cover eight first-layer pairs, so no large cone is possible.
If a path has even order, deleting an endpoint makes a perfect
matching of the other eight pairs impossible. Every four-edge
matching therefore uses the only incident edge at that pair.
Delete its port at the endpoint pair. Every wide cone loses the
whole pair's contribution. Thus an even-order path
also gives a deletion with no large support.

For the remaining starts the sole odd component is an odd-order
path. If it consists of an isolated pair, all wide cones omit that
pair. Deleting a port outside it leaves at most one possible
support of size fifteen. For a nontrivial odd path, use the second
vertex of the path. Each four-edge matching must include that
vertex. A matching using its edge toward the interior of the path
must omit the first vertex, since that vertex has no other edge.
Delete the port at the second vertex used by the edge toward the
first vertex. Any surviving large support must come from a matching
using the edge toward the interior, and all such supports omit the
same first-layer pair. Their union has at most fifteen inputs.

| Second-layer comparisons | Union bound 0 | Union bound 15 | Union bound 17 |
| ---: | ---: | ---: | ---: |
| 6 | 1 | 0 | 0 |
| 7 | 30 | 0 | 0 |
| 8 | 61 | 206 | 0 |
| 9 | 4 | 0 | 109 |

The minimum is over the eighteen normalized deletions. This transfer
reaches all 298 starts with a nonperfect second layer and four with a
perfect second layer. Each witness can use a deleted port that is
active in layer two, so the residual second layer loses one
comparison. In particular the **267** starts with eight second-layer
comparisons all project to eight first-layer comparisons and exactly
seven second-layer comparisons. In these projections, a surviving
first-layer pair is absent in its entirety from every possible large
support. At this width a large support uses at least seven whole
first-layer pairs, and it can use the singleton left by the deletion.

It suffices for a majority to prove the premise just for seventeen
wires with layer sizes eight and seven. In that form it says that
every first-layer pair belongs to some cut-four support of size at
least fifteen. The premise is open. Both saved depth-ten
seventeen-wire sorters meet the unrestricted version, since each
has a cut-four function that depends on sixteen inputs. They both
have eight second-layer comparisons. The
[sharp limit below](#even-sharp-scalar-preparation-bounds-allow-the-omitted-pair)
shows that improving independent signed comparison and depth
budgets cannot prove the premise.

Support diversity matters for this transfer. A demand for a
sixteen-input support or at least eight wires with fifteen-input
supports reaches only the 96 starts in the first column. In every
other start the contracted graph has one odd component. It is
either the only path or an odd cycle. In the cycle case, drop one
of its edges. Alternating the edges of the odd-order path and
each even cycle divides the remaining eight edges into two
four-edge matchings. For each group of four second-layer edges,
use two layers on their eight physical wires to make all eight
wires depend structurally on the same sixteen inputs. Pair the
blocks two at a time in layer three using both ports of each
block. In layer four compare the four outputs from one block
pair with the four from the other.

For a deleted first-layer port, either one group omits its pair
and retains sixteen inputs, or both groups include that pair
through different ports and one group retains eight cones of size
fifteen. The same two matchings give these guarantees for every
deletion. The census needs no search over these or any other
third and fourth matchings.

[Replay the support-union census](early_fanin_descent.py).

#### The exact structural limit of the support-union transfer

The **109** starts that pass the separate support bounds can all
meet the support-union condition for every signed deletion with
the same two added matchings. Their contracted graphs have a
single odd cycle and otherwise even cycles. The construction
works at any width $2^{h+1}+2$ with a perfect first matching.
Use cut $h+1$, count supports of size at least $2^{h+1}-1$, and
require their union to have size at least $2^{h+1}$ after every
normalized single deletion. The following argument gives the
exact structural criterion for a second matching with no
repeated first comparison.

A cut support of size $2^{h+1}$ on the original wires uses
$2^{h-1}$ second-layer edges covering all but one first pair
in the contracted graph. A projected support must lie within
its original support. If a saturated support uses the cut-one
port of the deleted input, it loses that whole first pair and
falls below $2^{h+1}-1$. Otherwise it survives with at most one
input lost. The path argument above therefore applies at these
widths. More than one odd component forbids the requisite
matching. On an even path, deleting the port of an endpoint
used by its only incident edge blocks every saturated support.
When the only path is odd, delete the port facing its endpoint
from the next pair. Any surviving large support must omit that
endpoint pair. If the path is an isolated pair, delete a port
outside it and all the large supports still omit it. Thus a
nonperfect second matching fails on at least one deletion.

For a perfect second matching with one odd cycle, number its
vertices consecutively from zero. Make four choices of second
edges. In choice $i$, leave vertex $i$ unmatched on the odd
cycle, taking indices modulo its length, and take alternation
$i\bmod 2$ on every even cycle. Choices zero and one are disjoint
as sets of second edges. The same holds for choices two and
three. Each second edge occurs at most twice, so allocate a
different output port to each occurrence. For each of the four
choices, join its allocated ports by a balanced comparison
tree. The four trees have disjoint ports, and their $h-1$
layers produce four saturated supports.

A deletion in a pair omitted by one of the choices leaves that
support intact. For any other deletion its cut-one port belongs
to at most two of the choices. Two choices that avoid the port
each keep a large support. With an odd cycle of length at least
five, the four omitted pairs are distinct. With an odd triangle,
each triangle vertex already has an intact support. A deletion
on an even cycle leaves the two choices using the other
alternation. Those two choices omit different triangle vertices.
In either case the two surviving supports omit different pairs,
so their union reaches the required size.

On eighteen wires the replay checks the construction on all
1,962 signed projections of the 109 starts. The support property
therefore has an exact ceiling of 302 structural exclusions on
the two-layer cover, even when all signed deletions share the
same added matchings. The 109 witnesses claim structural
feasibility through layer four. The sorting premise on seventeen
wires remains open.

#### Rescheduling the seventeen-wire premise

Fix a comparator order on each wire. The earliest schedule
after fixing the first two layers maximizes every structural
support at any later cut among schedules preserving that order.
Each gate receives the first time after its predecessors on
its two wires, so the earliest schedule has completed a
superset of the gates completed by any other schedule at the
cut. On a wire, adding its next gate can only enlarge its
structural support. Rescheduling keeps the computed function,
since any change of order concerns disjoint comparisons.

It thus suffices for the 302-start reduction to prove the
seventeen-wire property for the earliest schedules with the
first two layers held fixed. The transfer already bounds the
union over every possible next pair of matchings. This weakens
the universal claim about the seventeen-wire sorter without
changing which starts it would close.

The opposite calculation tests a fixed comparator order for a
counterexample to the stronger claim. Schedule each gate as
late as its successors allow. This minimizes the cut supports.
The two known depth-ten controls both have minimum support
union of size sixteen. Their latest schedules sort on all
Boolean inputs.

### Sharing the tail after two signed deletions reach the same port

A second-layer comparison between two minimum ports of first
pairs sends a low sentinel from either input port to the same
output. After layer two the identity of the deleted input is
irrelevant to its trajectory. The remaining matchings project
to one common suffix on the surviving ports. The suffix must
sort the **union** of the two projected images. Comparing two
maximum ports and using a high sentinel gives the dual rule.

Write $x$ for the other output of this second comparison and
$y,z$ for the first-layer mates of its two input ports. Before
applying the other second comparisons, the two low restrictions
give $x\le y$ and $x\le z$, respectively. Their union is
$x\le\max(y,z)$. Every assignment satisfying either inequality
has the indicated signed preimage. This leaves seven Boolean
rows on the triple. Choose one free port in each of the seven
other first pairs by fixing the mate to the appropriate extreme.
If the other second comparisons only route the three free ports
and the seven chosen ports, the result contains the full
seven-row triple times a seven-wire cube. Both branches use the
same fixed external values at the cut.

Such a ten-wire view exists exactly when the same-role second
comparison lies on an alternating **path**. Removing its two
ports from a path leaves the two mates at separate endpoints.
Starting with each mate free, follow its new path and choose
the far port of each subsequent first pair. Every second edge
then has a sentinel endpoint. The same one-port selection is
possible independently on all other components. On a cycle,
removing the two ports instead leaves a path between the two
already free mates. Selecting the far port of each pair from
one end forces a comparison of two reals at the other end.

Every eight-layer completion must use **at least four effective
comparisons in its first two layers** on this union. For a
contradiction, suppose it uses at most three. Remove comparisons
that only perform fixed routing on the union and keep their
permutations in the physical track labels. Each of the two
prepared-pair branches already has one comparison. Since
$C_6(10)=4$, all three further effective comparisons must be
effective on both branches. The equality rule makes those
three comparisons disjoint from each other and from either
prepared pair. Consequently they avoid all of $x,y,z$ and
match six of the seven ordinary reals.

There are four sorted pairs and two singleton wires in each
branch. The [four-pair replay](#four-effective-comparisons-in-the-shared-ten-input-restriction)
requires the two singletons to compare in the next layer to
leave a five-layer completion. In the branch with $x\le y$,
the remaining ordinary singleton must therefore compare with
$z$. In the branch with $x\le z$, it must compare with $y$.
The two obligations refer to the same physical track and the
same matching. The dual case follows by reversing the order.

The rule reaches **223 of the 411 starts**, all in the
302-start support reduction. The replay checks the path
criterion and both signed preimages of all **1,560** ten-wire
placements from **627** landings. Four is sharp for these
ten-wire images, since a full ten-wire cube has an eight-layer
sorter using four comparisons in its first two layers. Each
of the 223 wide starts has a common two-matching preparation
that meets this count and the existing nine-wire counts.
The stored controls already supply 222 of the witnesses. One
exchange in the saved third matching supplies the witness for
`n18-r0232`. A whole-start exclusion needs further constraints
on the shared matchings.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3.12 d18-search/signed_landing_union.py --check-ten-wire
~~~

#### One shared obligation from the full landing images

Keep every ordinary input on a same-landing restriction. For
each of **206 starts**, the replay gives one signed landing
and one coordinate placement used for both sentinel origins.
The resulting seventeen-wire unions contain 4,320 through
7,938 rows. Each adds 468 through 882 rows over its larger
single-origin image. They have an exact intersection of
**762 rows**.
A depth-ten completion of any of these starts would provide
one eight-layer comparator network sorting an entire image
in this bank.

The coordinate placement allows one global duality. Each of
the two constituent images contains the full sorted chain in
the chosen coordinates. To standardize the projected suffix,
transport a swap of the outgoing labels after every reversed
comparison. This gives an ordinary suffix and a fixed
permutation of its terminal ranks. Its standard comparisons
fix every word of the common sorted chain, so the terminal
permutation must fix that chain and hence every rank.
The attainable ranks on a wire in either constituent image
form an interval by adjacent-rank exchanges on the original
free inputs. Both intervals contain the wire's own rank
through the presence of the common sorted chain. Their union
is therefore an interval as well. The
[ending normalization](stationary-rank-prefix.md#rank-tests-on-subsets-and-relabelled-images)
applies to the full union in this layout.

The 762-row intersection has a verified eight-layer sorter.
It fails on both rows 98,161 and 111,680. Of the aligned
images, 146 contain both rows, 42 contain only the first, and
18 contain only the second. Thus a putative common completion
must sort the intersection and satisfy the disjunction of the
two row tests. The placements stay fixed throughout the proof,
so subsequent clauses can be combined on the same unknown
network. A bounded pilot with one selected complete image
used 418 extra row probes and remained inconclusive. The
full-image disjunction still needs a proof.

[Full-image placements, probes and control](results/signed-landing-majority.json.gz) ·
[Replay](signed_landing_majority.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3.12 d18-search/signed_landing_majority.py
~~~

#### Exact containment between full landing images

The shared tail after a signed deletion applies to any
second-layer comparison joining two minimum ports or two
maximum ports. The alternating-path condition is needed for
the ten-wire face. The full seventeen-wire union also exists
on a cycle. The complete two-layer cover has **1,603** such
landings across **396** starts. Each union is exactly
the slice obtained by fixing the landing output to the
sentinel bit and deleting that coordinate. In a row with a
zero at the minimum of two minimum ports, at least one
of those ports already had a zero before the comparison.
That first pair supplies the corresponding sentinel
origin. The maximum case uses ones.

A full image from one start could give a reusable obligation
for another if the latter contained a relabeled copy of the
former. The search permits every coordinate permutation and
global duality. An inclusion transfers the depth bound because
the same comparator suffix would sort the smaller family.
The physical layouts can be generalized layouts. A maximal
chain in either originating branch supplies a coordinate
order for standardizing the suffix and eliminating a terminal
permutation.

The containment checker groups rows by weight and jointly
tracks the two counts for each coordinate in each group.
Every proposed coordinate pair must fit the smaller group's
zero and one counts into the larger group's counts. A
bipartite matching first checks whether these coordinate
choices can form a bijection. To extend a partial bijection,
refine each current row group by the bit at the next pair
of coordinates. Both new counts must fit. Unmatched coordinates
can only refine these groups, so a failed count eliminates
every extension of the partial bijection. After all coordinates
are assigned, every group describes a single binary word.
The resulting check is exact. Each positive map is also
checked directly against the row sets.

The weight and one-coordinate checks give a ceiling of 230
starts for a single source image. Only ten source images
could reach the majority threshold of 206. For a target
start to count, at least one of its full landing images must
contain the source. When all of that start's candidate
landings fail, the upper bound drops by one. The audit can
stop checking that source once its bound is below 206.
All ten bounds dropped to 205. Thus **no single full
landing image in the cover transfers to 206 starts** by
containment, even after changing the landing, permuting
the wires and allowing duality. The exact maximum below
that cutoff remains undetermined. The audit uses only
the first two layers and closes no sorting case.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3.12 d18-search/signed_landing_subsumption.py
~~~

### A six-wire path restriction for 210 starts

A different sufficient condition concerns just the first two
layers of a depth-ten seventeen-wire sorter.

> With eight first comparisons and seven second comparisons,
> the union of the two matchings cannot have a six-wire path component.

Among the 411 eighteen-wire starts, **210** have a signed singleton
deletion with this structure. The deletion keeps the sentinel on
its port in layer one, as in the isolated-pair descent. The path
then uses three first comparisons and two second comparisons. The
other eleven wires use five in each layer. These five-edge matchings
leave one idle wire each, so their union consists of cycles and
one path containing the first-layer idle wire. A path of length
zero accounts for an input idle in both layers.

The cut-two image factors into the images of the path and the
eleven-wire remainder. The six-wire paths have three forms up to
reversal and duality. They all contain the same sixteen rows up to
relabeling. On wires numbered from zero, with wire zero the least
significant bit, the rows are

$$
B=\{0,16,32,34,40,42,48,50,52,54,56,58,59,60,62,63\}.
$$

The checker enumerates the six-input cube for each path to check
the three embeddings. The set $B$ contains the sorted chain and
is invariant under complementation followed by a wire permutation.
This lets us use one representative of each remainder image up
to relabeling and duality. The census gives 43 remainder signatures.
It suffices to show that none of their products with $B$ has an
eight-layer completion. The product contains all sorted words
in the chosen layout, which allows standardizing the relabelled
completion. This proof obligation remains open. It covers all
suffixes of the 210 starts.

#### One shared poset and three signed views

Coherent relabelings of the eleven-wire remainders give an
88-row poset image contained in a projection of each of the 210
starts. Its product with $B$ has 1,408 rows. An explicit
eight-layer merger sorts that product on every row, so a lower bound
for the common product at that strength cannot exclude the starts.

Relaxing the shared eleven-wire order gives a 108-row poset image
and preserves 207 starts with the additional views below. The new
product with $B$ has 1,728 rows and rejects the baseline merger.
There are three ways to extend the eleven-wire poset, each containing
all 108 shared rows and a complete six-dimensional signed cube.
The strengthened eleven-wire images have 128, 137 and 171 rows.
For each image, its recorded placements use one relabeling for the
shared poset, the entire cube, and all other added rows together.

| Strengthened eleven-wire image | Product rows | Starts with a placement |
| ---: | ---: | ---: |
| 128 | 2,048 | 171 |
| 137 | 2,192 | 109 |
| 171 | 2,736 | 45 |

The cover sets overlap and their union contains 207 starts. One
eight-layer merger would have to sort at least one of these three
products if any of the 207 starts has a depth-ten completion. A
refutation of this single disjunction would close all 207 starts
with all later matchings unrestricted.

In each product, fix wires zero and five of $B$ low and high,
respectively. The four remaining wires are arbitrary subject only
to the comparison order of wires two and four. Combining them
with the eleven-wire cube leaves ten reals with one prepared pair.
Thus every one of the three alternatives must allow at least
three further effective real-real comparisons in the first two
merger layers, by the [six-layer preparation bound](#counting-preparation-comparisons-before-a-six-layer-suffix).
At equality the three comparisons and the prepared pair must be
disjoint on the real tracks.

The [finite cover](results/six-wire-path-poset-cover.json) records the
relabellings and the baseline merger. The
[replay](six_wire_path_core.py) checks both. A bounded joint search over
the three strengthened products was inconclusive. None of the 207
starts has been excluded by the reduction.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/six_wire_path_core.py
~~~

#### Four effective comparisons in the shared ten-input restriction

Every eight-layer merger for the three products must use **at least
four effective real-real comparisons in its first two layers** on
the associated ten-input restriction. This strengthens the earlier
bound of three for all 207 starts in the cover.

To prove it, suppose that there are only three such comparisons.
Together with the prepared pair, the four effective gates are
disjoint by the equality condition for $C_6(10)$. The four-pair
preparation is attainable in isolation. An
[four-pair preparation on ten wires with a six-layer completion](results/ten-wire-four-pairs-depth-seven.json)
verifies $C_6(10)=4$ on all 1,024 inputs.

The next merger layer has to pair the ten real inputs internally
because $C_5(10)\ge9$. Of the 945 perfect matchings on ten wires,
341 repeat at least one of the four prepared pairs. The remaining
604 give 19 images up to signed equivalence. Exact five-layer replay
allows only one class, with three labelled matchings. Each merges
two pairs into a four-input diamond, twice, and compares the two
unpaired wires.

Release a fixed input in the eleven-wire factor of the product.
Each of the three alternatives has such a release for which the
local seven-input domain is a fork with two leaves and four
unconstrained inputs. The replay checks that the full fork image
occurs. Together with the six-wire factor's prepared pair and
two free inputs, this gives eleven real inputs prepared by three
comparisons. Take the released input to the appropriate signed
extreme to recover the ten-input domain. By duality it suffices
to consider a low released input.

Follow the released input's track under this extreme choice.
Fixing the other six spectator inputs lets us absorb their
routing into wire labels. When the released input compares
with an ordinary real, keep the minimum-output track labelled
as the released input. The shadow value in the ordinary real's
track is its maximum with the released input. The other
ordinary real wires have the same first-layer functions as on
the ten-input view.

An ordinary real-real comparison in the first merger layer that
is deterministic on the ten-input face can only use the prepared pair. It is also
deterministic on the released view since the fork is disjoint
from that pair. After the first merger layer the ten-input
state consists of independent sorted pairs and individual
inputs, since the three total effective comparisons and the
prepared pair are disjoint. A deterministic second comparison
must repeat one of these pair comparisons. A pair formed in the
first merger layer is disjoint from the released input's first
contact, since that layer is a matching. A repetition of the
initial pair remains deterministic unless the released input
met its lower port. In that event the lower shadow value may
have increased past the upper one. Fixed permutations from
deterministic comparisons can be carried into the later layers.

Without this exceptional repetition, $C_6(11)\ge8$ forces the
released input to compare with a real in both merger layers.
There are then eight preparatory comparisons. In the exceptional
case the released input meets the lower port in the first layer,
the pair compares again in the second, and the released input
can make one further contact in the second layer if its
endpoints are available. There are at most nine preparatory
comparisons. The next matching pairs exactly the ten ordinary
real tracks in either case. It uses one of the three diamond
matchings and leaves the released track idle in the restricted
eleven-input network.

After that matching, the two families have 51 and 21 distinct
images up to signed equivalence. The enumeration checks every
assignment of the three ordinary pair comparisons to the two
merger layers and every allowable fork and merger contact. It
prunes only by the established six-layer nine- and ten-input
bounds. At that cut there are at most 13 or 14 preparation
comparisons. [Harder's eleven-input size bound](https://arxiv.org/abs/2012.04400)
therefore requires 22 or 21 comparisons in the five remaining
layers. The two independent LRAT replays refute the two complete
families at these size bounds.

The merged search also uses the unconditional sizes of
[25 for nine inputs and 29 for ten](https://arxiv.org/abs/1405.5754).
If the ten-input preparation at cut two is disjoint, it fits
in a single layer, so the depth-seven
[31-comparison bound](https://arxiv.org/abs/1806.00305)
applies instead. The replay transports the extrema exactly and
conditions each scope on the corresponding product choice.
The refutation of the three full products remains open.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/check_tight_ten_lift.py --checker /path/to/lrat-check
~~~

The [three-product checker](six_wire_path_core.py) accepts the
same checker path with `--lift-checker` to replay the proof and
enable the strengthened first-two-layer constraint in its
bounded joint search.

#### Twelve-input restrictions of all three shared products

Each shared product has signed faces on twelve real inputs whose
induced order has six comparable pairs. Compare every such pair,
visiting the upper endpoints in increasing order. For a fixed
upper endpoint, visit its predecessors in increasing order too.
The upper endpoint's value increases during these comparisons.
The new values of ordered predecessors remain ordered because
both arguments of their minimum operations are ordered. A
predecessor that decreases cannot violate its inequality with
an untouched successor. Consequently the six comparisons
prepare a domain contained in the signed face. The replay checks
this inclusion on the full twelve-input Boolean cube.

The three products have 8, 5 and 15 such faces. Write $E_t$
for the number of retained real-real comparisons in the first
$t$ merger layers of a face. The known preparation bounds give
$E_2\ge4$, $E_3\ge8$ and $E_4\ge11$. The
[size bound on eleven inputs](https://arxiv.org/abs/2012.04400)
gives $C_3(11)\ge35-3\cdot5=20$. The two-comparison deletion
recurrence gives $C_3(12)\ge22$, so $E_5\ge16$.
The twelve-input size bound of 39 gives $E_8\ge33$.

In 19 of the faces, a signed singleton can remove three of
the six preparation comparisons. The eleven-input bounds
then raise the floors on $E_2,E_3,E_4,E_5$ to 5, 9, 12 and 17.
These inequalities hold even if the same singleton has no
further comparisons in the merger. The corresponding
eleven-input fork views also use $C_5(11)\ge12$, which
requires nine retained comparisons in their first three
merger layers.

The joint search enforces all faces of the chosen product on
one eight-layer network. The constraints apply to every
continuation of the 207 starts in the cover. The saved
1,408-row baseline merger satisfies the comparison budgets of
all three products, including their nine-real restrictions,
while failing the stronger shared row family. The budgets alone
therefore cannot establish the complete refutation.

#### Distinct rank assignments at a merger cut

Fix a rank order of the 17 input positions and require all its
Boolean threshold rows to belong to the chosen product image.
Any merger of that image must sort the corresponding
distinct-valued input. At a cut, write $A_v$ for the structural
input support of wire $v$ and $B_v$ for its reachable output ranks.
For any set $U$ of wires at that cut, at least $|U|$ distinct
origins $i$ must satisfy

$$
\text{there is a }v\in U\text{ with }i\in A_v
\text{ and the rank of }i\text{ in }B_v.
$$

Indeed, each wire of $U$ carries one value. Its origin must
reach the wire and its rank must be reachable from there. These
values have distinct origins. The requirement uses the two
reach sets at the same wire before taking a union over $U$.

The checker finds a violating order by a minimum-cost path in
the graph of threshold rows. Start at the all-zero row. Adding
the bit at origin $i$ to a row of weight $w$ gives that origin
rank $16-w$. This step costs one if the origin can serve any
wire of $U$ at that rank, and zero otherwise. Every path to the
all-one row is a valid threshold chain. A path of cost less
than $|U|$ is a certificate of the failure.

The baseline merger passes the signed comparison budgets and
fails this test on all three strengthened products. On the
third product, after two merger layers, wires 0 and 1 each
have one possible origin on the witnessing order. Both would
need input 7. The checker also verifies the baseline as a
positive control on its own 1,408-row image.

Each learned constraint uses only the cut, its wire set and
one witnessed order. It applies to every proposed schedule
for any of the products containing that order's threshold
rows. The shared search learns these constraints for sets of
one or two cut wires while keeping all eight matchings open.
A 90-second run used 21 such constraints and remained
inconclusive. The 207-start refutation remains open.

#### Rank transport through several cuts

Take two input rows $Y\subset Z$ from the same image. Through
a comparator network their difference consists of $|Z\setminus
Y|$ bits at every cut. A comparison with two differences
retains both. A comparison with one sends that difference to
one of its two outputs. If the merger sorts both rows, the
differences therefore follow vertex-disjoint paths from
$Z\setminus Y$ to the rank interval $[17-|Z|,17-|Y|)$.
The replay checks for these paths by working backward from
the output interval, allowing either switch setting at every
comparison.

A failed demand yields a separating region in the graph of
wire positions over time. Split each wire position into an
entry and an exit, joined by a capacity-one arc. The region
can be chosen so that no straight wire arc leaves it. Let $m$
be the number of capacity-one arcs leaving the region. For
any legal rank order, count its values that start inside the
region and finish outside. Each such value must cross the
boundary. A comparison can contribute at most one crossing
because both straight arcs remain available. Thus if the
largest such count over the legal orders is $q$, the merger
must use at least $q-m$ crossing comparisons. The threshold
chain calculation finds this maximum for each product.

The baseline can route at most five of the six required
values from input mask 84,520 to ranks 11 through 16. The
two rows witnessing this demand occur in every strengthened
product. The separator uses positions at four different
times. For one legal rank order realizing the demand, every
individual cut has a full matching of origins to cut wires.
This verifies that even the full single-cut Hall test can
miss the obstruction. The baseline routes every band on its
own 1,408-row image.

For a single Boolean row, a one can move only toward the
higher-numbered wire of a comparison. This gives a directed
version of the separating-region rule. For a row $Y$, count
its ones at input positions inside the region and subtract
the number of ones of its sorted word at output positions
inside. At least that many ones must cross the region.
Only upward comparison arcs can contribute to this bound.
The checker maximizes the difference over the rows of each
product and subtracts the fixed wire capacity.

A [control schedule](results/rank-band-flow-control.json)
routes every consecutive band of the third product when
switches may move either way. It fails to sort that product.
The directed test rejects the same schedule and yields a
strictly stronger requirement for that control.

The joint search learns the resulting comparison quotas with
all eight matchings open. The 207-start refutation remains
open.

#### Rank flow after mandatory comparisons

Apply the first $c$ matchings to a threshold row $x$. Write
$x_c$ for the resulting row and $s$ for the sorted word of
the same weight. Find a separating region in the remaining
directed movement graph. Let $P$ be its input positions,
$Q$ its output positions and $m$ its wire capacity. If $G$
is the set of possible upward comparisons crossing the
region, a merger that sorts $x$ satisfies

$$
\sum_{g\in G} g + \sum_{v\in P}(1-x_c[v])
   \;\ge\; |P|-|s\cap Q|-m.
$$

The prefix bits are computed from the same comparison
variables as the path graph. The inequality therefore
applies when either the prefix or the remaining matchings
change. The baseline passes the directed routing test from
the input row 94,776. After its first three layers execute,
the resulting row 113,296 has no directed route to its
sorted word. The input row belongs to the common product.

This family of cuts can detect every sorting failure with an
adjacent last matching. Just before the last matching, its
only possible preimages of a sorted word are the sorted
word and the word with the adjacent rank-boundary bits
inverted. Suppose optional upward moves in the penultimate
matching give one of those words. Executing all of that
matching's comparisons on the resulting word has the same
effect as executing them on the original input to the
matching. The comparisons already taken are idempotent and
disjoint. The remaining comparisons can fix the boundary
inversion if it exists, or leave the word for the last
matching. Thus optional directed routing through the last
two layers agrees with actual sorting through both.
Every failing row has a separating region after some
mandatory prefix of at most six merger layers.

The `--prefix-flow` search refines with these inequalities
in place of full Boolean row traces. The
`--prefix-cuts` checkpoint stores the input row, prefix
depth and region for each cut. Replay checks membership of
the row, reconstructs the capacity and comparison scope
from the region, and computes the prefix bits afresh. The
same checkpoint can supply additional constraints to the
ordinary row-based search. The
[saved checkpoint](results/six-wire-path-prefix-cuts.json.gz)
contains 857 inequalities from an inconclusive run. Replay
them with `--prefix-cuts`. Adding `--prefix-flow` grows the
checkpoint using the cut-only search. The shared eight-layer
obligation for 207 starts remains open.

#### Exact sorting constraints from neighboring rows

Fix a Boolean row $x$ and compare it with $x$ with one
bit flipped. Their images differ at exactly one position
throughout a comparator network. At a comparison touching
that position, read the other input bit from the trace of
$x$. If it is one, the difference goes to the minimum
output. If it is zero, the difference goes to the maximum
output. The rule follows directly from AND and OR and holds
whether the flip increases or decreases the weight.

Suppose the merger sorts $x$, and $x$ has $k$ ones.
A flip that increases the weight can only be sorted if the
change reaches the last zero at rank $17-k-1$. A flip that
decreases the weight can only be sorted if it reaches the
first one at rank $17-k$. A comparison preserves the
direction of a one-bit change. Hence a single backward
propagation from the two boundary positions checks both
directions at once. At each comparison, it uses the same
trace of $x$ to choose the appropriate successor.

In each product, cover the rows by selected centers and
their neighbors at Hamming distance one. Sorted rows are
already fixed. The checker assigns every remaining row to
a center in the same product. A product choice requires
the corresponding center to sort and its assigned flips to
reach the boundary. This is equivalent to sorting all its
rows. When a center serves several products, the Boolean
trace and backward requirements are shared. A candidate
merger still gets checked directly on every row of the
selected product.

The three-product disjunction has 3,424 distinct rows and
uses **538 center traces**. With the same matching and
signed preparation constraints, separate row propagation
uses 7,671,018 clauses. The neighbor cover uses 3,788,937
clauses. The comparison measures encoding size. Bounded
searches with the exact cover remain inconclusive.

The replay used 64,000 one-bit flips over all three-layer
four-wire schedules and checked 1,164 fixed-network and
selected-host combinations against direct Boolean sorting.
The full cover uses [the same three verified product
placements](#one-shared-poset-and-three-signed-views).

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3.12 d18-search/six_wire_path_core.py --exact-neighbors --seconds 60 \
  --prefix-cuts d18-search/results/six-wire-path-prefix-cuts.json.gz
~~~

#### Five-wire state bounds shared across the products

The three complete products can be covered by **159 signed five-wire
cubes**. Each cube carries the set of products that contain it. In a
full poset image, a cube is present exactly when the free coordinates
form an antichain and both extreme corners are present. A relation
between two free coordinates would lose one of their four assignments.
For every other relation, the extreme corners already check its
worst case. The checker verifies each selected cube by checking all
32 corners in each product that uses it.

There is also a cover by five-wire cubes for every original two-layer
start. The [exact nine-wire cover](nine-wire-prefix-cover.md) gives
products of disjoint sorted pairs and singletons. Fixing one member
of a sorted pair to either signed extreme covers its three states
using two one-real cubes. Taking the product of these choices with
the singletons leaves at least five reals since there are at most
four sorted pairs. Fix any extra reals in every possible way.
This gives the full row set as a union of five-real cubes. Their
physical comparisons and sentinel destinations still have to agree.

For one cube, delete the fixed low and high tracks. Record the five
live wires by their Boolean columns on the 32 local inputs, and
identify states that differ by a fixed wire relabeling. A comparison
of columns $A,B$ replaces them by $A\cap B,A\cup B$. Comparable
columns can be left out of a minimum schedule in this representation.
For incomparable columns the potential $\sum_A |A|^2$ increases
by $2|A\setminus B||B\setminus A|$. The finite state graph is
acyclic. All parallel comparison steps can be linearized, so it
suffices to generate reachable states with single comparisons.
In decreasing potential order, take the minimum successor cost plus
one over single comparisons for size and over disjoint matchings for
depth. A chain of columns has zero remaining cost. The **43,337**
states reproduce the five-wire minima of nine comparisons and five
layers. Allowing an arbitrary fixed ordering of the terminal columns
can only lower the cost for any physical placement.

The baseline merger retains fewer than nine real comparisons in
20 cubes shared by all three products. The state table also finds
two shared cubes whose images at merger cut six need three more
layers. This exceeds the two layers available. The first obstruction
can be identified from three sampled rows and the second from five.
For either witness, no reachable state sortable in two layers has
the same unordered column signature on the chosen sample. The
second projected image contains ten distinct rows and contains no
three-wire cube, so a three-wire cube test would miss it. Both
obstructions reject a known schedule for the easier 1,408-row
product. They leave the whole-start lower bound open.

#### A static preparation test on the three products

A signed face is the complete image of the poset induced on its free
coordinates if both extreme corners are present. All relations
involving a fixed coordinate follow from those two corners. The
induced order can be prepared with one comparison for every comparable
pair. Process the upper endpoints in increasing order, and process
their predecessors in increasing order. Lowering a predecessor
preserves earlier inequalities to its successors. It also preserves
the inequalities from its own predecessors, which have already been
compared to the current upper endpoint by transitivity. Every row
satisfying the order is fixed by these comparisons.

If a width-$r$ face has a preparation of fewer than
$2r-18-\lfloor r/2\rfloor$ comparisons, the face cannot be sorted
in eight layers. Appending the first matching of a hypothetical
completion to the preparation would contradict the [seven-layer
preparation bound](#seven-comparisons-in-arbitrary-preparation-layers).
This test only uses the shared images at the two-layer cut.

The replay computes the minimum induced relation count over all valid
signed faces at widths 13 through 17. The table gives its excess over
the eight-layer preparation lower bound.

| Product rows | 13 reals | 14 reals | 15 reals | 16 reals | 17 reals |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2,048 | 7 | 9 | 11 | 15 | 20 |
| 2,192 | 7 | 9 | 11 | 14 | 17 |
| 2,736 | 6 | 8 | 9 | 12 | 14 |

The direct comparison-per-relation test leaves all three products open.
The relation count is the cost of this particular preparation, and
the calculation gives no lower bound on a different preparation.

The [order-component bound](eight-layer-preparation.md#the-forced-order-graph-limits-a-direct-signed-projection)
also bounds the cost of every alternative preparation contained
in a cut-two signed slice. Its full-cover replay establishes a
limit of the current comparison-count bounds. A separate
[equality descent](eight-layer-preparation.md#four-shared-projections-of-the-seventeen-wire-equality-case)
reduces the weakest remaining seventeen-wire preparation count
to four shared thirteen-wire images.

~~~sh
PYTHONPATH=d18-search:thin-layers:thin-layers/hand \
  python3.12 d18-search/five_wire_cube_cover.py
~~~

### A limit of the six-layer preparation budgets

Use the first four layers of the
[78-comparison eighteen-wire sorter](results/dobbelaere18-78-11.json)
and fix input 0 low. The resulting seventeen-wire prefix has
maximum structural fan-in fourteen at cut four. This prefix meets
the six-layer preparation counts and dependency-height bounds on
every signed restriction to nine through seventeen reals.

In the original four layers every comparator joins disjoint input
cones. The two real inputs of a retained comparison under any
signed restriction are therefore nonconstant functions of disjoint
sets of free inputs. Both relative orders occur and the comparison
is effective. The checker can count and schedule the effective
gates exactly with the signed structural trace.

The minimum effective counts at widths nine through seventeen
are $4,6,8,11,13,16,20,24,28$. The checker also verifies the
dependency height and ten-wire equality condition on all 498,589
normalized signed placements. So these separate comparison-count
and height bounds do not imply the proposed seventeen-wire
fan-in premise. The prefix comes from an eleven-layer sorter.
Whether it has a six-layer completion remains unproved here.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/early_fanin_descent.py --budget-control
~~~

#### Even sharp scalar preparation bounds allow the omitted pair

Use the first four layers of the
[budget control](results/budget-counterexample18.json) and fix
input 2 high. The first two layers descend from a start equivalent
to `n18-r0002`. The projection has eight first-layer comparisons
and seven second-layer comparisons. Its two large cut-four cones
have the same fifteen-input support, omitting the surviving
first-layer pair on original wires 0 and 17.

For **every** normalized signed restriction of this prefix to
nine through seventeen inputs, a genuine sorter on the restricted
width fits within both of its preparation budgets and uses at
most six further layers. The checker removes comparisons whose
inputs have fixed relative order and accounts for fixed swaps
before computing effective count and dependency height. It checks
all 498,589 normalized restrictions.

| Reals | Sorter preparation comparisons | Sorter preparation depth | Control minimum effective comparisons | Control minimum dependency height |
| ---: | ---: | ---: | ---: | ---: |
| 9 | 3 | 1 | 4 | 1 |
| 10 | 4 | 1 | 6 | 2 |
| 11 | 8 | 2 | 9 | 3 |
| 12 | 10 | 2 | 12 | 3 |
| 13 | 15 | 3 | 15 | 4 |
| 14 | 18 | 3 | 19 | 4 |
| 15 | 21 | 3 | 23 | 4 |
| 16 | 24 | 3 | 27 | 4 |
| 17 | 31 | 4 | 31 | 4 |

The thirteen- through sixteen-wire witnesses come from signed
restrictions of a [nine-layer sixteen-wire sorter](https://bertdobbelaere.github.io/sorting_networks_extended.html#N16L61D9).
To obtain the seventeen-wire witness, move the comparison
$8$–$12$ from layer five to six in the saved
[depth-ten sorter](../thin-layers/results/controls/sorter17_depth10.json),
then move $8$–$16$ from layer four to five. The checker validates
all nine witnesses on their full Boolean cubes.

Thus even exact feasible preparation budgets cannot exclude this
prefix by a test that uses only width, total effective comparisons
and dependency height on each signed restriction and is monotone in
the two budgets. The witnesses realize the budgets with their own
preparations. The control still needs a common six-layer completion
for its actual images, which is open.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3.12 d18-search/fanin_preparation_limits.py
~~~

#### Sharing rank meetings and signed cubes on the same ending

The same omitted-pair prefix has a 702-word cut-four image.
Suppose the image contains all four rows obtained by varying two
coordinates $a,b$ while fixing the other coordinates. Regard the
fixed zeros and ones as signed sentinels. Any suffix that sorts the
image sorts these two reals, by the zero-one principle. The two
reals must meet in a comparison and finish at the adjacent ranks
$r,r+1$, where $r$ is the number of low sentinels. Different
rectangles of rows can therefore require different adjacent-rank
meetings for the same pair of cut wires.

The control gives 697 distinct requests $(a,b,r)$. They jointly
rule out every cut-wire relabeling of three six-layer layouts.
Fix a cut wire and a proposed position for it in the layout.
Each of the other wires must occupy a different slot that allows
all meetings with the fixed wire. A bipartite matching checks
the simultaneous assignment. The table gives a cut wire for
which every proposed position fails this test.

| Six-layer layout | Cut wire with no placement |
| --- | ---: |
| A normalized layout with full structural reach | 8 |
| Last six layers of the first saved depth-ten sorter | 3 |
| Last six layers of the Dobbelaere depth-ten sorter | 4 |

A separate normalized six-layer layout realizes all 697
meetings at once. The control also contains nine six-dimensional
cubes. For each cube, the two extreme Boolean corners determine
the positions of all six real tracks throughout any one proposed
ending. Propagating these corners gives exact counts of
comparisons between two real tracks. The meeting layout yields
counts $6,6,7,7,8,8,8,8,9$ in these nine views. Each view
requires at least twelve comparisons by the
[six-wire size bound](https://imada.sdu.dk/u/lcf/pubs/paper44.pdf#page=5).
Thus even a layout that satisfies every separate rank meeting
can violate the simultaneous signed restrictions.

The [replay](fanin_rank_meetings.py) verifies these statements
without searching over suffix matchings. The six-layer
obligation with both families of requirements remains open.

The same replay tests the three
[shared products covering 207 starts](#one-shared-poset-and-three-signed-views).
The saved eight-layer baseline merger passes every rectangle
meeting request on each product. It also passes both the
comparison-count and dependency-depth bounds on every cube with
seven, eight or nine free coordinates, after removing comparisons
with fixed relative order. Direct evaluation on those same signed
inputs finds failures in every product.

| Product rows | Rectangle meetings met | Seven-real cubes passing budgets | Eight-real cubes passing budgets | Nine-real cubes passing budgets | Nine-real cubes with an unsorted row |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 2,048 | 1,110 | 372 | 41 | 2 | 2 |
| 2,192 | 1,182 | 374 | 41 | 2 | 2 |
| 2,736 | 1,281 | 471 | 47 | 2 | 1 |

Thus the same layout obeys the listed conditions on all three
products. The ordered comparison outcomes in the signed views
impose a stronger requirement.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3.12 d18-search/fanin_rank_meetings.py
~~~

### Joint cut-four fan-in for 234 starts

The following weaker open condition would exclude **234 of the 411
normalized starts**.

> In a depth-ten eighteen-wire sorter with a perfect first layer,
> cut-four cones of size sixteen omit at least four distinct first-layer pairs.

A cone of size sixteen requires equality at every doubling step through
the first four layers. At cut one it uses eight wires from eight distinct
first-layer pairs, so its leaves omit exactly one pair. A signed singleton
deletion leaves this cone intact whenever the deleted input lies in that
pair. Conversely, a cone in the restricted network is contained in the
wide cone at the same physical output. At a sentinel comparison the real
support moves to one output and is contained in that output's wide union.
As the wide cap is sixteen, a restricted cone of that size equals the
wide cone. Thus the above condition is equivalent to requiring saturation
for the two normalized singleton deletions in each of at least four pairs.
The stronger seventeen-wire premise would require saturation in every pair.

The joint upper bound uses only the first two matchings. Call the two
outputs of each second-layer edge a block. A saturated cone uses four
blocks whose supports cover eight distinct first-layer pairs. The two
third-layer comparisons partition these blocks into pairs. Call an
unordered pair of blocks a third-edge type. The fourth-layer comparison
joins an output of each of the two third-edge types and witnesses the
omitted first-layer pair.

Choose one witness for each omission to be realized. A type used by $d$
witnesses needs $\lceil d/2\rceil$ third-layer comparisons of that type,
as each comparison supplies two fourth-layer ports. A set of witnesses
is feasible exactly when the sum of these copy counts at every block is
at most two. Necessity follows from the two ports in each block.
For sufficiency, assign a different input port at each block to each
requested third comparison, then give every witness an unused output
port at both its third comparisons. This constructs one shared pair
of third and fourth matchings. The maximization can enumerate omission
subsets and keep only the current degrees of the third-edge types.

| Pairs attainable separately | Pairs attainable jointly | Starts |
| ---: | ---: | ---: |
| 0 | 0 | 24 |
| 1 | 1 | 61 |
| 2 | 2 | 37 |
| 3 | 2 | 20 |
| 3 | 3 | 92 |
| 4 | 4 | 32 |
| 5 | 4 | 12 |
| 5 | 5 | 92 |
| 7 | 7 | 18 |
| 9 | 9 | 23 |

The 32 strict improvements come from two contracted graphs. A five-cycle
beside a four-vertex path gives five choices of omitted pair, but each
choice must use both edges of the unique perfect matching on the path.
Either path edge supplies only two third-layer ports, each of which can
support at most two witnesses. This caps the joint capacity at four.

A three-cycle beside a six-vertex path gives three choices, with three
fixed path blocks. If three witnesses coexist, let $x_i$ count those
whose cycle block compares with path block $i$ in layer three. The
three cycle blocks are distinct. Block $i$ needs $x_i$ ports for
the cycle contacts and $\sum_{j\ne i}\lceil x_j/2\rceil$ more for
contacts to other path blocks. At a block of maximum $x_i$, this sum
of port demands is at least three for every partition of three witnesses.
Thus at most two witnesses coexist.

The checker constructs a maximizing continuation for every start and
validates it on all eighteen signed singleton projections. There are
234 starts with joint capacity at most three. The required depth-ten
condition remains open. The saved depth-eleven sorters with perfect
first layers omit respectively zero and one first-layer pairs at cut four.
[Zero omissions](results/dobbelaere18-78-11.json) · [One omission](results/e18_4_d11.json)
[Joint fan-in checker](joint_fanin_coverage.py) · [Complete census](results/joint-fanin-coverage-census.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/joint_fanin_coverage.py
~~~

### Signed deletion in two Green crowns

Each eight-wire, three-layer Green block has the order image
of the three-dimensional Boolean lattice. Fix its bottom
entry low and its top entry high. The six middle entries
retain just the relations between singletons and the
two-element sets that contain them. Their comparison graph
is a cycle of length six, with all edges directed from
singletons to two-element sets. Alternating the cycle edges
gives two matchings. They produce the whole six-wire order
image because each comparison can only decrease a lower port
and increase an upper port. A state that already obeys all
the relations is fixed by both matchings. We call this
six-port order a crown.

Take two crowns and an independent sorted pair. This
fourteen-real support needs only thirteen preparation
comparisons in two layers. Pin any $k$ pairwise nonadjacent
crown ports, where $1\le k\le3$. Pin a lower port low and
an upper port high, inside any outer sentinel bands already
present. Each deletion erases two distinct preparation
comparisons and leaves the other relations on the free
ports unchanged. If this narrower support passes through
layers three and four by fixed routing, it leaves just
$13-2k$ preparation comparisons on $14-k$ reals, with six
layers left. This violates the existing bound
$C_6(14-k)\ge14-2k$.

Consequently every placement of the fourteen-real support
at cut two supplies an entire family of requirements before
the fourth matching. To blind layer three, every comparison
that is unordered on the support must have a chosen
sentinel endpoint. On the narrower support every other
comparison is still ordered. Trace the fixed routing of
the third matching to get the graph of unordered comparisons
that layer four must hit. The placement and the list of
independent deletion sets can be prepared before choosing
either matching.

For the complete 411-start cover, choose four normalized
sentinels on first-layer ports. The remaining first and
second real comparisons form paths and cycles. Embed
them in the two crowns and the pair, respecting the lower
and upper roles of the first comparisons. The second
comparisons can permute the labels as they route the support.
The checker verifies the transport on every accepted pin
set. It finds **62,006** pin sets in **397** starts. It
then follows one placement per pin set through the saved
third and fourth matchings, one continuation per start.
It finds **49** pin sets with a further deletion blinding
both layers, across **20** saved continuations. One witness
uses two additional deletions and the other 48 use three.
Fourteen of those twenty continuations pass every normalized
nine-wire comparison count at cut four. The census compares
only against that count at this cut. No whole two-layer
start is closed.

At the fixed three-layer Green prefix `e18_3`, the same
support occurs at cut three by pinning the two bottoms and
two tops. A fourth matching must use at least two effective
comparisons on it. A single effective comparison can be
erased by fixing an endpoint on a crown, leaving too few
comparisons on thirteen reals. If the fourth uses exactly
two or three effective comparisons, it is excluded whenever
the independent deletion can choose one crown port from
each. At two comparisons the only surviving shapes are two
pair contacts at adjacent ports of one crown, or a comparison
between two crown ports of the same role together with a pair
contact at their common neighbor. Two crown comparisons
would require the crown graph to contain a four-cycle.

| Effective fourth comparisons on the support | Projected matchings excluded | Projected matchings left by this test | Nonredundant labelled fourths excluded |
| ---: | ---: | ---: | ---: |
| 0 | 1 | 0 | 5,139 |
| 1 | 78 | 0 | 226,206 |
| 2 | 2,163 | 48 | 3,265,977 |
| 3 | 25,742 | 2,802 | 18,276,030 |

The count covers 21,773,352 of the 124,934,190 labelled
nonredundant fourth matchings of this fixed prefix before
other screens. All of its nonredundant perfect fourth
matchings have more than three effective comparisons on
the support. No perfect fourth is excluded by this test.

On seventeen wires, use two crowns and the singleton
instead. If layer four has no comparison between the two
eight-wire blocks and makes no effective comparison on the
two crowns or singleton, the six-layer suffix sorts the
two-layer thirteen-real preparation. This would give
$D(13)\le8$. Counting with the singleton allowed to compare
into one specified block, the rule rejects 96,768 of
2,001,680 fourth matchings. The general condition on the
sixteen-input cones of depth-ten seventeen-wire sorters
remains open.
[Transport census](green_crown_placements.py) · [Fourth matching checker](green_crown_descent.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/green_crown_placements.py
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/green_crown_descent.py
~~~

#### A common fifth matching for the nine-wire crown restrictions

Pin five independent crown ports. One crown loses three
ports and the other loses two, since an independent set in
a crown has size at most three. The first crown has no
remaining comparisons. The second has two, which are either
disjoint or share a lower or upper port. Including the
original sorted pair, the nine-wire preparation therefore
has three disjoint pairs, or a two-comparison fork and a
sorted pair. If both middle layers are ordered on the
restriction, their only effect is to place this same image
on different physical wires.

The bound $C_5(9)=7$ requires four effective fifth
comparisons from either preparation. The checker reuses
the existing [three-pair catalogue](nine_wire_merge_atlas.py)
of 90 matchings and verifies the 36-row fork catalogue by
exact replay on nine wires. A reversed comparison orientation
can be absorbed by an output swap. Global complementation
exchanges lower and upper forks. Thus the two catalogues
give necessary sets of physical matchings for every such
restriction, with one set per placement.

The fork catalogue has three forms. Write $c$ for the
center, $L$ for the two leaves, $P$ for the sorted pair,
and $S$ for the four separate singletons.

- The center is idle, $L$ compares into $P$, and $S$ is
  paired internally.
- The center uses one port of $P$ and the other is idle.
  The leaves compare with each other and $S$ is paired
  internally.
- The center again uses one port of $P$. Each leaf
  compares with a different member of $S$, and the
  remaining two singleton ports compare with each other.

Consider two fork views with the same five prepared ports
and singleton sets whose intersection is odd. Each common
singleton must compare with another common singleton or
with a leaf in both views. Hence an odd number of common
singletons must compare with common leaves. The catalogue
allows at most two such comparisons, so there must be
exactly one, placing both views in the third form. Each
view's other leaf then compares with an exclusive singleton
and is idle in the opposite view. The opposite view must
therefore have that leaf in its sorted pair. In particular,
two views with the same prepared ports and the same leaf
ports cannot have odd singleton overlap.

This condition also gives a scope before choosing the
fourth matching. Begin with two incompatible views at
cut three and require a comparison that is effective on
one, or that forces different routing in the two views.
Without either event, one permutation places both views
through the fourth. For equal leaf sets, it suffices to
include the routing differences that change agreement on
the prepared or leaf sets, or that flip the parity of
singleton overlap. The latter occurs only when the edge
crosses both singleton sets and swaps in just one view.
Disjointness of the fourth comparisons makes these tests
local. The checker finds 17,502 distinct scopes, counted
within each of 315 saved thirds. A missed scope excludes
25 saved fourths, and direct transport verifies the fork
obstruction after each of those fourths.

On the saved continuation of each of the 411 starts,
the nine-wire placements after cut four give 77 empty
joins. Thus every fifth matching on each of those fixed
four-layer prefixes is excluded. Fifty-six pass the
normalized nine-wire comparison counts at cut four.
Nineteen are also excluded by the eleven- to thirteen-wire
crown test. Forty-two pass both earlier tests. The parity
obstruction alone accounts for 25 of the empty joins.

At `e18_3`, consider all perfect nonredundant fourths
with five effective comparisons on the two crowns and
pair. Exactly four comparisons join an outer sentinel to
an unused real wire. Their assignments change the common
physical labels of those four wires, independently of
which five crown inputs are subsequently pinned. One
nine-wire catalogue join therefore covers all assignments
lifting the same five projected comparisons. Permuting
the axes in the crowns, exchanging crowns, and globally
dualizing preserve their join verdicts. The checker counts
the legal lifts separately and excludes **10,152 of
1,225,728** perfect fourths in this family. The other perfect
fourth families and all whole two-layer starts remain open.
[Catalogue join and scope checker](green_crown_fifth.py)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 -X faulthandler d18-search/green_crown_fifth.py
python3 -X faulthandler d18-search/green_crown_fifth.py --saved
python3 -X faulthandler d18-search/green_crown_fifth.py --scopes
~~~

#### Retaining effective middle comparisons

Keep the same signed nine-wire restrictions and allow
one effective comparison across the third and fourth
matchings. Delete deterministic comparisons after carrying
their fixed routes. The nine-wire image at cut four is
one of the two crown preparations followed by one
comparison. The exact Boolean columns track the comparison
even when it occurs in the third layer and affects the
order at a fourth-layer gate. In the upper-fork view the
columns use the common binary complement, with the output
roles exchanged when the effective comparison routes.

With four effective preparation comparisons and six
layers left, a fifth matching must use three or four
effective comparisons by $C_5(9)=7$. For each projected
matching, apply the five-layer checker to the resulting
image. With seven preparation comparisons, its next
matching needs four effective comparisons by $C_4(9)=11$.
With eight it needs three. The expanded checker uses the
actual preparation count for this step. Every retained
catalogue row for a four-comparison preparation has a
five-layer completion on its own narrow image. A common
fifth on the wide image must project into all the retained
catalogues simultaneously.

Allowing two effective middle comparisons instead leaves
five preparation comparisons. The two may share a track,
so the checker keeps their order. A fifth matching then
needs at least two effective comparisons. The rows at
equality have seven preparation comparisons in total and
receive an exact five-layer check. The rows with more
comparisons are all admitted for this part of the test.
This relaxation still supplies necessary constraints on
the common fifth matching.

At a fixed third, compute the signed states once and
reuse their columns, fixed routes, and preparation counts
across the fourth matchings. Two resulting preparations
share a single fifth catalogue when their images agree
under a checked wire permutation or common complement.
The catalogue entries then move through the same
permutation. The census through one effective middle
comparison uses 14 distinct nine-wire preparations and
761 distinct five-layer image replays.

| Audit | Four-layer continuations tested | Excluded with unchanged views | Additional exclusions with one effective comparison |
| --- | ---: | ---: | ---: |
| One saved continuation of each two-layer start | 411 | 77 | 203 |
| Stored rank and mate frontier for `n18-r0169/4047` | 1,357 | 0 | 36 |
| Stored transported-fourth set for `n18-r0169/4047` | 3,942 | 0 | 149 |

The two-comparison equality check excludes another
**60** of the 411 saved continuations, for a total of
**340**. It supplies views on 397 saved continuations.
The combined audit uses 68 catalogue representatives
and 1,444 distinct five-layer image replays.

Of the 203 additional exclusions in the first row, 177
pass the normalized nine-wire comparison counts at cut
four. A separate check of twelve of the 203 found six
whose earlier normalized nine-wire comparison bounds
admit a common fifth matching. In those six, the new
catalogue join excludes a continuation left by that
matching-count test. The two `4047` archives give
independent exclusions within previously settled families.

At `e18_3`, the perfect fourths with six effective
comparisons on the crowns and pair leave one sentinel
pair and two outer-sentinel contacts. Their assignments
only permute the remaining real wire positions. The
checker therefore replays one join per projected matching
orbit, counts legal lifts separately, and excludes
**3,080 of 1,048,448** such perfect fourths. The
five-comparison family above is disjoint from this family.
No whole two-layer start is excluded by these audits.
[Dense catalogue checker](green_crown_dense_fifth.py)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 -X faulthandler d18-search/green_crown_dense_fifth.py --replay-cache /tmp/green-crown-replays
python3 -X faulthandler d18-search/green_crown_dense_fifth.py --green --replay-cache /tmp/green-crown-replays
~~~

#### Alternative continuations and the shared sixth

To test the scope of the crown rule, try up to three choices of
nonredundant perfect thirds and fourths per start, using
shuffled partner order. Keep a fifth that satisfies all the
crown catalogues, preferring one that also meets the
normalized nine-wire comparison counts before five
remaining layers. A separate verifier checks each saved
matching, reconstructs all its crown projections, and
checks the fifth directly against every lifted catalogue.

The [checked witness archive](results/crown-alternative-continuations.json.gz)
has continuations at **254 distinct two-layer starts**.
This bounds the number of whole starts that the current
crown checker alone can exclude by **157**. Of the witnesses,
185 also pass the normalized nine-wire comparison counts
at cut five. Eight of those chosen fifths admit a shared
sixth under the existing normalized four-layer counts and
component scopes.

One can check the shared sixth for every fifth on a fixed
four-layer prefix. Join the crown catalogues to describe
the allowed fifths, extend each partial matching on its
unused ports, and filter by the normalized nine-wire
comparison counts. The same signed columns at cut four
can be used for every fifth. Intersect and unite the two
columns of each fifth comparison, counting it only when
both Boolean orders occur. The remaining unordered pairs
give the sixth-matching scopes for the four-layer bound.
The sixth matching may use the complete mate graph in
this check, which relaxes its legal comparisons.

| Start of the fixed four-layer prefix | Fifths meeting the crown catalogues and normalized counts | With a common sixth under the four-layer counts |
| --- | ---: | ---: |
| `n18-r0000` | 460 | 0 |
| `n18-r0003` | 444 | 0 |
| `n18-r0020` | 4 | 0 |
| `n18-r0348` | 28 | 0 |

These four complete fifth families refute their fixed
four-layer prefixes. The other third and fourth choices
of each two-layer start remain proof obligations.

#### A four-view obstruction forces a repeated comparator

Suppose four signed nine-real views retain exactly three
effective comparisons at cut four. Write $A,B,C,D$ for
their real supports. A four-layer tail requires at least
$C_4(9)=11$ effective preparation comparisons, so layers
five and six must each supply four in every view. Each
matching can omit at most one real wire per view.

The following membership populations at cut four give a
common obstruction. Every class absent from the table is
empty.

| Membership | Wires |
| --- | ---: |
| Outside all four supports | 7 |
| $A$ only | 1 |
| $ABC, ABD, ACD$ | 1 each |
| $BCD$ | 2 |
| $ABCD$ | 5 |

For counting, complete each matching arbitrarily on its
idle wires. These added edges can be treated as identities
when routing the supports. They cannot add any real-real
pair in a view that already has four such pairs. In a
perfect matching, the one omitted real wire corresponds
to one crossing of its support boundary. Thus the sum of
Hamming distances between the endpoint membership words
is four. A class of odd size must have an edge to another
class.

At layer five, six classes are odd, so at least three
edges have distinct endpoint memberships. Any edge from
the empty class to a class other than $A$ costs at
least three crossings. Such an edge would use too much
of the budget. The empty class therefore pairs one wire
with the $A$-only wire and exhausts the crossing of
$A$. The two $BCD$ wires must then be paired together.
They keep their memberships through that comparison.

Four odd classes in $A$ still need crossings after the
empty-class edge. At least two edges serve them on the
three remaining crossing bits. A one-bit crossing
preserves the unordered endpoint memberships under any
routing. At most one edge can cross two bits. A change
on that edge toggles the four corners of a square in
those two coordinates. At least one of $ABC, ABD, ACD$
lies outside this square, since the remaining coordinate
has both values across those three classes. Hence some
proper nonempty $BCD$ pattern in $A$ remains odd
after layer five.

At layer six, an edge from the empty class to either
$BCD$ wire would spend all three crossings of $B,C,D$.
Every wire of that surviving odd proper pattern would
then need a mate with the same $BCD$ pattern. There
are none with that pattern outside $A$, so this is
impossible. The odd empty class must again cross into
$A$, exhausting its budget. The same two $BCD$
wires must again pair with each other. This comparator
is real-real in three views and cannot come from padding
idle wires. It repeats the comparison in layer five and
cannot be effective in layer six, giving a contradiction.

The membership profile closes **65 of 411** four-layer
count witnesses and **15 of 254** alternative crown
witnesses. These are 80 fixed four-layer prefixes across
76 two-layer starts. The checker replays the profile
once using the independent two-matching search with free
routing, then recognizes it by the routed supports.

At each of the 80 prefixes, keep its third fixed. Fix
the fourth matching on every edge that is effective
in any of the four views or has differing routing
among its crossing views. Any other chosen edge either
preserves or exchanges its two membership words, so it
preserves all class populations and comparison counts.
This transfers the obstruction to every legal fourth
with the same projection. The 80 families have distinct
fixed thirds within their respective starts. Counting
before applying other fourth screens gives **953,485
size-eight fourths** and **33,095 perfect fourths**.
The largest family is on the alternative crown prefix
at `n18-r0315`, with 83,345 size-eight and 3,115
perfect fourths. No whole two-layer start is excluded
by this census.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/repeated_pair_obstruction.py
~~~

#### Transporting the repeated-pair obstruction across thirds

Fix the four signed placements at cut two. Keep the
seed third's projection on edges that are effective in
a view or that have conflicting deterministic orders
among the views. Each of the other chosen edges acts as
one common swap or identity. Undoing the seed's such
swaps and applying those of the new third gives the same
four signed column arrays up to one common permutation.

Pull the required fourth projection through that
permutation. When a mapped edge reverses orientation,
its two outgoing columns are exchanged in every view.
This preserves the comparison count and the multiset of
membership words. The nonredundancy of the physical
fourth must still be checked on the new third. The two
endpoint columns come directly from their cut-two
columns and third-layer mates. Cache the fourth count by
the resulting mate graph after removing the required
edges' endpoints. Count perfect matchings on that graph,
and separately count them after specifying the two idle
wires of a size-eight fourth.

The 80 third families from the two archives have
disjoint projections within each start. The census
covers 426,976 size-eight thirds and 18,542 perfect
thirds across 76 starts. These are compatible labelled
thirds for the obstruction, with the following numbers
of excluded legal third–fourth pairs before the earlier
screens.

| Third size | Fourth size eight | Fourth size nine |
| --- | ---: | ---: |
| 8 | 6,563,680,717 | 301,123,855 |
| 9 | 313,338,577 | 13,643,599 |

Direct binary replay agreed with the cut-three transport
on 64 sampled thirds. Direct restriction of 783 of their
transported fourths recovered the four tight supports.
For the fixed count-witness thirds of `n18-r0293` and
`n18-r0331`, explicit fourth enumeration after the
single-sentinel and normalized nine-real count scopes
and the tight three-view lookup retains 1,973 and 3,853
of the size-eight and size-nine fourths in the original
families. The four-view lemma excludes those 5,826
fourths. On the fixed crown-witness thirds for
`n18-r0315` and `n18-r0366`, the earlier scopes
already exclude their whole original families.
The census leaves every two-layer start open.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/repeated_pair_obstruction.py --transport
~~~

#### Transferring the type proof between starts

The repeated-pair proof only needs four effective
comparison counts of three at cut four. An upper bound
of three in all four views suffices. If a view is below
three, it violates the six-layer preparation bound
$C_6(9)=3$. Otherwise all four are tight and the
repeated-pair proof applies. Counting every real-real
comparison gives a structural upper bound, so this form
uses just the low, real and high entries of each wire's
four-view column.

Assign a four-bit sign choice to every first pair of
another start. These choices determine the type columns
at cut one. Each second comparison emits two columns
and charges the views in which both entries are real.
An idle second port emits its original column. Process
the first pairs in their contracted path or cycle order
and discard a partial assignment as soon as its
emissions or charges exceed the seed totals. A match
gives the seed's cut-two type population and structural
counts in another two-layer image.

Relabel the seed third to the new type columns and
update the relabelling after each reversed comparator
by exchanging its two outgoing labels. Do the same for
the fourth. Every real-real comparison count and the
final membership population are preserved under this
transport. Removing globally redundant comparisons
preserves the restricted images. The checker directly
replays the four restrictions after removing those
comparisons. It tries up to 128 relabellings within
equal type classes to retain dense middle matchings.

| Seed | Starts with a checked exclusion | Both middle matchings have size at least eight |
| --- | ---: | ---: |
| `n18-r0293` count witness | 47 | 47 |
| `n18-r0331` count witness | 204 | 189 |
| `n18-r0315` crown witness | 317 | 315 |
| `n18-r0366` crown witness | 9 | 9 |
| Distinct starts in the union | 333 | 326 |

Of the 326 starts with a checked dense lift, 85 have
one that passes the existing single-sentinel depth and
normalized nine-real count scopes. Eighteen also pass
the tight nine-real three-view lookup. The four-view
lemma excludes those continuations. Each checked lift
fixes a third and fourth, so the other matchings at
those starts are still proof obligations.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/repeated_pair_cross_start.py --earlier
~~~

#### Exact ten-wire preparation at equality

The lower bound $C_5(10)ge9$ is sharp. An explicit
ten-wire preparation of nine comparisons with a five-layer
tail sorts all 1,024 binary inputs. This gives the upper
bound with unrestricted preparation layers.

Any nine-comparison preparation admitting a five-layer
tail allows at most two visits for each signed singleton
path, by $C_5(9)=7$. The component recursion gives 4,260
images at this path limit. Signed deletion excludes 79
by the nine-wire count and another 4,144 by checked
inclusion in the nine-wire equality refutations. Exact
replay excludes 19 of the 37 remaining images. The
other **18** give the allowable ten-wire equality images
up to signed equivalence. The equivalence searches in
this test have enough budget to cover the entire finite
permutation tree.

Pinning four independent ports of the two crowns leaves
ten reals and five preparation comparisons. Through the
fifth matching, this view must reach nine comparisons.
At equality its image must appear in the ten-wire
catalogue. This test excludes **22** of the alternative
continuations after all their ten-wire comparison counts
pass. Seventeen of the 22 also meet the earlier normalized
nine-wire fifth counts. Here the ten-wire test refutes
the recorded five-layer continuation.
[Alternative and joint-matching verifier](crown_alternative_continuations.py) · [Ten-wire equality checker](ten_wire_equality.py)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 -X faulthandler d18-search/crown_alternative_continuations.py --ten --sixth --replay-cache /tmp/green-crown-replays
python3 -X faulthandler d18-search/crown_alternative_continuations.py --joint --replay-cache /tmp/green-crown-replays
~~~

### Extremal destinations can prevent signed prefix shortening

On $r$ free inputs, a preparation of depth $h$ has at least
$\lceil r/2^h\rceil$ possible destinations for a lone maximum,
and the same lower bound holds for a lone minimum. Each destination
can be reached from at most $2^h$ input wires. Relabeling the outputs
preserves the counts. An image containing the image of a depth-$h$
preparation has to meet both lower bounds.

Call each first-layer pair's ports low and high. After a perfect
first layer, the nine low ports are exactly the possible destinations
for a lone minimum. The nine high ports play the same role for a lone
maximum. A second comparison of two low ports merges two minimum
destinations, and a comparison of two high ports merges two maximum
destinations. A comparison of opposite roles preserves both counts.
The two landing sets are disjoint and stay disjoint after any matching.

When the second layer merges both kinds, each set has size at most
eight. Pair wires within both sets in each of the next three layers,
then pair any still unused wires to make a perfect matching. The two
sets have size at most four, two, and one at cuts three, four, and
five. Deleting a single low sentinel preserves the routes of the lone
maximum on each surviving input, as it always wins its comparisons.
Deleting a high sentinel gives the same result for the lone minimum.
The retained extrema therefore have at most $8,4,2,1$ destinations
at cuts two through five. The corresponding lower bounds for a
seventeen-wire preparation of depths one through four are $9,5,3,2$.
At each cut, the restriction's image cannot contain the image of a
preparation one layer shorter, under any fixed relabeling.

There are **363** starts with both kinds of second comparison,
including **199 of the 234** whose joint cut-four fan-in capacity is
below four. For each of the 363, the archive gives one common choice
of layers three through five. The checker verifies the destination
bounds for all 36 signed singleton choices, fewer than four omissions
at cut four, and the existing three- and seven-comparison requirements
on every first-two-blind nine-real view at cuts four and five. The
witnesses are preparation prefixes. Their existence rules out a general
image-inclusion shortcut at any one of these cuts based on the two
comparison counts and the low joint fan-in alone.
[Checker](extreme_image_barrier.py) · [Witness archive](results/extreme-image-barrier.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/extreme_image_barrier.py
~~~

### Which preparation counts reach the third layer

Let $B_d(r)$ be a proved lower bound on the preparation count
$C_d(r)$ for a suffix of depth $d$. In a signed restriction to
$r$ reals at cut three, let $g$ count the effective comparisons
already used and let $k$ count those retained in the fourth
layer. The six-layer bound requires $g+k\ge B_6(r)$. The
five-layer bound alone requires

$$
g+k\ \ge\ B_5(r)-\lfloor r/2\rfloor.
$$

The subtraction permits a largest possible fifth matching.
For $r\ge11$, even raising $B_5(r)$ from $2r-10$ to $2r-9$
would give $B_5(r)-\lfloor r/2\rfloor\le B_6(r)=2r-14$.
Thus tightening the eleven-wire five-layer bound by one
cannot add a count scope on the fourth by itself. It can add
one when the projected fifth has a stricter capacity, or
when several restrictions constrain the same fifth. The
twelve-comparison eleven-wire pilot was stopped during its
partial cover. The proved interval $12\le C_5(11)\le13$
still applies.

There is a stronger seven-layer bound that uses saturation.
For even $r$, suppose $C_d(r)\ge q+r/2$ and
$C_d(r-1)\ge q+r/2-2$. In a preparation with $q$
comparisons followed by $d+1$ sorting layers, the first
of those layers must be perfect. If a prep wire occurs
twice, start a signed sentinel on that wire and choose its
sign so it stays there after its first comparison. It meets
at least two preparation gates and one gate of the perfect
layer. Removing it leaves at most $q+r/2-3$ comparisons
before $d$ sorting layers on $r-1$ reals, a contradiction.
Consequently all $q$ preparation comparisons are disjoint.
In particular, $C_7(14)\ge7$, with disjoint preparation
comparisons at equality, by $C_6(14)\ge14$ and
$C_6(13)\ge12$.

At width fifteen the ordinary count gives $C_7(15)\ge9$,
since $C_6(15)\ge16$ and one layer has at most seven
comparisons. Suppose exactly nine preparation comparisons
suffice. The first of the seven sorting layers has size
seven. Since $C_6(14)\ge14$, every signed singleton can
meet at most two comparisons in the combined nine-gate
preparation and seven-gate layer. Any path that has met
two preparation comparisons therefore stays on its second
output wire, which must be the unique idle wire in that
layer.

The first preparation gate to reuse a wire creates such a
path. Until then, the gates are disjoint and each used
wire can be reached by a singleton of one sign. The gate
can use one fresh input or two used inputs of the same
sign. Opposite signs would create two paths with distinct
terminal wires. In the one-fresh case both outputs can be
reached by singletons. In the same-sign case only the
terminal wire can be reached and the other output is
unreachable. Every later gate must avoid all reachable
used wires. The sole unreachable used wire can compare
once with a fresh wire, which makes both outputs reachable
again. All other comparisons are disjoint from these
gates and from each other.

The component with a repeated wire thus has at most
two gates on three wires, three on four, or four on five.
The first two shapes fit at most eight gates on fifteen
wires after adding disjoint pairs. To reach nine, the
five-wire shape must use two disjoint gates, a comparison
of their same-sign outputs, and a comparison of the
unreachable output with a fresh wire. Place a singleton
in the original pair supplying the terminal side of the
merge. It removes that original comparison and the
merge. The other original comparison still shares a track
with the comparison to the fresh wire. They both remain
effective because the fresh input is independent.
This gives a seven-comparison preparation with a repeated
wire on fourteen reals, contrary to the equality condition.
The resulting bound and the two-comparison recurrence give

$$
C_7(15)\ge10,\qquad C_7(r)\ge 2r-20\quad(r\ge15).
$$

To measure the reach before choosing the third, every
restriction to $r$ reals loses at most $18-r$ comparisons
in each of the first two layers. All surviving second-layer
comparisons join different first pairs, so they are effective
on the restricted image. Thus at cut two there are at least
$2r-27+|L_2|$ effective comparisons. The new bound is
already satisfied when $|L_2|\ge7$, which covers 410
of the 411 starts. In the sole remaining start, each
relevant signed restriction requires one effective
third comparison. Its forbidden graph consists of the
active edges that miss that restriction, and each such
graph has maximum matching size at most six. The full
audit therefore excludes zero thirds of sizes seven,
eight and nine. It rejects 2,848 labelled size-six thirds
of `n18-r0410`. Existing augmentation rules account
for 2,846. The two remaining labelled thirds form one
cut-two symmetry class under the checked relabellings.
[Full-cover checker](seven_layer_preparation.py)

~~~sh
PYTHONPATH=d18-search:thin-layers:thin-layers/hand \
  python3 d18-search/seven_layer_preparation.py
~~~

#### The thirteen-wire saturation bound

The eleven- and twelve-wire preparation bounds give a smaller
base for the seven-layer recurrence. At twelve wires,
$C_6(12)\ge10$ and $C_6(11)\ge8$. The even-width saturation
argument forces every four-comparison preparation for seven
layers to use disjoint pairs.

At thirteen wires, $C_6(13)\ge12$ forces a six-comparison
preparation to be followed by a six-comparison sorting layer.
Any signed singleton that meets three comparisons in those
twelve gates leaves at most nine preparation gates for a
six-layer suffix on twelve wires. Thus any singleton that
meets two preparation comparisons must land on the sole
idle wire of the next layer. No later preparation gate can
touch that wire.

Consider the first preparation gate that reuses a wire.
Earlier gates are disjoint. Each used wire can be reached
by a singleton of one sign. Joining two used wires of
opposite signs would send two singletons to different
outputs on their second comparisons. The gate can instead
join a used wire to a fresh wire or join two used wires
reachable by the same sign.

Either way, it sends a singleton to the sole permitted
landing wire. All later gates must avoid every used wire
reachable by any singleton. Meeting a previously used
singleton would require another landing on that same wire,
which is already unavailable. In the used-to-fresh case
both outputs are reachable. In the same-sign case one
output is unreachable and can compare once with a fresh
wire, after which both outputs are reachable. Every other
gate is disjoint from the repeated component.

The resulting repeated component has two gates on three
wires, three on four, or four on five. In the five-wire
case put a singleton on the first pair that leads to the
sole landing wire. It removes two gates and leaves a
repeated wire in a four-comparison preparation on twelve
reals. This violates the even-width equality condition.
Six disjoint comparisons would fit in one layer, contrary
to $D(13)\ge9$.

That leaves two signed images. Completing the three-wire
component with four independent pairs gives 1,620 binary
states. Completing the four-wire component with three
independent pairs gives 1,728. The existing preparation
scopes leave 7,188 and 6,516 fourth matching classes. The
checked narrow catalogue join leaves zero in both cases.
The check stops at the fourth matching.
[Thirteen-wire replay](saturated_seven_layer.py)

Consequently $C_7(13)\ge7$. For every $r\ge14$, monotonicity
gives $D(r)\ge D(13)>8$. The two-comparison sentinel recurrence
now yields

$$
C_7(r)\ge 2r-19\qquad(r\ge13).
$$

At cut two on eighteen wires, a restriction to $r$ reals
retains at least $2r-27+|L_2|$ preparation comparisons.
The bound can therefore require third comparisons in the
31 starts with at most seven second comparisons. A signed
view retaining $g$ comparisons excludes every third with
at most $2r-20-g$ effective comparisons on that view.
The checker counts these families with the same budgeted
matching graph used for singleton exclusions.

| Third size | Classes excluded by the bound | Starts with exclusions |
| --- | ---: | ---: |
| 7 | 1,262,582 | 31 |
| 8 | 577,470 | 19 |
| 9 | 4,099 | 5 |

Sizes seven and eight use the static idle and one-to-two
augmentation rules. These counts can overlap other proof
families. On the already-filtered size-six frontier at
`n18-r0410`, the new bound removes 54 of 1,565 classes,
leaving 1,511. All 54 have direct three-layer restriction
witnesses. Independent explicit matching enumeration
also gives the 2,691 perfect-third exclusions at that
start.
[Full-cover census and size-six residual](results/thirteen-wire-preparation-census.json.gz)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
census=$(mktemp)
python3 d18-search/saturated_seven_layer.py --size 7 --size 8 --size 9 \
  --frontier d18-search/results/r0410-size-six-single-effect-residual.json.gz \
  --output "$census"
~~~

#### Packing disjoint signed singleton paths

Consider a preparation with $g$ comparisons on $r$ reals,
followed by a matching of size $k$ and a sorting suffix of
depth $d$. Choose $t$ signed singleton paths that each meet
two preparation comparisons, with disjoint comparison
sets. Let $T$ be their landing wires. If all wires of $T$
compare to wires outside $T$ in the next matching, the
singleton paths extend through distinct comparisons. Fixing
all $t$ inputs simultaneously removes all $3t$ comparisons
and leaves a sorter with $g+k-3t$ preparation comparisons
on $r-t$ reals.

Thus whenever a checked preparation bound satisfies
$C_d(r-t)>g+k-3t$, the next matching must leave a wire
of $T$ idle or contain an edge within $T$. Disjointness
lets the signed singleton paths run together, even when
they use different signs. The argument applies to every
matching size and to any available preparation bound.

To join the landing-set constraints, choose one with few
possible witnesses. Branch by marking a free wire of the
set idle or taking a free pair within it. The chosen
action satisfies every other set it witnesses. Memoize by
the free wires, number of idles left and remaining sets.
Once all sets are satisfied, any pairing of the remaining
nonidle wires completes the test. This allows all pairs
in the residual and gives a necessary condition for the
legal matching. It can refute a preparation without
enumerating full matchings.

For seven remaining layers the next matching is followed
by a six-layer suffix, so the test reuses the existing
$C_6$ bounds. On thirteen wires after seven comparisons,
a next matching of size five must leave every two-hit
landing idle. A size-six matching must leave one landing
idle or join the two landings for each pair of disjoint
two-hit paths. The same argument constrains three disjoint
paths for a perfect next matching on fourteen wires after
nine preparation comparisons.

| Real wires | First comparisons | Second comparisons | Shapes excluded | Shapes checked |
| --- | ---: | ---: | ---: | ---: |
| 13 | 4 | 3 | 20 | 64 |
| 13 | 5 | 2 | 1 | 20 |
| 13 | 6 | 1 | 0 | 3 |
| 14 | 5 | 4 | 77 | 220 |
| 15 | 6 | 5 | 320 | 601 |

The cut-two census checks signed restrictions and shares
the proof for equal alternating component signatures. A
refuted preparation requires the ambient third to make at
least one effective comparison on that restriction.
The count uses the same matching graph as the preparation
bound. An independent enumeration of 600 small matching
joins agrees with the memoized search. Direct restriction
checks in a thirteen-wire control remove six comparisons
in all 3,644 tested pairs of paths with distinct next
comparisons.
[Path packing checker](sentinel_path_packing.py)

The complete census checks all 411 two-layer starts.
It reuses the 14,873 checked preparation shapes, of
which the path rule excludes 4,969.

| Third size | Classes excluded by path packing | Starts with exclusions |
| --- | ---: | ---: |
| 7 | 2,741,194 | 200 |
| 8 | 677,406 | 115 |
| 9 | 2,571 | 21 |

Sizes seven and eight use the static idle and one-to-two
augmentation rules. The classes in this census can also
have earlier refutations. At starts with eight comparisons
in the second layer, path packing excludes size-seven
classes at 169 starts and perfect thirds at 14.
[Full path packing census](results/sentinel-path-packing-census.json.gz)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
census=$(mktemp)
python3 d18-search/sentinel_path_packing.py --output "$census"
~~~

#### A stronger bound for two-layer preparations

Sixty-two of the 64 thirteen-wire four-by-three
preparations close with narrow catalogues, signed
inclusions and the six- and five-layer D(17) image
banks. The last two use symmetries checked on the
13 real wires. Extending those permutations by the
identity on the padding reduces their late fourth
frontiers from 960 and 1,994 candidates to 17 and
65 representatives. The next matching leaves eight
fifths on each representative frontier. All of those
images reduce by signed inclusion to three exact
five-layer refutations on 225, 190 and 190 states.

These proofs also cover the other two-layer splits
of seven comparisons on 13 wires. If the first layer
has $a<3$ comparisons, at most $2a$ second comparisons
share a wire with it. At least $3-a$ second comparisons
can move to the first layer, giving a three-by-four
preparation. The archive checks all canonical shapes
with first layer sizes three through six.

| First comparisons | Second comparisons | Shapes closed |
| --- | ---: | ---: |
| 3 | 4 | 48 |
| 4 | 3 | 64 |
| 5 | 2 | 20 |
| 6 | 1 | 3 |

The archive uses 40 direct replays, 72 signed image
transfers and 23 path packing refutations. The previous
comparison bound already excludes preparations using at
most six comparisons on 13 wires.
[Thirteen-wire preparation proof archive](results/thirteen-wire-four-three-proofs.json.gz)

Write $C_{7,2}(r)$ for the preparation comparison
minimum with at most two preparation layers and a
seven-layer sorting suffix. If all preparation gates
are disjoint, they fit in one layer, contradicting
$D(r)\ge D(13)>8$ for $r\ge13$. Otherwise a wire is
used in both preparation layers. A signed singleton
on that wire can stay there after the first gate and
meet the second. Removing it loses two comparisons
and preserves the two-layer preparation. Induction
from $C_{7,2}(13)\ge8$ gives

$$
C_{7,2}(r)\ge 2r-18\qquad(r\ge13).
$$

A signed cut-two restriction retaining $2r-19$
comparisons now requires an effective third comparison.
This reaches the equality count for starts with eight
second-layer comparisons. The checker activates the
recurrence after replaying the complete 135-shape
thirteen-wire base.

The combined compact proofs and two-layer bound give
the following exact increases over the earlier general
preparation count and path packing rules.

| Start | Size seven | Size eight | Perfect thirds |
| --- | ---: | ---: | ---: |
| `n18-r0197` | 137,153 | 32,555 | 192 |
| `n18-r0404` | 171,747 | 205,829 | 3,547 |
| `n18-r0410` | 5,073 | 13,369 | 412 |

[Incremental control counts](results/thirteen-two-layer-bound-controls.json.gz)

The full census checks all 411 starts at each of the three
third sizes. It also rechecks the inventory of 1,511
unresolved size-six thirds of `n18-r0410`, which all pass
the new bound.

| Third size | Additional classes excluded | Starts with exclusions |
| --- | ---: | ---: |
| Seven | 13,938,165 | 237 |
| Eight | 7,187,986 | 144 |
| Nine | 48,096 | 42 |

[Full two-layer bound census](results/thirteen-two-layer-bound-census.json.gz)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
census=$(mktemp)
python3 d18-search/sentinel_path_packing.py --compact-increment \
  --compact-proof d18-search/results/thirteen-wire-four-three-proofs.json.gz \
  --output "$census"
~~~

#### Seven comparisons in arbitrary preparation layers

For a seven-comparison preparation on 13 wires, the
first of the seven sorting layers must have five or six
effective comparisons by $C_6(13)\ge12$. A signed
singleton meeting four preparation gates would leave
three comparisons on 12 wires, violating $C_7(12)\ge4$.
If it meets three, the four remaining gates on 12 wires
have to be disjoint by the equality condition.

With a three-hit path, the next layer must have size
six. A size-five layer leaves too few comparisons upon
deleting that singleton, by $C_6(12)\ge10$. A size-six
layer must leave its landing wire idle for the same
reason. All three-hit paths must therefore have the
same landing wire. Deleting disjoint three- and two-hit
paths would leave at most seven comparisons on 11 reals
if the two-hit wire were matched. This violates
$C_6(11)\ge8$, so the two paths would require distinct
idle wires in a size-six matching.

The first three tests persist when appending gates.
A four-hit path still has at least four hits. A
three-hit path that moves in a later comparison
becomes a four-hit path. If it stays at its landing,
reused tracks left by its deletion remain reused.
Distinct three-hit landings likewise stay distinct
unless a path gains a fourth hit.

Build the preparation images by connected components
of the comparator graph. Deleting the last gate of a
component leaves either a smaller connected preparation
or a product of two components. In the first case
extend the smaller image by an effective comparison.
In the second case take the Cartesian product and
compare one wire from each component. A connected
component with $g$ comparisons uses at most $g+1$
wires. Store the image and its actual comparator
sequence together, with one representative per checked
wire permutation. Independent components commute, so
their representatives can be combined without tracing
their interleavings.

The resulting product cover has 748 preparations.
The two-layer bound handles 103, three-hit tests
handle 125 and the matching conditions handle 195.
That leaves 325 image classes. The remaining check
reuses signed images with proved comparison bounds
on 11, 12 and 13 wires. For an image still needing a
direct replay, a size-five next layer must leave
every two-hit landing idle. For size six, choose the
single idle wire. Each two-hit pair clause disjoint
from it forces its internal edge. Complete the
matching on the remaining free wires and apply the
existing narrow catalogues.
[Component cover checker](seven_gate_preparation.py)

The proof archive verifies 169 signed image inclusions
and 63 direct replays. Signed inclusion then covers all
325 residual classes using those checked images. The
thirteen-wire base now gives $C_7(13)\ge8$ with an
unrestricted preparation. The two-comparison sentinel
recurrence raises the general bound to

$$
C_7(r)\ge2r-18\qquad(r\ge13).
$$

This bound applies after the third matching even if
the restricted preparation needs more than two layers.
The incremental census compares against the earlier
general count, the two-layer bound and path packing.
[Arbitrary preparation proof archive](results/thirteen-wire-seven-comparison-proof.json.gz)

| Start | Additional size-seven classes | Additional size-eight classes | Additional perfect thirds |
| --- | ---: | ---: | ---: |
| `n18-r0404` | 990,821 | 1,953,535 | 56,836 |
| `n18-r0410` | 978,869 | 2,365,760 | 78,928 |

[Incremental control counts](results/thirteen-general-bound-controls.json.gz)

The end-to-end replay verifies the full preparation proof
and checks all 31 starts with at most seven second-layer
comparisons. At starts with eight or nine second-layer
comparisons the cut-two lower bound already gives every
scope due to the new minimum. The additional counts below
are beyond the two-layer results above.

| Third size | Additional classes excluded | Starts with exclusions |
| --- | ---: | ---: |
| Seven | 26,134,984 | 31 |
| Eight | 29,636,570 | 31 |
| Nine | 482,528 | 19 |

[Full unrestricted bound census](results/thirteen-general-bound-census.json.gz)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
census=$(mktemp)
python3 d18-search/seven_gate_preparation.py \
  --proof d18-search/results/thirteen-wire-seven-comparison-proof.json.gz \
  --compact-proof d18-search/results/thirteen-wire-four-three-proofs.json.gz \
  --size 7 --size 8 --size 9 --output "$census"
~~~

#### Moving terminal comparisons into the next layer

After any signed restriction, list the effective
preparation comparisons in track order. A comparison
is terminal if no later preparation comparison uses
either track. Terminal comparisons are disjoint and
can commute to the end of the preparation. Let $g$ be
the number of preparation comparisons on $r$ reals
and let $B_d(r)$ be a lower bound on the comparisons
needed before a sorting suffix of depth $d$.

If the first suffix matching leaves both ends of
several terminal comparisons free, commute those
comparisons into that matching. The resulting
preparation still has a suffix of depth at most $d$.
Thus at most $g-B_d(r)$ terminal comparisons can be
disjoint from the effective first suffix matching.
An ordered or fixed comparison in that matching
contributes only an output relabelling and can be
removed before the move. For every set of
$g-B_d(r)+1$ terminal comparisons, add a scope
requiring one effective next comparison incident
with their endpoints.

For a perfect second layer on 18 wires, every signed
restriction to 13 reals keeps at least four
comparisons in each of the first two layers. Equality
at $C_7(13)\ge8$ therefore has the same layer counts
in every start. A third with no effective comparison
on such a restriction leaves that four-by-four image
for the seven-layer suffix. The 113 perfect-second
starts have 202,186 normalized signed placements of
this form. Their alternating signatures use all 130
four-by-four shapes. The signature identifies the
first-layer pair orientations and the undirected
second matching. Reversing a second comparison merely
relabels its outputs.

The terminal scopes at equality require the next
matching to meet every terminal preparation
comparison. The check also applies the scopes of
smaller signed restrictions and the independent
six-layer preparation count. The sharp eleven-wire
sorter at $C_7(11)=3$ satisfies the scopes with its
first matching placed wholly in one layer or split
across two layers.

On the four-by-four shape with second matching
`0–2 1–3 8–9 10–11`, the terminal scopes reduce
the labelled next matchings from 148,240 to 122,660
after the signed six-layer count scopes. The narrow
catalogue replay leaves 5,553 cases at cut five. The
three other controls leave 1,807, 50 and 71 cut-five
cases.
[Four-by-four checker](four_four_preparation.py) · [Terminal-scope controls](results/four-four-terminal-controls.json.gz)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/four_four_preparation.py --placement-census
~~~

#### Which thirds can leave an equality preparation

For a signed restriction of a perfect-second start
to $18-t$ reals that loses exactly $2t$ comparisons
at cut two, the sentinels use distinct comparisons
in each layer. A real output after the second layer
can then be expressed in the surviving first-layer
outputs. It keeps its original AND or OR, or becomes
one input after its partner is fixed. The projection
of the original cut-one image to those surviving
first-layer outputs is unchanged. An intact first
pair admits $00,01,11$, and the one surviving
output of a cut pair admits both bits independently
of other pairs.

Suppose two originally unordered outputs now obey
$F\le G$. Either $F$ was an OR shortened by a low
sentinel or $G$ was an AND shortened by a high
sentinel. Otherwise the original $F$ is at most
its shortened expression, and the original $G$ is
at least its shortened expression. The claimed
order would already hold on the original image.

In the first case the single input of $F$ must be
the lower output of an intact first pair, and $G$
must use the upper output of that pair. The
shortened input occurs on just one real wire after
the second layer. If it were a free singleton or
an upper output, it could be one with all the
inputs of $G$ zero. The second case gives the
dual condition. Each newly ordered edge can thus
be assigned to an intact first pair with its lower
output compared to a low sentinel or its upper
output compared to a high sentinel.

Two edges in a matching cannot use the same
assigned first pair. If only one output of that
pair was shortened, the edges would share its real
landing. If both were shortened, the two real
landings are the only possible endpoints of the
edge. So if there are $h$ such intact first pairs,
a third of size $k$ has at least $k-t-h$ effective
comparisons. In particular $h\le t$. A perfect third
always retains an effective comparison in an
equality restriction to 14 or more reals.

At 13 reals the reach census first applies this
bound and then checks the exact ordered real edges.
All active third edges of the 113 starts are
originally unordered. Potential zero-effect scopes
occur at 79 starts for size seven, 42 for size eight
and 12 for size nine. A complete four-by-four
proof could reach only 9,420 of the 287,657,618
perfect-third classes at perfect-second starts
by zero-effect projection. The count uses nine
shapes and precedes other independent exclusions.
[Projection reach census](results/four-four-projection-reach.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/four_four_preparation.py --projection-reach
~~~

### Switching two occupied third comparisons

Let $X$ be the image before a matching and let $W$ be four
wires occupied by two of its comparisons. For each Boolean
word on the other wires, form the fiber $F$ on $W$. A
pairing of $W$ gives two sums on each word of $F$, one
sum per pair. Each sum determines the sorted output on its
pair. Suppose a replacement pairing uses two nonredundant
comparisons and there is a fixed correspondence of its
pairs to the original pairs for which

$$
\{\text{replacement sums on }F\}
\subseteq \{\text{original sums on }F\}
\quad\text{for every fiber }F .
$$

Map the smaller and larger endpoints of each replacement
pair to the corresponding endpoints of its original pair.
For each input to the new matching there is an input with
the same exterior word giving the corresponding output of
the old matching. All other comparisons in the matching
act only on that exterior word. Thus the full new image
is contained in the old image under the same permutation,
independently of the other comparisons in the matching.

Strictness follows if fewer ordered pairs of sums occur
over the union of the fibers. This union gives the
projection of the full post-matching image onto $W$, and
exterior comparisons cannot change that projection. A
completing suffix for the original image also sorts the
relabeled new image. Push that permutation through the
suffix, reversing the labels of the two outputs whenever
a carried comparator has reversed orientation. The resulting
standard network fixes the sorted Boolean chain, which
forces the final permutation to fix the chain term by term.

Choose a completion with a maximum-size third and, among
those, one with minimum cut-three image cardinality. Its
third cannot contain a pair of comparisons with a strict
switch. This choice also permits the earlier third-layer
augmentations, which increase the size of the third.
The same image argument works with any fixed number of
occupied comparisons by using a tuple of sums.

For example, call wires $0,1,3,4$ of `n18-r0410`
$a,b,c,d$. The original pairs are $(a,d),(b,c)$ and
the replacement pairs are $(a,c),(b,d)$ in that order.
There are four distinct fibers. They have only the zero
word, have $a$ free with the other bits zero, have $c,d$
free with $a=b=0$, or satisfy $b\wedge d\le c$ with $a$
free. The two pairings give identical sum sets for the
first three fibers. The last gives all nine original sums
because all values of $b+c$ can be realized with $b\le c$.
The replacement misses only $(0,2)$, which would
require $a=c=0$ and $b=d=1$. The largest fiber contains
the others, so the switch is strict.

Across the 411 starts, the four-wire test certifies 2,056
forbidden pairs of comparisons in 142 starts. Its marginal
effect after the prior augmentation and one-layer replacement
rules is as follows.

| Third comparisons | Labelled before switches | Labelled after switches | Excluded |
| ---: | ---: | ---: | ---: |
| 8 | 30,903,471,868 | 30,367,882,304 | 535,589,564 |
| 9 | 4,838,237,579 | 4,727,104,768 | 111,132,811 |

On the full cover, the perfect candidates fall from
2,019,737,069 to 1,954,564,814 classes under cut-two symmetry,
a 3.23% reduction. The audit verifies that both the active
graph and the switch bans are invariant. A matching fixed by
a symmetry is a cover by disjoint edge orbits. Counting
these covers and averaging over the group gives the class
counts. This stage precedes any sharing of suffix obligations
between cut-three images.

Every start retains perfect candidates. In this census each
strict switch uses a wire left idle by layer two. The 113
starts with perfect second matchings therefore have no bans.
The four-wire audit and a six-wire pilot also give zero
strict switches on `n18-r0381`.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/dense_third_switches.py --after-replacements --perfect-orbits
~~~

### Transferring families of perfect thirds to earlier starts

Take two second-layer comparisons on four wires. A perfect
third matching that pairs those four wires among themselves
has a closed component of layers two and three there. Test
new local second and third layers on the cut-one fibers of
these wires. If one permutation embeds all new fiber images
in the old ones, the local rewrite works for every perfect
third containing the two original comparisons. All other
comparisons of both layers act on the exterior. The checker
also verifies the inclusion on the full image and verifies
that the revised cut-two image is equivalent to its named
earlier cover case.

For example, `n18-r0169` has first pairs $0,1$ and $2,3$.
Its second compares $0$ with $3$ and $1$ with $2$. The
third pairs $0,1$ and $2,3$ sort the local four outputs.
Alternatively, compare $0$ with $2$ and $1$ with $3$ in
the second and compare $1$ with $2$ in the third. This
sorts the same four wires and has the cut-two image of
`n18-r0040` up to relabeling. The seven other third
comparisons can be arbitrary.

Choose the earliest start with a hypothetical completion.
Among completions there choose a maximum-size third with
minimum cut-three image. This order permits both earlier
transfers and the strict switches above. Every symmetry
translate of a direct transfer pattern can also be removed.
A completion containing it would give one containing the
direct pattern by cut-two symmetry. The full orbit count
uses these translated patterns.

The audit verifies 2,718 direct four-wire transfer patterns,
giving 4,948 after symmetry. These reduce 377 of the 411
starts and 106 of the 113 whose second layer is perfect.
The counts are exact at the indicated stages.

| Perfect thirds | Before switches | After switches | After earlier-start transfers |
| --- | ---: | ---: | ---: |
| Labelled | 4,838,237,579 | 4,727,104,768 | 4,489,413,666 |
| Cut-two symmetry classes | 2,019,737,069 | 1,954,564,814 | 1,905,004,280 |
| Cut-two symmetry classes with a perfect second | 287,657,618 | 287,657,618 | 277,781,768 |

For example, the four-wire stage sends 1,926 of the 4,917
perfect-third classes of `n18-r0169` to earlier starts.
A transfer is a dependency in the ordered cover. It can
lead to a still-open target, and the census precedes further
sharing by exact cut-three images. Individual start replays
can cover some of the same transfers. Every start in this
census retains perfect candidates.

The same construction can use six or eight wires in a closed
alternating cycle of the second and third matchings. For a
given second matching a third can extend two distinct
such patterns only if their supports are disjoint. Count
with the existing pair bans and subtract completions
containing each cycle pattern and no later pattern in a
fixed order. The same recursion counts each subtraction on
the remaining wires, carrying forward the pair bans
implied by the already selected edges. This avoids listing
all the remaining perfect thirds.

The six-wire audit covers all 113 perfect-second starts. It
finds 1,573 transfer patterns and removes 4,982,645 additional
labelled perfect thirds in 103 starts. Four of those starts
had no four-wire transfer. The two widths together reduce
110 of the 113 perfect-second starts. Dividing each start's
additional labelled reduction by its group order and rounding
up gives a guaranteed reduction of at least 778,955 further
full symmetry classes. Six-wire patterns are counted before
closing them under symmetry, so this is a lower bound.

Of the three perfect-second starts left untouched, the
eight-wire check finds 16 patterns in `n18-r0011` and 18
in `n18-r0048`. They account for another 10,176 labelled
perfect thirds and at least 128 symmetry classes. The
remaining start is `n18-r0000`, which is first in the
cover. Together the transfers reduce 383 of the 411
starts, including 112 of the 113 with perfect seconds.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/perfect_third_transfers.py --eight-unreached
~~~

#### Transferring a path with open endpoints

Take a set $S$ of wires closed under the second matching
and a partial third matching $P$ on $S$. Call the vertices
of $S$ unused by $P$ its open ports. Replace the second
comparisons on $S$ and replace $P$ by a matching $P'$ of
equal size. For each exterior assignment at cut one, check
that the new local output image embeds in the old image
under one wire permutation $\pi$ of $S$. The same $\pi$
must take the open ports of $P'$ to those of $P$.

Let $Q$ be the rest of any third matching containing $P$.
All its endpoints in $S$ are open ports. In the revised
third matching use $P'$ and the pairs of $Q$ carried back
through $\pi$. These comparisons remain disjoint. If a
carried comparison has its endpoint order reversed, swap
its output labels when carrying the image forward. The
local inclusion now persists after applying $Q$, since
the two remainders implement the same comparisons up to
that output relabelling. The same witness therefore
transfers every extension of $P$, including crossings
between $S$ and its exterior. The proof uses only the
local fiber inclusions and holds at arbitrary width.

On six wires in the D(18) cover, take three second-layer
comparisons and two local third comparisons. The two unused
wires may compare outward in the full third. For example,
on `n18-r0011` the pattern `10–12 14–16` transfers to
`n18-r0000`. The revised local third uses
`10–14 12–16`. The checker verifies the earlier cut-two
map, the local fiber inclusions, and a full matching
extension for every retained pattern.

The audit of all 113 perfect-second starts finds 1,800
direct patterns across 109 starts. After symmetry and
the closed four-wire transfers, 440 additional patterns
transfer 20,724,568 labelled perfect thirds in 7,483,853
cut-two symmetry classes. The previous six- and eight-wire
closed-cycle tests leave 20,667,134 of those labelled
transfers across 88 starts. At most 57,434 of the transferred
classes can intersect the earlier cycle exclusions. A class
that intersects must contribute at least one of the 57,434
labelled matchings removed by the cycle tests, because the
new family is invariant under cut-two symmetry.

The exact overlap audit generates a graph for each earlier
closed cycle, forcing its comparisons and leaving all legal
edges on the other wires. It joins those graphs with the
D(17) sparse-start graphs, expands each orbit once, and counts
the union before and after adding the open-port patterns.
This leaves **20,542,433 labelled perfect thirds in 7,416,127
symmetry classes** transferred beyond the previous cycle and
sparse-start rules. On `n18-r0011`, an independent matching
count gives 93,748 labels in 2,335 classes that survive both
previous tests.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/perfect_third_transfers.py --open-paths --after-sparse
~~~

#### Absorbing a first pair unused in the second layer

Let $u\le v$ be the cut-one values of a first-layer pair
whose wires are both idle in layer two. Suppose another
second comparator joins $x$, a first-layer minimum, with
$y$, a first-layer maximum. Take the family of thirds that
compare the maximum of $x,y$ with $v$. Replace the one
second comparison by the pairs $(x,v)$ and $(y,u)$, then
compare their maxima in the third. The dual construction
applies to a third comparing the minimum of $x,y$ with $u$.

On Boolean values the revised comparisons give, in the old
output positions up to a fixed permutation,

$$
a=x\land v,\qquad
b=(x\lor v)\land(y\lor u),\qquad
c=y\land u,\qquad
d=x\lor y\lor v.
$$

These outputs occur in the old image with the same exterior
word. If $d=0$, take all four old inputs zero. If $a=1$,
give the old second comparison inputs $1,1$. In the remaining
case $a=0,d=1$, give it inputs $0,1$. In both nonzero cases
give the isolated first pair values $c,b$. They are ordered
because $c=1$ implies $u=v=y=1$ and hence $b=1$. The
replacement inputs satisfy $x'\le x$ and $y'\ge y$, so the
first comparisons' other outputs can retain their original
values. The old two comparisons on these inputs give
$(a,b,c,d)$. The output permutation maps the two unoccupied
ports to the old unoccupied ports. The earlier open-port
argument carries every remaining third comparison with it.
The proof applies at any width and to any third size.

The same second replacement works when the third compares
the old minimum with $v$ and the old maximum with $u$
simultaneously. In the revised third, compare $x\land v$
with $y\lor u$, yielding $A\le B$, and compare $y\land u$
with $x\lor v$, yielding $C\le D$. We have $C\le B$ and
$A\le D$ as well. Use $x'=A$ and $y'=B$ as the old
second inputs, and give the isolated first pair $u'=C$ and
$v'=D$. This preserves the exterior because $A\le x$
and $B\ge y$. The old third then compares $(A,D)$
and $(B,C)$, giving those pairs in their required output
order. Thus two opposite-role contacts can also transfer
as a family.

At width eighteen, the checker finds 628 single-edge rules
in 70 starts. Each gives an independently checked transfer
to an earlier start with a perfect second layer. The rules
agree with exhaustive four-wire rewrites using one second
comparison and two second-idle wires. The census retains
the earlier idle-pair replacements, strict switches, closed
four-wire transfers and six-wire open-port transfers.

| Candidate family across the 70 affected starts | Before | After single contacts | After both rules |
| --- | ---: | ---: | ---: |
| Labelled size-eight thirds | 4,977,084,611 | 2,876,213,965 | 2,774,890,534 |
| Labelled perfect thirds | 764,997,148 | 413,326,582 | 394,281,207 |
| Perfect thirds up to cut-two symmetry | 151,329,804 | 88,253,882 | 85,820,177 |

For `n18-r0381`, its sixteen contacts all transfer to
`n18-r0169`. The perfect-third symmetry count falls from
1,581 to 421 after the single-contact rule and to 322 after
the two-contact rule. In a remaining perfect third, the two
contacts of the isolated pair must join opposite roles.
For each contact there are eight partners, and the two
partners must come from different diamonds. This leaves
48 possible partner choices for the isolated pair before
the other third comparisons are considered.

Four transferred source thirds recover
already checked suffix proofs. These transfers reuse earlier
proof obligations. The idle-orbit command below applies the two
isolated-pair rules before enumeration and gives 491 perfect
thirds up to symmetry. The count of 322 also applies the
earlier transfer rules in the native census.

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/perfect_third_transfers.py --isolated-pairs
python3 d18-search/dense_third_census.py --case n18-r0381 \
  --idle-orbit-frontier --size 9 --isolated-pairs --jobs 1
~~~

#### Transferring contacts with different diamonds

Take two independent four-wire diamonds and an isolated first
pair. On ten local wires each diamond has two lower and two
upper wires, with every lower wire below every upper wire.
Consider a third that connects the isolated pair's lower
wire to an upper wire of the first diamond and its upper
wire to a lower wire of the other diamond. The certificates
use one of the following extensions and give a replacement
with a perfect second layer.

| Extra third comparisons between the diamonds | Old local image size | New local image size |
| --- | ---: | ---: |
| One comparison from a lower wire of the first diamond to an upper wire of the second | 107 | 95 |
| One lower-to-lower and one upper-to-upper comparison | 96 | 83 |

The ten-wire certificates verify strict image inclusion and
map every open port to an open port. The other components
are independent, so the replacement and the port relabelling
transfer the whole family of third matchings. On the seven
cover starts containing the blocks, the checker verifies
896 patterns and counts **4,212 additional perfect-third
symmetry classes** after the earlier local transfer rules.
In `n18-r0381`, 89 of the 322 classes transfer to
`n18-r0162` or `n18-r0163`. These earlier suffix
obligations remain open.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/diamond_pair_transfers.py
~~~

### Using the D(17) sparse starts to constrain the fourth

Suppose the cut-three image contains a signed copy of a narrow image
prepared by two matchings of at most $a=r-9$ comparisons each,
where $11\le r\le14$. For a fourth matching, remove comparisons
involving a sentinel or an ordered pair of that image. Their action is
fixed routing and is disjoint from the retained comparisons. If the
projected fourth has at most $a$ effective comparisons, it supplies
a third preparation layer within the cap. Six sorting layers would
give a depth-nine narrow sorter, contradicting $T_3(r,a)\ge10$.
Thus every fourth matching must use at least $a+1$ unordered
pairs of that witness.

Let $g$ count the comparisons in the two narrow preparation
layers. The six-layer preparation lower bound $C_6(r)$ applies
to those comparisons and the effective projected fourth together.
Thus their fourth matching needs at least

$$
\max\{a+1, C_6(r)-g\}
$$

effective comparisons on the witness. In particular, two
two-comparison layers on eleven wires require at least four
effective fourth comparisons by $C_6(11)=8$. This can strengthen
the existing fourth scopes even when the same witness already
supplies a one-hit constraint.

On eight fixed size-eight thirds drawn from the eleven-wire
witness archive, the [exact fourth census](results/r0410-sparse-fourth-image-counts.json)
falls from 10,543,478 to 9,429,208 classes after adding these counts.
The reduction occurs on two of the eight thirds. The other six
already satisfy the new count throughout their baseline frontier.
Further restricting the same witnesses by one or two sentinels and
applying the six-layer comparison bounds, including the ten-wire
equality condition, leaves the counts identical on all eight controls.

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/sparse_fourth_image_counts.py --sample 8 \
  --images d18-search/results/r0410-size-eight-smallest-sparse-proof.json.gz
~~~

The cut-two projection rules discover whole families of thirds on
which the witness is present. A zero-comparison family requires only
fixed routing on the witness. A family with a partial third matching
first checks the image after the required comparisons. Further
effective comparisons can be put into spare second-layer slots
when they use only wires idle in that preparation layer. The result
is again a two-layer narrow image, carried forward to constrain the
fourth. The family census measures where such a constraint applies.

### A width bound for signed matching images

A signed slice taken directly at the cut can have a
preimage that depends on the retained values. The preceding
input-placement test therefore leaves open the possibility
of a direct signed slice containing a narrow comparator
image. The following bound applies to a target image made
of independent sorted pairs and free singletons.

Let $P$ be the order of all universal inequalities on the
image entering an active perfect matching on $2m$ wires.
Write $w$ for the width of $P$ and $h$ for its height.
Suppose the outgoing image contains a signed matching image
on $r$ real wires. Let $k$ be the number of perfect-matching
pairs with both outputs real. Then $k\ge r-m$, and each
of those pairs must also be a pair of the target image.
A comparator imposes its own output order, and independent
target coordinates would allow both orders. The $2k$
input wires of the full pairs form an antichain $A$
in $P$. Their endpoints within a pair are incomparable
by activity. An order between different pairs would
prevent the target from giving one whole pair ones and
the other zeros.

Each half-free pair has an endpoint incomparable to all
of $A$. For a free minimum output the maximum is fixed to
one. Setting the free minimum to one and $A$ to zero shows
that neither input endpoint is below $A$. Setting all
of $A$ to one and the free minimum to zero shows that at
most one input endpoint is above $A$. A free maximum is
dual. The endpoints incomparable to all of $A$ have width
at most $w-2k$ and height at most $h$. The half-free pairs
are disjoint, so

$$
2k\le w,\qquad r-2k\le h(w-2k).
$$

After any two standard matching layers the order has
height at most three. Group the cut-two outputs by their
second comparator or idle wire. Every group depends on at
most two first-layer blocks. A block is a first pair or
an idle wire, and it can occur in at most two groups.
Outputs of groups with disjoint blocks vary independently.
Each group shares a block with at most two other groups,
so a four-element chain must include both outputs of a
second comparator. A different group sharing just one
block cannot compare to both outputs. For another comparator,
its minimum is incomparable with the first minimum, by
fixing the shared block to ones and varying the other
inputs independently. Its maximum is likewise incomparable
with the first maximum using zeros. For an idle port with
the smaller first-pair output, compare it to the minimum
of the gate using the larger output. It can exceed that
minimum when its first pair is all ones and the gate's
external input is zero. It can be below the minimum
when the first pair is mixed and the external input is
one. The idle larger output is dual. If two second
comparators share both blocks, their four outputs belong
to a two-layer network on four wires. A four-element
chain would sort those four inputs up to a permutation.
Four comparisons cannot distinguish all 24 input orders.

When the second layer is perfect it supplies a partition
of $P$ into $m$ comparable pairs, so $w\le m$.
The inequalities give $r+4k\le3m$ and hence $5r\le7m$.
At width eighteen no such target has thirteen or more real
wires. This argument places no conditions on the signed
preimages at the cut.

### Signed pair products that exclude whole thirds

The eleven-wire bound $C_6(11)=8$ implies that a product
of two sorted pairs and seven free wires needs more than
seven sorting layers. With seven layers, its first layer
could add at most five comparisons, leaving a preparation
of at most seven comparisons before six sorting layers.
Thus a signed copy of this product at cut three excludes
the entire third. This uses the comparison bound on the
smaller image, with no fourth matching to choose.

For a perfect third on eighteen wires, a signed copy of
this product must take both outputs from exactly two
comparators. It takes one output from each of the other
seven. Encode a comparator output `00`, `01`, or `11`
by 0, 1, or 2. The two full coordinates admit all three
values. Each remaining coordinate must admit either
$\{0,1\}$ or $\{1,2\}$. The resulting box has
$3^2 2^7=1,152$ words. All these boxes contain the word
with every coordinate equal to 1. The checker branches on
the full coordinates and then on the two possible sides
of each remaining coordinate. It checks a signed fiber
directly for each successful box.

The analogous candidate with twelve reals and three pairs
reduces to the eleven-wire product by fixing one endpoint
of a sorted pair to its consistent extreme. The search only
needs the eleven-wire boxes for these two product shapes.

| Two-layer start | Active labelled perfect thirds | Cut-two symmetry classes | Classes excluded by a signed product |
| --- | ---: | ---: | ---: |
| `n18-r0410` | 13,745,325 | 2,291,535 | 12,055 |
| `n18-r0406` | 12,865,275 | 6,432,969 | 6,289 |
| `n18-r0169` | 11,589,764 | 4,917 | 0 |

An independent Burnside count verifies the size of each
complete matching census. Each exclusion has a signed
restriction that can be checked from its three layers.
These are direct closures within the active perfect-third
cover, before crediting any overlap with other reductions.
[Eleven-wire census checker](third_matching_products.py) ·
[n18-r0410 certificates](results/r0410-hard-matching-product-thirds.json.gz) ·
[n18-r0406 certificates](results/r0406-hard-matching-product-thirds.json.gz)

#### Carrying the exclusion back to cut two

For each word of the hard product choose a preimage
under its third matching. Their union $Y$ lies in the
cut-two image. Write $S$ for the unordered pairs on $Y$
and $P$ for the selected comparisons in $S$. Any third
that agrees on $P$ and selects no other edge in $S$
acts on $Y$ by the same effective comparisons followed by
fixed routing. This is independent of the third's size.
In the matching graph, retain $P$ and delete both the
other edges of $S$ and the other edges at endpoints of $P$.
All matchings in that graph extending $P$ are excluded.

Eighteen checked preimage supports cover 10,327 perfect
classes of `n18-r0410`. One checked support covers 1,300
perfect classes of `n18-r0406`. The two family unions
agree with the corresponding subsets of the independent
product census. The first support bank was selected from
48 sampled perfect thirds. The second came from one.
[Checked preimage supports](results/third-product-families.json.gz) ·
[Family union checker](third_product_families.py)

The same supports exclude **230,290 size-eight classes**
across the two starts after the idle-pair, local-switch and
augmentation rules. The counter takes the union inside
each idle-pair orbit and applies the earlier bans before
counting exclusions.

| Start | Supports | Structural size-eight classes | Excluded by the supports | Remaining |
| --- | ---: | ---: | ---: | ---: |
| `n18-r0410` | 18 | 11,356,862 | 190,331 | 11,166,531 |
| `n18-r0406` | 1 | 33,946,081 | 39,959 | 33,906,122 |

[n18-r0410 near-perfect census](results/r0410-hard-product-size-eight-census.json) ·
[n18-r0406 near-perfect census](results/r0406-hard-product-size-eight-census.json)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/third_matching_products.py \
  --proof d18-search/results/r0410-hard-matching-product-thirds.json.gz
python3 d18-search/third_matching_products.py \
  --proof d18-search/results/r0406-hard-matching-product-thirds.json.gz
python3 d18-search/third_product_families.py \
  d18-search/results/third-product-families.json.gz
python3 d18-search/third_product_families.py \
  d18-search/results/third-product-families.json.gz --size 8
~~~

#### Carrying the product across the two-layer cover

The two-comparison bound applies both to two disjoint
pairs and to two comparisons sharing a minimum or a
maximum. To find a signed copy at cut two, scan the
eleven-wire fibers and pack the missing words. A pair
$a\le b$ forbids exactly the words with $a=1,b=0$.
The union of the two forbidden sets must cover every
missing word. Choose one missing word and try its
possible first inversions. The remaining missing words
determine the legal second inversions. This checks all
placements of the two shapes with zero effective third
comparisons, without listing any third matching.

For a perfect third and the two-disjoint-pair shape,
the two ordered real pairs must both appear in the third.
The other seven real wires must be matched to the seven
fixed wires. This leaves a bipartite mate graph on two
sets of seven wires. The same projected requirement
also excludes smaller matchings that leave some of the
real wires idle.

The cut-two scan across the other 409 starts gives
1,451 checked placements on 61 starts. One two-pair
image and three twelve-wire preimages supply all the
retained proofs. The direct eleven-wire scan is complete
for the two-comparison shapes. The twelve-wire search
uses a bounded signed-inclusion check. Their graph
unions exclude **249,390 perfect-third classes** on
29 of the other starts. An independent replay applies
one actual third on each of those 29 starts and
checks its eleven-wire product directly.
[Signed placements](results/third-product-transfers.json.gz) ·
[Placement search](third_product_placements.py)

To count smaller thirds, fix a representative idle set
$I$ in each cut-two symmetry orbit. Pad each partial
matching by a fixed pairing of $I$. The setwise
stabilizer of $I$ acts on the real wires. Its image
under restriction to those wires has exactly the same
partial-matching orbits. Extend each restricted
permutation by the identity on $I$, so it preserves
the padding. The existing perfect-matching union counter
now counts the original partial-matching orbits with
any even number of idle wires. The padding is bookkeeping
and cannot satisfy a product requirement.

At size seven, the exact union excludes **18,605,024
classes** across the 63 starts with placements, including
the two source starts. This is measured among 315,793,175
classes after the static idle and one-to-two replacement
rules, before the later structural and suffix screens.
At `n18-r0410`, the same procedure also permits a
comparison with the full size-six inventory after both
augmentation tests. The product rules exclude 4,701 of
its 6,733 classes. The 218 already verified exact
projected exclusions are disjoint from these. The
remaining 1,814 canonical thirds are saved for replay.
[Size-seven census](results/third-product-size-seven-census.json) ·
[Normalized size-six residual](results/r0410-hard-product-size-six-residual.json.gz)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/third_product_families.py \
  d18-search/results/third-product-families.json.gz \
  --transfers d18-search/results/third-product-transfers.json.gz --size 7
python3 d18-search/third_product_families.py \
  d18-search/results/third-product-families.json.gz \
  --transfers d18-search/results/third-product-transfers.json.gz \
  --case n18-r0410 --size 6 --normalized-six
~~~

#### Reducing sparse preparations to the eleven-wire product

Suppose a perfect third on $2m$ wires contains a signed
copy of an $r$-wire comparator preparation with at most
$r-m$ comparisons. At least $r-m$ comparators of the
wide third have both outputs real. They force that many
disjoint ordered pairs in the copy. Every wire in such
a pair must have been used in the preparation, since
an untouched input varies independently. Its comparisons
therefore use at least $2(r-m)$ distinct wires. Equality
forces exactly $r-m$ disjoint comparisons.

Deleting a singleton from a preparation with $r-m+1$
comparisons and a reused wire puts its smaller copy at
the same equality condition. Choose the sign of the
singleton to remain on that wire after its first
comparison. It removes at least two comparisons. The
resulting copy has $r-1$ reals and at most $(r-1)-m$
comparisons, so the disjointness argument applies.

With $m=9$, a disjoint product can be reduced to
eleven reals by fixing one endpoint of a different
ordered pair for each wire removed. This leaves exactly
two sorted pairs. Thus twelve-real preparations with
four comparisons and a repeated wire, and thirteen-real
preparations with at most five comparisons and a
repeated wire, already imply an eleven-wire witness.
Among thirteen-real preparations with at most five
comparisons, the additional witness shape to search is
five disjoint pairs.

#### A stronger bound on higher-width pair products

Use the antichain $A$ of endpoints of the $k$ full
comparators from the width bound above. Let $h_-$ and
$h_+$ be the numbers of half-free comparators with a
free minimum and maximum respectively. Let $q_-$ and
$q_+$ count target sorted pairs entirely among the
corresponding half-free outputs. Here the third is
perfect and $r=2k+h_-+h_+$.

Choose $h_- - q_-$ independent minimum outputs by
taking at most one from each such target pair. For each
chosen output in turn, set it to zero, the other chosen
minima to one, and the full pairs to ones. In a preimage
one endpoint of the zero minimum is zero. This endpoint
cannot be above any element of $A$ or any input of
another chosen minimum. If it were below an element of
$A$, the valid product word with that minimum one and
the full pairs zero could have no preimage. Thus the
chosen endpoints form an antichain among the wires
incomparable to $A$. Applying the dual argument to
maxima gives a disjoint antichain of size $h_+ - q_+$.

If the product has at most $p$ sorted pairs,
$q_-+q_+\le p-k$. The wires incomparable to $A$ must
therefore contain a subset of height at most two of size
at least $r-k-p$. In particular,

$$
r+3k\le 2w+p .
$$

The audit also checks the exact maximum size of a
height-two subset on those wires. It branches on deleting
at least one element of any remaining three-element chain
and caches the results by the available wires.

| Real wires | Largest pair count below the seven-layer bound | Starts permitted by the width and height bound | Starts permitted by the polarity bound |
| ---: | ---: | ---: | ---: |
| 11 | 2 | 411 | 411 |
| 12 | 3 | 411 | 399 |
| 13 | 5 | 223 | 31 |
| 14 | 6 | 1 | 0 |

These are necessary conditions for finding a signed product
after a perfect third. An excluded start in this table
cannot supply that witness shape, and still requires its
own sorting-depth proof. At width thirteen the remaining
possibilities occur on starts with at most seven second
comparisons.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/third_matching_products.py --audit-polarity
~~~

### Direct two-layer sparse images in the first start

For `n18-r0000` the semantic check tests all two-layer
targets with the D(17) caps, including nonmatching images.
Pad the first matching to the cap on its idle wires.
This restricts the image and preserves any inclusion.
Normalize those first pairs and quotient the second
matchings by the first image's symmetries. The resulting
templates cover arbitrary placements of the preparation
layers, allowing relabeling and global complement at the
cut.

For each of the 22,054 perfect-third classes, scan the
signed fibers above the template's minimum cardinality
that contain both constant real words. Both words occur
in every template. The permutation search tests complete
inclusion by successively refining the classes of rows
with equal weight and assigned bits. No candidate map
is discarded by a search budget.

| Reals | Templates | Minimum template size | Eligible fibers checked | Thirds containing a template |
| ---: | ---: | ---: | ---: | ---: |
| 11 | 16 | 648 | 70,708 | 0 |
| 12 | 58 | 729 | 367,732 | 0 |
| 13 | 220 | 972 | 107,110 | 0 |
| 14 | 682 | 1,296 | 4,002 | 0 |

This exhausts the direct cut-three descent to two capped
preparation layers for the first start's perfect thirds.
Its seven-layer suffix obligations remain open under this
test.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/cut_three_sparse_images.py
~~~

#### Sharing sparse preparations at cut three

A direct signed slice, or a product of checked component images, can
supply a sparse preparation at cut three. The geometric checks
used by the existing family archives remain valid. In particular, a
required comparison inside a component only changes that component's
local image. To handle a crossing comparison, omit selected second
comparisons and fix one input of each. Their action on the restricted
image is then a fixed permutation. Pull the required third
comparisons back through that permutation before factoring the
image over the resulting components.

Given a checked cut-three inclusion, choose preimages of its rows
with a fixed orientation on as many third comparisons as possible.
After undoing their routing, the remaining comparisons specify a
partial third matching for which the same witness is present.
This is how the direct archives can supply reusable fourth-layer
constraints for additional thirds.

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/cut_three_sparse_images.py --images \
  d18-search/results/r0410-size-eight-smallest-sparse-proof.json.gz
python3 d18-search/sparse_third_projections.py --case n18-r0410 \
  --lift-cut-three d18-search/results/r0410-size-eight-smallest-sparse-proof.json.gz \
  --family-output "$witness_families"
~~~

#### Carrying the spare slots into layer four

For a checked cut-two witness with cap $a$, apply the effective
comparisons $E_3$ of the remaining third on its real wires. If
$|E_3|\le a$, the routed cut-three witness has a three-layer
preparation within the sparse D(17) cap. A fourth that uses at most
$a-|E_3|$ effective comparisons on that witness can be absorbed into
the last preparation layer when all their endpoints are idle in
$E_3$. Six layers would then finish a forbidden depth-nine narrow
sorter. This reuses the same cut-two witnesses on different thirds
and gives a test before the fifth-matching join.

In a four-parent `n18-r0410` sample, the ordinary fourth scopes,
eleven-wire comparison counts, and direct D(17) cut scopes leave
849 sampled fourths. The carried profiles exclude 16 more. Each
retained cut-three placement was checked directly, and the sampled
exclusions have [independent cut-four image certificates](results/r0410-carried-fourth-slot-proofs.json.gz).
This sample precedes the other fourth and fifth matching tests.

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/sparse_fourth_slots.py --cover "$after_internal_anchors" \
  --families d18-search/results/r0410-component-slot-profiles.json.gz --output "$fourth_proofs"
python3 d18-search/sparse_fourth_slots.py \
  --replay d18-search/results/r0410-carried-fourth-slot-proofs.json.gz
~~~

The slot rule can use the existing exact fourth-matching search.
Let $F$ be the effective pairs touching the last preparation layer,
$C$ the other effective pairs, and $k$ the number of spare slots.
Every feasible fourth must hit $F$ or take more than $k$ edges in
$C$. For each inclusion-maximal matching $T$ inside $C$ with at
most $k$ edges, impose one ordinary requirement to hit
$F\cup(C\setminus T)$. These requirements are equivalent to the slot
rule. If a fourth fails the rule, its charged comparisons extend to
one of the matchings $T$. A fourth missing one requirement uses
only the charged comparisons in its $T$ and misses $F$.

The compiler removes any requirement containing a smaller one.
It indexes the proposed scopes by their edges and removes the
supersets of each known or retained scope together. On the
[three complete counts](results/r0410-fourth-slot-census.json)
with positive results in the sample, the compiled rules remove
**190,326** of 6,884,736 canonical fourths. Ordinary hits on the
whole witness scopes remove 1,602 of those. These counts use the
earlier count and direct-hit bounds before any atlas pruning.

Any comparisons in $E_3$ disjoint from the narrow second layer can
move into its spare slots. They commute with that layer and with
one another. Moving a maximum such subset frees both comparisons
and wires in the last preparation. On one previously open
size-seven source third of `n18-r0410`, this gives a full proof.
With the checked atlas available, the structural census drops
from 1,322,012 fourths to 1,159,901, and the projected fifth join
leaves **zero**. The
[complete replay record](results/r0410-fourth-slot-closed-third.json)
gives an individual size-seven exclusion using the six-layer
cut-four bound and the exact projected join.

On four sampled open size-seven thirds of `n18-r0381`, the carried
rules exclude five of 1,483 fourths passing the same earlier counts
and direct-hit scopes. Each exclusion has a checked
[cut-four image certificate](results/r0381-carried-fourth-slot-proofs.json.gz).

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/sparse_fourth_slots.py --census d18-search/results/r0410-fourth-slot-census.json \
  --families d18-search/results/r0410-component-slot-profiles.json.gz
python3 d18-search/sparse_fourth_slots.py --census d18-search/results/r0410-fourth-slot-closed-third.json \
  --families d18-search/results/r0410-component-slot-profiles.json.gz \
  --advance-comparisons --join --narrow-replay-cache "$checkpoints/narrow-replays"
~~~

#### Applying the same families to near-perfect thirds

For a fixed idle pair, add an uncharged bookkeeping edge joining
its two wires and remove their real incident edges. Near-perfect
matchings correspond bijectively to perfect matchings of that graph.
The checker uses the stabilizer of the idle pair for the orbit count
and verifies the total by fixed-matchings enumeration. Witness
coverage is recorded separately. The frontier exporter includes the
whole normalized graph and removes the bookkeeping edge from
its matching masks.

#### Testing idle additions by pair sums

Let $X$ be the cut-two image, $M$ the third matching and $u,v$
its idle wires. Choose an orientation for the proposed comparison
on $u,v$. For every $x\in X$ whose idle bits it would swap, find
a row $y\in X$ with the swapped idle bits and the same sum as $x$
on every pair of $M$. This is equivalent to image inclusion after
the addition, since the ordered outputs of each comparator are
determined by their sum. In the real coordinates where $x$ and
$y$ differ, the matching must pair each disappearing one with an
appearing one. Thus a proposed $y$ is checked by intersecting
mate requirements on those coordinates. The same condition tests
every matching in a batch using columns indexed by their edges.
An idle addition is tested when its comparison is nonredundant on
$X$. Its two wires keep their values throughout $M$, so the
comparison is also nonredundant on the cut-three image.
Small unfinished batches can be replayed on their packed images.

The pair-sum test and the local replacement rules are independent
of the sparse-start bound. Earlier numerical results for these
rules used a frontier that had already been filtered by the
withdrawn sparse exclusions. On the regenerated
[`(0,2)` census](results/r0410-idle-00-02-structural-census.json),
the valid structural rules remove 80,704 of 408,360 normalized
size-eight classes and leave 327,656 for further screening.
Across the [complete structural census](results/r0410-size-eight-valid-structural-census.json),
strict switches remove 1,783,492 of 13,244,530 normalized classes.
Six-wire replacements and additions triggered by at most two
comparisons remove 104,176 more, leaving 11,356,862 classes to
check by further rules. The census applies the local rules through
matching masks and checks each baseline independently by Burnside.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/near_perfect_structural_census.py --case n18-r0410
~~~

The same pair-sum criterion applies to simultaneous
additions on any idle set, using the idle output word under
the added matching in place of the two swapped bits.

#### Sharing witnesses learned from one idle-pair orbit

The [eleven-wire archive](results/r0410-size-eight-smallest-sparse-proof.json.gz)
contains 3,129 valid signed inclusions at `n18-r0410`. Each supplies
a fourth-layer constraint. The old sample of 8,532 thirds used a
withdrawn filter, so it is not a complete third-layer group.

Let (X) be the parent image, (W) a placed sparse image, and
(M) the candidate matching. For each (w\in W), (M(w)) belongs
to (M(X)) exactly when a row (x\in X) agrees with (w) on the
idle wires and has the same sum on each compared pair. Equivalently,
the matching pairs each wire in (w\setminus x) with one in
(x\setminus w). Equal weight and disjoint comparisons force
every changed wire on both sides to be paired. Intersect these
conditions for the rows in (W\setminus X). The same row's
compatible matching columns can be reused across different
witnesses. The resulting image inclusion, with the slot test,
lets those thirds share fourth-layer constraints.

#### Transporting a proof through added second comparisons

Let another start add a matching (C) on wires idle at layer two.
Restrict the cut-two image to a class of rows on which (C) has a
fixed input order on every edge. It then acts by a fixed permutation.
If the source third produces every required sparse witness row on
that class, conjugate the third by the permutation, accounting for
output orientation when standardizing the comparisons. This carries
the witness to the extended start, even when the added comparisons
share wires with the third. Every transported inclusion is replayed
on its resulting image.

The [309 transported inclusions](results/r0410-width11-second-transfers.json.gz)
at `n18-r0406`, `n18-r0345`, and `n18-r0116` remain available for
fourth-layer checks. The earlier cross-start census measured
witness coverage and does not close those thirds.

#### Folding a semantic seventeen-wire witness

Suppose the image after the cut-two prefix and some required third
comparisons contains a signed copy of the output of two oriented
matchings $A,B$ on seventeen wires. Let $E$ consist of the remaining
third comparisons that act on unordered pairs of that witness.
Ordered pairs and sentinels only route tracks. Mark the wires
of each comparison of $B$ that touches $A$. A feasible third
must contain a comparison of $E$ on a marked wire. Otherwise
move every comparison of $B$ that touches $E$ into the layer of
$A$. The moved comparisons are disjoint from $A$ and from the
rest of $B$. All of $E$ now fits beside the rest of $B$.
Seven sorting layers after this preparation would give a
nine-layer seventeen-wire sorter, contrary to the proved $D(17)$
lower bound.

The argument uses image inclusion, so $A,B$ can differ from the
actual projected preparation. Products of local preparations at
`n18-r0410` supplied 185 checked witnesses with zero or one
required third comparison. Their scopes excluded none of the
1,197,183 classes left after the unanchored size-eight census.

The seven-layer preparation count gives a second consequence.
A witness on $w$ wires prepared with $g$ comparisons can exclude
a third if $g+|E|<C_7(w)$ follows from the known lower bound.
The count allows any ordering of the preparation comparisons.
The earlier pilot used a restricted sample and found no additional
exclusions by this comparison count.

#### Separating long components with fixed inputs

Choose some second-layer comparisons and omit them temporarily.
Fix one input of each omitted comparison at the output of the
first layer. That wire is idle in the retained second matching,
so the condition can be imposed on its local output instead.
The resulting restricted image factors over the components of
the two retained matchings. Applying the omitted comparisons
routes the fixed bits and the other endpoints by a single
permutation. For an omitted comparison, a fixed zero goes to
its low output and a fixed one goes to its high output, regardless
of the other input. Thus every product prepared inside the
conditioned component images routes into the original cut-two
image. The construction fixes one designated wire per separator.
Earlier order constraints may fix further wires.

The interaction graph of two matchings consists of alternating
paths and cycles. Choosing the separators in the second matching
keeps all earlier comparison constraints within the resulting
components. The same component templates and width and budget
table therefore apply even to starts whose interaction graph is
connected. The implementation tries every endpoint and bit for
each chosen separator and verifies each retained product against
the actual cut-two image.

The archived separator placements are checked images. Their
perfect-third census measures the availability of fourth-layer
constraints.

### Balancing an alternating path before applying S11

Take a component of two consecutive matchings that is an
alternating path starting and ending with first-layer
comparisons. Suppose each second-layer bridge joins the
high endpoint of one first-layer pair to the low endpoint
of another. The first layer's image consists of the
inequalities from its low endpoints to its high endpoints.

Write the bridge output values as $u\le v$, in their
actual output positions. In testing whether a word is in
the two-layer image, choose the preimage of each bridge
with $v$ on the old high endpoint and $u$ on the old low
endpoint. These choices relax every first-layer inequality
at once. They are therefore feasible whenever any
preimage is feasible. The remaining constraints on the
output word are the bridge inequalities and the
first-layer inequalities with their endpoint roles
carried to $u$ and $v$.

Apply the bridges as the new first layer. Use the
carried first-layer comparisons as the new second layer.
The carried pairs are disjoint because the endpoint map
is a permutation on the component. Each $u$ is a low
endpoint of a carried pair and each $v$ is a high endpoint,
so the new second layer preserves the bridge inequalities.
Every word satisfying both sets of inequalities is fixed by
these two matchings. The two preparations have the same
image, and this moves one comparison from the first
layer to the second. A single isolated first-layer pair
is the path with no bridges.

At cut three of an eighteen-wire candidate, a signed
eleven-wire product with five sorted pairs supplies the
first preparation layer. If its projected fourth uses
three comparisons and contains such a path, balance the
two preparations to four comparisons each. The same
move applies if the fourth uses fewer than three
comparisons. After balancing, S11 forces five
effective comparisons in the projected fifth. All fifths
must satisfy the resulting requirements on their routed
supports simultaneously. An ordered pair cannot count
toward a peak. Each actual fourth comparison orders its
own outputs, and each earlier inequality still holds
from the lower output available to its low endpoint to
the higher output available to its high endpoint. This
also supplies ordered pairs on components that were
unaffected by the balancing move.

The signed product occurs with five pairs on 176 of the
194 remaining size-six targets of `n18-r0410`. In a
fixed-seed sample of 8,517 fourths passing the ordinary
count scopes, the eleven-wire preparation bound
$C_6(11)=8$ excludes 3,937. The balanced fifth requirements
exclude another 693 even with the complete fifth mate
graph. Of those, 137 need a path with at least one bridge.
The existing nine-wire catalogue join independently
excludes all 8,517 sampled fourths.

On the first fixed-third control, the new eleven-wire
count scopes reduce the exact census before the final
projected join from 1,180,632 to 824,987. Both replays
leave zero fourth matchings, and neither generates any
fifths for a tail search.

All 194 tested fixed thirds have complete exclusions by
the projected join. Across them, 242,595,879 fourths reach
that join and zero survive. The [archive](results/r0410-balanced-six-thirds.json)
stores the three-layer prefixes and exact census counts.
The regenerated size-six frontier contains 6,733 canonical
thirds after the two augmentation tests. All 194 exact archive
entries belong to it. The other 6,539 thirds were previously
removed via the withdrawn sparse third-layer test.
An independent projected-join replay of the twelve reopened
thirds with the smallest cut-three images excludes all twelve.
Across [these replays](results/r0410-reopened-six-exact-proofs.json),
8,131,891 fourth candidates reach the exact join and zero survive.
A second [exact replay](results/r0410-varied-six-exact-proofs.json)
takes three additional thirds from each of four signed-image
templates. All twelve close. Across them, 5,417,741 fourth
candidates reach the exact join and zero survive. The 218
checked size-six exclusions leave 6,515 classes unsettled
by these proofs.
The Python and native peak checks also agree on 4,928
perfect fourths in a separate control.

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/balanced_eleven_views.py --cover "$remaining_cover" --sample 96
python3 d18-search/balanced_eleven_views.py \
  --proof d18-search/results/r0410-balanced-six-thirds.json \
  --fourth-checkpoints "$checkpoints"
python3 d18-search/balanced_eleven_views.py \
  --proof d18-search/results/r0410-reopened-six-exact-proofs.json \
  --fourth-checkpoints "$checkpoints"
python3 d18-search/balanced_eleven_views.py \
  --proof d18-search/results/r0410-varied-six-exact-proofs.json \
  --fourth-checkpoints "$checkpoints"
~~~

#### Reusing allowed fourths on two-by-two eleven-wire preparations

For a fixed eleven-wire preparation with two comparisons in each
layer, $C_6(11)=8$ restricts an effective projected fourth to size
four or five. Its child image has six layers left. A checked
six-layer image inclusion excludes that fourth. Otherwise, any
projected fifth must satisfy the $C_5$ preparation bounds on the
full image and on its signed nine- and ten-wire restrictions.
When the preparation through the fourth can be scheduled in two
layers of size at most four, S11 also forces five effective
comparisons in the fifth. If the resulting requirements admit
no matching, the projected fourth is excluded.

These checks depend only on the narrow preparation and projected
matching. A signed copy of the same preparation in any wider
cut-three image can use the same catalogue after relabelling
the unordered pairs. A wider fourth must project to one of
the retained labelled matchings.

For a fourth that passes the counts, form the child image after
each admissible fifth. That image has five sorting layers left.
The checked D(17) cut-five bank can exclude it on eleven wires or
on a signed nine- or ten-wire slice. If it excludes every fifth,
the fourth is impossible. This composes the smaller-depth
refutations into a reusable eleven-wire fourth catalogue.

The three templates below have first layer $\{(0,1),(2,3)\}$.
The counts are classes under checked signed image symmetries.

| Second layer | Fourth classes | Six-layer image exclusions | Fifth count exclusions | Five-layer image exclusions | Retained |
| --- | ---: | ---: | ---: | ---: | ---: |
| $(0,4),(5,6)$ | 481 | 93 | 0 | 142 | 246 |
| $(4,5),(6,7)$ | 143 | 33 | 0 | 40 | 70 |
| $(0,2),(4,5)$ | 271 | 7 | 15 | 86 | 163 |

The catalogue excludes 416 of 895 narrow fourth classes. The three
templates occur in 17,711 checked placement records across the
five sparse archives for `n18-r0169`, `n18-r0171`, `n18-r0381` and
`n18-r0410`. The `n18-r0381` archive also contains placements on
other two-layer starts.

A fourth must pass every placed catalogue simultaneously. If
two scopes $S$ and $T$ allow patterns $P$ and $Q$ respectively,
the patterns must agree on $S\cap T$, and $P\cup Q$ must be a
matching. Equivalently, write $R=P\cap T=Q\cap S$. Then
$V(Q)\cap(V(P)\setminus V(R))=\varnothing$, where $V$ lists the
wires of a matching. A pattern with no compatible partner in
another catalogue can be deleted. Repeat the deletions until
they stop. If any catalogue empties, no wide fourth can satisfy
the placements. Every deletion is checked on eleven-wire
patterns without enumerating completions of the wide fourth.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/narrow_fourth_catalogue.py --replay-five
~~~

On the same eight `n18-r0410` size-eight controls used for the
comparison-floor test, the [catalogue census](results/r0410-wide-fourth-catalogue-join.json)
gives these counts of eighteen-wire fourth matchings.

| Requirements applied | Fourths remaining |
| --- | ---: |
| Structural counts and sparse comparison floors | 9,429,208 |
| One checked placement per control | 6,344,390 |
| The same placements with five-layer refinements | 3,464,261 |
| All discovered placements with compatible projections | 2,193,533 |

Four controls had additional placements. Before the wide matching
census, enforcing pairwise support across the discovered placements
removed 52,523 of 155,910 narrow patterns. On the control with five
placements, the wide count fell from 385,116 after the individual
refined catalogue to 33,545 after combining the placements.

The [fixed-third proof](results/r0410-wide-fourth-catalogue-proof.json)
checks a separate end-to-end result on the second control. Its basic
catalogue reduces 708,864 wide fourths to 475,873. Each remaining
fourth fails the checked nine-wire join, closing that fixed third
without a direct tail search. The other seven controls also
[close by that join](results/r0410-anchored-catalogue-proofs.json).
Their refined and combined catalogues leave 1,921,345 fourths
in total, and the nine-wire join rejects all of them.

#### Deciding compatibility using only smaller projections

For each checked placement choose one allowed row $P_i$ on its
comparison scope $S_i$. A single matching realizes these rows
if and only if every pair agrees on the intersection of its
scopes and their union has no wire conflict. Indeed, their
union $M=\bigcup_i P_i$ is then a matching. An edge of $M$
in $S_i$ lies in some $P_j$ and agreement puts it in $P_i$.
So $M\cap S_i=P_i$ for every $i$. This argument works for
any ambient width and any mixture of catalogue widths.

One can therefore decide compatibility without completing or
enumerating a wide fourth. First delete rows with no compatible
partner in another scope. If a scope empties, follow the
deletions that led to it to retain a sufficient set of
placements. Otherwise choose a row from the scope with the
fewest compatible rows, require its comparisons, forbid its other scoped
comparisons, and propagate that choice. Every such branch
decides a new scope. If a branch reaches a compatible union,
additional checked placements can be tested against that union
before materializing their translated rows.

A signed inclusion preserves the unordered pairs in each
scope. Thus the contradiction depends only on the narrow
preparations and how their wires overlap. Independent replay
checks the archived signed inclusions and reuses the comparison
check for equal overlap geometries under relabelling.
[Projection verifier](projected_catalogue_cover.py)

On the normalized size-six residual of `n18-r0410`, the
eleven-wire projection check closes 150 of 169 tested classes.
It reuses eight two-by-two eleven-wire preparations. One more
class, found in a check of 80 held-out thirds, contains every
placement of an existing contradiction on the same wires. It
can use the same overlap proof after its signed inclusions are
checked. The [projection proofs](results/r0410-size-six-catalogue-proofs.json.gz)
record the placements for these 151 exclusions. Replay checks
145 distinct overlap geometries after wire relabelling.

The [anchored replay](results/r0410-size-six-catalogue-anchored-proofs.json)
closes the other 19 tested classes. Across those classes,
2,163 fourth matchings reach the nine-wire join and zero
survive. The 169 tested classes include all 82 residual rows
whose archived placement has second layer $\{(0,2),(4,5)\}$.
The projection check closes 81 of those 82. The last reaches
the nine-wire join with three fourths, which it excludes.
The two archives are disjoint and leave 1,644 size-six
classes of this start [open](results/r0410-size-six-catalogue-residual.json.gz).

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/projected_catalogue_cover.py \
  --proof d18-search/results/r0410-size-six-catalogue-proofs.json.gz
python3 d18-search/wide_fourth_catalogue.py --anchored --join-placements --replay-five \
  --images d18-search/results/r0410-size-six-sparse-cut-three.json.gz \
  --proof d18-search/results/r0410-size-six-catalogue-anchored-proofs.json
~~~

#### Pulling an overlap contradiction back through the third

Take the union $H$ of the signed images used by one checked
catalogue contradiction. Its placements share one fourth
matching, so any output image containing $H$ needs more than
seven further layers. Let $A$ be a subset of a two-layer
image, and let a donor third $M$ satisfy $H\subseteq M(A)$.
Write $S$ for the pairs unordered on $A$ and $P=M\cap S$.
Any matching $M'$ with $M'\cap S=P$ also refutes a seven-layer
suffix. The comparisons in $P$ have the same effect. Each
other comparison in either matching acts on $A$ as the
identity or a fixed wire transposition. These comparisons
are disjoint from $P$, so their action is still deterministic
after $P$. Undoing the donor's transpositions and applying
those of $M'$ carries the whole overlap geometry together.
When $P$ is empty, every third with a seven-layer completion
must compare an unordered pair of $A$.

The same family transfers to another two-layer image
containing a signed copy of $A$. Fixed wires can take new
sentinel values, and a reversal of a comparison's orientation
under the signed placement amounts to an output transposition.
Each transferred comparison scope is checked against the
destination image. The argument applies to every third size.

For each word in $H$, the checker reconstructs a preimage
with a shared choice of orientations on the ordered donor
edges. The archive stores those orientations, the source
proof reference and the chosen fixed bits and signs.
Replay recovers the preimage
support and recomputes its unordered comparison scope.
[Preimage checker](catalogue_third_families.py) ·
[Transfer checker](catalogue_third_transfers.py)

The 151 source proofs give 150 distinct local preimage rules.
They exclude 64 of the 1,644 open size-six classes of
`n18-r0410`. An additional 447 signed placements on the
same start exclude 14 more, leaving 1,566.
[Preimages](results/r0410-catalogue-third-families.json.gz) ·
[Remaining size-six classes](results/r0410-size-six-catalogue-family-residual.json.gz)

Before counting these additional placements, the original
preimages also exclude 3,648 size-seven and 155 size-eight
classes beyond the earlier product preimages on this start.
Including the same-start placements raises these counts to
15,541 and 411 and leaves 1,301,879 size-seven classes and
11,166,120 size-eight classes after the counted rules.
The size-seven count applies after both idle augmentation
rules. The size-eight count also applies the checked local
switches. Relearning minimum preimages from the 64 first
size-six exclusions yields the same family union.
[Local census](results/r0410-catalogue-third-local-census.json)

A signed-fibre scan of the other 410 starts gives 39,028
distinct placed rules on 391 starts. All of these placements
come from eleven source preimages on thirteen or fourteen
varying wires. The destination proof replays the overlap
contradiction once per source geometry. It then verifies
each signed inclusion in the corresponding cut-two image.
Direct application to nineteen representative transferred
third matchings independently recovers the transported
overlap images across the source shapes and signs.
[Signed placements](results/r0410-catalogue-third-transfers.json.gz)

The exact census on all 391 destinations excludes another
529,971 size-seven classes across 275 starts and 140
perfect-third classes across eight starts, after subtracting
the earlier product-family exclusions. Size seven uses the
same two augmentation rules as the earlier census. Its
baseline agrees with all 62 earlier census entries on
these destinations. The faster checker removes an idle set
when every family graph leaves a nonidle wire without a
nonidle mate. It reproduces both sizes on eight control starts.
[Cross-start census](results/r0410-catalogue-third-cross-census.json.gz)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/catalogue_third_families.py \
  d18-search/results/r0410-size-six-catalogue-proofs.json.gz \
  --families d18-search/results/r0410-catalogue-third-families.json.gz \
  --self-transfers d18-search/results/r0410-catalogue-third-transfers.json.gz \
  --frontier d18-search/results/r0410-size-six-catalogue-residual.json.gz \
  --products d18-search/results/third-product-families.json.gz --size 7 --size 8 --size 9
python3 d18-search/catalogue_third_transfers.py \
  d18-search/results/r0410-size-six-catalogue-proofs.json.gz \
  d18-search/results/r0410-catalogue-third-families.json.gz \
  --placements d18-search/results/r0410-catalogue-third-transfers.json.gz \
  --size 7 --size 9
~~~

#### Raising a one-comparison requirement with singleton exclusions

Let a checked zero-effect support $A$ have unordered comparison
scope $S$. Suppose $H\subseteq S$ consists of comparisons $e$
for which the image $e(A)$ still needs more than seven layers.
If $M\cap S=\{e\}$ for an $e\in H$, the rest of the third
again acts deterministically on $A$ and routes the hard child.
Consequently every third $M$ with a seven-layer completion satisfies

$$
2|M\cap(S\setminus H)|+|M\cap H|\ge2.
$$

The forbidden projections have at most one edge from $H$ and
zero edges from $S\setminus H$. One graph with a unit budget
on $H$ represents the entire forbidden family. Signed placement
transports all of the singleton exclusions together. The same
argument works at any width and gives a two-comparison minimum
on $S$ when every singleton is excluded.

Preimage 138 has fourteen varying wires and eighty unordered
pairs. Its signed symmetries give 38 singleton orbits.
The checked search excludes ten orbits, covering 17 unordered
pairs. The fourth census on these ten compact children reaches
643,185 candidates. The nine-wire catalogues leave 2,937.
The eleven-wire fourth catalogues leave 98, and the D(17)
six-layer bank leaves 84. The mixed nine- and eleven-wire
catalogues exclude every fifth for those 84 fourths.
[Singleton proof archive](results/r0410-catalogue-single-effects.json) ·
[Seven-layer verifier](catalogue_single_effects.py)

The 17 singleton exclusions strengthen the rule at each of its
10,499 checked placements across 322 other two-layer starts.
The [budgeted census](catalogue_single_effect_census.py) subtracts
the earlier product and overlap preimage families on the same
matching orbits. A control with 200 small matching problems
agrees with explicit expansion of the singleton cases into
separate comparison graphs.

| Third size | Additional classes excluded | Other starts with exclusions |
| --- | ---: | ---: |
| 7 | 3,112,854 | 303 |
| 8 | 510,666 | 224 |
| 9 | 1,663 | 58 |

Sizes seven and eight use the two early augmentation rules. Size nine
counts active perfect thirds. The size-six replay at
`n18-r0410` excludes one more class and leaves 1,565.
[Cross-start census](results/r0410-catalogue-single-effect-census.json.gz) ·
[Size-six residual](results/r0410-size-six-single-effect-residual.json.gz)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
census=$(mktemp)
python3 d18-search/catalogue_single_effects.py \
  d18-search/results/r0410-size-six-catalogue-proofs.json.gz \
  d18-search/results/r0410-catalogue-third-families.json.gz \
  --proof d18-search/results/r0410-catalogue-single-effects.json
python3 d18-search/catalogue_single_effect_census.py \
  d18-search/results/r0410-size-six-catalogue-proofs.json.gz \
  d18-search/results/r0410-catalogue-third-families.json.gz \
  d18-search/results/r0410-catalogue-third-transfers.json.gz \
  d18-search/results/r0410-catalogue-single-effects.json \
  --frontier d18-search/results/r0410-size-six-catalogue-family-residual.json.gz \
  --size 7 --size 8 --size 9 --jobs 2 --output "$census"
~~~

#### Completing the fourth after fixing one narrow projection

Choose an anchor scope $A$ whose checked catalogue is small.
Every wide fourth has a unique pattern $P=M\cap A$ in that
catalogue. Fix $P$ and delete the other edges in $A$ and all
edges touching a wire used by $P$. The remaining search uses
at most ten wires for the eleven-wire catalogues above.
For another scope $S$ requiring at least $b$ fourth comparisons,
let $U$ be the wires free after fixing $P$. Its remaining
comparisons lie in the graph $G[S\setminus A]$ restricted to $U$,
where $G$ is the graph of legal fourth comparisons. Thus
the whole branch for $P$ is excluded if

$$
|P\cap S|+\nu\bigl((G\cap(S\setminus A))[U]\bigr)<b,
$$

where $\nu$ is maximum matching size. For each scope, the
value for $U$ is computed from smaller free sets by leaving
one wire idle or matching it to one of its neighbours.
It is memoized by $U$, so different projected matchings
with the same free wires share the calculation.

While extending $P$, a placed catalogue keeps a bitset of
its remaining patterns. Choosing or discarding an edge
intersects this bitset with the rows that agree with the
decision. An empty bitset rules out the entire subtree.
The unfiltered structural search remains available as an
independent census. Catalogue-first branching reproduced all
eight combined fourth counts above. It visited 3,430,969
partial matchings for the eight controls, compared with the
9,429,208 complete matchings streamed into the previous filter.
The residual capacity check refuted 1,053 of 64,453 anchor
projections at the root. All 2,193,533 fourths accepted by
the anchored search failed the nine-wire join.

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/wide_fourth_catalogue.py \
  --images d18-search/results/r0410-size-eight-smallest-sparse-proof.json.gz \
  --controls d18-search/results/r0410-sparse-fourth-image-counts.json \
  --replay-five --join-placements
python3 d18-search/wide_fourth_catalogue.py \
  --images d18-search/results/r0410-size-eight-smallest-sparse-proof.json.gz \
  --proof d18-search/results/r0410-wide-fourth-catalogue-proof.json
python3 d18-search/wide_fourth_catalogue.py \
  --images d18-search/results/r0410-size-eight-smallest-sparse-proof.json.gz \
  --proof d18-search/results/r0410-anchored-catalogue-proofs.json \
  --replay-five --join-placements --anchored
python3 d18-search/wide_fourth_catalogue.py \
  --images d18-search/results/r0410-size-eight-smallest-sparse-proof.json.gz \
  --controls d18-search/results/r0410-wide-fourth-catalogue-join.json \
  --replay-five --join-placements --anchored
~~~

Supplying an existing replay cache shares the checked eleven-wire
catalogues across runs. The catalogue receipts are keyed by the
preparation and by a digest of the proof inputs and implementation.
A replay without that cache reconstructs the catalogues.

#### Conditioning a fifth catalogue on the preceding projection

Take a checked signed inclusion at cut three. For a wide
fourth $M$, project its effective real comparisons onto
the narrow preparation $A,B$, obtaining $E$. Route the
deterministic swaps and reverse any comparator whose
orientation changes under the signed relabelling. Applying
$M$ to the inclusion now gives a signed inclusion of the
output image of $A,B,E$ at cut four.

On this image, retain every projected fifth that meets the
preparation bounds and survives the checked five-layer
refutations. Any wide fifth must project to one of these
rows. The row set depends only on $A,B,E$. Two projected
fourths related by a signed symmetry of $A,B$ share a row
set. The output relabelling after $E$ carries those rows
to either wide placement.

The eleven-wire views and the existing nine-wire views
constrain the **same** wide fifth matching. Joining them
can rule out a fourth even when each collection of views
admits a matching on its own. The join applies the same
left-shift edge restriction as the earlier nine-wire replay.

A cheaper necessary check also follows from the row sets.
Given a current wide edge graph, delete rows that use any
edge outside it. Edges in a scope absent from all remaining
rows can be deleted from the graph. A wire used in every
remaining row must also get a mate in that scope, so delete
its other incident edges. Repeating these two deletions
preserves every feasible wide fifth. An empty row set gives
a refutation without an exact join. On all 5,126 fourths
of this control, the [native propagation replay](results/r0169-mate-propagation-census.json)
finds 1,463 empty catalogues. The exact join rejects a further
1,323. Both native engines were run on identical placed catalogue
rows and agree on each of the 5,126 answers. On that run the
native stage took 9.64 CPU seconds with propagation and 10.80
without it, excluding the preparation of the signed views.
A single pass of mate support followed by a matching covering
the mandatory wires found none of the 64 rejections in the
earlier diagnostic sample.

The first perfect-third control of `n18-r0169` used 16
checked placements and 115 distinct canonical preparation
and projected-fourth pairs. The 115 catalogues supplied
20,483 views across the 5,126 fourths from the nine-wire
join. The combined replay closes this fixed third.

| Stage | Fourths remaining |
| --- | ---: |
| Anchored fourth catalogue | 66,659 |
| Nine-wire projected join | 5,126 |
| Mixed conditional fifth join | 2,340 |
| New cut-four views | 2,233 |
| Direct D(17) image inclusions | 1,741 |
| Completed fifth and sixth replay | 0 |

The final replay checks 740,912 fifths. The cut-four rules
exclude 515,937, the cut-five bank excludes 224,938, and
the sixth-layer mate and rank checks exclude the remaining 37.
The [control](results/r0169-perfect-third-fifth-control.json),
[nine-wire survivors](results/r0169-perfect-third-nine-survivors.json.gz)
and [terminal proof record](results/r0169-perfect-third-conditional-proof.json)
give the two-stage replay. The terminal proof checks the
digest of the exact fourth list as well as the census.

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/wide_fourth_catalogue.py \
  --images d18-search/results/r0169-sparse-cut-three.json.gz \
  --controls d18-search/results/r0169-perfect-third-fifth-control.json \
  --anchored --replay-five --join-placements --projected-join \
  --surviving-fourths "$residuals"
python3 d18-search/conditional_fifth_catalogue.py \
  --images d18-search/results/r0169-sparse-cut-three.json.gz \
  --residuals "$residuals" \
  --proof d18-search/results/r0169-perfect-third-conditional-proof.json
~~~

Both commands can share a local replay cache. The conditional
fifth cache is keyed by the proof implementation, the smaller
proof inputs, the preparation, and its canonical fourth.
A replay without a cache reconstructs the catalogues.

The propagation census can be repeated separately from the
tail proof. The comparison flag checks each projected-join
answer against the original native engine.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/conditional_fifth_propagation.py \
  --images d18-search/results/r0169-sparse-cut-three.json.gz \
  --residuals d18-search/results/r0169-perfect-third-nine-survivors.json.gz \
  --compare-baseline
~~~

#### Reusing incompatible pairs of fifth catalogues

Two local rows can be the projections of one wide matching
exactly when they agree on comparisons in both scopes and
their union is a matching. These conditions depend only on
which local wire positions are identified between the two
placements. Any other placements with the same shared-wire
coordinates inherit the exclusion. Extra wires outside the
two views leave the test valid.

The [nineteen checked pair rules](results/r0169-fifth-pair-rules.json)
exclude 569 fourths of the 5,126-fourth control without
graph propagation or the exact join. Of these, 540 were
outside the 96-fourth sample used to find the rules.
Propagation rejects another 894 and the exact join rejects
1,323, with the same 2,340 survivors as before.
[Pair-rule census](results/r0169-fifth-pair-census.json)

One pair rule only needs two shared-wire identifications.
Both eleven-wire templates have second layer
$\{(0,4),(5,6)\}$. After fourth projection
$\{(0,7),(1,2),(6,8),(9,10)\}$, every one of the three
retained fifths compares $(8,10)$. After fourth projection
$\{(2,7),(3,6),(5,8),(9,10)\}$, the sole retained fifth omits
$(5,9)$, an unordered pair in that image. Identifying the
first catalogue's wires $(8,10)$ with the second's $(5,9)$
forces and forbids the same wide comparison, irrespective
of the remaining wire identifications.

Add `--pair-rules d18-search/results/r0169-fifth-pair-rules.json`
to the propagation command to check the pair rules and apply
them before the graph and exact stages.

#### Using fifth-pair proofs during fourth enumeration

For a placed smaller image, the effective real comparisons
of a fourth determine its local catalogue reference. The
comparisons that deterministically swap a real position
determine its output placement. Comparisons outside those
two sets leave the reference and its real-wire placement
unchanged. This gives a preimage rule for a checked pair of
incompatible fifth catalogues.

Let $P$ be the selected fourth comparisons needed for the
two views. Let $Q$ be the remaining comparisons that could
change either view. Comparisons touching a wire already
used by $P$ can be dropped from $Q$. Every fourth containing
$P$ and disjoint from $Q$ is excluded. The anchored search
therefore requires a comparison in $Q$ as soon as it has
selected all of $P$. It can refute the entire subtree when
the required comparison is unavailable.

A two-wire conflict needs less routing information. If one
view forces a comparison and another forbids it on the
same two real positions, retain the effective projections
and the routing on those two positions. The other swaps
can vary freely. The compiler checks the forced and forbidden
comparisons on the smaller tables before emitting each rule.

| Perfect fixed third of `n18-r0169` | Rules | Fourths before the nine-wire join | Fourths after the nine-wire join |
| --- | ---: | ---: | ---: |
| Original 5,126-survivor control | 3,485 | 66,659 to 63,887 | 5,126 to 4,557 |
| 286-survivor control | 274 | 946 to 581 | 286 to 160 |

The first replay reproduces exactly the exclusions of the
nineteen fifth-pair rules. The second learns from 64 donor
fourths and excludes 82 additional fourths outside those
donors, besides the 44 exclusions among the donors.
[Early guard censuses](results/r0169-early-fifth-guard-censuses.json)

The nineteen rules reduce the before-join count on two
of fifteen archived perfect `n18-r0169` controls. The
count on the second drops from 122,374 to 122,319.
The other thirteen perfect controls and two size-seven
`n18-r0171` controls have the same counts.
[Cross-start census](results/cross-start-fifth-preimage-census.json)

Counting the first control alone took median native CPU
times of 0.84 seconds before guard propagation and 0.91
seconds with the guards. The timing excludes guard
construction and the nine-wire join. The guarded search
visits 667,698 partial matchings and detects 5,553
guard cutoffs. The unguarded search visits 683,057.

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/wide_fourth_catalogue.py \
  --images d18-search/results/r0169-sparse-cut-three.json.gz \
  --controls d18-search/results/r0169-perfect-third-fifth-control.json \
  --anchored --join-placements --replay-five --projected-join \
  --fifth-pair-rules d18-search/results/r0169-fifth-pair-rules.json
python3 d18-search/wide_fourth_catalogue.py \
  --images d18-search/results/r0169-sparse-cut-three.json.gz \
  --controls d18-search/results/r0169-286-survivor-control.json \
  --anchored --join-placements --replay-five --projected-join \
  --fifth-force-donors d18-search/results/r0169-fifth-force-donors.json
~~~

#### Using transported six-layer proofs during fourth enumeration

A checked proof consists of a support image $A$, a matching
$P$ on its unordered pairs $S$, and a D(17) refutation
embedded in $P(A)$. Every signed placement of $A$ at cut
three gives the same exclusion. A fourth with projection
$P$ on $S$ uses the same effective comparisons. The other
comparisons on $A$ act by fixed routing, and reversing a
transported comparison only swaps its outputs.

Consequently, after the search selects all of $P$, it must
select at least one more comparison in $S$. Comparisons
incident to $P$ cannot supply that escape. With $P$ empty,
this is an ordinary hit requirement. Otherwise it is an
anchored guard. The verifier checks the narrow refutation
once per support and checks each signed placement before
passing any of its constraints to the search.

From three donor thirds, 22 narrow proofs on eleven to
thirteen wires give 79 placements on four other thirds of
`n18-r0169`. Ten proofs apply to at least two destinations.
For every placement, an independent check applies an actual
fourth and verifies the resulting D(17) image in its output.
The middle three columns count the anchored search before
the nine-wire join. The last column counts coverage of
the previously saved nine-wire survivors.

| Saved fourths after the nine-wire join | Before preimages | With preimages | Early exclusions | Exclusions in saved fourths |
| ---: | ---: | ---: | ---: | ---: |
| 180,348 | 1,305,192 | 1,290,617 | 14,575 | 895 |
| 65,544 | 369,209 | 364,193 | 5,016 | 339 |
| 43,770 | 3,096,057 | 3,070,407 | 25,650 | 484 |
| 60,460 | 2,893,619 | 2,857,108 | 36,511 | 951 |
| **350,122** | **7,664,077** | **7,582,325** | **81,752** | **2,669** |

On the 65,544-fourth control, a full native run through the
nine-wire join leaves 64,898 fourths. The archived
placements account for 339 exclusions. Symmetries of the
cut-three image extend the empty-projection requirements
to another 307. The exact native residual matches that
set difference. All 421 previously checked singleton
landing exclusions remain in this residual. Applying them
too leaves 64,477 fourths.

The same discovery scan supplied no exclusions on separate
14-fourth and three-fourth controls. The table measures early
pruning within four fixed thirds of one two-layer start.
[Portable proofs](results/r0169-portable-fourth-preimages.json.gz) ·
[Controls](results/r0169-portable-preimage-controls.json)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/wide_fourth_catalogue.py \
  --images d18-search/results/r0169-sparse-cut-three.json.gz \
  --controls d18-search/results/r0169-portable-preimage-controls.json \
  --anchored --join-placements --replay-five \
  --fourth-preimages d18-search/results/r0169-portable-fourth-preimages.json.gz
~~~

#### Closing further fixed thirds with the same replay

Three additional fixed thirds close. The size-seven
`n18-r0171` case leaves three fourths after the nine-wire
join. Two lack any conditional fifth on a checked
eleven-wire placement, and the mixed join rejects the third.
[Size-seven proof](results/r0171-three-survivor-proof.json)

The two perfect `n18-r0169` cases leave fourteen and 830
fourths after the nine-wire join. The mixed join reduces
the first to two fourths, and the five-layer image bank
excludes all 74 fifths of those fourths. The mixed join
reduces the second to 249 fourths. The cut-four views and
direct D(17) inclusions leave 230, and the terminal replay
excludes all 71,386 fifths.
[Fourteen-survivor proof](results/r0169-fourteen-survivor-proof.json) ·
[830-survivor proof](results/r0169-830-survivor-proof.json)

Each terminal proof can be replayed with the corresponding
stored fourths. All three anchored controls use combined
placements. The two `n18-r0169` controls also use the
five-layer refinement during fourth enumeration.

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/conditional_fifth_catalogue.py \
  --images d18-search/results/r0171-size-seven-sparse-cut-three.json.gz \
  --residuals d18-search/results/r0171-three-survivor-fourths.json \
  --proof d18-search/results/r0171-three-survivor-proof.json
python3 d18-search/conditional_fifth_catalogue.py \
  --images d18-search/results/r0169-sparse-cut-three.json.gz \
  --residuals d18-search/results/r0169-fourteen-survivor-fourths.json \
  --proof d18-search/results/r0169-fourteen-survivor-proof.json
python3 d18-search/conditional_fifth_catalogue.py \
  --images d18-search/results/r0169-sparse-cut-three.json.gz \
  --residuals d18-search/results/r0169-830-survivor-fourths.json.gz \
  --proof d18-search/results/r0169-830-survivor-proof.json
~~~

Three more fixed thirds also close. The other perfect
`n18-r0169` proof leaves 286 fourths after the nine-wire
join and 60 after the mixed fifth join. The terminal replay
excludes all 90,693 fifths. Two size-seven `n18-r0171`
proofs close at the nine-wire join, after respectively
284,685 and 73,962 fourths from the anchored catalogue.
[286-survivor proof](results/r0169-286-survivor-proof.json) ·
[Size-seven anchored proofs](results/r0171-anchored-size-seven-proofs.json)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/conditional_fifth_catalogue.py \
  --images d18-search/results/r0169-sparse-cut-three.json.gz \
  --residuals d18-search/results/r0169-286-survivor-fourths.json.gz \
  --proof d18-search/results/r0169-286-survivor-proof.json
python3 d18-search/wide_fourth_catalogue.py \
  --images d18-search/results/r0171-size-seven-sparse-cut-three.json.gz \
  --proof d18-search/results/r0171-anchored-size-seven-proofs.json \
  --anchored --join-placements --replay-five
~~~

The perfect third `0–4 1–5 2–8 3–9 6–10 7–11 12–16 13–17 14–15`
of `n18-r0169` also closes. The anchored catalogue leaves
187,335 fourths and the nine-wire join leaves 17,523. One
checked eleven-wire placement supplies 15 conditional
catalogues. Their mixed join with the nine-wire views leaves
3,753 fourths, and direct D(17) image inclusions leave 1,881.
The D(17) slices at cut four and their projected fifth checks
exclude 1,290,078 of the 1,660,896 fifth matchings. The
five-layer D(17) image bank excludes the remaining 370,818,
including 339,355 by reusing already checked projections.
A separate anchored run regenerated the same 17,523
fourth identities, with the digest checked against the tail
record. [Anchored census](results/r0169-17523-survivor-control.json) ·
[Projected fourths](results/r0169-17523-survivor-fourths.json.gz) ·
[Tail proof](results/r0169-17523-survivor-proof.json)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/wide_fourth_catalogue.py \
  --images d18-search/results/r0169-sparse-cut-three.json.gz \
  --controls d18-search/results/r0169-17523-survivor-control.json \
  --anchored --join-placements --replay-five --projected-join \
  --surviving-fourths /tmp/r0169-17523-replayed-fourths.json.gz
python3 d18-search/conditional_fifth_catalogue.py \
  --images d18-search/results/r0169-sparse-cut-three.json.gz \
  --residuals /tmp/r0169-17523-replayed-fourths.json.gz \
  --proof d18-search/results/r0169-17523-survivor-proof.json
~~~

On the perfect third beginning `0–4 1–8 2–6 3–12`,
the mixed fifth join reduces 39,526 saved fourths to 21,998.
The cut-four catalogue then leaves 20,469, and the direct
D(17) image test leaves 18,178. The checkpoint retains
their exact matching identities for suffix replay.
[Cut-four residual](results/r0169-39526-cut-four-residual.json.gz)

The same preparation count can prune individual edges of an
anchored fourth before enumeration. Suppose a rule still
needs $b$ edges from $S$ and $W$ is the set of unused
wires. If $uv$ is chosen, the residual matching in $S$ has
capacity at most $\nu(S[W\setminus\{u,v\}])$, using the
residual edge graph of the anchor. Therefore $uv$ is
impossible if this capacity plus $1_{uv\in S}$ is below
$b$. Removing two wires reduces matching capacity by at
most two, so only rules within one edge of saturation
need testing. This uses the same cached matching capacities
as the anchor check. In eight controls across `n18-r0169`
and `n18-r0171`, it preserved the fourth counts and
removed 3,301 of 7,120,106 search nodes. This small reduction
keeps the rule outside the deployed census.

#### Applying the singleton landing bound before the fourth

Fix a signed restriction to $r$ real inputs. After untangling
deterministic swaps, let $g$ be the number of effective
comparisons before the next matching $M$. Let $S$ consist of
the effective edges for $M$, and write $k=|M\cap S|$.
Let $h$ be the longest path of a low or high singleton
through the effective preparation. Mark every wire on which
a path of that length lands.

Fix an input giving such a singleton and remove its path.
This removes at least $h$ comparisons. If $M\cap S$
compares a marked wire, use a singleton that lands there.
That comparison is removed as well. Consequently, with a
depth-$d$ suffix after $M$ and lower bounds $B_d$ on the
preparation counts,

$$
g+k\ \ge\ \max\bigl(B_d(r),\ B_d(r-1)+h+
  1_{M\cap S\text{ meets a marked wire}}\bigr).
$$

This is the same reduction used for the fifth, applied one
layer earlier with $d=6$. A rule with scope $S$ that requires
$b$ hits, or $b+1$ when a guarded edge is taken, can also be
used in a matching search. Keep the ordinary requirement
on $S$ and require $b$ hits in $S\setminus\{e\}$ for each
guarded edge $e$.

On three selected perfect thirds of `n18-r0169`, the ordinary
twelve-, thirteen- and fourteen-wire counts leave all
122,593 saved fourths. The landing rule excludes 421 of
65,544 for the third beginning `0–4 1–5 2–10 3–12`.
It excludes zero in the two controls with 17,523 and 39,526.
One excluded fourth has eleven effective comparisons on a
twelve-real restriction, clearing $C_6(12)=10$. Fixing
input 12 low in that restriction leaves seven effective
comparisons, below $C_6(11)=8$. A direct replay of the
eleven-wire restrictions checks all 421 exclusions.
[Anchored controls](results/r0169-fourth-landing-controls.json) ·
[Signed example](results/r0169-fourth-landing-example.json) ·
[421 signed restrictions](results/r0169-fourth-landing-proof.json.gz) ·
[Landing checker](fourth_preparation_landings.py)

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/wide_fourth_catalogue.py \
  --images d18-search/results/r0169-sparse-cut-three.json.gz \
  --controls d18-search/results/r0169-fourth-landing-controls.json \
  --anchored --join-placements --replay-five --projected-join \
  --surviving-fourths /tmp/r0169-fourth-landing-controls.json.gz
python3 d18-search/fourth_preparation_landings.py \
  /tmp/r0169-fourth-landing-controls.json.gz \
  --output /tmp/r0169-fourth-landing-survivors.json.gz
python3 d18-search/fourth_preparation_landings.py \
  d18-search/results/r0169-fourth-landing-proof.json.gz --proof
~~~

#### Six catalogues for unbalanced eleven-wire preparations

Suppose a projected fourth adds three effective comparisons
to an eleven-wire product of five sorted pairs. If the
preparation cannot balance by the preceding path argument,
all five earlier pairs meet the projected fourth. If the
remaining singleton participates, each earlier pair is met
once. The interaction components are paths on three, four
and four wires. If the singleton does not participate,
one earlier pair is met twice and the other four once.
The components are paths on six and four wires, plus the
singleton. An alternating cycle would require at least two
earlier pairs to be met twice.

Checking the orientations of these two path patterns gives
160 cases without a balancing path. Untangling and checking
signed image equivalence leaves six representatives. Their
next layer must have four or five effective comparisons,
by $C_5(11)\ge12$. Reuse the nine- and ten-real preparation
bounds and the checked D(17) five-layer images on the
children. The resulting [catalogues](results/unbalanced-eleven-catalogues.json)
contain every feasible projected fifth. Each retained row
is allowed in this check, with its own completion still
subject to the later layers.

| Form | Fifths before the smaller-width tests | Retained size four | Retained size five |
| ---: | ---: | ---: | ---: |
| 1 | 6,000 | 0 | 10 |
| 2 | 6,000 | 0 | 11 |
| 3 | 7,380 | 8 | 67 |
| 4 | 7,815 | 43 | 175 |
| 5 | 7,815 | 7 | 127 |
| 6 | 7,815 | 23 | 139 |
| Total | 42,825 | 81 | 529 |

The first two forms force a fifth-layer peak even though
their preparations have no balancing path. The other forms
give restrictions on which wires can meet in the fifth.
The same six checked tables apply to a copy in any signed
placement. The verifier checks the projected image map and
transports the table through the deterministic fourth
comparisons before joining it with the other views.

In the same size-six sample of `n18-r0410`, 4,580 fourths
pass the count scopes and 693 of them fail the earlier
balanced-peak test. Of the remaining fourths, 676 admit a
placement of the new tables. The tables exclude 137 by
themselves and 377 when joined with the balanced-peak
requirements. This measures pruning before the existing
nine-wire join, which already closes this sample. The
`n18-r0169/4047` control has no qualifying eleven-wire
product. A trial using the new tables to forbid partial
fourth projections transferred only one exclusion to
912 held-out fourths, and the balanced-peak test also
excluded that fourth.

~~~sh
export PYTHONPATH=thin-layers:thin-layers/hand
python3 d18-search/unbalanced_eleven_catalogues.py
python3 d18-search/unbalanced_eleven_catalogues.py --cover "$remaining_cover" --sample 96
~~~

The opposite profile of three then five comparisons always
balances to four then four. Their interaction graph has at
least two paths that start and end with second-layer
comparisons, by subtracting the matching sizes component by
component. With only three first-layer comparisons, one of
these paths has at most one first-layer comparison. At a
path endpoint untouched in the first layer, the preimage
choice has no earlier order inequality to satisfy. Choose
the endpoint value so the bridge relaxes the inequality at
its other end. The preceding path proof therefore interchanges
the two matchings on this component and moves one comparison
into the first layer. More generally, for first and second
sizes $a<b$, at least $b-a-\lfloor a/2\rfloor$ disjoint
second-heavy paths can be moved this way when this number
is positive. A nonmovable second-heavy path must contain
two or more first-layer comparisons.

### Counting preparation comparisons before a six-layer suffix

Let $C_d(n)$ be the minimum total number of comparisons in
a preparation on $n$ inputs followed by a sorting suffix
of depth at most $d$. The preparation may use any number
of layers. If $D(n)>d+1$, then

$$
C_d(n)\ge C_d(n-1)+2.
$$

Disjoint preparation comparisons could all run in one layer,
contrary to $D(n)>d+1$. Choose a wire used by two or more
preparation comparisons. Its first comparison has an
untouched input on that wire. Choose the sign of a sentinel
there so that it stays on the wire after this comparison.
The sentinel meets the next comparison on that wire as
well. Deleting it removes both comparisons and leaves a
sorter on $n-1$ inputs with at most $d$ suffix layers.
The sign is determined by whether the shared wire is the
minimum or maximum output of the first comparison.

The [nine-wire two-layer criterion](nine-wire-two-layer.md)
gives $C_6(9)\ge3$. Any sequence of at most two preparation
comparisons fits in two layers, with empty layers allowed.
A single sentinel in the first nonempty preparation
comparison gives $C_6(10)\ge4$. Equality at ten requires
the four comparisons to be disjoint. A repeated wire
would let one sentinel remove two, leaving at most two
comparisons on nine reals.

At eleven wires the recurrence and $D(11)\ge8$ give at
least six comparisons. Suppose exactly six suffice.
Draw an arc between consecutive comparisons on each
wire. A source is a comparison with no earlier comparison
on either wire. For each arc $u\to v$ from a source, a signed
sentinel can meet $u$ and $v$ by following their shared
wire. It must meet exactly two preparation comparisons.
Meeting more would leave at most three on ten reals.
The four remaining comparisons have to be disjoint.
If another arc had both endpoints outside $\{u,v\}$, its
comparisons would still share a real track, so the endpoints
of every source arc meet every arc.

This property schedules the six comparisons in three
slots of capacity two. Ignore isolated comparisons first.

- If a source has two successors, any arc outside that
  source joins its two successors. These three comparisons
  fit in the three slots.
- If there is one source with one successor, any other
  arcs go from that successor to at most two later
  comparisons. Put the source and successor in the
  first two slots and the later comparisons in the third.
- If there are several sources, all their arcs go to one
  common successor. It has at most two incoming and two
  outgoing arcs because it has two wires. The sources,
  common successor and later comparisons occupy the three
  successive slots.

Fill the remaining places with the isolated comparisons.
The resulting depth-nine sorter violates the proved
$T_3(11,2)\ge10$ bound. Consequently

$$
C_6(9)\ge3,\qquad C_6(10)\ge4,\qquad
C_6(n)\ge 2n-15\quad(n\ge11).
$$

For example, consider this preparation on eleven wires.

~~~text
0–4  6–7
2–4  8–9
2–5
3–5
~~~

The four comparisons on the first component have
dependency height four. A high sentinel on wire 0
deletes the first two of them. The remaining two share
wire 5, violating the ten-wire equality case.

These bounds give fourth-layer requirements without
choosing the fourth. For a signed restriction, remove
ordered comparisons from the first three layers, recording
any fixed swaps. Let $g$ be the retained count. Let $E$
contain the fourth comparisons that would compare two
unordered real values after that projection. With six
suffix layers, the fourth must hit $E$ at least
$C_6(n)-g$ times, using the lower bounds above.

At ten reals, if the earlier $g$ comparisons reuse a
track, raise the required total to five. If they are
disjoint and $e\in E$ would reuse an earlier track,
require at least $4-g$ hits in $E\setminus\{e\}$ as well.
This excludes exactly the case in which the total is
four and the fourth uses $e$. Every new requirement is
again an ordinary matching count scope. The signed
cut-two states are prepared once for the whole family
of thirds.

Across 24 predetermined perfect thirds of `n18-r0000`,
the scoped fourth count falls from 1,146,631,208 to
1,109,268,807 before checking the shared fifth matching.
Seventeen thirds have a smaller fourth count. For the
`n18-r0169/4047` control, the corresponding counts are
10,986,454 and 10,914,119. The latter's 24,807 archived
projected fourths all meet the new requirements. The
ten-wire disjointness scopes add no further reduction
on these controls.

For the fixed third
`0–6 1–7 2–11 3–14 4–17 5–8 9–12 10–15 13–16`
of `n18-r0000`, select 1,024 size-eight and 1,024 size-nine
fourths that pass the ordinary scopes and fail a new one.
The previous projected fifth-layer join admits 125 and 141
of those candidates respectively. Every one of these 266
exclusions has a nine-real witness. For example, the fourth
`0–2 1–5 4–8 7–11 9–14 10–13 12–16 15–17`
retains only `3–4` and `12–3` in track labels when inputs
`2,6,10,14` are fixed low and `1,5,9,13,17` are fixed high.
These two comparisons can prepare a nine-wire image in two
layers, contradicting the earlier eight-layer criterion.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/preparation_comparisons.py --case n18-r0000 --sample 24
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/preparation_comparisons.py \
    --archive d18-search/results/r0169-4047-fourth-frontier.json
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/preparation_comparisons.py --projected-control
~~~

### Matching requirements from signed dependency depth

Fix signed sentinels on some original inputs of a
prefix of depth $p$. Track the remaining real
inputs through the prefix. Drop an ordered comparison.
If it always swaps, drop it and exchange the two
track names. Both decisions can be checked on the
entire Boolean cube of the surviving inputs, since
thresholding commutes with min and max.

Assign level zero to every real track. Each retained
comparison takes one plus the larger of its two input
levels and assigns that level to both tracks. The
maximum level $h$ is the least depth obtained by
commuting disjoint comparisons in the retained order.
Every retained gate can be scheduled at its computed
level. A longest ordered path through gates sharing
a track needs that many levels in any such schedule.

Suppose the wide network is to finish in $d$ layers
and the restriction has $r$ real inputs with known
lower bound $D(r)\ge\delta$. The ordered residual
prefix followed by the projected continuation has
depth at most $h+d-p$. Consequently:

- If $h<\delta-(d-p)$, the wide prefix is impossible.
- If $h=\delta-(d-p)$, the next wide matching must
  compare a real track of level $h$ with another real
  track whose Boolean column is incomparable with its
  column. Otherwise the next matching adds no level
  to this restriction. The remaining suffix would
  then give total depth at most $\delta-1$.

Compute the set of qualifying physical comparisons
at the cut once per restriction. The next wide
matching must hit all such sets. This is an ordinary
matching requirement and can be joined with other
scopes before selecting a later matching.

For D(18) the known bound $D(17)\ge10$ makes every
single-sentinel restriction tight. The bound
$D(13)\ge9$ makes a thirteen-real restriction tight
when it has lost one level. For example, take
start `n18-r0175` and these two additional matchings
in zero-based wire labels.

~~~text
L3  1-16 4-9 5-8 2-6 0-14 3-10 11-12 7-13
L4  12-13 11-15 4-5 2-16 10-17 0-9 3-7 6-8 1-14
~~~

Fix wires 2, 6, 8 and 11 low and wire 5 high.
After deterministic comparisons are pruned, the
retained order fits in two layers. The six unknown
wide layers therefore leave a thirteen-wire sorter
of depth at most eight. Retaining every real-real
comparison under this restriction gives depth
three, so the contradiction uses the Boolean
order check.

In a deterministic pilot, select one third matching
for each of the 411 starts. Construct the scopes
from 2,048 sampled thirteen-real restrictions,
omitting views whose structural depth exceeds two.
A matching recurrence over free wires and still
unmet scopes counts **294,039 exclusions out of
2,699,905,665 active perfect fourth matchings**.
The exclusions occur on 124 of the chosen thirds.
These are counts for the specified sample before
other fourth-layer filters. No two-layer start is
closed by this test.

The replay also checks one six-layer preparation
per start against all 36 singleton signs. Three
of those preparations already contain a shortening
witness before choosing a seventh matching. Both
saved depth-ten seventeen-wire sorters and a
depth-eleven eighteen-wire sorter pass the control
checks.
[Replay](signed_depth_paths.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 -X faulthandler d18-search/signed_depth_paths.py
~~~

### Fifth-layer saturation from the preparation count

The preparation bound with five suffix layers is

$$
C_5(9)=7,\qquad C_5(n)\ge 2n-11\quad(n\ge9).
$$

The nine-wire checker builds the images of arbitrary preparations
with zero through six comparisons. Each preparation is a product
of its interaction components. Removing the last comparison of a
connected component leaves either a connected component or two
independent ones. This gives a recursion by wire and comparison
count. Each component image is saved up to signed equivalence,
preserving relative complement choices when taking products.
An orientation reversal at a gate is a fixed swap of its outputs
and is absorbed into the next relabelling. Every discarded image
has a checked equivalence to a representative. The five-layer
token replay excludes all 373 images, with counts
`1, 1, 2, 6, 18, 64, 281` for the seven budgets. A separate
enumeration adding one gate at a time gives the same image classes.
A known seven-layer sorter with first two sizes three and four
shows equality and is checked on all binary inputs. The general
bound follows by the two-comparison sentinel recurrence above
because $D(n)>6$ for $n\ge9$.
[Nine-wire checker](preparation_image_cover.py)

The stronger eleven-wire base below raises this bound by
one for every $n\ge11$.

At cut four, a signed ten-real restriction with exactly four
effective preparation comparisons must use five effective
comparisons in layer five, since $C_5(10)\ge9$. The earlier
six-layer bound requires the four preparation comparisons to be
disjoint. For two such restrictions, a common fifth matching
would pair up each ten-real set internally. Their intersection
must therefore have even size.

This can give a fourth-layer requirement before choosing the
fourth. At cut three, let $g_i\le4$ be the effective comparison
count and let $U_i$ be the fourth-layer edges effective on
restriction $i$. With $t_i=5-g_i$, the existing four-comparison
bound requires at least $t_i-1$ selected edges in $U_i$. If it
uses fewer than $t_i$, the restriction demands a full fifth.
The parity of the intersection after layer four is its parity
at cut three plus the parity of the number of selected edges
that cross both real sets and swap the real endpoint in exactly
one restriction. The other edges preserve intersection parity.
The contribution of each edge can be computed at cut three.
If both restrictions demand a full fifth, the fourth must leave
the intersection even.

In particular, for an initially odd intersection, the fourth
must either reach one threshold $t_i$, or use at least one
parity-flipping edge. These edges are outside both effective
scopes. The union of the two scopes and parity-flipping edges
therefore needs at least
$\min(\max(t_1,t_2-1),\max(t_2,t_1-1))$ comparisons.
This ordinary count scope can be applied during fourth generation.
For $t_1=t_2=1$ it is simply an edge hit.

There is also a nine-real explanation of the ten-real saturation.
With four independent preparation pairs, fix a low or high
sentinel to remove either endpoint of any one of those pairs.
Each of the eight resulting nine-real views has exactly three
preparation comparisons and needs four effective fifth
comparisons. A fifth with only four effective comparisons on
ten reals could retain all four only when the deleted wire is
one of its two idle real wires. It cannot do so for all eight.
The nine-real restrictions already have matching images at cut
three because all four preparation comparisons are disjoint.
Thus an exact join that sees all these nine-real restrictions
implies the ten-real peak as well. The advantage of the
ten-real rule is that it reaches into fourth generation without
first building the projected fifth domains.

In the complete perfect-third cover of `n18-r0000`, 5,348 of
22,054 classes have a relevant ten-real view, 1,730 yield a
pairwise parity requirement, and 1,664 yield an edge-hit scope
before intersecting with the legal fourth graph or the existing
scopes. Across four high-scope thirds the complete counts
used the ordinary scopes and the earlier preparation bound
$C_6(n)\ge2n-15$.

| Perfect third index | Fourths before the parity scopes | Fourths after |
| ---: | ---: | ---: |
| 1669 | 61,231,032 | 61,148,040 |
| 1670 | 36,888,615 | 36,806,679 |
| 1675 | 25,844,429 | 25,812,969 |
| 1871 | 50,140,843 | 50,031,782 |

The 109,061 removed fourths for third 1871 can be partitioned
by their first missed scope. Replaying those regions with the
previous projected omission screen left zero fourths.
The exact pair predicate also gives no additional exclusion
on the full 24,807-fourth archive of `n18-r0169/4047`.
Fixed third 8033 has no eligible ten-real view. These results
show earlier pruning on four complete families, with no
new closure past the existing projected checks in these controls.
[Fourth-layer scope checker](ten_wire_peak_scopes.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/preparation_image_cover.py
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/ten_wire_peak_scopes.py
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/ten_wire_peak_scopes.py --third-index 1669 \
    --third-index 1670 --third-index 1675 --third-index 1871
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/ten_wire_peak_scopes.py \
    --archive d18-search/results/r0169-4047-fourth-frontier.json
~~~

### Conditional fifth-layer quotas from sentinel landings

Suppose a restricted preparation on $r$ reals uses $g$
effective comparisons before the fifth layer. That layer uses
$f$ effective comparisons, with five further layers available.
For any one of the $r$ inputs, fix one extra signed sentinel.
Let it visit $h$ of the retained preparation comparisons and
land at wire $v$ at cut four. If its landing wire meets an
effective fifth comparison, set $e_v=1$, and otherwise
set $e_v=0$. The resulting preparation on $r-1$ reals
uses at most $g+f-h-e_v$ comparisons. Consequently

$$
g+f\ge C_5(r),\qquad g+f\ge C_5(r-1)+h+e_v .
$$

This applies to any lower bounds $b_r$ on $C_5(r)$ at
adjacent widths. If the longest singleton path has $H$
visits at cut four, require at least
$\max(b_r,b_{r-1}+H)-g$ effective fifth comparisons.
When $b_{r-1}+H$ attains that maximum, require one more
if the fifth uses any landing of a longest singleton path
in an effective comparison. Thus one signed restriction
gives a count scope and an additional quota conditional
on the selected edges. Ordered comparisons contribute
no counts and carry the landing labels by fixed routing.

To compute the path information, keep at each wire the
largest visit count of a low sentinel and of a high
sentinel that can reach it. At an effective comparator
only the low output can retain a low sentinel, with
count one plus the larger incoming low count. The high
output is dual. Fixed routing permutes both arrays.
Prepare these arrays and the retained Boolean functions
once at cut three, then project the fourth to obtain
the fifth scope. The optimized projection agreed with
1,680 independent controls that traced every individual
sentinel. The known eleven-layer sorter also passed the
check on signed restrictions to ten through eighteen reals.

For example, in partition `10605` of fixed third `8033`,
take the fourth
`0–2 1–14 3–9 4–10 5–8 6–16 11–12 13–15`.
Fix input 4 low and inputs 3, 10, 11, 14, 15 and 17 high.
There are nine effective preparation comparisons on the
eleven reals. The only fifth left by the earlier join
and shared-track scopes has two effective comparisons,
`9–11` and `12–13`. Fixing one more low sentinel at input
12 deletes two comparisons before the fifth and lands
on wire 11. The fifth therefore deletes another one.
The resulting ten-real preparation has at most eight
comparisons, below $C_5(10)\ge9$.

Across all 1,396 projected fourths of partition `10605`,
the earlier joins and D(17) shared-track scopes leave
23,919 fifths. Using the earlier bound $b_r=2r-11$,
searching eleven- and twelve-real
restrictions with at most ten and twelve preparation
comparisons respectively excludes 215 of those fifths.
Of these, 83 meet all the unconditional count quotas and
fail a conditional one. Nine normalized fourths have no
remaining fifth. Seven saved eleven-real placements
suffice to replay all nine closures, covering all 28 of
their fifths. The same seven placements, prepared once,
exclude 13 of 11,301 fifths on the separate complete
projected partition `20536`, with no newly closed fourths.
Each of those 13 passes the unconditional counts.
[Closure certificate](results/r0169-8033-preparation-landings.json)

The standard shared-track rule and cut-five bank together
exclude all 26,811 fifths generated in the complete proof
of partition `10605`. The new certificate proves a subset
earlier and leaves the default replay as it was.

When the direct preparation count has already been checked
on every signed restriction of the next smaller width,
the singleton landing test adds no exclusions. Fixing the
extra sentinel is itself one of those signed restrictions.
The direct projection deletes at least the gates visited
by that sentinel and can discard additional comparisons
that become ordered. Consequently, failure of the guarded
count would already fail the direct smaller count. This
explains the fourth-layer control using the six-layer bounds.
It adds zero fourth exclusions on the 24,807 archived
projected fourths of `4047` and the 678,648 saved projected
fourths in the 127 then-open partitions of `8033`. The
conditional rule can summarize restrictions or add a test
where the smaller-width count screen is absent.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/preparation_landings.py
~~~

### The sharp six-layer preparation count on eleven wires

The preparation count strengthens to

$$
C_6(11)=8,\qquad C_6(n)\ge 2n-14\quad(n\ge11).
$$

The earlier argument already excludes six or fewer comparisons
on eleven wires. The image-cover recursion gives 1,514
seven-comparison candidates. The six-layer count bounds on
ten and nine reals remove 1,227 and 105 respectively by fixing
inputs. At ten reals the four-comparison equality case still
requires disjoint gates. The checked six-layer D(17) image
bank excludes 92 more, leaving 90 parents.

The first of six suffix layers must use four or five effective
comparisons, since the resulting preparation before a five-layer
suffix must use at least $C_5(11)\ge11$ in total. Fix one or two
sentinels within the eleven-real preparation and let $P$ be their
landing positions. If its remaining preparation uses $a$ gates,
a first suffix matching $M$ of size $s$ must satisfy

$$
\#\{e\in M:e\cap P\ne\varnothing\}\le
s+a-C_5(11-|P|).
$$

For fixed idle positions, the left side is the number of used
wires in $P$ minus one if its two wires are paired together.
Therefore each restriction either allows the idle set,
rules it out, or forces a specific comparison. Combine the
forced pairs and enumerate perfect covers of the remaining
used wires on the effective edge graph. The same formula
applies to larger sets $P$ by subtracting the number of
selected edges entirely within $P$.

The resulting 14,734 first matchings are cut to 10,039 across
37 parents by replaying the exact signed preparations, now
including the first matching. These give 1,856 distinct
five-layer images after checked relabellings. All have checked
signed inclusions of previously refuted D(17) images, with
1,853 proofs on nine reals, two on ten and one on eleven.
A saved eight-layer sorter with first two comparison counts
three and five verifies the upper bound on all 2,048 inputs.
The two-comparison sentinel recurrence gives the new bound
at every higher width. The fourth-count checker now uses it.

It is tight at twelve wires as well. In Dobbelaere's eight-layer
sorter, move comparisons $3$–$5$ and $6$–$8$ from layer two
to layer three, and move $5$–$6$ from layer three to layer
four. Every comparison keeps its order relative to comparisons
sharing a wire. The resulting network has ten comparisons
before its final six layers. The checker validates its layers
and all 4,096 binary inputs, proving $C_6(12)=10$.
[Rescheduled certificate](results/twelve-wire-six-layer-preparation.json) · [Source sorter](https://bertdobbelaere.github.io/sorting_networks.html#N12L40D8)

For a fixed network this rescheduling can be found by
computing the longest successor chain from each comparison,
following the next comparison on either of its wires.
A gate can be scheduled in the last $d$ layers exactly
when its chain contains at most $d$ comparisons. Lay out
the eligible gates by decreasing chain length, and leave
the other gates in preparation order. This minimizes the
preparation count among schedules obtained by commuting
disjoint gates.

| Fixed third | Fourth count with the earlier preparation bound | Fourth count with the new bound |
| --- | ---: | ---: |
| `n18-r0000` projected control above | 31,944,440 | 30,515,224 |
| `n18-r0169/4047` | 10,914,119 | 5,616,735 |

These counts cover the complete legal fourth families after
the ordinary scopes and before the projected fifth join.
An additional 897 of the 24,807 archived projected fourths of
`4047` fail the stronger scopes. That frontier already has
a complete proof. On the saved native journal for `8033`,
161 of 678,648 projected fourths from 127 open partitions
fail the stronger scopes. Every one of those partitions
still has a projected fourth after the check.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/six_layer_preparation.py
~~~

### Raising the five-layer preparation bound above eleven wires

An eleven-wire preparation with eleven comparisons and a
five-layer completion could let no signed singleton visit
three preparation comparisons. Otherwise the remaining ten
reals would have at most eight, below the bound $C_5(10)\ge9$. This is a
hereditary restriction on the preparation before its suffix is
chosen.

Use the earlier image-cover recursion with this path limit
inside each independent interaction component. A path of
length three in a partial component remains a witness even
when the remaining gates are appended. The image quotient
is sound with this pruning. Replacing a partial component
by its signed-equivalent representative preserves comparison
counts and the depths of the later layers after untangling.
If the representative has a forbidden path, a completion of
the original would therefore supply a completion of the
representative and violate the ten-wire bound.

The restricted cover has 84,195 images. Checked nine-wire
D(17) inclusions exclude 84,191. A two-sentinel restriction
has fewer than seven preparation comparisons for one
further image. Of the remaining three, one closes by a
supplemental D(17) inclusion and two by the exact five-layer
token replay. The verified sparse eleven-wire sorter gives
the upper bound of thirteen preparation comparisons. The
result and the two-comparison sentinel recurrence give

$$
12\le C_5(11)\le13,\qquad C_5(n)\ge 2n-10\quad(n\ge11).
$$

The sentinel-landing checker uses the stronger bounds at
both widths in its conditional inequality. At eleven reals
this raises the unconditional quota by one, up to the point
where the projected ten-wire bound already gives as much.
At twelve reals and above it raises both terms by one.

On all 1,504 saved projected fourths of partition `11265`
of `8033`, the earlier catalogue joins and D(17) track
scopes leave 33,470 fifths. Checking the same eleven- and
twelve-real placements with both bounds excludes 96 fifths
with the earlier bound and 857 with the stronger one.
Six normalized fourths close, including four that retained
fifths under the earlier bound. Six saved placements suffice
for those six proofs. They join the seven from partition
`10605` in one certificate proving all 15 fourths and their
51 fifths with thirteen placements.
[Combined landing certificate](results/r0169-8033-preparation-landings.json)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/five_layer_preparation.py
~~~

### A sharp four-layer preparation bound

Let $C_4(r)$ count the comparisons in a preparation
before a four-layer sorting suffix. The inequality
$D(5)\ge5$ gives $C_4(5)\ge1$. Fixing a singleton
through a preparation comparison gives $C_4(6)\ge2$.
Equality on six wires requires disjoint comparisons.
A signed singleton can meet two comparisons on any
reused track, which would leave no preparation on
five wires.

For $r\ge7$, $D(r)>5$. Disjoint preparation
comparisons would fit into one layer, so the
two-comparison deletion recurrence applies.
It gives $C_4(7)\ge4$. At equality, every singleton
meets at most two comparisons. There are 12
seven-wire images under this restriction. Eight
violate the six-wire equality condition after
deletion. Four exact suffix replays settle the
rest, giving $C_4(7)\ge5$ and $C_4(8)\ge7$.

The checker builds the next catalogues by connected
comparison components. It carries each image with
the preparation that realizes it and identifies
images only by checked signed equivalence. A path
that has already met too many preparation
comparisons keeps those visits when more gates are
appended. The singleton bounds therefore also prune
the component recursion.

| Wires | Preparation comparisons | Image classes | Excluded by smaller widths | Direct suffix replays | With a completion |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 7 | 4 | 12 | 8 | 4 | 0 |
| 7 | 5 | 52 | 18 | 34 | 22 |
| 8 | 7 | 238 | 188 | 50 | 13 |
| 9 | 9 | 2,944 | 2,944 | 0 | 0 |
| 9 | 10 | 177,155 | 171,320 | 5,835 | 0 |

On nine wires with ten preparation comparisons,
a three-hit singleton leaves at most seven
comparisons on eight wires. At equality the
restricted image must admit a four-layer suffix.
If a second singleton would then remove three
comparisons, the preparation on seven wires falls
below five. Otherwise the checker tries to identify
the eight-wire image with one of the refuted
equality images. These steps remove 118,651 and
42,574 classes respectively. A further 10,095
fail the eight-wire count directly.

A seven-layer nine-wire sorter with 11 comparisons
in its first three layers gives the upper bound.
The checker verifies it on all 512 binary inputs.
Consequently

$$
C_4(9)=11,\qquad C_4(r)\ge 2r-7\quad(r\ge9).
$$

This has a useful equality consequence at cut
five. A nine-real projection with the minimum
$C_5(9)=7$ must retain four effective comparisons
in layer six, leaving exactly one of its real wires
idle. Three comparisons in that layer would leave
a nine-wire preparation below $C_4(9)$.
[Four-layer preparation checker](four_layer_preparation.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/four_layer_preparation.py
~~~

#### Sharing a sixth matching on the half-blind views

The [two-layer cover](nine-wire-prefix-cover.md#simultaneous-comparison-counts)
has 411 saved choices of layers three through five
that meet the simultaneous nine-real comparison
counts. On each signed restriction of such a
prefix, let $g$ be the effective comparisons
already used. The sixth matching must use at
least $C_4(r)-g$ comparisons from the scope of
unordered real pairs. The nine-real component
theorem also requires a crossing for every
partition into three nonempty groups of the
current components.

The checker branches on a scope that still needs
a comparison. It partitions its extensions by
their first chosen edge in the scope. When an edge
is chosen, it removes incident alternatives and
lowers the quotas of every scope that contains
that edge. The same physical matching must meet
the conditions of every signed projection.

| Restrictions used | Excluded with ten at nine reals | Additional exclusions with eleven | Still admit a scoped sixth |
| --- | ---: | ---: | ---: |
| Nine-real views and one further deletion | 7 | 173 | 231 |
| Also release one sentinel to make ten reals | 8 | 172 | 231 |

Both rows leave the same 231 prefixes. The
shared-matching counts concern the saved
five-layer prefixes, one per two-layer start.
Across 175 small matching problems the scope
search agrees with direct enumeration.

Checking all 512 one-sentinel-per-first-pair
placements per start gives a stronger baseline
than the half-blind views. The earlier five-layer
bound alone refutes 400 of the saved prefixes.
Each of the 11 left has a checked common sixth
matching under the previous four-layer floor of
ten. All 11 lose every common sixth when the floor
is eleven. The independent native matching
counter also returns zero on those 11 joins.
The same full-nine check still admits sixth
matchings on all 48 saved five-layer beam controls.
[Shared-sixth checker](half_blind_sixth_scopes.py) · [Full census](results/half-blind-sixth-scope-census.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/half_blind_sixth_scopes.py --full-nine
~~~

#### Exact five-layer proofs at the nine-wire equality

The comparison bound $C_5(9)=7$ leaves equality
images with different outcomes. The full
component cover for seven comparisons contains
1,438 image classes. Exact five-layer replay
refutes 1,333 and accepts 105.

On the saved half-blind count witnesses, there
are 1,989 seven-comparison projections across
404 starts. Normalize the real-track labels
before replaying the suffix. Each placed image
is checked against direct propagation of all
512 rows through the corresponding wide prefix.
The projections use 297 distinct images under
checked signed equivalence. Of those, 259 are
refuted, ruling out the saved continuation at
397 starts. The catalogue records the narrow
preparations for reuse through other placements.
[Equality checker](half_blind_equality_fifths.py) · [Equality catalogue](results/nine-wire-five-layer-equality.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/half_blind_equality_fifths.py --full
~~~

### A shared fifth and sixth must meet both comparison budgets

For a signed restriction with $r$ real tracks and $g$
effective comparisons through the fourth, let $a$ be the
number of fifth comparisons joining two reals. Let $b$
count the sixth comparisons joining two reals after the
fifth has routed their tracks. Every completion satisfies
$$a\ge C_5(r)-g,\qquad a+b\ge C_4(r)-g.$$
These counts include any already ordered comparisons in
the restricted image, so they give necessary conditions.
A comparison in both consecutive physical layers is
ordered when it reaches the second of the layers. Remove
such repetitions before applying the conditions.

For several restrictions at once, label each physical
wire by its vector of low, real, and high track types.
A fifth comparison sends the componentwise minimum and
maximum of its two type vectors to the respective ends.
It spends one omission in every restriction where exactly
one endpoint is real. Group fifth comparisons crossing
different real membership patterns by the types of their
two wires. On the complete mate graph, only the multiset
of routed endpoint pairs matters to the sixth. All
remaining wires of the same real membership can be
paired until at most one remains in each class. Adding
such a comparison and dropping a repetition from the
sixth preserves the required total in every restriction,
since both endpoints keep their real membership.
The sixth then has one common matching problem with the
representative fifth edges forbidden. This tests the
two budgets exactly on the complete mate graph. The
checker agreed with direct enumeration on 480 small
signed matching problems.

On the 411 saved choices of third and fourth, examine
all 512 normalized signed placements retaining nine
reals. A placement with $g<3$ gives an earlier
obstruction, and a placement with $g=3$ demands at
least four real-real comparisons in the fifth and eight
across the fifth and sixth. Also test the ten-real
placements made by releasing one sentinel when they
leave exactly four effective comparisons.

| Placements | Earlier comparison count | First matching alone | Both matchings | Two matchings exist in the relaxation | No applicable views |
| --- | ---: | ---: | ---: | ---: | ---: |
| Tight nine-real | 52 | 104 | 24 | 137 | 94 |
| Also tight ten-real | 52 | 107 | 21 | 137 | 94 |

The two rows exclude the same saved four-layer prefixes.
Each of the 24 two-matching exclusions in the first row
admits a pair under the previous floor $C_4(9)\ge10$.
For the saved fourth at n18-r0097, one physical fifth
even passes exact five-layer suffix replay on all tight
nine-real placements. The two-layer obstruction rules
out that prefix using three of the views.
[Budget checker](consecutive_matching_budgets.py) · [Census](results/consecutive-matching-budgets-census.json.gz) · [Exact fifth witness](results/consecutive-fifth-witness.json)

Two-layer obstructions can be reused before the fourth
matching has been chosen. For a fixed third and a small
set of signed views, label a possible fourth edge by its
change to the multiset of type vectors and by the views
in which it is an effective comparison. The multiset
change subtracts the two input vectors and adds their
componentwise minimum and maximum. These changes and
the effective counts add across disjoint edges. Every
fourth with the same multiset of nonzero edge labels
therefore reaches the same two-layer problem. Edges
with zero change and zero charges can vary freely.
The resulting families can be counted by first choosing
the edges with nonzero labels and then counting matchings
on the graph of zero-label edges by vertex subset.
Direct enumeration agreed on 140 small matching families.

The 24 saved fourths give 21 obstructions using three
views and three using four. Their families cover
61,353,019 labelled fourths across 24 fixed thirds before
the earlier screens. For n18-r0097, one three-view
obstruction covers 6,575,181 fourths. Of these,
1,721,818 pass both the single-sentinel depth scopes
and the 512 normalized nine-real comparison scopes.
They include 1,057,462 size-seven fourths, 625,248
size-eight fourths, and 39,108 size-nine fourths.
The counts apply to those fixed thirds. Families can
overlap exclusions from other proof rules.
[Family checker](consecutive_budget_guards.py) · [Guard census](results/consecutive-fourth-budget-guards.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/consecutive_matching_budgets.py
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/consecutive_budget_guards.py --case n18-r0097 --earlier-scopes \
  --fifth-witness d18-search/results/consecutive-fifth-witness.json
~~~

#### Reusing the overlap of three real supports

For a fifth comparison whose endpoints have different
real memberships, allow either endpoint to retain the real
track in each view where exactly one is real. This
relaxes the signed routing while keeping the same fifth
edge and the rule against repeating that edge in the sixth.
Membership patterns now suffice to decide the relaxed
problem. An exclusion applies to every sentinel signing
with those real supports and bounds.

With three views, the populations of all eight membership
classes follow from the three support sizes, the three
pairwise intersections, the common intersection, and the
ambient width. Relabelling the views and the wires
preserves the matching problem.

One obstruction holds at every odd common size. Let
the three supports consist of an odd common set $U$
and two private wires per view, with the three private
pairs disjoint. Suppose every view can omit at most
one real endpoint per layer. Each edge from a common
wire to a wire missing from at least two views uses
at least two of the three omissions. In particular,
at most one edge leaves $U$ in the fifth. Consider
that edge and the possible routings through it.

* If no edge leaves $U$, its odd size consumes an
  omission in every view. Each private pair is then
  a fifth comparison. In the sixth each private pair
  needs a real mate outside the pair, since its two
  wires cannot compare again and cannot both be omitted.
  All such mates are common, and at most one sixth
  edge can leave the common set.
* If the fifth edge goes to a private wire of view $i$,
  both other views spend their omissions on that edge.
  Their private pairs must be fifth comparisons. After
  routing, every external real mate of either of these
  pairs is real in view $i$. Their two required sixth
  edges would spend two omissions in view $i$.
* If the fifth edge goes to an exterior wire, it spends
  all three omissions. Every private pair is a fifth
  comparison. If the routing leaves the three memberships
  together, the sixth has the same obstacle as in the first
  case. Otherwise the two routed endpoints carry two
  views and one view respectively. Call the two-view
  endpoint $z$, real in views $i$ and $j$. Neither private
  pair can repeat, so each needs a real mate among the
  remaining common wires or $z$. At most one sixth edge
  can join a common wire to either private pair, since
  both edges would spend an omission in the third view.
  Thus one pair, say $i$, uses a common mate, and $j$ uses
  $z$. The latter edge spends the omission in view $i$.
  The other private wire of $i$ now needs a real mate and
  has none available.

This proves the example with seven common wires in the
18-wire table and applies to any number of exterior wires.

The complete table for the tight nine- and ten-real quotas
has 1,000 triple patterns on 18 wires. Each nine-real
view has three effective preparation comparisons at cut
four. Each ten-real view has four.

| Real counts | First matching excluded | Both matchings excluded | Relaxed pair exists |
| --- | ---: | ---: | ---: |
| 9, 9, 9 | 0 | 29 | 136 |
| 9, 9, 10 | 70 | 33 | 247 |
| 9, 10, 10 | 220 | 8 | 107 |
| 10, 10, 10 | 125 | 0 | 25 |

The 70 two-matching obstructions form a reusable table.
For a fixed third, compute the effective comparison
scope of each signed view once. A fourth determines its
tight views by counting hits in those scopes and routing
the selected views. Their triple intersections can then
be looked up without searching for either matching.

After the earlier preparation count, this lookup finds
67 obstructions among the 411 saved third and fourth
pairs. The full shared matching check already excludes
all 67. It detects 63 in the first matching and four
only after joining both matchings. On the independently
archived residual of 24,807 fourths for fixed third
n18-r0169/4047, five nine-real patterns establish 20
of the existing exclusions. They cover two size-seven
and 18 size-eight fourths. Each was independently
checked by restricting the full four-layer prefix and
replaying its three supports.
[Triple checker](consecutive_incidence.py) · [Catalogue and replay data](results/consecutive-incidence-census.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/consecutive_incidence.py --release-one \
  --archive d18-search/results/r0169-4047-fourth-frontier.json
~~~

#### A width reduction for the joint matching test

Suppose view $i$ has $r_i$ reals and requires at least
$t_i$ real-real comparisons across the two matchings.
It can omit at most $2(r_i-t_i)$ real endpoints across
both. Let $B$ be the sum of those omission budgets.
Every comparison crossing two different memberships
spends an omission in at least one view. Across both
layers there are therefore at most $B$ such comparisons.

In a class of identical input type vectors, retain the
parity of its population and at least $B+4$ representatives
if the class originally has that many. Remove the excess
in pairs. For a view in which the class is real, subtract
one from its first-layer requirement and two from its
total requirement for every pair removed. This preserves
feasibility of the joint matching test. With free routing,
the same reduction works on classes of equal real
membership.

To see this, fix the crossing comparisons and their
routed memberships in both layers. A crossing in the first
uses at most one member of the chosen class. After this
step a crossing in the second uses at most one further
member whose membership remained unchanged in the first.
At most $B$ members of the class need to be preserved
for these edges. Taking the class down to $B+4$ or
$B+5$ leaves at least four such members available in
each layer. Pair the unassigned members within their
membership class in the first. In the second, the remaining
vertices of that membership can be paired up to parity
while avoiding first-layer repetitions. A complete graph
on at least four vertices still has a matching of size
$\lfloor m/2\rfloor$ after deleting a matching. These
replacements preserve the crossing edges and achieve the
adjusted requirements. The same argument restores the
removed pairs.

For a fixed number of views and a fixed omission budget,
this bounds the number of wires that the two-matching
test must inspect independently of the original width.
The two routing versions agreed with exhaustive matching
enumeration on 480 small controls each. The compressed
and uncompressed checks agreed on 1,067 instances in
which compression removed at least one pair, including
widths above 18.

#### Applying the overlap proof before choosing the fourth

Fix any three signed views at cut three. Label each
possible fourth edge with seven changes. The first
three record which views charge an effective
comparison. The next four are the changes in the
three pairwise real intersections and the common
real intersection. Each change is computed on the
two endpoint columns by routing their track types
through that edge. Because matching edges are
disjoint, the seven changes add to the cut-three
totals. Edges with zero change are unrestricted.

Group the edges by their nonzero changes. A profile
gives the number of selected edges in each group.
For deciding whether a profile is attainable in a
mate graph, ask for one matching meeting the
profile's lower quota in each group. The groups
are disjoint sets of edges, so any surplus edges
can be deleted independently. This recovers the
exact profile. Cache that matching test for profiles
visited by more than one set of group bounds.

Given lower and upper bounds on the group counts,
check all attainable profiles within them. A profile
is excluded if one view falls below its preparation
count or if the three views are tight and their
intersection pattern is a known obstruction.
Profiles with no matching in the mate graph can
also be discarded. Starting with one seed profile,
widen the group bounds as long as every remaining
profile is excluded. This proves an entire family
of fourth matchings with one set of signed views.

The family gives a requirement in an unfinished
fourth. Once the chosen edges meet the lower bounds,
an extension that could sort must exceed some
group's upper bound. For each group, keep its
remaining edges and the number needed to exceed
the bound. Discard a group if its remaining graph
cannot supply that many edges. If none remain, the
partial fourth is already refuted. Otherwise the
remaining groups give a disjunction of ordinary
matching quotas. Taking their union with the
smallest quota gives a weaker single scope.

On fixed third n18-r0169/4047, one seed uses three
nine-real views. The fixed profile and the widened
family have the following exact counts after the
641 earlier structural and preparation scopes.
The counts are of labelled fourths.

| Size of fourth | Fixed profile | Widened family | Refuted before the last edge in edge order |
| ---: | ---: | ---: | ---: |
| 7 | 96 | 776 | 12 |
| 8 | 8,832 | 13,024 | 5,852 |
| 9 | 1,632 | 3,600 | 3,248 |
| Total | 10,560 | 17,400 | 9,112 |

The last column uses the group quotas at each
partial matching in increasing edge order. The
single union scope at the initial trigger for this
family is already implied by the earlier screens.
The improvement comes from retaining the
individual group bounds. The 9,112 counts are
from the edge-order replay, with no timing claim
for the production traversal.

The cut-two signed transport applies to these
groups as well. When the third has the same
sensitive comparisons, the remaining third edges
differ only by common fixed swaps. Under the
resulting relabelling, reversing the orientation of
a fourth comparator only swaps its two routed
endpoint columns. The effective comparison counts
and the real intersections are invariant under that
swap. The verifier checks all three signed images
and all the nonzero edge groups on the new third,
then applies the original group bounds. No new
fifth or sixth test is needed for the transport.

The same proof transfers to all five other
size-eight thirds with the required cut-two
projection at this start. There are 576,416
labelled fourths across those five fixed thirds
after the single-sentinel depth requirements and
normalized nine-real count scopes. The full earlier
structural and preparation scopes leave 82,904 of
these fourths, including 3,408 to 3,600 perfect
fourths per third. These are families of excluded
continuations of individual thirds. On a separate
saved third of n18-r0165,
one guard excludes 50 perfect fourths after
4,828 ordinary and preparation scopes.

Direct enumeration agreed with the bounded-profile
and escape-quota checks on 250 small matching
graphs. A separate check matched the seven totals
to direct signed propagation through 400 full
four-layer restrictions.
[Fourth-scope checker](consecutive_fourth_scopes.py) · [Replay data](results/consecutive-fourth-scope-census.json.gz)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/consecutive_fourth_scopes.py --hit 2 --count --partials --transport
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/consecutive_fourth_scopes.py --case n18-r0165 --count
~~~

### Joint omission budgets transfer across thirds

Let $R_i$ be the routed real support of a signed restriction
after the fourth. If the restriction retains $g_i$ effective
preparation comparisons, its fifth must use at least
$C_5(|R_i|)-g_i$ effective comparisons. Give $R_i$ a budget
of $|R_i|-2(C_5(|R_i|)-g_i)$ omissions. An idle real wire
or one paired outside $R_i$ spends one omission.
Ignoring comparisons that are ordered inside the restriction
gives a relaxation. An obstruction in this complete mate
graph therefore excludes every possible fifth.

For any list of supports and omission budgets, the
complete mate graph can be checked on just the membership
patterns with odd multiplicity. A wire has one membership
bit for each support. Pad the ambient wire count to even
with a wire outside all supports if necessary. Completing
a partial matching to a perfect matching can only lower
its omissions. Now contract the perfect matching to a
multigraph on the membership patterns and discard loops.
Pairings between different patterns spend one omission in
each bit where they differ. The odd-degree vertices of
the multigraph are precisely the patterns of odd
multiplicity. Decompose its edges into trails pairing
odd-degree vertices and closed trails. Replace each trail
between odd patterns by a single pair of its endpoints.
In every coordinate the new pair spends at most what the
trail spent. Conversely, a matching on the odd patterns
can be realized on one wire from each such pattern, with
all other wires paired inside their own patterns. Deleting
the dummy wire leaves the same omission counts. This gives
an exact dynamic program on remaining odd patterns and
remaining budget per support. It allows unequal budgets
and supports of both parities.
[Omission checker](matching_omission_budgets.py) ·
[D(17) Hamming costs](d17_feedback_round9_frontier.md#3-a-cheap-exact-construction-from-hamming-costs)

The fourth matters to this test through the effective
comparison counts and changes in membership-pattern parity.
Outside the effective scopes, a comparison changes parity
only if some of the views with exactly one real endpoint
move their real endpoint and some keep it. If all such
views swap, the two membership
patterns exchange and their parities are unchanged. Thus
fixing the fourth's projection on the effective scopes and
these differing swaps suffices to exclude an entire family.

The same proof transports across a family of thirds. Return
to the original signed placements at cut two and record any
comparison that is effective in a view, or that has conflicting
fixed routing among the views. Fix the seed third's projection
on those comparisons. Each other selected comparison acts
as one common identity or swap across all views, including
their fixed values. Undo the seed's common swaps and apply
those of the new third. This carries the same views, effective
counts and semantic comparison scopes to the new third.
Relabel a family of fourths by this permutation. If a moved
comparison reverses orientation, its outputs undergo one
additional common swap, which leaves all membership-pattern
parities unchanged.

On the full 24,807-fourth archived residual of `n18-r0169/4047`,
509 nine- and ten-real views exclude 17 fourths at peak
budgets and 10 more when views one comparison below peak
are allowed into the join. The exclusions come from 19
distinct fourth projections. The largest peak-only proof
has a broad legal family before count scopes, and every
member of that family already fails the earlier count scopes.

The largest proof using relaxed budgets has seven nine-real
views, four with budget one and three with budget three.
It fixes a single fourth comparison in a scope of 63.
At its source third, 115,701 legal fourths satisfy that
projection. The ordinary and preparation count scopes
leave 272, including 258 of sizes eight and nine. Four
are in the archived projected residual. At cut two, the
same signed placements can be transported across 1,568
labelled size-eight thirds and 32 size-nine thirds. The
specific size-eight seed fourth remains nonredundant on
518 of those size-eight thirds and on zero of those
size-nine thirds. Each of those 518 seed fourths fails an
earlier count scope. For eight separately sampled size-eight
thirds, transporting the entire family and applying the
earlier count scopes leaves 374 size-eight or size-nine
fourths across four of those thirds. The same proof excludes
all 374. The existing projected nine-wire catalogue join
also excludes all 374. The transported proof certifies
them before that join. Eight sampled size-nine thirds
give zero fourths after the count scopes.
The other fourths at those thirds remain to be accounted for.
[Archive and transport check](preparation_omissions.py)

For an earlier test on `n18-r0000`, two saturated ten-real
supports split the fifth into four membership blocks. A
third saturated nine-real support that meets three blocks
oddly would spend three omissions despite a budget of one.
Among all 22,054 perfect-third classes, 442 supplied
1,642 candidate scopes beyond the earlier two-view
parity test. In every candidate the older fourth requirements
already force at least one restriction below its peak.
The three-support version therefore adds no early fourth
exclusion on that complete control.

~~~sh
PYTHONPATH=d18-search:thin-layers:thin-layers/hand \
  python3 d18-search/preparation_omissions.py --check-transport
~~~

### Conditioning the next matching on the last layer

In a signed restriction of a sorting completion, let $r$ wires
be real and let $\ell$ fixed values be low. The real outputs
occupy positions $\ell$ through $\ell+r-1$. This follows even
for a signed slice at a later cut. The all-one real word locates
all low sentinels at the start of the sorted output. The all-zero
real word locates the high sentinels at the end. Both words
belong to every embedded full comparator-prefix image.

Normalize the wide last layer to adjacent comparisons and pad it
to a maximal adjacent matching. The local last layer of the
restriction is its restriction to the real rank interval. If bit
$i$ of $M$ denotes the comparison $(i,i+1)$, the local mask is

$$
(M\mathbin{\gg}\ell)\ \mathbin{\&}\ (2^{r-1}-1).
$$

An image map using global complementation reflects the local mask.
A wire permutation of the image gives the map of the first suffix
matching. It does not permute the local output ranks. To see this,
push the permutation through the suffix and untangle the induced
comparators. On the standard sorted chain in the reference image
the untangled comparators act trivially. The resulting output map
therefore agrees with the sorted rank order. The same argument
with all values reversed gives the reflection in the complemented
case.

For each possible wide last layer, join the narrow first-matching
catalogues conditioned on its projected masks. Both the selected
edges and their absence on intersecting scopes must agree, as in
the original first-matching join. An impossible join for every
wide last layer excludes the wide prefix. Maximal adjacency gives
114 wide last layers at width eighteen. Different last layers
with identical projected masks use the same join. A successful
narrow completion for one last matching also certifies every
adjacent matching extending it, by padding on idle positions.
[Fixed-ending replay](terminal_matching_compatibility.py)

To apply one of these proofs before the entering matching is
chosen, fix that matching's projection on the union of the
nonredundant comparisons touching a real wire of any selected
signed preimage. Every other comparison preserves all real
images and placements. It can permute fixed values outside those
images, leaving $\ell$ unchanged. Thus the same narrow first and
last conditions apply to the whole family.

On the saved five-layer beam, last-layer projections alone leave
a possible ending for all 46 prefixes whose selected narrow
first-match catalogues are nonempty. Conditioning the first
matchings on the last layer closes five of these prefixes using
smaller collections of views. In case 41, two signed views leave
two common sixth-matching projections before conditioning and
zero after it. Among projections of a maximal wide last layer,
both narrow catalogues require the local last edge $(1,2)$
for either sixth-matching choice, using zero-based ranks.
Their real intervals start at ranks 3 and 4. They would
therefore require the wide edges $(4,5)$ and $(5,6)$ together.
Those two views exclude 107 fifths in their
preimage family. The verified union across the five prefixes is
303 fifth matchings, including 139 outside the previous
68,587-match family archive. An additional comparison using all
saved signed input placements on the two affected four-layer
prefixes also excludes those 139 by a first-matching join.
The conditional proofs use fewer signed views.

At cut four, use the 19 checked nine-wire catalogues from the
earlier half-blind proof. For nine sampled four-layer prefixes
outside its 165 stored closures, the first-only join leaves one
to ten projected fifths. The joint test excludes all of them.
All nine have perfect third matchings. The preimage rules exclude
561 fourths across these fixed thirds. Of those, 121 pass the
earlier ordinary fourth scopes. The richer projected catalogue
screen also excludes all 121. The gain on this control is a
proof using earlier signed information and a smaller catalogue bank.
[Four-layer family replay](terminal_fourth_families.py)

The fixed-ending option is compiled separately. The usual
token executable is byte-identical under the local build, which
preserves its stored replay receipts. Direct enumeration on
three to five wires agrees with 2,592 fixed-ending queries.
Both replays accept the same `--narrow-replay-cache` directory.

~~~sh
PYTHONPATH=d18-search:thin-layers:thin-layers/hand \
  python3 d18-search/terminal_matching_compatibility.py
PYTHONPATH=d18-search:thin-layers:thin-layers/hand \
  python3 d18-search/terminal_fourth_families.py
~~~

### Sparse images require incompatible fifth matchings

Suppose the Boolean image after layer four contains a signed copy
of a two-layer image on eleven or twelve wires. Both layers of the
copy use at most four or five comparisons respectively. Restrict any
six-layer completion to that copy and prepend its two-layer
preparation. This gives a generalized eight-layer sorter, with the
same layer sizes after untangling. The eleven-wire bound S11, and
its twelve-wire consequence S12, require the first suffix layer to
use all five or six possible effective comparisons. A comparison
with a fixed value routes a real track. A pair that is always ordered
in the copied image also acts by fixed routing. Both leave real
endpoints uncovered by effective comparisons.
[S11 and S12](../thin-layers/README.md#names-used-here)

Each signed copy therefore supplies a real support $R$, an omission
budget $|R|\bmod 2$, and a ban on internal pairs that are always
ordered in either direction. Such a pair would cost two omissions.
A crossing pair costs one omission, as does an idle real wire.
Combine every ban in one fifth mate graph and charge omissions to
every affected support. The matching check first refines a partition
of the wires. Given blocks between which no comparison is possible,
each odd intersection with $R$ spends one omission. If too many
intersections are odd, the fourth is impossible. The count of odd
intersections has the same parity as $|R|$, so in every feasible case
it spends the full budget. An even intersection admits no crossing
comparison and splits its block. Iterate and check the remaining
blocks independently by memoizing their free wires and remaining
omission budgets.

The template bank drops any image that strictly contains a signed
copy of a smaller template. On the same real support the smaller
image can only add ordered pairs, so its fifth constraint implies
the larger one's. Strict inclusion chains terminate at retained
templates. The checker verifies each inclusion and retains 94 of
177 width-eleven templates and 151 of 387 width-twelve templates.

A contradiction that holds with the complete fifth mate graph
can rule out a whole fourth-layer family. In the cut-three image
choose one preimage for each word in each copied template. For each
preimage set record the unordered comparison pairs and the pairs
that act as fixed swaps. Fix the seed fourth's choices on every
unordered pair. After those effective comparisons, mark any
remaining pair on which the templates meeting an endpoint disagree
about whether it swaps. Fix the seed fourth's choices on those
pairs too. The selected marked comparisons have the same effect
as at the seed and share no endpoints with other selected pairs.
Each unmarked selected pair now acts by the same permutation on
all the real supports meeting it. A view disjoint from that pair
can change its fixed exterior word freely. Thus the remaining
comparisons move the real supports and their banned pairs by one
common permutation, preserving the fifth contradiction. The same
family is valid in any cut-three image containing the chosen
preimages.

The saved certificate for `n18-r0000` uses two source fourths
that survived the earlier projected joins and the D(17) cut-four
screen in the comparison. Each needs four eleven-wire views. The
two resulting rules exclude 261 distinct nonredundant fourths
for that fixed third, including 250 of size eight and 11 of size
nine. Applying the earlier screens to those same families leaves
198 after the ordinary and preparation scopes and the projected
join with omissions, 194 after the cut-four catalogue joins, and
109 after the D(17) cut-four screen. The last 109 consist of 101
size-eight and eight size-nine fourths. The checker reconstructs
the families and verifies the copied images and fifth contradiction
on every covered fourth. The two-layer start remains open.
[Family certificate](results/r0000-semantic-peak-families.json)

On the already settled `n18-r0169/4047` control, testing 1,024
fourths gives 95 complete-graph contradictions. All 95 can be
proved using width eleven. The same 95 seeds give family rules
covering 183 of the 24,807 archived fourths, compared with 158 if
each real placement is fixed. The test preserves the archive's
original coverage digest and checks each transported contradiction.
Separately, on all 1,396 projected fourths of partition `10605`
of the open fixed third `8033`, the sparse views exclude none,
even when joined with the earlier nine-wire requirements. These
controls measure reuse at the fourth layer.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/semantic_peak_views.py \
    --proof d18-search/results/r0000-semantic-peak-families.json
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/semantic_peak_views.py
~~~

### Reuse in the size-five verifier

The global census already had a compiled implementation of maximality
and the idle signed slices. The individual rich replay repeated those
steps in Python. The two implementations returned the same ordered
frontier on the controls below. The rich replay now uses the same
compiled screen as the global census, with the direct implementation
available for checks.

| Start | Maximal third orbits | After idle slices | Direct | Compiled |
| --- | ---: | ---: | ---: | ---: |
| `n18-r0156` | 26 | 26 | 29.39 s | 2.91 s |
| `n18-r0110` | 44 | 44 | 56.50 s | 4.70 s |
| `n18-r0010` | 37 | 37 | 123.19 s | 8.18 s |
| `n18-r0038` | 38 | 38 | 36.93 s | 3.05 s |

The screen compiled once in 2.08 seconds. A single command can
take several `--rich-size-five` arguments and share this
screen, the native replay binaries and the checked catalogues.
The full signed fourth rules now apply to new cases as well as
recorded ones. If a new case has surviving fourths, it checks
the D(17) cut-four and cut-five banks and only loads sixth
catalogues when the cut-five bank leaves a candidate.

An exhaustive early D(17) scope scan was tested on the first two
remaining `n18-r0110` thirds. It reduced the candidate counts
from 21,918 to 5,254 and from 60,186 to 18,225. The rich signed
join already yielded zero survivors on both. Elapsed time rose
from 24.96 to 53.19 seconds and from 23.33 to 25.97 seconds
in these controls. The size-five replay uses the D(17) bank
after the signed join, whose input at that point consists of
the residual fourths and fifths. On the two surviving
`n18-r0010` fourths, one archived projection to D(17)
reference 17 closes both at cut four. The replay saves
the 24 previously necessary fifth checks, the sixth
catalogue setup and the search for a new signed placement.
[The shared cut-four projection](r0381-third-cover.md#three-further-size-five-frontiers)

In a bounded transfer control on `n18-r0039`, this same
support had 302 checked placements across 9,264 eligible
fibers. None matched the effective fourth projection of
the five open candidates. Their earlier sixth mate proof
still applies. Count projection hits on open matchings
when assessing a support's coverage.

The existing six-wire rule and signed catalogue join close
`n18-r0156` and `n18-r0110`. These two size-five proofs
leave 29 such frontiers among the 411 starts.
[Replays and replacement witness](r0381-third-cover.md#the-size-five-frontiers-of-n18-r0156-and-n18-r0110)

The signed replays reject all 267,511 fourth candidates of
`n18-r0198`, all 655,534 of `n18-r0153` and all 1,808,458
of `n18-r0148`, bringing the size-five count to 385 of 411.
The first checked map per fiber gives 76 further projection
exclusions on the journals of `11858` and `8033` in five
placements of the `n18-r0010` preimage. This support has
one effective comparison. Fixing its destination to one of
the eight most frequent real-real edges in the pending
fourths finds eight more placements, excluding another
122 fourths in 60 seconds across the two journals. Each
placed support must lie inside the cut-three image, and
the fourth must have exactly the required projection.
An independent replay applies the actual fourth matching
to the placed support in all 198 cases.
[The shared cut-four projection](r0381-third-cover.md#three-further-size-five-frontiers)

On the first four `n18-r0198` thirds, the nine-wire
mate test rejects 46,958 fourths and the omission bound
rejects the other 2,331. A subsequent replay uses these
two tests alone on all 24 thirds and excludes all 267,511
fourth candidates. The default replay for this case
now uses those tests.
[Odd-component omission bound](r0381-third-cover.md#an-odd-component-obstruction-in-one-signed-view)

The final receipt audit verifies all 379 `11858`
partitions through the suffix. They account for 17,644,535
fourth candidates, 447,467 projected survivors and
28,589,904 excluded fifths. The cut-three image is
contained in four distinct size-eight source thirds,
so the completed suffix proof closes all four.
[Completed proof and four signed transfers](r0381-third-cover.md#the-completed-suffix-proof-for-target-11858)
The fixed third `8033` has 218 native partitions and 136
verified through the suffix, out of 442. Four more
suffix partitions closed with the combined nine- and eleven-wire
catalogues, covering 10,612 projected fourths and 95,848
excluded fifths. The audit matches each suffix receipt
to its exact batch in the native journal.
The next four suffix receipts bring the audit to 140 of 442
closed partitions, with 221 native screens complete. The
closed partitions account for 5,238,545 fourth candidates,
127,621 projected fourths and 1,126,491 excluded fifths.
The next eight receipts bring the total to 148 of 442
closed partitions, with 226 native screens complete.
The following batch of eight brings the total to 156 of
442. Its audit matches the closed partitions to 159,943
projected fourths and 1,341,285 excluded fifths.
Eight more compatible suffix receipts bring the verified total to
164 of 442, with 234 native partitions complete. They bring the
closed portion to 185,664 projected fourths and 1,604,071 excluded
fifths.

Applying any fourth matching to a fixed image with no
seven-layer completion gives an image with no six-layer
completion. This lets the same proof supply descendant
images without a new suffix search. A bank of 4,096 such
images from `11858` and the closed merger gave no signed
inclusion on 768 sampled `8033` fourths left by the
previous projection families.

### Transferring a partition after two fourth comparisons

Let a partition fix two fourth comparisons and allow the rest
from a given edge set. Compare the two partial images up to
a wire map that carries the four occupied wires onto one
another. The unused wires carry the rest of the fourth
matching. An image inclusion transfers a completion when
those edges map into the source partition's allowed set.
They remain disjoint from the two fixed comparisons. Apply
them to both images, carry any fixed output swaps into the
six-layer suffix, and use the resulting inclusion.
If the source proof is for canonical fourths, the canonical
representative must also fall in a closed partition.

For `8033`, the 442 partition descriptors were checked against
the exact native plan. The signed inclusion search compared
the 140 closed partitions with the other 302. The 16 image
inclusions all have equality and reflect the same two chosen
edges and the same remaining edge set under the existing
cut-three involution. They give zero new closed partitions.
Using the complete `11858` proof as the source allows any
remaining edge set. Its 379 partial images and their duals
give zero transfers in the tested two-comparison prefixes
of `8033`, `7574`, and `8728`.

The same involution supplies a small check on empty partitions.
Split by the first unequal pair of edges under the involution.
Earlier pairs are either both present or both absent, and the
smaller edge of the first unequal pair must be present. Include
the case where all pairs agree. In each case, reject a clash
among the forced comparators or a fourth-layer scope whose
minimum cannot be reached with the remaining edges. This
accounts for the 23 already empty partitions of `8033` and
seven of `11858` without testing a projected catalogue.

### Recovering completed normalized n18-r0116 thirds

The older size-six worker continued recording projected join
results after its summary ledger stopped advancing. Regenerating
the census reproduces the exact order of the 421 representatives.
The common fourth counts agree wherever the independently
recorded replays overlap. Of 303 recorded native joins, 224
exclude every fourth, including 135 representatives missing
from the completed ledgers. Combining the checked records
gives 262 direct exclusions in this normalized census.

The [third replacement](r0381-third-cover.md#replacing-one-third-comparison-with-two)
already transfers all 421 normalized representatives to larger
thirds. For a fixed-third exclusion, the recovered replay can
cover fourths with no comparison between two third-idle wires.
The additional branch requires at least one such comparison.
The target with 2,618 cut-three words now closes as a fixed
third. Both fourth classes have zero projected survivors.
The standalone verifier reuses the 328 completed partitions
in the first class before checking the other 313.
[Standalone replay](r0381-third-cover.md#a-standalone-fixed-third-proof-for-n18-r0116)

### Local matching proofs inside the omission test

For the graph of one signed view, let $M(A)$ be the largest
matching on the remaining real wires $A$. Choose $v\in A$.
Either $v$ is unmatched and the subproblem is $A-v$, or
it is matched to a neighbor $w$ and the subproblem is
$A-\{v,w\}$ with one additional comparison. If the
catalogue minimum is $m$, then $M(A)<m$ excludes the
fourth. The inequality $M(A-v)<m$ makes $v$ compulsory
in this view. The inequality $1+M(A-\{v,w\})<m$ forbids
the comparison $v$–$w$. These implications depend only
on the small graph and the minimum, so the replay can
share them when those inputs repeat.

An eight-view control using this recurrence and propagating
the compulsory mates closes 2,326 of the 2,331 earlier
joint omission rejections on four `n18-r0198` thirds,
all 2,576 on two `n18-r0156` thirds, and 3,311 of 3,883
on two `n18-r0148` thirds. The first control made 5,691
requests for small graph proofs and computed 284 distinct
answers. Paired native timings were mixed, and all controls
returned the same projected survivors.

The two-view union and intersection bound also handles
296 of the 383 `n18-r0198` cases left by the single-view
odd-component bound. It handles all 475 such cases on the
two `n18-r0156` thirds. In an `n18-r0031` control, applying
the two-view bound to slices already fixed by a partial
fourth reduced the candidates reaching the projected screen
from 97,028 to 91,701. The paired native runs took 6.74
and 7.02 seconds and returned identical projected survivors.
[Capacity proof with three checked views](r0381-third-cover.md#a-matching-capacity-bound-for-two-signed-views)

Counting edges that appear in at least one, two or three
views closes all 87 `n18-r0198` cases left by the two-view
component bound in the four-third control. An instrumented
replay of all 24 thirds closes all 267,511 fourths using
the shifted mates and the component bounds for one, two,
and three views. The last bound closes 147 fourths. A
separate derivation on the four-third control closes 11 by
deleting one vertex in the pair bound and the other 76
by maximizing the total two-view weight. The weighted
recurrence also closes all 146 cases left by the component
bounds on three `n18-r0148` thirds. On 96 cut-four join
requests each for `11858` and `8033`, the one- and two-view
component bounds give no early exclusions. The exact joins
exclude 45 and 38 fourths, respectively.
[Three counted views using one catalogue](r0381-third-cover.md#counting-comparisons-in-three-signed-views)

The signed replays close every size-five representative
of `n18-r0031` and `n18-r0073`. Their 19,481,810 fourth
candidates all fail the projected screen. The global
size-five count reaches 387 of 411.
[The two size-five replays](r0381-third-cover.md#the-size-five-frontiers-of-n18-r0031-and-n18-r0073)

### Checking retained-fourth additions by their missing outputs

Let $C_f$ be the cut-three image closed under swapping
the endpoints of the first retained fourth comparison $f$.
For an idle comparison proposed in layer three, collect
its escaped outputs outside $C_f$. A disjoint second
comparison $g$ repairs the proposal exactly when swapping
$g$ sends every missing output into $C_f$. One missing
output therefore gives a necessary test for $g$. The
replay caches the second comparisons that repair that
output and checks the whole missing set for each candidate
that survives. The witness order and native requests
stay the same.

A timing profile on two `n18-r0311` thirds put 12.16
and 13.12 seconds of the rich replay in the old retained
addition check. On twelve paired controls the production
check returned identical single and double witnesses.
The eight five-comparison controls used 3.50–3.94
seconds of CPU time with the old check and 0.56–0.68
seconds with the new check. On four eight-comparison
controls the corresponding ranges were 0.84–0.97 and
0.04–0.07 seconds. The existing `n18-r0379` retained-addition
replay checks the full images and reproduces its
candidate counts.

The existing signed rules close all 395,072 fourth
candidates for `n18-r0311` and all 4,234,776 for
`n18-r0025`, taking the size-five count to 389 of 411.
On one `n18-r0000` third, the retained-addition
change reuses all 114 native checkpoint partitions. Three
fourths survive the cut-four views, and one archived
input support excludes them by the same effective
comparison.
[Size-five and shared projection replays](r0381-third-cover.md#the-size-five-frontiers-of-n18-r0311-and-n18-r0025)

### Checking one support across multiple fourths

The cut-five exclusion depends on the input support and
the comparisons on its unordered pairs. Once a support
gives a checked D(17) refutation, any cut-four image
containing the support inherits the same restriction.
Comparisons outside the unordered pairs act by fixed
routing on the support. The replay keeps its 128 most
recent supports and checks inclusion before applying any
of their restrictions to a new cut-four image.

The paired `n18-r0000` replay excludes the same 1,659
fifths across 151 fourths with either cache setting.
Sharing supports excludes 1,121 fifths with a support
from a different fourth and reduces fresh checks from
233 to 77. The two runs took 12.92 and 12.50 seconds,
respectively. At cut four, naming the preimage wires in
the order of the checked D(17) reference lets 16 narrow
proofs serve 33 placements across seven thirds. All 110
fourth exclusions from these placements were checked
against the actual fourth matchings.

The size-five replay checks the archived projections
for a third before constructing cut-four fibers. The
archive removes 284 of the 812 projected `n18-r0000`
fourths. A paired control on the eight thirds with
archived placements gives identical surviving lists
after both checks. Summed cut-four fiber check times
fall from 58.58 to 39.60 seconds, with the same saved
native fourth partitions in both runs.

The signed replays close size five for `n18-r0000` and
`n18-r0155`, bringing the count to 391 of 411. The
`n18-r0048` replay shortens an existing size-five proof.
[Size-five replays](r0381-third-cover.md#the-size-five-frontier-of-n18-r0000)
The existing catalogue rules then close all 31,341,109
fourth candidates for `n18-r0037`, bringing the count
to 392 of 411.
[The n18-r0037 replay](r0381-third-cover.md#the-size-five-frontier-of-n18-r0037)
The same rules close all 25,203,247 fourth candidates
for `n18-r0029`, bringing the count to 393 of 411.
Adding its census to the separate size-five table preserves
the completed fixed-third receipts.
[The n18-r0029 replay](r0381-third-cover.md#the-size-five-frontier-of-n18-r0029)
The same projected join excludes all 401,828 fourths
for `n18-r0065`, bringing the count to 394 of 411.
[The n18-r0065 replay](r0381-third-cover.md#the-size-five-frontier-of-n18-r0065)
The same 112 nine-wire catalogues exclude all 2,615,553 fourths
for `n18-r0136`, bringing the count to 395 of 411.
[The n18-r0136 replay](r0381-third-cover.md#the-size-five-frontier-of-n18-r0136)
The same projected join excludes all 7,655,241 fourths for
`n18-r0024`, bringing the count to 396 of 411.
[The n18-r0024 replay](r0381-third-cover.md#the-size-five-frontier-of-n18-r0024)
The same projected join excludes all 42,064,429 fourths for
`n18-r0036`, bringing the count to 397 of 411.
[The n18-r0036 replay](r0381-third-cover.md#the-size-five-frontier-of-n18-r0036)
The same projected join excludes all 9,166,407 fourths for
`n18-r0027`, bringing the count to 398 of 411.
[The n18-r0027 replay](r0381-third-cover.md#the-size-five-frontier-of-n18-r0027)
The same projected join excludes all 9,716,412 fourths for
`n18-r0022`, bringing the count to 399 of 411.
[The n18-r0022 replay](r0381-third-cover.md#the-size-five-frontier-of-n18-r0022)
The same join excludes all 28,985,421 fourths for
`n18-r0003`, bringing the count to 400 of 411.
[The n18-r0003 replay](r0381-third-cover.md#the-size-five-frontier-of-n18-r0003)

For `n18-r0004`, the first checked trial with D(17)
one-hit scopes at cut three closes the three final
representatives of the 136-third census.
The projected join excludes their 238,059, 96,157 and
151,131 fourth candidates. On the first third, a paired
control reduces the fourth count from 2,113,714 to
618,592, with zero projected survivors in both runs.
The combined driver reuses a complete ordinary journal when
its exact request and partition plan match. It uses early
D(17) scopes for the other thirds. The two requests keep
separate journals, so a previously checked partition keeps
its own enumeration and count.

Two ordinary replays left five and ten fourths after
the cut-four views. D(17) reference 30 excludes all five
in the first third. Reference 27 excludes five in the
second, and the cut-five bank excludes all 82 fifths
from its other five fourths. The two direct references
each occur after seven fourth comparisons on a support
with three free low wires fixed at zero. The remaining
free wire has the largest label. Any comparison among
those four wires preserves the support, so each reference
excludes all ten extensions of its seven-comparison core.
The same proofs have smaller cut-three supports. Reference 30
requires zero comparisons among 47 unordered pairs. The
complemented reference 27 requires just `6–15` among 49.
Each support covers all ten extensions of its original core.

Two further ordinary journals leave 14 and 5 fourths after the
cut-four views. The first group shares references 30 and 17
across nine of its fourths. Reference 53 covers the second
group, and the cut-five bank excludes all 59 fifths from the
five fourths left in the first group. The fourth-preimage archive
now uses three previously checked narrow supports and one new
support across these four thirds. The new, one-comparison support
also excludes two projected fourths of target `7574` in native
partition `9801`.

On four already checked `n18-r0004` thirds, the narrow supports
give 1,437 signed placements. Applying their verified projection
patterns after the existing one-hit scopes would avoid 141,471 of
1,103,939 calls to the projected join. Those four thirds already
close with the existing scopes and join. The paired counts measure
pruning before the join. A broader pass finds 48,396 placements
on the exact 136-third census.

The scoped screen leaves six fourths on each of two further
thirds. On the first, two placements of a one-comparison reference
44 support and one placement of reference 30 cover all six.
The required comparison in both reference 44 placements is `15–17`.
On the second, a zero-comparison reference 82 support covers two,
and the cut-five bank excludes the four remaining fifths. All
four placements cover pairs of fourths that differ only by
the comparison `0–1`. Rechecking the four placements uses two
new narrow supports and the previously checked reference 30.

The combined audit closes all 136 distinct thirds and raises
the number of starts that can skip size five to 401 of 411.
It uses both checkpoint directories.
[Complete census](r0381-third-cover.md#the-size-five-frontier-of-n18-r0004) ·
[Archived placements](results/r0381-d17-fourth-preimages.json)

```sh
python3 d18-search/d17_fifth_family_replay.py --r0004-fourth-families
python3 d18-search/r0004_size_five_scopes.py \
  --ordinary-checkpoints /tmp/d18-size-five-replays \
  --scoped-checkpoints /tmp/d18-r0004-scoped \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

### Carrying a D(17) slice from cut two to cut three

Find a signed copy of a refuted eleven-wire image at cut two.
If a third matching misses its unordered pairs, every comparator
on the copy is the identity or a fixed swap. The third therefore
carries the whole copy to cut three by a wire permutation,
including its fixed wires. The cut-three copy still needs more
than six layers. Its reordered unordered pairs must contain a
fourth comparison.

The replay finds the cut-two placements once per parent binary
image and D(17) bank. It stores these candidate maps and checks
each retained fourth scope against the actual cut-three image.
The `n18-r0004` cut-two scan produced 18,896 candidate maps.
On fixed representatives 0, 69, 70, and 133 through 135, the
inherited scopes exclude a further 539,544 of 1,962,762 fourths
that pass the directly discovered scopes. The per-third routing
step takes 0.03 to 0.04 seconds before placement checks. These
counts are measured before the projected join.

The `--carry-cut-two` replay first reads any complete compatible
ordinary or directly scoped journal. New fourth requests can then
use the inherited scopes without rerunning those saved requests.
In a complete native replay of representative 69, the new request
checks 314,415 fourths against 438,746 with the direct scopes.
Both requests leave 125 projected fourths and exclude the same
19 fifths. On `n18-r0105`, the transported scopes and projected
join now close all 154 size-five thirds. The join excludes all
3,132,713 fourth candidates in the complete replay.
[Complete census](r0381-third-cover.md#the-size-five-frontier-of-n18-r0105)

### Projecting effective third comparisons on cut-two fibers

Fix an eleven-wire signed fiber at cut two. A third comparison
between two real wires is effective when both relative orders
occur in the fiber. Every other comparison acts on the fiber by
the identity or a fixed swap, including a comparison with a
constant wire. The third is a matching, so these swaps are
disjoint from the effective comparisons.

First apply the effective comparisons to the packed narrow
image, then transport the real wires and fixed values by the
swaps. This gives the exact image of the fiber after the third.
The replay caches the narrow images by packed parent and projected
matching. It looks up an existing six-layer D(17) exclusion in
each child and checks the transported inclusion against the
actual cut-three image. Each retained inclusion requires the
fourth to hit an unordered pair of the embedded obstruction.

On the `n18-r0004` control the 47,356 placements share 8,316
packed parent images. Across size-six representatives 0 and 3,
the new scopes reduce the total entering the fifth catalogue
join from 5,544,824 to 4,484,045. The scopes exclude 8 of 117
projected fourths of representative 0 and 24 of 524 projected
fourths in the sampled saved partitions of representative 1.
They exclude none of the 36 projected fourths of representative 3.
The routing and bitset projection agree with direct comparison
on 2,000 generated signed fibers. Use `--project-cut-two` on
new requests to retain the existing journals for the baseline.
With `--occupancy-join`, the replay first looks for complete
baseline journals from either matching executable. It checks
the partition plan against the exact request and sends the
saved survivors to the suffix verifier. The control reused
all four completed transported requests for representatives
0 through 3, covering 12,097,209 fourth candidates.

### Grouping fifth-catalogue rows by occupied wires

Selecting a fifth comparison uses its two endpoints. In a view
that records the comparison, keep the rows containing it.
Those rows already avoid all competing incident edges because
each row is a matching. In every other view, remove all rows
that use either endpoint. An endpoint bitmask therefore applies
all incident-edge bans to that view in one update.

The resulting join agrees with exhaustive matching enumeration
and the existing join on 3,000 restricted instances. Replaying
four saved size-six partitions of `n18-r0004` verifies the same
58,933 fourth candidates and the same ordered projected survivors.
Total user CPU time falls from 21.38 to 13.58 seconds.

The optimized executable has its own checkpoint identity.
Before reusing a partial legacy journal, the driver checks that
both executables use the same ordered partition plan for the
exact request. It copies only completed partitions and checks
any overlapping records for equality. A control carried 132
completed partitions and found the same records on restart.

### What the smaller proofs require of the D(18) search

The two-layer starts partition the theorem. The shared subproblems
are the signed images inside those starts. Index each by its image,
remaining depth, and any restrictions on the suffix. Image
equivalence lets one checked answer serve every equivalent request.
A checked inclusion transfers an exclusion in the appropriate
direction. A checked catalogue also transfers information from an
image that admits a completion, by restricting the next matching.
This last step is what closed the hard width-14 D(17) families.

The D(18) verifier implements all three forms of reuse. Its nine-wire
catalogue builder reduced 60,440 nominal queries to 27,285 native
replays by grouping equivalent children and applying the D(17)
archives. Its fixed-third verifier checks signed placements of the
same D(17) proofs at cuts three, four and five. It also transports
checked preimages between fixed thirds. At cut five it currently
learns some preimages again for different fourths. The full-width
grouping leaves 11,107 fixed thirds with a single source, so running
that grouping at larger scale has limited value. The missing
operation at that scale is to find which open fourth families
contain the same narrower obligation and verify the narrow result
once.

A closure count measures work only at the level counted. In the
review snapshot, 321 of the 379 partitions of fixed third `11858`
were closed through their suffixes. They accounted for 13,551,174
of 17,644,535 raw fourths and 261,156 of 447,467 projected fourths.
The count for fixed third `8033` was 90 of 442 through the suffix,
with 169 through the native screen. The replay pilots select small
open partitions first. Their fraction completed gives neither the
fraction of suffix work finished nor an estimate for all 411 starts.

### Cost of reusing a catalogue in the suffix

The fourth and fifth batches were rebuilding the same catalogue
header and mate constraints. The header and checker now stay in a
bounded cache keyed by the exact ordered scopes and rows. The
fifth and sixth requests still start with a fresh stream. The
mate checker can also reuse a projected restriction on the same
physical wires. A changed row list uses a different cache key.
The cache lives in the suffix caller, so the existing native
partition and verified nine-wire catalogue receipts retain their
identities.

Twenty repeated setups took 6.45 and 7.99 seconds on the two
controls. Reusing the prepared data took 0.13 and 0.17 seconds.
The native join still reads the atlas on each invocation.
Paired controls of 96 fourths per target generated identical
native requests and closed the same 5,491 and 2,245 fifths. The
cached runs took 24.79 and 27.71 seconds, up from 23.37 and 23.96
under the concurrent proof runs. In a separate 64-fourth
`8033` control, Python CPU time fell from 4.59 to 3.99 seconds
and native user CPU time was 7.57 and 7.51 seconds. Both runs
closed the same 2,131 fifths. A named replay of fixed third
`59270` reused all 112 checked two-layer catalogues and its
saved suffix proof across all 375 partitions.

Two other changes were tested on matching input batches. Keeping
complete fifth requests from cut four saved 0.04 and 0.15 seconds
of preparation per 128 fourths. End-to-end time moved from
30.58 to 29.22 seconds on `11858` and from 31.46 to 31.85 on
`8033`. The replay keeps the smaller signed-fiber cache.

Moving the shared nine-wire preimages into a separate native
pre-screen gave the same decisions as the Python screen on
1,536 fourths. In paired full suffix replays of 160 fourths
per target it preserved the closure counts. Elapsed time moved
from 33.07 to 36.61 seconds on `11858` and from 38.77 to 36.81 on
`8033`. The common path continues to combine these preimages
with the existing join. Earlier fourth-family scopes that have
a measured gain continue to run before the native join.

For the next proof search, count open fourths after all existing
scopes, then group the surviving obligations by the narrower
proofs they could share. Choose which narrow obligations to
settle using their coverage across starts, including the cost
of finding and checking placements. The measure for a new rule
is complete replay time and newly closed obligations on held-out
starts. The number of matching projections that merely meet
the rule's premise cannot serve as an exclusion count.

### Joining transported nine- and eleven-wire catalogues

A fourth can activate both kinds of checked catalogue
preimage. Route each preimage through the fourth and
lift its next-matching rows to the wide wires. A fifth
must agree with one row of each lifted catalogue.
The overlap-and-disjointness test from D(17) can check
all the rows together before constructing the cut-four
image.

On 512 projected fourths of `8033` with both kinds
of placement, the eleven-wire join excludes 233 and
the separate nine-wire join excludes 89. The common
join excludes 281. Nineteen of the 281 pass both
separate checks. The production request also excludes
all nineteen before the cut-four image scan. The
earlier full replay of those nineteen constructs 47
fifth candidates. Both replays close every fourth, in
8.93 and 4.11 seconds. On a separate held-out sample
of 96 fourths with both types of placement, the combined join
raises its early exclusions from 41 to 46. The complete
checks take 21.40 and 18.37 seconds and exclude the
same 1,857 fifths.

The combined join has its own suffix receipt context.
The verifier continues to accept complete receipts
from the earlier join under their original context.

#### Testing which views belong in the early join

The exact fifth-edge graph can be checked on the cut-three
words. At either endpoint of a proposed fifth, substitute the
bit at that wire if the fourth leaves it idle, or the AND or OR
of the two fourth inputs if it is compared. A fifth edge is
nonredundant exactly when some word gives one at its lower
endpoint and zero at its upper endpoint. The existing layer-shift
rule also requires at least one endpoint used by the fourth.
The resulting edge table agrees with constructing the cut-four
image directly on 256 projected `8033` fourths and 1,120
controls spanning matching sizes zero through nine.

On 452 `8033` fourths with eleven-wire placements, the exact
graph reduces the sum of the allowed fifth edges from 68,754
to 52,197. Both joins reject the same 249 fourths. In a separate
64-fourth replay, both reject the same 33 fourths early, leave
16 after the cut-four views and exclude all 185 generated fifths.

The same early join can use transported nine-wire views even
when no eleven-wire placement applies. It excludes 241 of
1,278 such `8033` fourths before forming their wide images.
The required-mate test alone excludes none of the 241. On a
held-out set of 64, enabling this join excludes 19 earlier.
Both runs leave 20 after the cut-four views and exclude the
same 61 fifths. Total replay time rises from 14.06 to 15.51
seconds. In a 512-fourth sample the full nine-wire join
excludes 103 in 24.05 seconds. Capping the request at 24
or 64 views, including at least one transported view, finds
21 in 3.47 seconds or 60 in 9.23 seconds. The 64-view
screen needs to save about 0.15 seconds per early exclusion
to recover its cost.

For a separate cut-five control, choose one preimage
of each hard output word from the cut-four image.
For a comparison in the fifth, keep only preimages
consistent with one fixed orientation when every
hard word still has a preimage. The comparison then
acts by a fixed route on the resulting support.
The smaller effective projections reduce fresh
witness checks from 160 to 124 on 43 `8033` fourths
and from 96 to 93 on 33 `11858` fourths. The paired
runs take 13.57 and 15.49 seconds on `8033`, and
14.69 and 12.36 seconds on `11858`. All four
replays reproduce the same closure counts within
each pair.

### Reusing checked catalogues across starts and restarts

The two-layer starts partition the top-level proof. The reusable
subproblems are narrower images indexed by remaining depth and
suffix constraints. Two starts can use the same narrow answer
when their signed placements check. A closed narrow image rules
out every image that contains it under those conditions. A
catalogue restricts the next matching even when the narrow image
has a sorter. The overlap between these catalogues is the
recurrence used to close the exceptional width-14 D(17) family.

The five D(17) cut archives contain 1,470 native template
refutation records for 779 distinct requests. Identical requests
give identical saved proof counts. The D(17) verifier now
compiles its token replay once and shares the query results across
its checks. The `--narrow-replay-cache` directory can also be the
`narrow-replays` subdirectory of a D(18) checkpoint directory.
The key covers the executable and exact native request and
settings. Each caller still checks the returned proof counts. A
test of three archived refutations took 18.38 seconds on a fresh
cache and 0.002 seconds through the separately compiled D(18)
backend. An interrupted receipt caused just one replay.

The D(18) verifier previously rebuilt the nine-wire image
classes and fetched every narrow receipt whenever it loaded the
same atlas. With checkpointing, it now records an exact
catalogue check after verifying every row. This receipt covers
the row list, checker inputs, native executable and replay
options. The row data remains in the proof archive. A control
with pre-existing native receipts verified all 112 catalogues
and 129,464 rows in 41.03 seconds. Loading the same checked rows
on restart took 0.028 seconds. The full receipt supplied a
five-catalogue subset in 0.011 seconds. A changed row list missed
the receipt and failed verification. Both two-layer and
three-layer catalogue controls reproduced their archived rows.

The remaining cost is finding reusable signed placements and
using them early enough to replace expensive work. Repeating an
open fixed third in a different process cannot share an
unpublished narrow result. A wider stage should record the
checked narrow proof and its placements separately, so the
same proof can be tested on another start before scheduling
another wide search. The 11,107 single-source targets make
this step more consequential than grouping only whole
cut-three images.

The D(13) descent indexed its shared residuals before scheduling
token searches. D(17) also reused allowed next matchings, so a narrow
problem could contribute a constraint even when it admitted a
completion. The exceptional D(17) cases exposed the limits of direct
reuse. None of the single-sentinel residuals in the 787 exceptional
width-12 classes reached the proved sparse eleven-wire family. Signed
projection still supplied matching constraints, and sampled direct
token searches were roughly 200 CPU-hours per class on one idle
performance core. The useful dependencies are signed image
inclusions and checked matching catalogues.
[D(13) descent and D(17) measurements](../thin-layers/efficient-prefixes.md#10-d17-the-same-strategy-probe)

The D(18) implementation reuses exact equivalence across requests in
one batch and checks signed inclusions into smaller images. Newly
completed fixed thirds previously had no durable entry in the raw
request planner. With `--fourth-checkpoints`, a complete fixed-third
replay now saves its prefix and image key. A later raw request can use
the completed proof before setting up native catalogues. The image key
locates candidates. A full image check establishes equivalence,
including a possible complement, or the inclusion after a checked
augmentation. The records are local verifier receipts tied to the
18-wire, seven-layer obligation, the proof inputs, and the replay
implementation. A snapshot can finish individual partitions. Only a
complete replay can publish a fixed-third receipt.

The `59270` replay recovered its 375 native partitions and saved
suffix proof. It covered 381,577 fourths, with six projected survivors
and zero after the cut-four views. A raw lookup of those layers and a
distinct reflected prefix used one completed receipt in 0.80 seconds
for the two requests. The original prefix also has a named proof.

The fourth-family lookup previously required the three comparator
layers to match the archive key. The alternate realization of merger
target 0 gives the very same 1,875-state cut-three image. It now uses
all 432 verified D(17) projections through the same lookup. Checking
1,394 signed placements, counting complements, on 21
unarchived targets found no further placements. A wider transfer
needs a new wire map.

The Python family screen now uses the same indexing idea as the
native screen. A nonempty forbidden projection is tested only if the
fourth contains one of its required comparisons. The index selects
the least frequent required comparison. A zero-comparison projection
is checked by testing whether its scope is empty in the fourth.

| Full-census control | Fourths | Identical exclusions | Previous | Indexed |
| --- | ---: | ---: | ---: | ---: |
| Merger idle pair `1–4`, before the conditional rewrites | 245,724 | 134,706 | 6.51 s | 5.17 s |
| Native survivors for `11858` | 447,467 | 122,097 | 45.19 s | 18.04 s |

Full and proof-screened preset requests now share one batch lock.
When a wider replay exposes a position skipped by a D(17) proof, it
reads any saved native flags and searches just the exposed positions.
An overlapping control ran native positions `0,2` in one worker and
`1,3` in the other. Older full and sparse receipts worked in the same
control. A snapshot requires a native result or a current proof for
every position it counts.

The suffix partitions also share a lock across compatible proof
versions. When an earlier worker is checking the same partition,
the newer worker waits for its receipt and then checks the saved
counts. The receipt key still identifies the rules and the exact
fourth list. In a forked control, an older worker started first
and the current worker used its result without calling the
suffix checker. The control also covered a worker using the
previous lock and recovery from an interrupted receipt.

Large native pilot ledgers have separate proof obligations. The
size-seven `n18-r0381` pilot uses six-wire and retained-fourth rewrites
that can change the third matching. Its zero-survivor rows require the
ordered transfer dependencies before they can be counted toward a
standalone exclusion. A replay count, a transferred case, and a proof
of a fixed cut-three image answer different questions.

The next shared search should group the open obligations by the
narrow proof they can use and measure the new fourths or fifths each
proof eliminates across those groups. The 11,107 single-source
full-image targets make it important to do this below cut three.
Time spent discovering and checking a witness belongs in the
comparison with replay. This is the part of the D(13) workflow the
current D(18) search still needs at scale.

## Review of the fixed-third search order

The smaller proofs found shared narrow obligations before replaying
individual wide matchings. At cut three, the D(18) search uses the
D(17) theorems and hard images to require effective fourth comparisons.
It joins compatible projected fifth matchings from verified nine-wire
catalogues. The cut-five replay uses a D(17) refutation when it finds a
signed copy, and the same proof applies to sibling fifths with the same
effective projection.

The fourth-family archive arrived late in the search. The native
join checked every fourth that met the earlier constraints. Its
survivors then went through the verified scopes in the archive.
For `11858`, the 2,494 verified projections cover 117,739 of the
447,467 native survivors. The same scope test can precede the
native join because it depends only on the fourth matching.
On two disjoint sets of partitions, applying it there gave the same
ordered survivors as applying it after the join.

| Native control on `11858` | Fourths counted | Joins avoided by the archive | Survivors after both tests | Before | After |
| --- | ---: | ---: | ---: | ---: | ---: |
| Partitions 12423, 12432, 12440, 12453 | 33,179 | 10,982 | 88 | 24.61 s | 13.47 s |
| Partition 1564 | 60,346 | 13,550 | 672 | 36.42 s | 25.23 s |

On a separate `8033` control, its 344 verified projections reduced
191 native survivors to 165 over 22,293 fourths. Screening before
the join returned the same 165 in the same order and took 63.07
seconds, compared with 87.28 for the native join alone.

Fresh raw fixed-third searches with an applicable archive now run
the checked projections before the join. The ordinary matching
count and partition plan are unchanged. An existing ordinary journal
still uses its original binary and request. A new early-screen journal
fixes its verified projection list at startup. Later invocations check
that every saved projection is still verified. The suffix can also
use proofs added after the native screen started.

The ordinary executable remained byte-for-byte identical when built
under the same name. The current `11858` journal predates it and
uses an older pilot binary. The live suffix run reads that journal
with its original identity. The early-screen controls independently
checked the same 379 partition IDs and matched the filtered saved
rows and the raw counts on both test sets.

A profile of 96 fourths found that the signed-image bank spent
more time unpacking its narrow fibers in Python than in the native
inclusion search. The decoder now reuses the expansion of each
packed byte and supplies the same sorted states to the inclusion
search. Two disjoint 96-fourth controls closed all 1,302 and 746
generated fifths with identical counts. The replays took 19.39 and
14.21 seconds, down from 25.32 and 20.93. A second index for
fifth-family preimages took 19.61 and 15.18 seconds and was left out.

The first-witness lookup now runs the existing signed-fiber
traversal in process when its companion library is available.
It stops on the same accepted placement, and the verifier
still checks the mapped D(17) image against the full wide
image. The command-line counter rebuilt byte-for-byte, so
existing native journals and suffix receipts retain their
identities. Exhaustive ordered-output comparisons passed
for widths nine, ten and eleven on both cut-three images.

In two 96-fourth suffix controls, the old and new paths
returned the same ordered witnesses and closed the same
2,157 and 935 fifths. End-to-end times went from 25.50 to
21.80 seconds on `11858` and from 30.16 to 25.40 on `8033`.
First-witness lookup time went from 10.08 to 4.57 seconds
and from 10.02 to 4.03, respectively.

A separate cut-four cache trial carried the full child image, its
signed views and its active fifth edges into the suffix. On 96
fourths of `11858`, it reduced full-width cut-three-to-four image
computations from 205 to 75. It reproduced the ordered fifth list
and closed all 1,302 fifths with the same counts. The timed replay
took 27.23 seconds, compared with 25.79 for the existing fiber
cache. A forced four-entry cache also reproduced the proof.
The production replay keeps the fiber cache, which retains less
data per fourth.

The inverse of the isolated three-wire merger path could use the
closed `2–4` orbit as a destination. Its pilot tested 128 projected
fourths with a possible inverse path in the open `1–4` orbit. The
existing suffix tests closed all 956 generated fifths in that pilot,
and the inverse path excluded none of them earlier.

A later pilot tried every previously closed destination. The
reverse path transfers 365 of 961 generated fifths in a control
of 103 projected fourths. Its destinations are the augmentable
pair `3–4` and the `1–6` representative of the closed `2–5`
orbit. [Bidirectional three-wire rule](r0381-third-cover.md#a-three-wire-path-that-changes-the-idle-orbit)

The major remaining reuse gap is choosing narrow obligations that
apply across starts. Whole cut-three image grouping leaves 11,107
single-source targets in the standalone `n18-r0381` cover. The existing
preimage transfer shows how one hard D(17) child can give fourth
exclusions on distinct starts. Its learned families are still stored
by target. Cross-target discovery should measure how many pending
fourths each checked support covers, along with the time to find and
verify the map. That provides a way to choose the next shared proof
before committing to a new wide replay.
[Cross-target transfer](#transferring-a-fourth-projection-between-starts)

### Using fourth-family proofs on partial matchings

An exclusion of the exact projection $P$ on scope $S$ says
that a fourth containing $P$ needs an extra edge in $S\setminus P$.
The extra edge must avoid the endpoints of $P$. The pilot also
removed any extra edge for which $P$ together with that edge
already made another archived requirement impossible. Repeating
the implication gives 27 forbidden extensions of fixed partial
matchings on `11858`, up from 24 after removing the incident
edges. Five require four specified comparisons, and 22 require five.

Inside a native partition, the rule can close the entire branch
when all extra edges have gone. If one or two remain, it can
branch on the first such edge that the fourth uses. The controls
preserved the projected survivor sets. Timing gains varied, so
the production search keeps applying the archive before each join.

| Control | Fourths reaching the report, before and after | Time before and after |
| --- | ---: | ---: |
| `11858`, four small partitions | 33,179 → 27,815 | 13.41 s → 12.50 s |
| `11858`, partition 1564 | 60,346 → 55,788 | 22.76 s → 24.66 s |
| `8033`, partition 4410 | 10,891 → 9,524 | 34.10 s → 33.16 s |

### Joining mate requirements while the fourth can still change

For a signed cut-three view, enumerate the possible projections
of the unfinished fourth on its sensitive comparisons. For each
projection, the checked catalogue gives possible fifth mates and
compulsory wires. Take the union of the mate domains and the
intersection of the compulsory wires over those projections.
Every completion obeys these relaxed requirements. Intersect
them across the different views. An empty mate domain for a
compulsory wire excludes the partial fourth.

For target `11858`, fix fourth comparisons
`0–10 1–8 2–13 3–14 4–7 5–12 6–11 9–16` and leave
`15–17` optional. Three signed views use the same 36-row
nine-wire catalogue. Adding `15–17` swaps tracks 15 and 17
in two views. In both choices, every view requires a mate
for wire 11. Their respective unions of possible mates are
`{7,8,10,12,14}`, `{7,8,10,12,16}` and
`{4,13,14,15,16,17}`. The three sets have empty intersection.
The verifier checks the signed placements for both fourths
and recomputes the domains from the catalogue rows.

```sh
python3 d18-search/four_view_omissions.py --partial-fourth
```

The union of the three cut-three supports has 648 words.
A bounded signed-inclusion search finds checked maps into
30 of 468 target images. For each map, the verifier checks
the support and the output permutation induced by any reversed
comparators for both fourth matchings. Requiring nonredundant
fixed comparisons finds eligible maps for 13 of the targets.
The search can also require the fourth with the optional comparison
to pass the original count bounds and the D(17) hit scopes and
to be canonical under cut-three wire symmetry. It finds such
maps for `ordered-4210`, `ordered-5344` and `ordered-24097`.
The transferred proof excludes these fourths before the catalogue join.

```sh
python3 d18-search/four_view_omissions.py --partial-fourth-transfers
```

In a native trial on `11858` partitions `1564` and `1980`,
the partial test closes 1,389 subtrees and reduces the number
of reported fourth candidates from 79,585 to 77,710. The
ordered projected survivors are identical and the trial took
78.30 seconds versus 89.34 seconds for the earlier test.

## Where the current search reuses smaller proofs

| Stage | Checked smaller proof | Effect |
| --- | --- | --- |
| Cut three | D(17) and single-sentinel scheduling | A fourth must preserve enough dependency depth on every 17-wire restriction. A restriction with an empty required scope closes the entire fixed third. |
| Cut three | Six-layer exclusions for 48 eleven-wire D(17) images | Any embedded hard image must receive an effective fourth comparison. These constraints reduced 104,806,175 fourth candidates to 50,802,171 in six fixed-third pilots. |
| Fourth-matching search | H9 and its first-layer refinement, S11, and checked nine-wire matching catalogues | Project the fourth on signed slices, then intersect requirements on the fifth. H9 and S11 supply comparison minima. The catalogues constrain which projected edges can coexist. |
| Cut four | The same 48 D(17) images | Direct signed inclusions excluded 782 of 1,564 fourths left by the earlier tests in five fixed-third pilots. |
| Cut five | Five-layer exclusions from the D(17) cut archive | The nine-wire bank closed all 36,606 generated fifths in those pilots. No sixth-layer catalogue had to be built. |

[Replay counts and proof references](r0381-third-cover.md#reusing-eleven-wire-exclusions-from-d17-at-cut-four)

## Gaps found in the implementation

- **The default skipped known work.** New `--fixed-third` requests
  used to search even when a checked fixed-prefix lemma applied, and
  they required an explicit flag to load the D(17) bank. Raw requests
  now reuse named exclusions, check single-sentinel descent before
  building catalogues, and group exactly equivalent unresolved images
  in a batch. The remaining requests use the D(17) bank at cuts three,
  four and five. Named replays can still check their recorded counts.
- **Identical narrow problems were searched repeatedly.** Different
  physical signed placements can yield the same packed narrow image.
  A bounded cache now reuses the narrow search result within each
  archive bank. Each successful map is still checked against the
  whole current wide image. A cached miss supplies no exclusion.
  Across five cut-three inputs the cache
  avoided 43,222 of 86,997 native inclusion searches and returned
  identical comparison scopes. In that paired trial, total scope
  setup took about 127 seconds with reuse and 142 without it.
- **Updating the proof cover counted saved source links without
  rechecking them.** The refresh now replays the source-to-target
  inclusion for every source counted as solved by a named lemma.
  It checks the 18-wire, seven-layer context and the wire permutation
  and complement on each such link.
- **Full-width grouping is a limited source of reuse.** The 13,894
  third obligations reduce to 12,318 targets, and 11,107 targets cover
  only one source third. A previous bounded relabelled strict-inclusion
  scan of the fixed lemma images found no additional targets. The paired
  idle additions supply 44 further strict links and remove four
  independent proof targets.
- **A long fourth search could lose all traversal work on interruption.**
  A fixed-prefix replay can now save completed parts of the native
  search. Each part contains either a singleton report or the subtree
  reached by the first two edge choices. The existing scope test chooses
  the branch edge and removes earlier choices before descending, so
  these parts are disjoint and cover the same matchings as the usual
  traversal. Resuming restores the counts and ordered survivor lists
  from completed parts and runs the rest of the search.
- **Restarting a wide replay repeated the native narrow proofs.**
  With checkpointing enabled, each completed token search now has a
  receipt keyed by the executable, the exact input and its search
  settings. The replay still regenerates and checks the catalogues
  from these results. In a test of the three-pair merger and the
  two-view cycle, the same 19 narrow results reproduced both checks
  in 0.03 seconds after a 13.95-second initial run. An incomplete
  receipt reran just its query.
- **Separate catalogue parents replayed the same five-layer problems.**
  The 112 nine-wire two-layer catalogues generated 60,440 queries even
  after quotienting the first matchings within each parent. The search
  now groups the resulting three-layer images across parents. An image
  fingerprint selects candidate partners. A full checked relabelling,
  with optional complement, is required to share a result. This reduces
  the census to 27,572 independent replays before using any archive
  exclusions.
- **The nine-wire catalogue replay omitted applicable D(17) exclusions.**
  Of the 60,440 catalogue queries, 4,601 have no completion in the
  recorded atlas. The existing five-layer D(17) archive excludes 1,442
  of those queries by exact image equivalence. Combining these transfers
  with the cross-parent groups leaves 27,285 native replays. All 112
  catalogue row lists were reconstructed exactly in a check that
  supplied the recorded answer for each remaining representative.
  The native replay checks each remaining representative and requires
  the same row list for every parent. On eight control catalogues,
  the grouped and independent native replays produced identical
  row lists. The grouped route used 266 of the original 402 queries.
  A fresh grouped native replay reproduced all 112 catalogues and
  saved receipts for the narrower queries.
- **The merger replay could not load those receipts.** The fixed-third
  and merger entry points now use the same token replay cache.
  On this machine the grouped replay of all 112 catalogues took
  383.13 seconds with fresh queries and 35.40 seconds with the saved
  results. Both runs checked the same row lists against the archive.
  The cached merger controls reproduced the singleton obstruction
  and the mixed-view row counts `126, 18, 6, 0`. The shared cache
  covers the narrow replays. The merger's `--fourth-checkpoints`
  option also saves the native wide batches. A receipt identifies the
  executable, serialized signed views, catalogue and ordered fourths.
  A control with 18 fourths and four projected survivors reused a
  receipt with a separately copied executable, checked a truncated
  receipt again and treated a changed row order as a fresh request.
  Two concurrent requests for the same batch ran the native check once.
  For an idle-pair replay, `--fourth-snapshot` reads only complete
  projected batches and can replay their suffixes while the screen
  runs. The suffix receipts are keyed by the cut-three image,
  signed views, matching catalogues, fourth and proof inputs.
  A later snapshot or complete replay uses the same receipts.
- **The idle-pair merger replay could skip the D(17) cut bank.**
  It now uses those signed cuts by default. The recorded
  pre-bank censuses can still be reproduced with
  `--no-d17-cut-bank`.
- **Raw fixed-third requests skipped known strict inclusions.** They
  now check the two transfers to the shared `n18-r0169` lemma
  and try the one- and two-comparison augmentation rules against
  named fixed-third lemmas. The checker recomputes the full image
  inclusion before using any transfer. Both shared-transfer
  sources and a seven-comparison third that reduces to
  `n18-r0381-third-5344` closed through the raw entry point.
  An augmentation control tested 611 parents made by removing
  one or two comparisons from named lemmas and found 262 transfers.
  This control measures reuse on those parents.

Use the same directory when restarting a fixed-prefix replay.
The native checkpoint filename identifies the exact executable and
serialized request, including the comparison constraints and signed
catalogues. The request and narrower checks are regenerated at startup.
After the native search, the fixed-prefix verifier checks the suffix
of each partition independently. A completed suffix receipt identifies
the ordered fourth matchings, the fixed three layers, the verified
catalogues, the proof archive, and the suffix checkers. Failed or
interrupted suffix checks produce no completed receipt.

With `--fourth-snapshot`, a second invocation can check the tails of
the native partitions already on disk. It reads only complete records
and leaves the native journal alone. A subsequent ordinary replay
requires the entire planned native cover and reuses the corresponding
suffix receipts. The directory can be shared across fixed prefixes so
their common narrow queries use the same receipts. A replay without
this directory runs the checks independently.

On `n18-r0381-third-59270`, the snapshot and full replay agreed on
381,577 fourths in 375 native partitions, with six projected fourths
in one partition. A full restart reused that partition's completed
suffix proof and recovered the named exclusion with no suffix check
repeated. A missing or truncated receipt reran its check, changed
prefix or matching inputs created a separate receipt, and the snapshot
left a partial native record untouched.

The partitioned and original traversals agreed on 36 count and
projected-join controls. One live interruption preserved 80 completed
parts. Restarting with a separately compiled copy of the executable
reused those parts and completed the exact count of 10,349,535
nonempty matchings on fifteen wires.

With a checkpoint directory, `--jobs` also shares the fourth search
among native workers. A short planning pass lists the partitions in
the original traversal order. Each worker checks its assigned open
partitions and reports the same plan. The journal saves each completed
partition as it arrives, and the final replay restores the original
survivor order. Changing the worker count preserves completed entries.
Independent suffix partitions can also run in parallel on platforms
with fork workers. Partitions with more than 512 projected fourths
save separate 512-fourth receipts before saving the whole partition.
Changing the worker count preserves both types of suffix receipt.
The serial verifier and fork workers use the same proof checks and
receipt keys.
On `n18-r0381-third-59270`, one worker took 66.16 seconds and four
took 28.93. Both counted 381,577 fourths and returned the same six
projected survivors in order. A restart with three workers kept 188
saved partitions and reproduced the result in 18.16 seconds.

```sh
python3 d18-search/signed_branch_replay.py --fixed-lemma n18-r0381-third-35340 \
  --fourth-checkpoints /tmp/d18-fourth-checkpoints --jobs 4
python3 d18-search/r0381_block_merger.py --idle-pair 2 4 \
  --fourth-checkpoints /tmp/d18-fourth-checkpoints --jobs 4
python3 d18-search/r0381_block_merger.py --idle-pair 2 4 \
  --fourth-checkpoints /tmp/d18-fourth-checkpoints --fourth-snapshot --jobs 2
```

## A hard slice must reuse a real track across the fourth and fifth

Let a signed slice of the cut-three image contain an eleven-wire
D(17) reference whose image needs more than six remaining layers.
Trace its real wires through the fourth comparison layer. A
comparison between two reals whose relative order varies is effective.
Every other comparison either leaves the real labels in place or
routes them by a fixed permutation. Mark the output track of each real
that took part in an effective fourth comparison.

If the fifth has no effective projected comparison incident to a
marked track, its effective comparisons use real labels disjoint
from the effective fourth. The two projected layers can be performed
in one layer, pushing fixed wire permutations into the suffix.
Together with the five later layers this gives a generalized
six-layer completion of the reference. Its image contains all
sorted binary words, so untangling yields an ordinary six-layer
completion. This contradicts the archived exclusion. Thus the fifth
must compare two routed real tracks, at least one of them marked.

The replay retains the verified slice data from the fourth-layer scope
setup. It uses the same witnesses at the fifth, before searching for
separate cut-five exclusions. On the first eight fourths per fixed
third still open after the direct eleven-wire cut-four test, or all
when fewer remained, the rule reduced 3,377 projected fifths to 1,020
and closed six of 35 fourths. The scoped test and subsequent
nine-wire cut-five replay together took 9.90 seconds, compared with
15.65 seconds for the bank alone over the same candidates. The
original bank also closes this sample.

For lists of at least 128 fifths, the replay assigns one bit to
each distinct track scope. Each comparison carries the bits for
the scopes it hits. A fifth satisfies the scopes exactly when
the union of its comparisons' bitsets contains every required
bit. In a control on six fourths of `11858`, the packed test
retained the same 2,782 of 4,341 fifths in the same order. The
screen took 0.16 seconds with a cold cache, down from 0.60.
The smaller-list replay and 120 generated routing controls
also agreed with the original test.

For the shared transfer to `n18-r0169`, take the fourth
`0–1 2–3 4–5 6–14 7–9 8–16 10–11 12–13 15–17`.
D(17) reference 30 embeds before that fourth in wire order
`1 3 5 7 11 15 16 2 6 17 12`, with ones at `8 9 13`
and zeros at the other fixed wires. The effective fourth comparisons
in this slice are `2–3` and `15–17`. The routed real tracks are
`1 2 3 5 7 8 11 12 14 15 17`.

The two projected fifth candidates share `2–4 3–16 5–12 6–10 7–11 8–14`.
One adds `9–15 13–17` and the other adds `9–17 13–15`. Each fifth
comparison incident to `2 3 15 17` has a fixed partner in the slice.
This one reference therefore excludes both fifths.
[Shared transfer](r0381-third-cover.md#two-standalone-exclusions-sharing-a-fixed-prefix) ·
[D(17) references](../thin-layers/results/d17-residual-covers.json.gz)

### A shared track needs an effective fifth comparison

The fifth must use a marked real track in a comparison whose
input order varies on the routed hard reference after the fourth.
An ordered comparison acts as the identity or a fixed swap on
that image. If the fifth has only comparisons of those kinds at
marked tracks, remove their fixed permutations and pull the other
effective fifth comparisons back through the fourth's routing.
They are disjoint from the effective fourth comparisons, so one
matching realizes both projected layers up to output permutation.
With the five later layers this contradicts the reference's
six-layer exclusion.

For target `11858`, take fourth
`0–11 1–2 3–6 4–13 5–8 7–16 9–14 10–12`.
Complemented D(17) reference 13 embeds at cut three in wire order
`4 5 15 10 11 14 9 16 13 8 1`, with a one on wire 17 and
zeros on the other fixed wires. The marked output tracks are
`4 5 8 9 13 14`. The projected catalogues leave four fifths.
All four meet the shared-track test for this placement only
through `5–13`, whose inputs have patterns `00`, `01`, and `11`
throughout the routed reference. This one reference excludes all
four fifths before constructing any cut-five image.

The standalone replay checks fourteen signed catalogue placements
directly in the cut-four image. These views alone leave 36 fifths,
all excluded by the same reference. It reuses four nine-wire
catalogues and the sorted four-pair catalogue.

The same certificate can transport views to another fourth.
On a checked preimage support, preserving the unordered comparisons
preserves their effect. Fixed swaps on comparisons common to the
two fourths cancel. The remaining output permutations come from
undoing swaps on the removed comparisons and applying swaps on the
added ones. The replay tries these permutations and checks each
transported view directly in the new cut-four image. It then checks
the shared-track scope using the same D(17) reference at cut three.
Eight neighboring fourths close this way. Their joins leave 318
fifths in total, all excluded by reference 13.

In the 447,467 projected fourths of the saved `11858` native
frontier, 89 matchings carry at least eight seed views from at
least three catalogues under the tested preimage choices. The
seed is the only one of those 89 that the transported views and
reference 13 exclude. The eight neighboring fourths are outside
that projected frontier.

```sh
python3 d18-search/d17_fifth_family_replay.py --effective-track-example
```

On separate saved suffix samples, testing the exact scopes after
the existing cuts excludes 72 of 3,815 fifths on `8033` and 18 of
2,828 on `11858`. A bitset replay computes the effective pairs
directly from the narrow reference. It represents the set of words
with a one at each wire and takes intersections and unions for the
fourth comparators. The replay reproduces the counts in 5.86 and
5.01 seconds. The three most frequent `8033` references in that
sample exclude no additional fifths on a disjoint group of 96
projected fourths, whose ordinary shared-track check leaves 361
fifths.

A further control tries to replace both projected layers by one
matching on each connected component, up to a fixed output
permutation. The pointwise test on components of at most four
wires finds no further exclusions among 3,743 `8033` fifths
and 2,810 `11858` fifths, using six references per target.
Allowing strict local image inclusion within each fixed outside
fiber also gives zero exclusions on 1,024 of those fifths per
target.

## Eleven-wire matching requirements after the fourth

Use the D(17) compatibility method when direct signed inclusion leaves
a fourth open. The D(17) fourth-layer deadlines and landing
transversals give upper bounds on the allowed first suffix matchings
of eleven-wire references. These bounds apply to every wide cut-four
image containing a reference in a signed slice, including references
that admit a valid sorter. Lift each reference's scope to the wide
wires and require agreement with the same wide fifth on all scopes.

A bounded pilot used the first four fourths still open after the
direct eleven-wire test in each of five fixed thirds, or all of them
when fewer than four remained. The earlier nine-wire joins generated
1,113 fifths over those 19 fourths. Adding the eleven-wire
requirements reduced the fifth count to 160 and closed 10 of the 19
fourths. These are additional proofs of exclusions already covered
by the cut-five replay. Testing membership in the stored matching
bitsets and scanning only fibers large enough to contain a reference
gave the same result in 19 seconds, compared with 104 seconds when
lifting each complete narrow row set.

For example, take `n18-r0381-third-24063` and fourth
`0–3 1–17 2–5 4–8 6–7 9–16 10–11 12–13 14–15`.
The following three signed slices suffice. The real wires are listed
in reference order. Wires outside both lists are fixed to zero.
Complement applies to the narrow image before embedding it.

| D(17) reference | Real wire order | Fixed ones | Complement | Fifths remaining |
| --- | --- | --- | --- | ---: |
| 577 | `3 13 10 11 9 17 6 7 4 5 8` | `14 15 16` | no | 51 |
| 345 | `10 13 11 14 2 4 5 8 3 9 17` | `15 16` | no | 8 |
| 430 | `11 9 17 3 10 13 12 8 4 5 2` | `14 15 16` | yes | 0 |

Each of the 106 original fifths has an effective projection in all
three scopes. A projection survives its slice if it belongs to
`d17_frontier` for the reference. The witness is a contradiction
between the three projections and the earlier nine-wire views.
[Deadline and landing-transversal rules](../thin-layers/late-layer-rules.md) · [Reference prefixes](../thin-layers/results/d17-residual-covers.json.gz)

The extra 52 references and four alternatives retain nonempty
fourth-matching catalogues in the saved D(17) coverage. The archive
class digests reconstruct 307,682 and 10,591 distinct fourth images,
respectively. They supply restrictions on the fifth at D(18) cut
four. A direct six-layer refutation requires a separate proof.

Two later controls sampled 56 signed-reference hits each on
`11858` and `8033`. The eleven-wire frontier screen ran only
where the existing shared-track and cut-four scope rules had left
at least six fifths. On `11858` it reduced 1,548 fifths to 956
across 28 fourths and closed one fourth. On `8033` it reduced
1,127 fifths to 1,046 across 21 fourths. These loops regenerated
the frontier from the deadline and landing-transversal rules.
Combined discovery and validation
still cost more than the routine cut-five bank in the earlier
paired control, so a full scan at each fourth remains a pilot.

The `11858` fourth `0–2 1–3 4–12 5–8 6–14 7–13 10–17 11–16`
has a replay using 15 nine-wire views. They leave 101 fifths.
D(17) references 349 and 584 restrict these to 62 and then zero.
The verifier checks both signed placements in the cut-four image
and regenerates the two frontiers from the D(17) rules.

```sh
python3 d18-search/d17_fifth_family_replay.py --eleven-wire-catalogue-example \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

The four alternative D(17) catalogues gave a stronger result in
a selected control. The D(17) verifier replayed the 275 narrow
templates and 59 fifth intersections and checked 850 strict links.
The remaining 2,076 image classes give the allowed catalogue
rows. On eight eligible `8033` fourths with an already identified
alternative reference, the catalogues combined with the
frontier rules reduced 65 fifths to eight and closed five
fourths. The archive rows account for 55 of the 57 exclusions.
On two eligible `11858` fourths they reduced 56 fifths to 37 and
closed one fourth. These counts measure reuse conditional on a
known signed placement.

### Transporting a catalogue through a family of fourths

Fix a signed cut-three fiber $X$, and let $U$ be the pairs
that attain both orders on it. A fourth matching $F$ acts on
$X$ by its effective matching $R=F\cap U$ followed by
deterministic swaps on the remaining selected pairs. Fixed-wire
comparisons are included in this routing. The two sets of
comparators are disjoint. If $R(X)$ contains the signed image
of a D(17) reference, every fourth with this projection inherits
the same fifth catalogue on its routed tracks. The checker
verifies the inclusion on $R(X)$ once for the family and maps
fifth projections back to the reference's edge indices.

The 36 checked families for `11858` reach 7,667 projected
fourths in the open-partition snapshot after the earlier fourth
exclusions. The 29 for `8033` reach 7,987. For example, one
`8033` family uses free wires `1 4 6 7 8 10 12 13 14 15 16`
with wire `17` fixed to one and the other fixed wires zero.
The effective fourth `10–15 14–16` gives reference 603.
Its catalogue independently reduces 23, 25, two and three
fifths to zero on four different fourths.

| Selected fourths with transported views | Fifths after the earlier scope rules | After catalogue projection | Fourths excluded by the catalogue |
| --- | ---: | ---: | ---: |
| `11858` | 5,107 | 1,843 | 20 of 72 |
| `8033` | 4,298 | 1,636 | 19 of 88 |

A separate 96-fourth sample per start reproduced the
ordinary proof census with the new rule enabled. The transported
catalogues excluded 2,702 of the 5,744 fifths that reached the
cut-five bank on `11858` and 1,522 of 2,717 on `8033`.
This is a control on fourths where a family can apply.

An earlier join using only the transported eleven-wire pairs
and the fifth's idle-pair restriction left a compatible union
for all 1,330 `8033` fourths with multiple views. The nine-wire
views supply the additional constraints, so the replay uses
the transported catalogues alongside them.

The fixed-third replay checks the archived families before
sharing the suffix work with fork workers. New tail receipts
identify the catalogue table, placement archive and verifier.
The verifier can also reuse earlier complete tail receipts for
the same native partition and proof context.
[D(17) catalogue rows](../thin-layers/results/d17-alternate-fourth-catalogues.json.gz) · [Fourth-family placements](results/r0381-d17-catalogue-families.json)

The new replay closed `8033` partitions 9843, 9829, 9835 and
8793. Their 1,427 projected fourths generated 12,293 fifths
in total, all excluded by the suffix checks.

```sh
python3 d18-search/d17_fifth_family_replay.py --verify-catalogue-families
```

#### Transport between fixed thirds

For each word of a catalogue reference in $R(X)$, choose one
preimage in $X$. Their union $Y$ is enough to carry the catalogue.
This yields a smaller signed support that can occur in a
different cut-three image. The physical comparison layer is
obtained by relabelling $R$. Relabelling and complementing may
reverse the orientation of a comparison, which swaps its
output tracks. Comparisons ordered on $Y$ can then be absorbed
into the deterministic routing. Each new placement is checked
by applying its effective comparators directly and testing
inclusion of the routed reference.

In the open-partition snapshots, preimages learned on `11858`
supplied additional placements on 35,302 projected fourths of
`8033` beyond the local catalogue families. In the reverse
direction they reached an additional 14,924 fourths. On the
`8033` sample, the old scope rules left 2,117 fifths across
52 fourths. The transferred catalogues reduced this to 684
and closed 28 fourths. The `11858` sample dropped from 3,093
fifths to 957 and closed 16 of 41 fourths. A greedy selection
on a later `8033` snapshot retained 64 placements that cover
22,454 of the 36,587 additional fourths reached there.

The fixed-third replay now checks nine narrow preimages and
their 708 signed placements across the two fixed thirds. It
checks each narrow inclusion once and normalizes its ordered
comparisons before routing the effective comparisons through
each placement. A separate control applied each placed
effective matching to the signed support and checked the
resulting inclusion directly. The archive retains all checked
placements in 6.3 KB and the replay keeps the earlier
baseline and local-catalogue receipts eligible for reuse.
[Preimage archive](results/r0381-d17-catalogue-preimages.json.gz)

On 80 new fourths per start selected for transferred views,
the full suffix counts agreed. On `8033` 1,613 of the
3,148 fifths left after local rules were excluded before
cut-five replay. The run took 42.09 seconds compared with
52.39 seconds for the local catalogue control. On `11858`
the transferred views excluded 1,923 of 2,838 fifths. The
paired times were 36.52 and 43.36 seconds. Each replay used
a fresh cut bank, and the order of the two methods was
reversed between the starts.

#### Joining the catalogues before the cut-four scan

The nine-wire views transported from cut three already restrict
the same fifth matching as the eleven-wire preimages. Join
them before computing the wide cut-four image. The early join
uses every ambient fifth edge incident to a wire used by the
fourth. This is an upper bound on the active edge graph of a
normalized fifth, so an empty join excludes the fourth.

The native join uses eleven local indices for this check.
The nine-wire rows keep their original scopes and have no
edge incident to either padding index. Thus their constraints
on the physical fifth are unchanged. Running the nine-wire
controls through the padded join gave the same decision in
all 640 requests. The mixed join excluded 167 of 384 sampled
fourths on `8033` and 97 of 256 on `11858` before the
cut-four scan. All of these sampled fourths passed the
nine-wire early join.

The ordinary nine-wire executable rebuilt byte for byte.
The mixed stage uses a separate native executable and records
its proof inputs in new tail receipts. The baseline, local
catalogue and preimage receipts remain usable.

In a paired control on 64 fourths per start eligible for
the transferred views, both replays closed every fourth.
The early join excluded 36 fourths on `8033` and 25 on
`11858` before scanning their cut-four fibers. The complete
`8033` replay went from 19.36 to 16.97 seconds and generated
1,372 fifths instead of 1,575. The `11858` replay went from
28.46 to 26.60 seconds and generated 3,611 fifths instead of
3,919. The order of the paired runs was reversed between
the starts. The raw fixed-third replay uses the early join
when it has an archive of checked catalogue placements for
that third.

The cross-start replay closed `8033` partitions 9822, 9816
and 9813. The early mixed join then helped close partition
8794. Together the four partitions cover 3,194 projected
fourths and exclude all 31,346 fifths generated in their
suffix replays.

#### Checking and sharing the cut-five witness

The signed inclusion checker now uses the existing
permutation tables to map witness words. The signed word
set and the membership check against the entire target image
stay exact. In paired replay controls, time inside the map
check fell from 5.14 to 1.45 seconds for `11858` and from
1.92 to 0.49 seconds for `8033`. Both controls reproduced
the same proof counts and called the checker the same number
of times.

A cut-five witness gives a second use of pointwise preimages.
For each word of the signed refutation, choose an input word
that the fifth maps to it. An output pair `01` can have
come from either `01` or `10`. The other output pairs have
only their unchanged preimages. The comparisons are disjoint,
so the verifier can enumerate these choices and check each
candidate in the cut-four image.

The resulting set of preimages may combine several signed
fibers. Let $U$ be its unordered pairs. Any fifth with the same
projection on $U$ applies the same effective comparisons. Its
other comparisons act by deterministic swaps, which transport
the refuted image. The verifier applies the original fifth
to the chosen support and checks the full refutation before
recording the projection rule for siblings.

##### Testing reuse across fourth matchings

A signed copy of a checked support can serve a different fourth.
Transport its unordered scope $U$ and effective matching $P$ by the
wire map. If the target fifth has that projection, its effective
comparisons agree with the original ones after relabelling.
For each effective comparison whose orientation reverses, swap its
two output tracks. The other comparisons act by fixed routing on
the support. The resulting cut-five image contains the same
nine-wire D(17) exclusion in the new coordinates. Constant signs
outside the support's varying wires can also change. They affect
the fixed routing, and the nine-wire suffix proof still applies
after those constant wires are removed.

The same test can start one layer earlier. Pull one preimage of
each cut-four support word through the fourth. Check this set once
against the cut-three image. Other fourths with the same projection
on its unordered pairs realize the same cut-four support up to
fixed routing. Route the fifth scope and projected matching by that
permutation before using the four-layer support proof.

On two disjoint training and test splits of `11858` and `8033`,
there were 308 and 336 distinct training supports. The existing
screens left 867 and 2,329 fifths for the cut-five bank in the two
held-out sets. Exact transfer at cut four ruled out four and one
of those fifths, respectively. Two of the five would otherwise
need a fresh search within their fourth. Changing the constant
signs, complementing the signed support on the same wires, and
pulling the supports back to cut three produced no additional
exclusions. Each hit was verified by applying the actual layers
and checking the lifted reference image. A whole-image
equivalence scan also found no checked equivalence across
different fourths among the 6,643 cut-five candidates in both
samples.

At a narrower level, a second pair of samples logged 32,439 and
34,732 distinct width-nine fiber queries. The two sets had no
exact common query. Checked equivalence, including complements,
found two further usable answers between the two halves of
`11858` and none between the targets. The ordinary search
already resolved both equivalent queries. The existing in-memory
cache still had 2,998 and 1,973 hits within the two samples.

A different wire map gave substantially more reuse. We restricted
the library to supports with exactly nine varying wires. Each
library entry supplied a signed inclusion and an effective fifth
projection. The held-out test used 30 fourths in each direction,
with the support library learned from the other fixed third.
Every accepted fifth was checked on the full transported
support against its D(17) reference.

| Transfer | Fifths tested after the earlier cuts | Excluded by transferred supports | Fresh witness searches avoided | Fourths whose listed fifths all close |
| --- | ---: | ---: | ---: | ---: |
| `11858` to `8033` | 1,514 | 1,045 | 227 | 12 |
| `8033` to `11858` | 661 | 499 | 119 | 20 |

The archive stores the 31 useful nine-wire supports once and
verifies each placement independently. It contains 149 and 96
distinct projected exclusions across the two sets of fourths.
The verifier also checks the stated census against the archived
lists of sample fifths.
[Support and placement archive](results/r0381-d17-fifth-support-transfers.json.gz)

```sh
python3 d18-search/d17_fifth_family_replay.py --verify-fifth-support-transfers
```

The native visitor took about 19 seconds per direction to find
the useful placements, checking the full inclusion only when its
projected matching covered a remaining fifth. By the first 1,024
fiber queries per fourth, the scan had covered 330 and 85 fifths
in the two directions. It had closed the listed fifths on two
and one fourths. The ordinary replay continues to use its
existing witness search. The checked placements are reusable
without this discovery scan.

##### Reusing the support before constructing the fourth image

Pulling the newly placed supports back through the fourth gives
96 checked preimages for `11858` and 149 for `8033`. Of those,
68 and 106 have exactly nine varying input wires. The rule
depends on which comparisons of the fourth are effective on
the preimage. All other comparisons in the fourth act by a
fixed route and carry the fifth exclusion along with them.
On separate 512-fourth samples, a preimage supplies a verified
fifth exclusion for 419 fourths of `11858` and 417 of `8033`.
These counts measure where a rule applies.

Using the cut-four catalogue views and the existing shared-track
requirements, the joint screen leaves 162 of 661 fifths on
`11858` and 469 of 1,514 on `8033`. It establishes that 20 and
12 sampled fourths have empty fifth domains before enumerating
their candidates. Explicit enumeration on the 60 controls
agrees exactly with the projected exclusions.

The cut-three views give seven shorter proofs. On 192 sampled
fourths per target, adding the preimages increases the number
excluded before the cut-four scan from 31 to 35 and from 32 to
35, respectively. Each of the seven additional exclusions
uses one portable support and between nine and seventeen
earlier nine-wire views. The verifier lifts the portable
support's forbidden projection, represents its complement
as a matching catalogue, and checks that the joint domain is
empty using the existing matcher.
[Cut-three preimages and selected views](results/r0381-d17-fifth-support-preimages.json.gz)

```sh
python3 d18-search/d17_fifth_family_replay.py --verify-fifth-support-preimages \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

In the two 192-fourth controls the broad early-screen time
increased from 3.39 to 8.38 seconds and from 5.43 to 11.70
seconds. The seven selected proofs use the standalone replay.
The broad pre-screen remains outside the routine search.

##### Moving the same preimage to another fixed third

Delete the nine fixed coordinates of a cut-three
preimage with nine varying tracks. Keep its effective fourth
matching and the signed projection where the portable fifth
support lands. A signed inclusion of this compact preimage
into a new cut-three image transports both. There is one
output exchange for each effective fourth comparison whose
orientation reverses. The existing preimage checker verifies
the resulting cut-three placement and the resulting cut-four
support.

A placement scan used 171 distinct compact preimages from
the two fixed thirds. On each target it checked at most
35,000 candidate signed fibers. It found an applicable
projection on every sampled fourth in the three targets below.
To choose what to replay, ask the earlier catalogue join
for one surviving fifth. If a portable projection excludes
it, add that projection and repeat. A surviving fifth that
matches none of the available projections ends the attempt.

| Fixed third | Fourths tested | Additional fourths closed | Catalogue views in the saved proofs |
| --- | ---: | ---: | ---: |
| `11858` | 128 | 1 | 12 |
| `8033` | 128 | 4 | 9–18 |
| `58912` in `n18-r0169` | 160 | 3 | 7–8 |

The solver made 436 witness queries across the 416 fourths.
Each of the eight closures uses one transported support.
The independent verifier replays the signed wire maps, uses
the ordinary positive catalogue complement for that support,
and checks the empty join. The placement archive refers to the
original preimages by index.
[Cross-third placement archive](results/r0381-d17-fifth-support-preimage-placements.json.gz)

The scan also supplied placements on all 540 tested fifth-size
fourths of `n18-r0254` and `n18-r0059`. The earlier
catalogues already close those samples. The placement count
therefore contributes no extra exclusions on those samples.
For `n18-r0254`, the
[alternating-path replacement](r0381-third-cover.md#one-replacement-on-an-alternating-path)
settles the entire size-five census before the fourth search.

Four further `11858` partitions closed using the existing
catalogues, signed slices and suffix replay. Partition `17265`
contributed 60,747 excluded fifths. The audit then found
327 of 379 partitions closed for `11858` and 90 of 442
for `8033`. The native screen had reached 171 partitions on
`8033`.

The next four tail replays closed `11858` partitions `18486`,
`20095`, `19932` and `20094`. Together they excluded 23,300
generated fifths. The subsequent audit, including the continuing
suffix worker, found 335 of 379 partitions closed for `11858`.
The `8033` audit had 90 complete suffix proofs and 173 native
partitions.

The next replay closed four more `11858` partitions and
excluded all 46,847 fifths they generated. With the continuing
suffix worker, the audit reached 341 of 379 closed partitions
for `11858`. The corresponding counts for `8033` were 90
complete suffix proofs and 175 native partitions.

Four more standalone suffix replays closed `11858` partitions
`17011`, `17009`, `18494` and `20092`, excluding all
28,032 generated fifths. The next audit counted 348 of 379
fully closed partitions for `11858`. It counted 90 of 442
for `8033`, with 178 native partitions.

The global size-five count uses the union of the signed
proofs, the replacement census and the rich replays.
Earlier signed proofs already covered `n18-r0011` and
`n18-r0254`. The shorter proofs preserve that part of the
census. The `--six-wire-orbits` report now prints the
remaining starts from the union, in order of the remaining
representative count. The exact census for the three
additional starts is recorded with their
[size-five replay commands](r0381-third-cover.md#three-further-size-five-frontiers).

| Paired control | Fifths generated | Fresh signed witness checks with full fibers | Fresh signed witness checks with pointwise support |
| --- | ---: | ---: | ---: |
| `11858`, 33 fourths | 7,371 | 140 | 97 |
| `8033`, 43 fourths | 2,689 | 316 | 160 |

Both methods closed all generated fifths. Time inside support
learning fell from 1.66 to 0.07 seconds for `11858` and from
2.79 to 0.16 seconds for `8033`. The verifier uses the
pointwise support for subsequent fifths of the same fourth.

#### Two smaller catalogues from the original D(17) references

The original D(17) archive supplies necessary next-matching
catalogues with nine rows for reference `106` and one row for
`115`. The focused check reconstructs the 73,904 fourth-image
classes, then follows the checked dependencies of the 3,205
classes involving these references. It replays 100 narrow
templates and 102 fifth-matching intersections. The four
classes whose paths lack either kind of exclusion in this
check contribute all their requested rows.
[Catalogue bounds](../thin-layers/results/d17-initial-positive-catalogues.json)

```sh
python3 thin-layers/hand/d17_initial_catalogues.py \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

One cut-three slice on `11858` has free wires
`0 1 2 3 4 6 9 11 13 14 16`. Wire `12` is fixed to zero
and the other fixed wires are set to one. Fourths whose
effective projection on the slice is `0–2 6–9 13–14`
transport reference `106` in wire order
`0 1 13 11 14 16 6 9 2 4 3`. The projection occurs on 230
fourths of the open-partition snapshot after the earlier
fourth-family exclusions. Of 96 sampled fourths in that
family, 80 reached the new catalogue check with fifths
remaining. The nine-row bound excluded all 5,958 of those
fifths after the existing catalogue and scope checks. A full
replay of the same projection in a later snapshot checked
214 fourths. The nine-row bound excluded all 11,817 fifths
remaining across 176 of them. The earlier checks handled
the other 38 fourths.

Taking one preimage per reference word gives 288-word
supports. One such support needs only `13–14` as its
effective fourth comparison. Its other unordered pairs
must be absent from the fourth. On a separate 72-fourth
sample from two such supports, 50 fourths reached the new
catalogue with a total of 2,060 fifths. All 2,060 failed.

The next fixed-third replays on `8033` closed partitions
9817 and 7628, covering 2,496 projected fourths and 17,097
generated fifths. Eight fifths in 9817 were excluded by the
sixth-layer rank test.

The replay archives four independently checked supports for reference
`106`. They give 71 checked placements on `11858` and 30 on `8033`.
The same narrow rows are reused for each placement. Before generating
any fifths, the verifier joins the transported rows with the existing
nine- and eleven-wire views. If no common fifth matching exists, the
fourth is excluded.

A paired control selected 72 fourths to which a new placement applied
on `11858`. The previous join and cut-four views left 49 fourths and
generated 7,296 fifths. The new join excluded all 72 fourths before
the cut-four views. The two complete checks took 32.87 and 8.69
seconds, respectively. This measures the gain on fourths with a new
placement. The two fixed thirds still have other open partitions.

| Fixed third | Newly checked partitions | Projected fourths | Generated fifths |
| --- | --- | ---: | ---: |
| `11858` | `19939`, `20240` | 936 | 12,390 |
| `8033` | `9819`, `4353` | 3,046 | 20,136 |

These partitions used the full tail verifier. A later receipt audit
counted 246 of 379 partitions fully closed on `11858` and 71 of 442
on `8033`. The latter had 146 completed native partitions.

A cut-four scan supplied four more pointwise supports for the two
initial references. Checking their signed placements in the cut-three
image added seven rules on `11858`, including one for reference `115`.
Together the rules applied to 88 fourths outside the earlier placement
cover. The single-row reference applied to 22 of them. The new join
excluded all 88 in 5.93 seconds. The previous full check took 21.32
seconds and generated 336 fifths. Checking the same four supports on
`8033` found no placements covering an open fourth. The verifier keeps
the earlier archive and its completed partition receipts.

A pilot checked whether one nine-row view could rule out a fourth by
comparing its rows with each other view separately. All 173 exclusions
out of 256 fourths also followed from the existing mixed join, which
excluded 254. The separate test took 2.55 seconds in addition to
constructing the views. The mixed join took 3.50 seconds. The existing
join handles this proof in the production replay.

### Signed inclusions for the nine-wire catalogues

A signed cut-four slice can contain a nine-wire atlas image even
when the slice has no two-layer product description. The image
inclusion suffices to impose the same next-matching catalogue.
The replay checks the embedded words and adds the transported
catalogue to the existing cut-four join. It scans for 19 verified
references with at most 1,000 catalogue rows and at least 150
image states, and retains up to 12 additional views per fourth.

On 192 fourths per target outside the earlier transported
eleven-wire catalogue coverage, the pilot found a contradiction
at cut three and cut four in 98 cases on `11858` and 94 on
`8033`. The ordinary cut-four checks left 80 and 77 of those
fourths for further replay. A separate 128-fourth control on each
target checked every remaining fifth in both runs.

| Fixed third | Fourths after cut-four views, previous to new | Fifths generated, previous to new | Full check, previous to new |
| --- | ---: | ---: | ---: |
| `11858` | 82 to 43 | 16,302 to 15,842 | 39.20 s to 34.76 s |
| `8033` | 104 to 57 | 5,044 to 4,805 | 36.43 s to 35.44 s |

There is a reusable cut-three proof for the same inclusion.
Choose one cut-three preimage for each word of the signed
nine-wire reference, and let $P$ be the set of chosen words.
Keep only the fourth comparisons on pairs unordered in $P$.
The other fourth comparisons act as fixed permutations on
these words, so the verifier can check the inclusion after
the effective comparisons alone. Any fourth with the same
effective comparisons gives that catalogue after its own
deterministic routing. The support can use more than nine
free wires at cut three. The signed reference has nine free
wires after the effective comparisons.

The archive stores 64 checked supports per target. After
earlier fourth-family exclusions and with the training fourths
omitted, the supports apply to 36,314 of 193,082 fourths on
`11858` and 52,122 of 290,503 on `8033` in the sampled
partition ledgers. An early join of the routed catalogues
with the existing cut-three views closed 21 and 12 of 160
fourths sampled from each covered set. Each sampled inclusion
was also checked against the complete cut-four output image.
[Preimage archive](results/r0381-nine-wire-catalogue-preimages.json.gz)

A separate early join for the archived views gave mixed timings.
The fixed-third replay merges the archived views and the newly
found signed inclusions into the ordinary cut-four join. It saves
those views for the surviving fourths and uses them again when
enumerating fifths. The same 128-fourth controls then left 42
and 57 fourths after the cut-four join. They generated 6,856 and
1,742 fifths, respectively, and the full checks took 31.30 and
28.33 seconds. Every fifth generated by every version of the
control was excluded. Earlier complete partition receipts
remain eligible for reuse.

#### Placing the same preimages on other fixed thirds

Delete the constant wires of a checked cut-three preimage
and store the remaining words in their local coordinates.
A signed inclusion of those words in a different cut-three
image transports the preimage. The effective matching travels
with its wires. If the new wire order and sign reverse an
effective comparator, swap the two output tracks of that
comparator in the catalogue placement. The replay checks the
placed words in the new cut-three image and checks the
catalogue reference after applying the effective matching.

The transfer archive identifies earlier supports by their
original start and rule. Each new placement adds a wire map
and sign pattern. Among the remaining fourths after the
earlier exclusions, 64 placements from `8033` cover 90,009
`11858` fourths outside its original nine-wire preimage cover.
The reverse transfer covers 144,740 further `8033` fourths.
One support from the same archive also applies to all four
remaining fourths of the seven-comparison `n18-r0116` branch
whose previous proof generated 24 fifths.
[Transfer archive](results/r0381-nine-wire-catalogue-transfers.json.gz)

The paired controls sampled 128 fourths from the new cover
on each target. Both versions replayed every generated fifth.
The earlier fourth-tail receipts also passed a restart check
through the fixed-third entry point.

| Fixed third | Fourths after cut-four views, before and after transfer | Fifths generated, before and after transfer | Full replay, before and after transfer |
| --- | ---: | ---: | ---: |
| `11858` | 50 to 40 | 1,779 to 1,453 | 28.93 s to 26.33 s |
| `8033` | 65 to 60 | 1,529 to 1,513 | 28.06 s to 27.92 s |

A separate `11858` control tested the archived views on their
own. The 5,435 fourths with a placement gave 4,930 distinct
joins after restricting the allowed fifth edges to the union
of their view scopes. All those joins had a common matching.
The main replay combines the transported views with the
other cut-four views to obtain the exclusions above. A separate
early join with the cut-three views removed 31 and 14 fourths
from the two 128-fourth controls. It reached the same suffix
counts in 29.09 and 32.80 seconds. Using the transferred views
in the existing join took 26.33 and 27.92 seconds.

#### The equal-end rule for two three-pair views

In a nine-real image with three sorted pairs, every row of
the verified next-matching catalogue has four comparisons.
It uses all three singletons and compares two of them to each
other. The other singleton compares to an end of a sorted
pair. The two remaining comparisons connect distinct sorted
pairs. They either connect the same two blocks in parallel
or form a path through all three blocks.

The three checked orbit representatives give a rule in terms
of the lower and upper ends of each sorted pair.
Parallel comparisons connect equal ends. On a path, the
comparison to the block containing the idle wire connects
equal ends. The other comparison can connect either end.
The parallel case has 36 possibilities before the equal-end
test and 18 afterward. The path has 144 before the test and 72
afterward. The checker reproduces every one of the 90 verified
catalogue rows. [Three-pair catalogue](nine_wire_merge_atlas.py)

Two such views on ten wires have the following layout. Pairs
are written in lower-to-upper order within their own view.

| View | Sorted pairs | Singletons |
| --- | --- | --- |
| A | `0–1 5–4 7–8` | `3 6 9` |
| B | `1–2 6–4 7–9` | `3 5 8` |

The joint size and singleton conditions allow 29 projected
fifth matchings. Each view's equal-end rule alone leaves eight.
Applying both leaves zero, even with every ambient comparison
available. Two fourths of `11858`, in native partitions 14335
and 18493, have checked copies of this ten-wire layout. One
obstruction excludes both. The specific layout occurred zero
times in two 512-fourth held-out samples.

```sh
python3 d18-search/three_pair_overlap.py --narrow-replay-cache /tmp/d18-narrow-replays
```

The more general experiment extracted unconditional empty joins
from 64 of 112 sampled fourths on `11858` and 51 of 112 on
`8033`. Transporting the selected joins with fixed effective
projections and a common routing passed independent cut-four
checks. The resulting families covered only 24 and 12 fourths,
respectively, respectively, including the proof seeds. In these pilots the
union of the unordered scopes of a join usually contained many
more edges than the scope of an individual catalogue view.
Keeping the output placement fixed and allowing alternate
pointwise preimages covered 14 fourths across ten `11858`
proof seeds. Each view had one usable fixed-value assignment
in its seed image. Separately, the cut-four equivalence
fingerprints were distinct in two 8,192-fourth samples per
target, including samples drawn from adjacent journal partitions.

### Checking for a required fifth comparison before the tail

The nine-wire five-layer archive also supplies requirements at cut
four. Suppose a signed slice contains one of its refuted images.
If the fifth uses no comparator between two unordered real tracks
of that image, the entire layer acts as a fixed routing on the
restricted inputs. A comparison with a fixed value just moves or
retains the real track. A comparison on an ordered pair either
keeps or swaps its tracks deterministically. The five remaining
layers would then sort the archived image after this routing,
contradicting its five-layer refutation.

In a sample from partition `1980` of target `11858`, checking
up to 256 embedded images per fourth reduced 5,086 fifth
matchings left by the shared-track rule to 2,368. The two largest
fifth lists fell from 1,530 and 3,224 to 587 and 1,553. On those
lists and a smaller control with 151 fifths, the scope test and
nine-wire archive replay together took 10.92 seconds. The controls
without the scope test took 13.66 and 14.04 seconds, and every
fifth closed in each run. The 151-fifth list was slower with the
scope test. The fixed-third replay checks the earlier requirement
on lists with at least 1,024 fifths and retains its existing tests
for the fifths that survive.
The production replay and the control closed the same 5,625 fifths
in the original 36-fourth sample and the same 2,389 in a disjoint
36-fourth sample from the same partition. The additional
requirements excluded 2,614 and 862 fifths before their individual
checks. The fifth and sixth checks took 16.2 and 11.0 seconds,
compared with 19.8 and 13.1 seconds for the two controls.
Saved suffix proofs may still be reused since their exclusions
remain valid.

For the fourth `0–12 1–6 2–3 4–5 7–16 9–14 10–17 11–13`,
three placements of the same reference, `3005` in the original
D(17) cut archive, remove 934 of 1,530 fifths. The reference
prefix is `1–2 5–6 / 0–2 3–6 / 0–1 3–4 / 1–8 3–5 4–6`.
Each row lists the physical wires in reference order. The reference
is used as written and the remaining fixed wires are zero.

| Real wire order | Fixed ones | Fifths remaining |
| --- | --- | ---: |
| `7 9 10 12 6 11 4 8 14` | `5 13 15 16 17` | 664 |
| `6 7 8 12 11 14 13 5 10` | `15 16 17` | 626 |
| `11 14 13 12 6 10 4 8 15` | `5 16 17` | 596 |

[Original D(17) cut archive](../thin-layers/d17-residual-cover.md#replay)

### Applying the fifth inside a full signed fiber

The signed scan that proves a required fifth comparison also
finds the full nine-wire fiber containing each archived image.
For a fixed fiber, retain the fifth's comparisons between
unordered real pairs. All omitted comparisons act by fixed
routes on this source. Consequently the child's nine-wire image,
with its real tracks routed to their output positions, is a
signed subset of the cut-five image. If that child contains any
checked five-layer refutation, every fifth with the same retained
matching is excluded. The narrow checker verifies the archive
inclusion before applying it to a group of fifths.

In the earlier control on partition `1980`, 16 full fibers
reduce the 2,238 fifths left by the one-hit requirements to 148.
In a held-out control on partition `1568`, they reduce 4,429
to 454. Fresh wide-image checks fall from 589 to 73 and from
1,367 to 243. Full tail time on these controls falls from
14.52 to 4.26 seconds and from 30.41 to 10.46 seconds. Checking
the embedded reference images alone, even in the 64-view control,
supplied no additional exclusions. The full fibers include
other states that can supply a different hard image after the
fifth comparison.

The fixed-third replay keeps the existing threshold of 1,024
fifths and checks at most 16 of the largest full fibers already
found by the one-hit scan. It checks each distinct projected
matching once per fiber and leaves the later archive and
sixth-layer checks available for the survivors.
The normal fixed-third suffix pipeline reproduced the same
12,933 excluded fifths on the 64-fourth sample from partition
`1568`. With the 1,024 threshold in force, full-fiber projections
removed 3,651 fifths before wide suffix replay. Fresh wide-image
checks fell from 1,696 to 690 and end-to-end time fell from
50.42 to 32.74 seconds.

In partition `1980`, the fourth
`0–12 1–9 2–3 4–5 6–13 7–16 10–17 11–14` has a
216-state fiber on real wires `4,7,8,9,10,11,12,13,14`, with
ones at `5,15,16,17` and zeros elsewhere. The fifth
`1–6 2–12 3–15 4–11 5–13 7–9 8–16 10–14` compares the
unordered real pairs `4–11 7–9 10–14` and moves the real from
13 to 5. Its projected child has 132 states and contains the
106-state reference `2966` from D(17). An independent control
checked the full-width routing and inclusion for this and 22
other examples from the projected families.

On a separate 64-fourth sample of target `8033`, the nine-wire
test with 16 fibers closes the same 5,739 fifths as the original
replay. It removes 945 fifths before the wide suffix and reduces
end-to-end time from 85.89 to 73.60 seconds. The 32-fiber control
removes 1,022 and takes 79.96 seconds. The fixed-third replay
uses 16.

### Refining a fifth-matching catalogue before the wide join

Let a signed nine-wire fiber $B$ at cut four contain a product $P$
of three or four sorted pairs and the remaining singletons. Write
$E(X)$ for the unordered pairs of an image $X$. Every allowed
projection onto $E(P)$ is in the checked sorted-pair catalogue.
The only possible edges of $E(B)\setminus E(P)$ are the sorted
pairs of $P$. For each catalogue row, extend it by the available
extra edges that avoid its endpoints. Apply each extension to
$B$ on nine wires. If the result contains an archived D(17)
five-layer exclusion, remove that row on $E(B)$. Comparisons
outside $E(B)$ act by fixed routing on the fiber, so every wide
fifth must project to a surviving row. The wide join can use the
refined rows alongside the original signed views.

On 24 sampled fourths of target `11858`, this reduces 5,168
fifths to 2,026. It closes six entire fourths by incompatibility
of their views. A separate check lifted 32 of the narrow
refutations into the corresponding full-width fifth outputs.

The fourth `0–14 1–10 2–3 4–9 5–16 6–17 7–11 8–13` had 22
fifths under the original join. Five original views and two
refinements suffice to exclude it. The 188-state fiber reduces
967 rows to 818. The 299-state fiber reduces 90 rows to two.
The seven-view certificate replays only the five ordinary
atlas entries it uses and the two sorted-pair catalogues.

Those five entries reduce 2,104 queries to 1,808 after sharing
equivalent children and applying the D(17) exclusions. The
first selective run wrote 1,018 new native query receipts to
the cache used by the full-atlas run. The cache key identifies
the concrete token input, and selecting a subset can change
which prefix represents an equivalent child. The selective
replay now builds the needed image classes in the original
atlas order. It checks equivalence with the earlier representatives
and reads only receipts needed by the selected catalogue rows.
Fingerprints restrict the search for representatives. The
checker verifies the complete mapped image for every transfer.

All 1,808 queries for this proof now use receipts from the
full-atlas run. A disjoint selection of five other catalogues
reuses all 189 of its queries. Both selections reproduce the
archived rows, and the complete replay reproduces all 112
catalogues.

```sh
python3 d18-search/d17_fifth_family_replay.py --refined-catalogue-example \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

| Control | Baseline | Refinement or grouping | End-to-end time |
| --- | ---: | ---: | ---: |
| Native suffix on 12 fourths | 4,839 fifths generated | 2,415 fifths generated | 10.82 s → 26.57 s |
| Narrow queries using shared trimmed preimages | 11,241 distinct queries | 8,841 distinct queries | 11.28 s → 25.33 s |

Both native suffix controls close all of their generated
fifths. The preimage controls give the same 9,879 row
exclusions. The timing includes constructing and checking the
new restrictions. The routine suffix keeps its existing order.
The refinement is available for individual fourths where a
small intersection of views gives a shorter proof.

A transport check used the two refined fibers with their
physical wires and signs fixed. In 447,467 projected fourths
of `11858` and 221,399 of `8033`, it found six fourths that
could reuse a refined domain, including the certificate's
source. Only the source closed with all seven transported
views. This control measures reuse at those physical
placements. A search with new wire maps is a separate test.

### Releasing a fixed wire before the fifth

Take one cut-four signed fiber on nine real wires. Release one
fixed wire and keep the other fixed values. This gives a
ten-wire fiber whose projection through the fifth is governed
by the same unordered-pair rule. Fix any output track of the
ten-wire child. The corresponding nine-wire image is a signed
subset of the cut-five image after routing the real tracks.
A checked D(17) exclusion there applies to every fifth with
that same projected matching. Releasing the wire allows a
single output fiber to use states from both of its input values.

For example, in partition `1980` of target `11858`, release
wire 12 to obtain a 278-state ten-wire fiber. The fifth compares
`9–12`. Its smaller output on wire 9 is zero whenever one of
those inputs is zero. The output fiber with wire 9 fixed at zero
contains all 90 states of D(17) reference 2985. Checking either
single input value of wire 12 leaves out some of those 90 states.
An independent check verifies this example at full width.

```sh
python3 d18-search/d17_fifth_family_replay.py --ten-wire-example
```

| Tail control | Fifths after the nine-wire test | After eight ten-wire fibers | Fresh wide-image checks before and after |
| --- | ---: | ---: | ---: |
| Partition `1980` | 148 | 16 | 73 to 6 |
| Partition `1568` | 454 | 169 | 243 to 90 |
| Target `8033`, partition `1884` | 600 | 96 | 378 to 52 |

The remaining tail time fell from 1.86 to 0.42 seconds and from
8.86 to 6.13 seconds in these controls. In the usual fixed-third
pipeline, on 64 fourths from partition `1568`, the extra
projections exclude another 222 fifths before wide replay.
End-to-end time falls from 48.07 to 43.60 seconds, and both
runs exclude all 12,933 generated fifths. The replay keeps
the 1,024-fifth threshold and tries at most eight ten-wire
extensions of the already checked nine-wire fibers.
The separate `8033` tail control took 3.85 seconds with
that extension versus 11.73 seconds without it.

### Checking a family of fourth matchings at once

The same projection applies one layer earlier. Take a full
eleven-wire signed fiber of the cut-three image and retain the
fourth's comparisons between unordered real wires. Every fourth
with that same projection gives the same eleven-wire child up
to fixed routing. If the child contains a six-layer refutation
from D(17), the whole family of fourths closes before the
cut-four catalogue checks or any fifth enumeration.

On target `11858`, an offline pass groups the projected survivors
using the 16 largest full fibers found during the existing D(17)
cut-three scan. It checks at most 2,048 projections per fiber,
starting with those that occur most often and skipping repeats
with fewer than four fourths. This yields
425 exclusions on 14 fibers. Together they cover 65,368 of the
447,467 saved fourths. The first four fibers account for 58,197
of those exclusions. Three native partitions have all of their
projected fourths covered by these families and already had
completed suffix receipts. In the receipt audit at 149 completed
partitions, 58,460 of the covered fourths still awaited replay.
The restart at 150 completed partitions verifies the same
archive and finds 58,176 covered fourths still awaiting replay.
The same census on the 125,276 fourths saved so far for target
`8033` found 104 forbidden projections on nine fibers. They cover
5,075 fourths.

The [archived families](results/r0381-d17-fourth-families.json)
record each fixed prefix, the free wires and ones of its source
fiber, the unordered comparison mask, and the forbidden
projections. The replay reconstructs each source from the full
cut-three image. It checks the stated scope and a D(17) inclusion
for every forbidden projection before pruning matching families.
Earlier native and suffix receipts remain valid.

```sh
python3 d18-search/d17_fifth_family_replay.py --verify-fourth-families
```

In the initial small control on `11858`, eight full fibers
exclude 15 of 105 fourths before the direct cut-four archive scan.
The shared scan and the remaining direct checks took 25.12 seconds
versus 27.24 seconds for the direct scan alone. On the separate
`8033` control, the same cutoff excludes one of 89 and takes
20.96 versus 20.12 seconds. Releasing a twelfth real wire supplied
three and one additional local exclusions, respectively, after
checking 32 eleven-wire fibers. The direct scan already finds
these exclusions and the twelfth-wire search takes longer on
both controls.

A separate normal suffix control on 64 fourths of `11858`
excludes seven before any cut-four checks. The ordinary
cut-four views send 45 fourths to the direct bank instead of
49. Both runs generate and exclude the same 3,455 fifths.

The expanded search selects the 64 largest full cut-three fibers
by size. It checks up to 384 frequent residual projections per
fiber, then spends a larger budget on the fibers that gave
the most exclusions. A separate pass reconstructs the 32,768
previously checked projection queries from the saved fourths
and the original selection order. It then checks new projections
on eight of the earlier fibers. The two passes overlap and the
archive takes the union of their verified exclusions.

| Target | Signed fibers | Verified projections | Fourths covered |
| --- | ---: | ---: | ---: |
| `11858` | 26 | 2,184 | 106,680 of 447,467 |
| `8033`, original 48-partition snapshot | 12 | 216 | 6,516 of 125,276 |
| `8033`, 49-partition snapshot | 12 | 216 | 6,540 of 129,258 |

The enlarged `11858` archive covers another 41,312 fourths
and leaves 95,645 covered fourths that still awaited replay at
the 152-partition audit. The archived projections validate in
the normal checker without rebuilding the search that found them.

A forbidden fourth projection can allow extra comparisons on
its idle tracks. Let the required projected matching produce a
signed image containing a hard reference. Extra comparisons are
disjoint from the required matching. Any extra comparison on a
pair ordered throughout the embedded reference acts by a fixed
route, so the refutation still applies. On the earlier 425-row
archive for `11858`, this relaxes 149 rows and excludes 2,091
more fourths. Direct full-width checks verified 64 of the extra
exclusions. For instance a family requiring `1–16 13–14`
also permits `6–7` on the idle real tracks of its 340-state
refutation. This relaxation adds no fourths on the earlier
`8033` control. Transporting the enlarged archives through their
cut-three symmetries adds 355 fourths on `11858` and 72 on the
latest `8033` snapshot. The replay uses the checked archive masks.

### Releasing a fixed wire before the fourth

The ten-wire fifth-layer argument also works a layer earlier
with twelve real wires. Release one fixed input wire of an
eleven-wire cut-three fiber. Project the fourth on the widened
source and fix one output wire of the child. A six-layer
D(17) exclusion on the resulting eleven wires applies to the
entire family with the same fourth projection.

The search fixes the lower output of a projected comparator
to zero or its upper output to one. Each choice can include
states from both input values on a wire. The opposite choices
force the other comparator output too. A width-eleven
reference contains states with both values on every free wire,
so a fiber with that extra fixed coordinate cannot contain it.
The archive records the chosen output coordinate and sign and
checks the eleven-wire inclusion directly.

For one family on `11858`, the widened source has 834 states,
with real wires `0,1,2,3,6,7,9,11,13,14,16,17` and ones at
`4,5,8,10,15`. The retained comparisons are
`1–2 3–6 9–14 11–16`. Fixing the lower output of `9–14`
to zero gives the 325-state reference `31`. The full-width
control checks its lifted location after the fourth.

On `11858`, 36 widened sources and a follow-up on eight
of them produce 82 verified projections on nine fibers.
They exclude 6,771 fourths beyond the enlarged eleven-wire
archive, for 113,451 covered fourths in total. Full-width lift
checks pass on 16 examples from the search. The 24-source
`8033` control gives no extra exclusions.
At the 154-partition audit, 100,735 of the covered fourths
still awaited replay.

A fixed-third worker checks for an atomic archive update between
replay batches. It retains already verified projections for the
same cut-three image and checks any added projections before
applying them. In a control, a continuing worker loaded a new
widened family between two batches and excluded the newly
covered fourth. Its original verification was reused.

#### Releasing two fixed wires before the fourth

Release two fixed wires of an eleven-wire cut-three fiber.
Project the fourth on the thirteen-wire source and fix two
outputs. If the remaining eleven-wire image contains a
checked six-layer D(17) exclusion, the same effective
projection excludes the whole fourth family. Comparisons
outside the unordered scope only route wires, so the
verifier applies the two signs at the routed output tracks.

The first pending-partition control found five families on
`11858` covering 225 fourths and three on `8033` covering
107. For four families, recovering the checked eleven-wire
image requires both values on every input wire somewhere
in the preimage support.

One 988-state source on `11858` has real wires
`0,1,2,3,5,6,7,9,11,13,14,16,17` and ones at `4,8,10,15`.
Retain `0–2 1–3 5–7 11–16` from the fourth. Fixing output
0 to zero and output 7 to one gives 426 states, including
the 360-state reference `167`. This family excludes 61
fourths in the pending sample.

The five proofs on `11858` also supplied trimmed supports.
Three supports use eleven real wires and give two distinct
placements in the existing preimage archive. Together with
the five full-fiber families, the recorded rules exclude
650 fourths from the pending snapshot beyond the previous
archive. A separate twelve-wire trimmed support exposed
22 more fourths in the pilot. The verifier replays all eight
full-fiber families using the same command as the earlier
fourth families. Independent checks lifted the hard images
into the full-width output of 48 sampled fourths.
[Double-release archive](results/r0381-d17-double-release.json)

### Transferring a fourth projection between starts

Let a projected fourth $P$ on a cut-three fiber $B$
produce a checked hard image. Keep one preimage in $B$ for
each word of that hard image. Write $A$ for the selected
preimages and $E(A)$ for its unordered real pairs. The
comparisons in $P$ outside $E(A)$ give fixed wire routes.
If a signed relabelling embeds $A$ in another cut-three
image, any fourth whose projection onto the transported
$E(A)$ agrees with the transported $P\cap E(A)$ inherits
the same six-layer refutation. Relabelling can reverse a
comparison, which exchanges its two output tracks.

For a checked example, the `11858` projection
`2–7 3–11 6–13 9–16` yields the 312-state D(17) reference
10. Choosing the greatest binary preimage of each word makes
`6–13` the only unordered comparison in the projection.
The preimages embed in `8033`, where this pair maps to
`3–9`. The example checks the preimage set, its inclusion
in the second start, and the hard image in the full-width
target fourth output.

```sh
python3 d18-search/d17_fifth_family_replay.py --cross-target-example
```

There are 3,483 distinct useful supports from the enlarged
eleven-wire archive on `11858`, using the smallest and
greatest preimages. On `8033`, checking one proposed inclusion
on each of 512 fibers finds 29 fourth projections and excludes
411 additional fourths. Checking several independent groups
of supports on 1,100 fibers finds 128 projections and excludes
1,400. On `11858` itself, the same transfer to other fibers
finds 228 projections and excludes 4,288. Each destination
projection is checked on the full destination fiber before
it is added to the ordinary archive.

With these transfers, the archive covers 117,739 of the
447,467 projected fourths on `11858`. At the 155-partition
audit, 104,063 covered fourths still awaited replay. On the
50-partition native snapshot of `8033`, the archive covers
8,000 of 131,998 projected fourths.

#### Storing the preimage proof once

The [preimage archive](results/r0381-d17-fourth-preimages.json)
stores an eleven-wire support, its effective fourth comparisons and
an explicit map from a refuted D(17) image into its child. A target
placement stores the support reference, fixed bits, free-wire map
and complement. Replay checks the narrow exclusion once per support,
then checks inclusion at each target placement. The fourth must agree
with the transferred pattern only on pairs unordered on the support.
Other comparisons leave the values ordered or move them by a fixed
permutation. This applies even when those pairs are unordered on the
full target fiber.

The archive contains 116 support proofs and 265 placements.
Fifteen supports have checked placements on both `11858` and
`8033`. The pilot found 4,358 fourth exclusions on `11858` and
821 on an `8033` snapshot of 156,601 projected fourths. Both
counts are additional to the earlier archive. On a later snapshot
of 157,322 projected fourths on `8033`, the same proofs exclude
825. At the 165-partition audit of `11858`, 3,531 of the new
exclusions were on fourths still awaiting suffix replay. Each
placement was also tested on one of the full fourth
matchings it excludes. Applying the full fourth and removing the
fixed outputs reproduced the checked narrow child up to signed
relabelling in all 265 tests.

Support 78 gives a common one-comparison example. Its 288 states
map to D(17) reference 89 after comparing support wires `7–9`.
On one placement in `11858` this comparison is `11–16`, and
on one in `8033` it is `10–15`. There are 48 unordered pairs
in either transported scope. Across all saved placements of
this support alone, the rule excludes 797 fourths on `11858`
and 200 on `8033` beyond the earlier archive.

The source supports come from choosing preimages of each word
in a D(17) refutation. Besides the smallest and largest preimages,
one pilot retained choices satisfying extra wire inequalities
whenever each hard output still had an available preimage. This
helps make some effective scopes smaller. The new `8033` exclusions
include 150 from supports found by that choice.

The same 116 supports yielded no additional fourth exclusion
in the 244,058-candidate `1–4` merger orbit. That control
checked all 1,224 signed eleven-wire fibers above the scanner
threshold in the merger cut-three image.

```sh
python3 d18-search/d17_fifth_family_replay.py --verify-fourth-families --cross-target-example
```

#### Grouping eleven-wire fibers across starts

The complete fiber scans of `11858` and `8033` contain 4,315 and
2,377 distinct packed images at the D(17) size threshold. Only
two images agree in their local wire order. Checked relabellings
and complements take 1,345 of the `8033` images to 143 of the
`11858` images. Each mapped fiber supplies a candidate placement
for the same narrow proof.

On those 143 images, the search checks 5,377 single-comparison
projections that occur on an open fourth in either target. For
each hard child, choose a preimage of every word it needs and
check the reduced support once. Lift the support back through
the map for each target. A separate pass checks single comparisons
in the 384 largest fibers of each target. The union adds 130
useful supports, including 26 used on both targets. Every retained
placement also passes an independent full-width check on a fourth
that it excludes.

| Fixed third | Projected fourths in the audit | Added placements | Additional exclusions |
| --- | ---: | ---: | ---: |
| `11858` | 447,467 | 82 | 2,444 |
| `8033` | 195,507 | 205 | 1,695 |

The projected-matching census uses two bitsets for each physical
scope. One records fourths with any comparison in the scope and
the other records those with at least two. Their difference
counts the fourths with exactly one comparison. Each candidate
projection then needs just its own comparison mask. The archive
retains the checked narrow proof and the signed placements so
the replay needs no search to rediscover them.

At the receipt audit of `11858`, 188 of 379 partitions had full
suffix proofs, covering 5,445,042 fourth candidates and 6,590,023
generated fifths. The enlarged archive excludes 124,541 projected
fourths in the entire native ledger. Of those, 94,173 were in
batches still awaiting a complete suffix proof.

A later audit independently matched 192 suffix receipts on
`11858` to its 379-partition native cover. They account for
5,713,211 fourth candidates and 6,712,018 generated fifths.
For `8033`, the snapshot verified 91 of its 442 native
partitions and found 22 closed end to end. Those 22 account
for 186,582 fourth candidates and 10,378 generated fifths.
Eleven of the 22 have no projected survivors.

The next receipt audit matched 210 of 379 partitions on `11858`
and 46 of 442 on `8033`. The closed partitions account for
7,092,637 fourth candidates and 8,170,069 fifths on `11858`,
and 634,771 fourth candidates and 103,271 fifths on `8033`.
The native ledger is complete on `11858` and has 105 partitions
on `8033`. These are two fixed thirds within `n18-r0381`.

## Where to spend further proof work

The scheduling unit for a shared proof is a reachable image, its
remaining depth, and any constraints used on the suffix. A signed
inclusion is the checked dependency from a wide obligation to a
narrow one. A proved exclusion closes that obligation. A proved
catalogue instead narrows the next matching, and several
catalogues can close the parent by intersection. The two-layer
starts and their fixed thirds are the roots of these dependencies.

Index the open obligations by the narrow images or catalogue
constraints they share. Count newly covered obligations after
applying the current proof bank. Include discovery, checking and
transport in the cost, and measure on held-out branches before
making a new rule part of the default search. The fixed-third
controls below put a bound on the gains from reusing an exact
physical placement. New maps matter when the same proof is
available on different wires.

Measure reuse before broadening a replay. The cut-four family test
pruned 403,424 fourths from 20,151,570 after the existing D(17)
requirements in two pilots. That establishes the rule on those
inputs, with a roughly 2% marginal gain. For the 19-fourth pilot,
the cut-five bank and its family rules took 4.74 seconds after the
nine-wire join. The eleven-wire requirements took 14.90 seconds,
and replaying their 160 survivors took another 2.17 seconds. Keep the
cut-five bank as the default and retain the eleven-wire rule for
cases where it gives a shorter proof or where the cut-five bank
leaves an open branch. Both tests used previously settled fixed
prefixes.

The original cut-five bank contained only one of the D(17)
archives. A fifth that survives the usual tests now also gets
checked against the extra and alternate width-eleven archives,
the width-twelve cuts and the fourth-compatibility cuts. The
original fast search is still used first. The supplemental
archives include ten-wire images with 105 states, below the
original ten-wire threshold of 110.

In a same-width comparison of the extra and alternate archives,
the original bounded search missed 72 of 301 distinct nine-wire
images and 214 of 283 distinct ten-wire images. Three selected
templates were independently replayed and each gave a signed
inclusion into a planted wider image that the original bank
left open. The 48 saved D(18) beam prefixes still need their
existing compatibility proofs in 38 cases. The original
bank closes 10 and the supplemental archives add no direct
cuts in that sample.
[D(17) cut archives](../thin-layers/d17-residual-cover.md#replay) · [D(18) beam proofs](sixth-matching-compatibility.md)

The twelve-wire consequence of S11 would force a fifth matching
to cover a routed twelve-real slice internally whenever the first
two projected layers use at most five comparisons each. Two such
supports with odd intersection would therefore exclude the fourth.
The five cut-three images above contained no twelve-wire signed
product with five or fewer sorted pairs, so this form produced no
additional constraints in that sample.

The same sample also gave no direct cut-three transfer to the
seventeen-wire two-layer cover. Its smallest image has 2,592 words.
Twenty-four bounded inclusion searches passed the size threshold,
counting both complements, and none found a map.

At cut four, a signed slice containing a realizable
three-layer image on seventeen wires would also descend
to D(17). A bank of twenty products of small three-layer
prefixes reached 800 output states. The bounded placement
search found no inclusion across 555 cut-four images with
6,451 slices above that threshold. A separate test tried
replacing the last two projected layers by one matching
of their comparison pairs in the original wire order.
It found no inclusion in 5,436 single-sentinel restrictions
across 151 cut-four images.

The D(17) width-twelve sparse-start references supplied no direct
cut-four inclusion in 35 sampled fourths left by the original
eleven-wire bank. A separate bounded test using the D(18) beam
images found no whole-image cut-five transfer in 51 sampled fifths.

Moving 4, 12 or 32 of the smallest packed D(17) scopes into the
ordinary branching requirements left the exact count of 6,486,993
fourths unchanged for `n18-r0381-third-23880`. The packed-only count
took 18.8 seconds. All three mixtures took at least 19.2 seconds,
so the packed form remains the default.

A partial fourth matching can also fix some wires as idle for
every extension. The usual fifth-layer shift excludes a pair
of such wires from the fifth matching, even before the fourth
is complete. Adding this information to the fixed-view test
removed 31 of 381,577 candidates on `n18-r0381-third-59270`
and 28 of 951,444 on `n18-r0381-third-58149`. The projected
survivors were identical. The two runs gave mixed timings,
so this extra test remains a pilot.

Iterating through the set bits of the existing branch mask
preserved the exact counts and survivor order on both thirds
and on 24 controls, including checkpoint restarts. The two
full trials took 49.64 and 61.50 seconds, down from 55.13 and
64.25 seconds on the same requests. The native search now
uses this traversal.

Replacing a pair of third comparisons by another pairing on
the same four wires yielded no checked strict inclusion in
41,664 trials across 600 high-reuse targets. The cut-three
cover instead uses the verified inclusions from idle additions.

### Reusing refuted children of the nine-wire atlas

A missing row in an exact catalogue can supply a reusable proof
as well as restricting the catalogue's parent. Apply the
corresponding first matching to the nine-wire parent. The
resulting image has a checked five-layer exclusion. A signed
copy of that image at cut four needs an effective fifth
comparison on its unordered real pairs. Comparisons outside
those pairs act by fixed routing, so a fifth with an empty
projection would leave the refuted image with only four layers.

The atlas has 4,601 refuted matching representatives, giving
4,597 distinct physical images. A bounded signed-inclusion scan
against the original and supplemental D(17) banks left 601
images. Grouping by verified equivalence gave 323 classes.
Removing images with a verified strict inclusion from a smaller
member left 166 candidate references. The search bounds can
leave additional redundancy in this pool.

On 96 fourths of `11858`, the shared-track test leaves 3,488
of 5,330 catalogue-compatible fifths. The atlas cuts reduce
3,488 to 2,923 across 13 fourths, including one that closes.
Six narrow source refutations suffice for all 565 exclusions,
and all six were replayed independently of their parent
catalogues. A control on the 48 saved five-layer beam prefixes
found the same ten direct exclusions as the D(17) banks.

The same six sources, with new signed wire maps, also transfer
to a separate sample of 96 fourths on `8033`. The ordinary
catalogues leave 1,969 fifths, and the shared-track test leaves
1,184. The atlas scopes reduce those to 682 across 50 fourths,
including 15 complete fourth exclusions.
In a further check of nine of those closed fourths, the atlas
scopes alone close eight directly after the ordinary join.
For example, the same 96-state child of atlas entry 59 closes
`0–12 1–10 3–11 4–8 5–15 6–16 9–13 14–17` on `8033`.
Its real wires in reference order are `6,1,11,9,16,13,7,4,14`,
with fixed ones at `8,10,15,17`.

| Atlas entry | Refuted next matching |
| --- | --- |
| 0 | `1–5 2–4 6–7` |
| 0 | `1–5 2–8 4–7` |
| 8 | `0–5 2–6 4–7` |
| 28 | `0–2 3–4 5–6` |
| 58 | `1–4 2–6 3–5` |
| 59 | `0–4 1–8 3–5` |

For the fourth `0–15 1–10 2–9 3–16 4–5 6–13 7–11 8–14`,
sixteen ordinary catalogue views leave the fifth
`0–17 1–11 2–6 3–8 4–14 5–10 7–16 9–13`.
The 96-state child of atlas entry 59 occurs on the real wires
`7,8,4,9,16,10,11,17,15` in reference order, with fixed ones
at `5,14`. The only fifth comparison between these real wires
is `7–16`, which is ordered on the child. The required-scope
view and the sixteen other views therefore have empty
intersection.

The same verifier uses thirteen catalogue views for the
`8033` example above. They leave four fifths, and the scope
rules out all four. It replays the 96-state refutation once and
checks its signed placement separately on each start.

```sh
python3 d18-search/d17_fifth_family_replay.py --atlas-scope-example \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

These controls measure earlier proof coverage. The routine
suffix replay still uses its existing bank and scope order.

#### Carrying an atlas scope through a family of fourths

Let `H` be the mapped nine-wire refuted image, including its
fixed ambient wires. At cut three, choose one preimage of each
word of `H` under the fourth that produced the placement.
Their union `A` lies in the cut-three image and the fourth
maps it onto `H`. A second fourth with the same projection
on the unordered pairs of `A` applies the same effective
comparisons. Its remaining comparisons act by fixed swaps or
leave the words alone. Undoing the first fourth's fixed swaps
and applying the second fourth's fixed swaps gives the new
wire map of `H`. The transported unordered pairs of `H`
still require a fifth comparison. This proves the scope using
the fourth's matching mask and the checked preimages.

Choosing the least and greatest preimages of each word
gives 57 checked supports on `11858` and 338 on `8033`.
They supply a scope to 83,318 of 447,467 saved projected
fourths on `11858` and 53,534 of 233,264 on `8033`. The
wire map moves on 39,369 and 46,092 fourths, respectively.
Direct wide-image checks verified representative routings.
The physical cut-three preimage supports lie only in their
source starts in this control. Each start reuses the same
six narrow refutations with its own supports.

Fresh discovery was slower on two 120-fourth suffix controls.
On `11858`, scanning all remaining fourth images removed
779 fifths and took 114.68 seconds, compared with 30.84
seconds for ordinary replay. On `8033`, it removed 277 and
took 160.71 seconds, compared with 33.88. Transporting the
saved supports instead took less than 0.01 seconds for lookup
and filtering on each control. The transported one-hit
scope excluded zero fifths on the `11858` control and one on
`8033`. A scope may hold for every fifth the ordinary
catalogues generate.

The exact six-layer first-matching catalogues for the six
small images explain this limit. Of 6,095 nonempty matchings
on their unordered pairs, 6,094 admit a completion. The
only extra forbidden projection is the single edge `0–3`
on the child of atlas entry 28. Its prefix uses
`0–2 3–4 5–6` as the third layer in the atlas coordinates.
The original and supplemental D(17) banks found no direct
five-layer obstruction on the 6,095 projected images.

#### Applying the D(17) bank to a transported full fiber

The transported real wires and fixed signs give the entire
cut-four fiber containing `H`. Extract that fiber and keep
the fifth's comparisons on its unordered pairs. A checked
D(17) five-layer exclusion in a projected child eliminates
the whole group of fifths with that projection. The atlas
preimage supplies the placement without a fresh signed-image
search. The larger fiber supplies the states needed by the
D(17) refutation.

Among 48 sampled fourths with transported placements on each
start, the ordinary catalogue join leaves fifths on 36
fourths of `11858` and 44 of `8033`. Screening up to two
of the largest transported fibers gives the following counts.

| Target | After ordinary join | After one-hit scopes | After full-fiber projections | Fourths closed by full fibers |
| --- | ---: | ---: | ---: | ---: |
| `11858` | 2,730 | 2,716 | 2,523 | 9 |
| `8033` | 1,503 | 1,488 | 953 | 6 |

The sample is conditioned on having a transported placement.
It measures what the full fibers add on those fourths.

For the `11858` fourth
`1–17 2–12 3–13 5–10 6–9 7–14 8–15 11–16`,
the atlas entry 58 child is already present at cut three.
The fourth acts on it by the fixed swap `5–10`. The routed
placement identifies a 267-state signed fiber. The D(17)
bank leaves 172 local rows on that fiber. Their intersection
with four ordinary catalogue views is empty. Those four
views alone leave 265 fifths.

```sh
python3 d18-search/d17_fifth_family_replay.py --transported-fiber-example \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

In two broader suffix controls with 120 projected fourths
per start, transported full fibers removed nine fifths on
`11858` and six on `8033`. The one-hit scope removed one
more on `8033`. All 2,518 and 969 fifths were closed in both
versions. Repeated baseline and transport runs had similar
wall times, so the rule stays in the proof verifier.

## Later pilots and their use in the search

### What the smaller cases tell us about the cost of D(18)

Both fixed targets below begin with the adjacent perfect matching.
Their second layer starts with `0–3 1–2 4–7 5–6 8–11 9–10`.

| Cover target | Rest of second layer | Third layer |
| --- | --- | --- |
| `11858` | `12–15 13–17 14–16` | `0–1 2–4 3–5 6–8 7–10 9–17 11–15 12–14 13–16` |
| `8033` | `12–17 13–14 15–16` | `0–1 2–4 3–8 5–10 6–7 9–14 11–15 12–13 16–17` |

The two targets have 742 and 696 additional one-hit scopes,
respectively. Each list is already minimal under scope containment.
Dropping a requirement when a smaller scope implies it therefore
removes no work on these two requests.

The smaller-case proofs shared the cost of proving narrow residuals
and checked a separate map into each parent. The D(13) independent
check transferred 4,561 refuted ten-wire images to 315,619 parents.
The D(17) width-14 check also reused catalogues of residuals that
could still complete. Their joint fourth-matching constraint closed
7,044 of 7,092 parents. These are two distinct proof dependencies.
A refuted image rules out a parent, and an admissible catalogue
constrains the next layer even when its image has a sorter.

At cut three in D(18), seven layers remain. The six-layer exclusions
from D(17) require an effective fourth comparison. They become
direct refutations after a fourth comparison layer, when six layers
remain. D(17) catalogues obtained by ruling out five-layer
completions after the next comparison apply at cut four. Transferring
those catalogue restrictions at cut three would require a proof
with one more layer available. The known nine-wire catalogues
that support six-layer completions after the fourth remain
applicable at that earlier stage.

The cut-three placement of a hard slice also does not determine
all the hard slices at cut four. In samples of 96 projected fourths
from each of targets `11858` and `8033`, projecting the fourth only
within the already located hard eleven-wire slices found no
exclusions. A fresh cut-four signed scan found 27 and 9,
respectively. The earlier placements still supply the fourth
one-hit scopes and the shared-track fifth scopes.

On nine completed native partitions of target `11858`, the
scope and symmetry census took 2.29 seconds. Including the
projected mate, omission and catalogue tests took 56.23
seconds. The two runs counted the same 84,106 fourths and
the projected test left 193. This sample points to the
projected tests as the place to measure performance changes.
Instrumenting three partitions attributed 16.57 of 19.50
measured seconds inside the projected tests to the catalogue
join. Mate propagation took 0.61 seconds. A pilot that
cached and intersected full mapped mate masks preserved the
result but took 62.34 seconds versus 57.23 on a separate
nine-partition control. Those masks are outside the main
cost and the search keeps its existing mate propagation.
In the three-partition profile, the first join used at most
eight views and excluded 5,989 of 7,579 inputs. Its complete
input, including the wide mate graph, repeated only 132 times
by fingerprint. The later joins had no repeated fingerprints.
Whole-join memoization therefore has a small opportunity on
this sample. The existing reusable objects are the smaller
catalogues and the signed restrictions that place them.
Adding a four-view stage before the eight-view join took
22.79 seconds compared with 21.05 and 21.21 on the same
three partitions. Following a singleton catalogue row in
one step took 23.96 seconds, within the two control times
of 23.52 and 24.02. Both variants gave identical results.
Testing a join on up to eight views already fixed by a partial fourth
left the same candidate count and the same 37 projected fourths on
the three-partition control. Its 11.18 seconds were within the control
times of 11.24 and 11.37.

The catalogue join now keeps the list of edges incident to
each chosen edge. Propagation visits those 32 other edges in
the same order as before and skips edges outside the list.
The three-partition control returned the same ordered
survivors in 21.92 seconds versus 23.31 and 23.87. Two
512-matching merger controls gave identical projected tests
in 61.76 and 28.88 seconds, compared with 63.24 and 30.46.
The enumerating entry point also reproduced all 2,727 fifth
matchings in the same order across 12 fourths.
Live searches keep their original executable and journals.

#### A three-view exclusion that needs no wide mate graph

The D(17) matching-compatibility lemma can also exclude a
D(18) fourth using a small collection of views alone. On the
three-partition control, 7,579 fourths reached the catalogue
join. Taking the first three views in catalogue order and
retaining only their relative wire labels gave 2,911 distinct
placements. Their three-way join excluded 907 fourths even
with every wide edge available. The ordinary replay gives the
same final survivors. Running the extra test took 13.27 seconds
versus 13.34 for the ordinary replay on this sample.

The most frequent excluded placement occurred 36 times. All
three views use the nine-wire prefix `0–6 / 1–3 2–7`. Its
verified first suffix catalogue has 90 rows of four comparisons.
The placements below give the wide wires in reference order.

| View | Wire order |
| --- | --- |
| A | `0 1 2 3 4 5 6 7 8` |
| B | `0 2 9 7 4 5 6 1 8` |
| C | `6 1 2 3 4 5 10 7 8` |

Joining B and C by the D(17) rule leaves 42 unions. In 30 of
them, A already has three projected comparisons and at most
one free wire, too few to reach four. The other twelve have
four projected comparisons and no free wire in A. In all twelve
the projected matching uses `1–6` and omits wire 0 or wire 3.
Among A's 90 rows, the six that use `1–6` omit wire 2 or wire 7.
This excludes all 42 unions. Joining A with B or with C alone
leaves 27 unions in either case. An independent check used the
same overlap-and-disjointness verifier as the D(17) proof.
[D(17) compatibility rule](../thin-layers/d17-residual-cover.md#compatibility-of-the-fourth-matching-closes-width-14)

For one occurrence on target `11858`, the fourth is
`0–10 1–9 2–3 4–6 5–16 7–13 11–12 15–17`.
The three embeddings below were checked directly in its cut-four
image. The reference is used as written and the other fixed wires
are set to zero.

| View | Physical wire order | Fixed ones |
| --- | --- | --- |
| A | `0 3 14 8 13 12 9 15 5` | `6 10 16 17` |
| B | `0 14 2 15 13 12 9 3 5` | `6 8 10 16 17` |
| C | `9 3 14 8 13 12 6 15 5` | `10 16 17` |

#### Two catalogue copies on an exchanged pair of tracks

A ten-real signed product can have one sorted pair on
`p,q` and eight other real tracks. Fix one endpoint of
that pair to its appropriate extreme to obtain a nine-real
view, then fix the other endpoint to obtain a second view.
The two views share eight real tracks and differ only in the
location of the ninth. The fourth preserves this structure
whenever it keeps `p,q` separate from the common eight
real tracks. A fourth comparison on `p,q` itself can swap
the ninth track's positions in the two views simultaneously.
Comparisons to shared fixed wires can also route a ninth track.

Suppose both views use the same nine-wire catalogue in the
same order on the common eight tracks. If the ninth track is
compulsory and all its possible mates are compulsory on the
common eight, the fourth is impossible. Any mate of one
ninth track must compare inside the other view, where the
first ninth track is absent. This handles both settings of
the optional fourth comparison with the same proof.

On `11858`, the two nine-real products together have 432
words. Their ninth track is on wire 11 or 14. The checker
replays references 40 and 52 and checks all twelve completions
of two seven-comparison partial fourths. In a separate
four-partition native control, this rule excludes 2,944 of
26,974 fourth candidates before the projected join. The
20 ordered survivors agree with the original journals.
A three-partition control on `8033` finds zero hits.

```sh
python3 d18-search/four_view_omissions.py --exchanged-tracks \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

#### Joining exchanged-track rows before the wide replay

Fix a row's comparisons on the shared eight tracks.
The two ninth tracks use different mates among the
remaining common tracks, unless a row permits a ninth
track to stay idle. Grouping the catalogue by the common
comparisons therefore determines the compatible unions.
Across the 112 nine-wire catalogues, 21 track positions
always have a mate and have at most one possible mate for
each common row. The simpler compulsory-neighbor test
recognizes 17 of these positions.

Reference 2 at narrow position 8 admits 90 rows and 81
common patterns. Nine patterns allow two distinct mates.
Their 18 combined rows all contain narrow comparison
`4–5`. On three checked fourths of `11858`, that
comparison would use two fourth-idle wires, so it can be
shifted into the fourth. These fourths therefore leave
the normalized search before the wide catalogue join.

The joined catalogue can also tabulate the fourth-layer
usage masks that permit a fifth. Each joined row is a
matching. Choose one endpoint of each of its comparisons,
then mark those masks and their supersets. This gives the
exact table for the fourth-idle rule on the ten projected
tracks. If a partial fourth fixes the narrow comparison
pattern, apply the table to all tracks that could still
be used by the fourth. A failed test excludes every
extension of the partial fourth.

On the same four `11858` partitions, the table excludes
2,975 of 26,974 fourths, adding 31 to the simpler test.
Using it on partial fourths cuts 474 subtrees and avoids
reporting 283 of those candidates. Both variants preserve
all 20 ordered survivors. The three sampled partitions
of `7574` lose ten subtrees and keep the same reported
fourth counts and ordered survivors. A search for three
exchanged tracks found zero placements in 68 fixed thirds.

```sh
python3 d18-search/four_view_omissions.py --exchanged-row-join \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

#### Reusing the smallest incompatible sets of views

The 907 exclusions above involve 317 distinct ordered placements.
Seventy of those placements already fail on a pair of views. The
[small-view archive](results/r0381-small-view-compatibility.json)
stores 53 such pairs and 243 triples after removing redundant third
views and grouping by wire relabelling and view order. Its checker
replays every exclusion with the D(17) overlap rule and the pinned
nine-wire catalogue rows.

```sh
python3 d18-search/small_view_compatibility.py
```

An independent partition of target `11858` had 1,276 sampled fourths
that reached the catalogue join. Checking the stored pairs among
the first eight views excluded 67 of them. Checking the original
ordered triples among the first three views excluded one. The pairs
left the same survivors and took 2.57 seconds compared with 2.79
seconds in the paired control. The pairs found no additional matches
in the sampled `8033`, `n18-r0169` and merger `(0,4)` fourths.
Expanding the pairs by verified symmetries of the narrow row sets
gave 121,344 ordered placements and found one additional match in
the `11858` sample, with the same results elsewhere. The ordinary
replay continues to run without a separate small-view lookup.

One of the 67 exclusions uses fourth
`0–2 1–6 3–14 5–10 7–12 8–11 9–13 15–16`. The following
signed embeddings were checked directly in its cut-four image.
The fixed wires outside the ones column are zero.

| Narrow prefix | Physical wire order | Fixed ones | Complement |
| --- | --- | --- | --- |
| `1–7 / 0–7 2–3` | `15 13 8 6 4 5 12 9 14` | `10 11 16 17` | yes |
| `3–6 5–7 / 0–5 2–6` | `9 4 6 8 5 15 11 13 12` | `10 16 17` | no |

The 36- and 375-row catalogues assign 25 common edges.
Only 18 row pairs agree there. In each agreement the two rows
still assign different comparisons at one shared wire. Six
agreements clash at wire 13 and six at wire 15. The remaining
six clash at wires 4, 5 and 12, with two at each wire.

#### Sharing a two-view obstruction across fourth matchings

Fix two signed slices of the cut-three image. A fourth's
projection on either slice depends only on the comparisons
that change its projected matching or its wire map. Thus a
two-view incompatibility excludes every fourth that agrees
with its witness on those comparisons. Once a comparison is
required, all other comparisons at its endpoints are absent
because the fourth is a matching.

The 67 two-view hits in partition `12423` give four conditions
of this kind. They exclude 179 of its 6,761 fourths before
their individual joins. To broaden a family, remove a presence
or absence requirement and check the resulting local matching
choices in the two views. The four archived conditions allow
eleven local fourths in all. The checker verifies both cut-three
slices and replays the incompatibility on every local choice.

For example, one condition on target `11858` requires
`7–12 8–11 9–13` and excludes each comparison in
`4–5 4–6 4–14 4–16 5–6 5–14 5–16 6–14 6–16 14–16`.
The excluded comparisons `10–14 10–16 15–16` from its
original condition are permitted in the broader proof.

In a held-out group of 28,310 fourths, the broader conditions
exclude 103 before the individual joins. The original conditions
exclude 34. Applying the broader conditions while extending a
partial matching avoids reporting 35 of the 103. The resulting
39 projected survivors are identical in every run. The 9.76-second
branch replay and 9.75-second control give no overall speed gain
in this sample. Another three held-out partitions have no hits
from the original conditions. Matching the cut-three signs and
sorted pairs of these witnesses found no corresponding placements
in the image of target `8033`.

Applying the same construction to the 907 three-view sample
hits gives 598 distinct conditions after removing conditions
subsumed by others. The independent checker verifies all 598.
Together they reject 1,902 fourths on the 26,692-fourth
training sample. None applies on a later held-out group of
30,468 fourths. These conditions are useful as local proofs
in the parts of the search where they are discovered.

#### Repeated narrow domains inside the join

After applying the wide edge bans, a view's row domain depends
only on its reference catalogue and which of its narrow edges
are banned. The `11858` control had 10,521 constrained requests
and 2,953 distinct domains. The `8033` control had 27,307
constrained requests and 4,818 distinct domains. A bounded
cache reproduced the same projected survivors and the same
2,727 enumerated fifths. The cached replay took longer on
`8033` and the merger sample. Skipping the cache setup for
views whose edges are all available brought the `8033` control
to 26.70 seconds versus 26.82 seconds for the existing join.
These controls do not establish an overall gain.

A separate pilot carried a feasible matching from each small
join to the next larger join. It also tried the most recent
matching from the same stage on the next fourth. Acceptance
required checking the whole matching against the wide mate
graph and the new projected rows. On two sampled fixed thirds
of `n18-r0105` and target `7574`, the replay preserved the
partition counts and projected survivors. The largest of the
three samples reused 800 of 12,728 first-stage matches, but
the complete replay took the same time within repeat variation.
The native join keeps its existing search.

The full D(13) bound at cut four gave signed witnesses for
two earlier starts. On a later control of 226 projected fourths
from the size-six frontier of `n18-r0005`, searching all 117
two-layer D(13) references with the bounded placement search
gave no exclusion. Tests using a complete single matching on
eleven or twelve wires also gave no exclusion on that control.
The verified D(13) preimages remain available as local rules.

On a separate chosen batch of nine partitions of the same
target, the checked native search counted 72,430 fourths
and returned 183. The cut-four views left 104, then direct
D(17) inclusions left 43. The suffix proofs closed all 2,151
generated fifths. This verified
nine of 379 partitions end to end. A second batch brought
the total to 18 partitions. They count 188,819 fourths,
with 810 after the native screen, 521 after cut-four views,
304 after direct D(17) inclusions and 7,336 excluded fifths.
The new snapshot replay reused
those results after matching their native record digests. It closed
another seven partitions while the native search continued. The
25 closed partitions count 261,447 fourths, 1,006 after the native
screen, 645 after the cut-four views, and 8,181 excluded fifths.
A further snapshot reused their receipts and closed six more.
The 31 fully checked partitions count 337,446 fourths, with 1,775
after the native screen, 1,193 after cut-four views, and 24,235
fifths, all excluded by the suffix checks.
Later snapshots brought the total to 77 closed partitions. These
count 1,016,215 fourths, with 6,028 after the native screen and
3,806 after cut-four views. The suffix checks exclude all
60,533 generated fifths.
A further snapshot brings the total to 93 of the 379 partitions. They cover
1,483,917 fourths, including 8,908 projected survivors. The cut-four
views leave 5,730, and all 113,078 fifths generated from the
remaining fourths are excluded by the suffix checks.
The first snapshot using the new fifth scope has receipts for
110 partitions, covering 1,730,859 fourths and 123,820 fifths.
The native projected screen had finished 345 of the 379 partitions
at that snapshot.
The next suffix snapshot proved 117 partitions, covering
1,892,145 fourths and 138,213 fifths.
The native search then finished all 379 partitions. An independent
read matched their IDs to the planned cover and checked uniqueness
across the 447,467 projected survivors of 17,644,535 fourths.
The suffix census at handoff covered 135 partitions and 2,286,634
fourths. Of 15,136 projected survivors, 9,891 passed the cut-four
views. The suffix checks excluded all 165,985 generated fifths.
The full suffix run resumed from these receipts and closed
partition 1583. Its 84,588 fourths give 664 projected fourths and
4,800 generated fifths, all excluded. That brings the end-to-end
cover to 136 partitions and 2,371,222 fourths.
The next three partitions bring the cover to 139 partitions and
2,590,400 fourths. The suffix checks close all 367,872 generated
fifths across those partitions. Partitions 1564 and 1568
account for 79,207 and 106,892 of the fifths, respectively.
Two more partitions brought the cover to 141 partitions,
2,737,835 fourths and 440,403 excluded fifths.
The restart with full-fiber projections matched saved suffix
proofs to the native plan. It verified closure of 145 partitions,
including seven with zero native fourths. Those partitions cover
2,977,774 fourths and 661,488 excluded fifths, including
168,948 fifths from partition 1606. Another 512 projected
fourths have a completed batch receipt in an open partition.
The restarted replay closed partitions 1649, 1652 and 1639.
That brings the cover to 148 partitions, 3,136,783 fourths
and 1,065,830 excluded fifths. Partition 1639 contributed
327,477 fifths.
The ten-wire replay then closed partitions 1651 and 1653.
The completed cover reaches 150 partitions, 3,205,669
fourths and 1,364,841 excluded fifths.
With the initial fourth-family archive, two further partitions
close end to end. The 152 completed partitions cover 3,281,894
fourths and 1,542,475 excluded fifths.
The enlarged archive replay then closes partitions 1656 and
1657. The 154 completed partitions cover 3,352,421 fourths
and 1,937,675 excluded fifths.
The reloadable replay closes partition 1872. The 155 completed
partitions cover 3,433,109 fourths and 2,073,085 excluded fifths.
Partition 1874 brings the completed cover to 156 partitions,
3,507,142 fourths and 2,236,242 excluded fifths.
The same run closes partitions 1926, 1916, 1928 and 1914.
The completed cover reaches 160 of 379 partitions, covering
3,887,054 fourths and 2,758,787 excluded fifths.
It then closes partition 1957. A replay using the preimage
archive closes 1978, 17255, 19673 and 15877. The preimage rules
exclude 76 additional fourths in those four partitions. The
`11858` cover reaches 165 of 379 partitions, 4,137,840 fourths
and 2,840,403 excluded fifths. On `8033`, the same replay closes
partitions 4444 and 4374, covering 31,674 fourths and all 974
generated fifths. The preimage rules exclude 12 more projected
fourths in those two partitions before the suffix checks.
Partition 1947 also closes on `11858`. The combined proof now
covers 166 of the 379 partitions, including 4,223,192 fourths
and 3,198,197 excluded fifths.
The continuing replay closes 1959, 1958, 1961 and 1963.
It reaches 170 of 379 partitions with 4,564,674 fourths
and 4,528,723 excluded fifths.
Partitions 1962 and 1964 bring the completed cover to
172 partitions, 4,706,926 fourths and 4,986,592 excluded fifths.
Eight further partitions bring it to 180 of 379, covering
5,154,297 fourths and 5,551,591 excluded fifths.

Cut-four view requests now run in bounded batches. The
checker retains the cut-four images for one batch and
uses them again for the ten-wire test. A control with the
183 fourths above and a forced batch size of 16 reproduced
the ordered survivors, rejection counts and saved fibers.
It took 23.52 seconds versus 14.87 for a single request.
The default batch size is 256 to limit the overhead on
large replays.

The original nine-wire cut-five bank can now stop the
native fiber scan once it verifies a signed witness.
It returned identical mapped witnesses on a 68-image
control in 0.96 seconds versus 2.38 seconds when buffering
the entire scan. Both modes returned an empty result on
a negative control. Cut-four discovery uses the buffered
scan. Streaming that scan was slightly slower on a
separate 96-image control.

### Additional restrictions and controls

Two controls on disjoint blocks of 96 fourths from partition 1564
checked whether a forbidden fifth projection learned for one
fourth transfers to another. A checked source transfers directly
when it occurs in the target cut-four image. A second transfer
routes it from a common cut-three fiber when the fourths agree
on the unordered comparisons. The latter has an independent
[worked example](r0381-third-cover.md#carrying-a-fifth-projection-across-fourth-matchings).

| Control | Baseline fifths sent to a fresh image check | Reusing full sources | Reusing refutation preimages | Also routing from cut three |
| --- | ---: | ---: | ---: | ---: |
| First 96 fourths, 1,302 fifths | 424 | 392 | 383 | 367 |
| Held-out 96 fourths, 3,477 fifths | 424 | 416 | 412 | 402 |

Both controls closed all generated fifths in every mode. The
first control took 26.12 seconds for the baseline, 26.05 for
whole-source reuse and 25.60 for preimage reuse. The held-out
times were 24.25, 24.59 and 27.02 seconds. In the first control,
routing via cut three supplied 36 additional applicable projections.
They excluded 95 fifths ahead of the local family checks and left
367 fresh image checks. In the held-out control, 70 transported
projections excluded 151 fifths ahead of the local family checks.
Constructing and checking the transports increased the full replay
times to 37.35 and 35.49 seconds. The production replay continues
to learn its projection families at each fourth.

For the fixed paired-idle target `11858`, 31,291 projected
fourth matchings gave 31,289 cut-four image fingerprints.
The full image checks found no equivalence among the first
3,000 matchings. Across a 192-fourth sample from this target,
the D(17) cut-four bank and same-projection transfers
excluded 71 matchings. The 59 checked comparison patterns
from that sample cover 2,299 of 34,802 fourths in the
checkpoint as it stood when the pilot ran. On a separate
64-fourth control, moving that bank ahead of the cut-four
views preserved the 26 survivors and took 13.71 seconds,
compared with 11.96 seconds in the existing order.

The ten- and eleven-wire D(13) refutations can also be used
at cut four. A slice containing one of those hard images
needs an effective fifth comparison, since skipping it
would leave only five layers. Across twelve residual fourths
of target `11858`, the D(13) scopes reduced 2,727 projected
fifths to 1,117, with a total sample time of 356 seconds.
A shortcut that searched only whole fibers left untouched
by a fifth found no exclusions in its twelve-fourth sample.
The existing D(17) route closed all 2,727 fifths across the
same twelve fourths. The shared-track rule excluded 111,
and the cut-five bank excluded 2,616, including 1,996 by
reusing checked projection patterns. All twelve fourths
closed before the sixth-layer replay.

One pilot enforced the D(17) shared-track requirement inside the
cut-four fifth join. For each checked cut-three slice, a fifth needs
an edge on two routed real tracks that touches a track used by an
effective fourth comparison. Otherwise the projected fourth and
fifth can share one layer, giving a six-layer completion of the hard
image. On 256 fourths of `11858`, the original join left 185. Using
the 4, 16 or 64 smallest requirements left 172, 167 and 164,
respectively. On 64 held-out fourths, 16 requirements reduced the
cut-four survivors from 48 to 45 and the generated fifths from 2,458
to 2,456. Both runs sent the same 1,850 fifths to the nine-wire
archive. They took 22.01 and 22.13 seconds. A separate 256-fourth
control required the fifth edge also to be unordered in the
projected image after the fourth. It narrowed 2,778 of 4,096
requirements, and the two versions left the same 169 fourths.
The main replay applies the shared-track lemma after fifth
enumeration.

There is also a direct descent to `D(13) >= 9` that uses no
archived image searches. On a signed restriction to 13 through 16
real wires, delete ordered gates and route fixed swaps. If a prefix
ending at layer three has dependency height two, the fourth must
compare an unordered pair touching a height-two track. Otherwise
the projected first four layers fit into two, giving at most eight
layers on at least 13 wires. The same argument forces the fifth to
extend a height-three path when the first four projected layers
have height three. Every scope used in the pilot was checked with
the Boolean restriction verifier.

The fourth-layer test gave no scopes for `8033` or `11858`.
On three named controls its scopes followed from existing
requirements. On `n18-r0381-third-40077`, three additional scopes
reduced 2,043,497 fourth candidates to 2,043,495. The fifth-layer
version supplied 139 scopes across the twelve sampled fourths of
`11858`. All 2,727 projected fifths already met those scopes.

The shared-track argument extends to the sixth. In a hard
D(17) slice of the cut-three image, mark both output tracks
of each effective fifth comparison that touches an effective
fourth comparison. The sixth must use one of the marked
tracks in an effective comparison. Otherwise the first three
projected layers have no dependency chain of length three.
Scheduling their comparisons by dependency height fits them
into two layers, leaving a forbidden six-layer completion.
For safety the pilot included every real-real fifth comparison
with the required fourth overlap among the possible landings.
Across the 48 saved five-layer beam prefixes, the single
landing-scope test found no new exclusion, even with the
recorded sixth-layer mate restrictions. A separate bounded
cut-five search using the 4,561 ten-wire and 216 eleven-wire
D(13) refutations also found no additional signed transfer in
that beam. [D(13) proof archive](../thin-layers/efficient-prefixes.md#92-an-independent-check-hash-free-fewer-facts) · [Beam proofs](sixth-matching-compatibility.md)

The single-sentinel descent to the full seventeen-wire statement
also gives fifth-layer scopes. If a fifth never extends a height-four
track in a restriction, the restricted first five layers fit in
four and the entire restriction fits in nine. On the twelve-fourth
sample of target `11858`, the fifth-layer scopes took 3.80 seconds
to construct and test. The sample had 2,616 fifths after the shared
track rule. All 2,616 already met these additional scopes.

The merger's preset fourth-matching screen now orders the
staged joins by the number of narrow rows still allowed by
the wide mate graph. The final join uses the same views.
On two controls the ordering preserved every result and
reduced 19.21 seconds to 16.51 for 512 matchings, and
14.48 seconds to 13.61 for 160 matchings. A 576-matching
control gave identical results in about 103 seconds either
way. The ordering is used for preset joins without the
omission test. It took longer in a fixed-third control with
that test.

The [conditional idle-pair rule](r0381-third-cover.md#transferring-size-eight-matchings-to-the-closed-perfect-case)
uses the closed perfect merger case to exclude a further
3,502 fourth matchings across three size-eight strata.
Each transfer is triggered by two comparisons and checked
on the chain product before any suffix replay.
The [eight-wire replacements](r0381-third-cover.md#replacing-three-comparisons-on-eight-wires)
reuse that same perfect case for another 672 fourths across the
three open size-eight strata. An attempted transfer by replacing just
two comparisons with two had no inclusion into a closed idle-set
orbit in 65,548 tests for `0–4` and 70,380 tests each for
`1–4` and `2–4`.
Keeping three comparisons on an eight-wire support also gave
no transfer into a closed idle orbit in the bounded pilot.
It tested 32,044, 53,412 and 46,120 replacements, respectively,
using supports made of contiguous pieces from at most three runs.
Computing effective fifth comparisons from exact cut-four merger
columns gave the same wide edge sets as the direct image checker.
Using those sets earlier in the projected join gave identical results
on 384 fourths in each open idle orbit and on 160 projected survivors
of `0–4`. The measured times were mixed, so the production
join keeps its existing mate graph.

Searching for equal or smaller cut-four images among all 771
proved projected fourths of `0–4` found no inclusion in
512 sampled fourths from each of the two open orbits. The
bounded search recovered six planted permuted inclusions.
The larger local cut-four search also found no transfer on
29 ten-wire supports for each open orbit, with each support
made from contiguous pieces of at most three runs. Both searches left
room for the [three-wire transfer at cut five](r0381-third-cover.md#a-three-wire-path-that-changes-the-idle-orbit),
which changes the fourth's idle set while preserving the
output of the first two merger layers pointwise.

Two further projected-screen controls tried fixing degree-one
mandatory mates and requiring compatible aligned pairs across
blind ten-wire views. Each checked 384 fourths in each of
`0–4`, `1–4` and `2–4` against the existing screen.
The mandatory mate graphs had no degree-one required wire in
these samples. The ten-wire aligned pairs supplied no
earlier exclusions. Their existing exact rows still constrain
the fifth in the suffix replay.

For the merger's idle pair `(0,4)`, the 1,168 D(17) cut-three
scopes leave 123,628 fourths. A saved snapshot covers 75,264
of them and returns 377 projected fourths. The suffix replay
reused the preceding 292 results and checked the other 85.
Across the snapshot, signed inclusion in the D(17) archive
excludes 62 fourths, mixed nine- and ten-wire views exclude 33,
and cut-four views exclude 23. The remaining fourths give
2,590 fifths. The cycle, ten-wire and mate tests close all
2,590. A later snapshot reused those results and covered 100,864 of
the 123,628 fourths. The final run reused all 565 projected
suffix proofs from that snapshot and proved the remaining 206.
It closes the [entire idle orbit](r0381-third-cover.md#the-idle-pair-0-and-4).
The `2–4` snapshot checked 46,080 of 227,450 first matchings
end to end. It closed the 70 projected survivors and the
193 fifths generated by the suffix. A later snapshot reused
all 70 suffix proofs and checked 20 new ones. It covers 53,248
first matchings and closes all 251 fifths generated by the
90 projected survivors. The next snapshot reached 76,800 of
227,450 fourths. It reused those 90 suffix proofs and closed
69 new ones. The suffix checks excluded all 515 generated fifths,
including three by isolated three-wire path transfer.
The following snapshot reached 105,472 of 227,450 fourths.
It reused 159 suffix proofs and checked 73 new ones. Across
the snapshot six of the 653 fifths are excluded by path
transfer, and the other existing tests exclude the rest.
The next snapshot covers 148,480 fourths. It reuses the 232
previous suffix proofs and checks 98 more. Cycle replacements,
the path transfer, ten-wire views and mate tests together exclude
all 867 generated fifths. The path transfer excludes 44.
The next snapshot reaches 182,272 of 227,450 fourths. It
reuses 330 suffix proofs and checks 43 new ones. The suffix
proof excludes all 936 generated fifths, including 57 by the
path transfer.
A later snapshot reaches 196,608 fourths. It reuses 373 suffix
proofs and checks 30 new ones. The suffix proof excludes all
1,024 generated fifths.
The completed native cover has 227,450 fourths and 541 projected
survivors. The final suffix replay reuses all 403 previous
proofs and checks 138 new ones. It closes the
[entire idle orbit](r0381-third-cover.md#the-idle-pair-2-and-4),
including all 2,844 generated fifths.
The `1–4` replay uses the same
checkpoint directory and has 244,058 fourth candidates after
the existing reductions. Its first suffix snapshot covers 16,384
fourths and closes all 39 projected survivors. The mixed views
exclude 24 fourths and the D(17) archive excludes three. The
ten-wire and mate tests exclude the 657 generated fifths.
The next snapshot covers 26,624 fourths and 48 projected
survivors. It reuses 39 suffix proofs, checks nine new ones,
and closes all 663 generated fifths.
The following snapshot reaches 38,912 fourths and 101 projected
survivors. It reuses 48 suffix proofs, checks 53 new ones, and
closes all 852 generated fifths. Two use the path transfer.
A later snapshot reaches 58,368 fourths and 118 projected
survivors. It reuses 101 suffix proofs and checks 17 new ones.
The suffix proof excludes all 887 generated fifths.
The review snapshot reaches 96,256 fourths and 284 projected
survivors. It reuses those 118 suffix proofs and checks 166 new
ones. All 1,914 generated fifths are excluded. This snapshot
accounts for 96,256 of the 244,058 fourths in the orbit.
The bidirectional replay reaches 120,832 fourths and 369
projected survivors. It reuses all 284 earlier suffix proofs
and checks 85 new ones. All 2,539 generated fifths are
excluded, including 222 by three-wire path transfer.

The first 128 D(17) preimage rules cover 56,318 fourths of
the `1–4` orbit, including 23,079 outside the saved native
batches at the audit. The first snapshot with these rules
closes 137,216 fourths. Its 326 projected survivors use 304
earlier suffix proofs and 22 new ones. All 2,579 generated
fifths are excluded.

The exhaustive single-comparison pass adds 77,382 disjoint
exclusions, including 27,222 outside the native batches saved
at that audit. A preset batch still reads any full native
receipt first. If only a subset needs a native check, the
receipt stores those native flags at their original positions.
An unchecked position still requires a verified preimage rule
on each replay. A control adds and withdraws rules and reuses
the saved native flags, checking only the exposed position.
[Merger preimage rule](r0381-third-cover.md#one-comparison-d17-transfers-for-the-last-orbit)

The expanded-archive snapshot combines the original native
receipts with independently screened batches from the far end
of the fourth list. It closes 165,888 of the 244,058 fourths,
reusing 326 suffix proofs and checking 45 new ones. All
2,701 generated fifths are excluded.

A further snapshot closes 210,944 of the 244,058 fourths in
the last merger orbit. It reuses all 371 previous suffix proofs
and checks 70 new ones. All 2,904 generated fifths are excluded.
A probe widening the signed source to twelve free wires found
2,484 valid two-comparison inclusions of an eleven-wire D(17)
reference. The full-source rules excluded no further fourths
after the 432 one-comparison rules. A separate probe selecting the
smallest and greatest preimage of each hard output also supplied
no additional coverage in this orbit.

The completed replay closes all 244,058 fourths. It reuses 441
suffix proofs and checks the remaining 38. Together the suffixes
exclude all 2,954 fifths. This settles the seven-layer merger and
transfers to all 496 internal thirds across the five starts whose
two-layer images contain this chain product. The fixed-prefix lookup
checks the resulting equivalence or full binary image inclusion.
[Final merger replay and transfers](r0381-third-cover.md#closing-the-last-merger-orbit)

The bounded full-width map search tried the chain product against
12,322 standalone cut-three targets. Its sole hit was the existing
internal merger target. The corresponding cut-two pilot found five
placements across the 411 starts. All five are the previously
identified internal-block cases. The search used budgets of 500
and 1,000 refinement steps per proposed map, respectively.

### Reusing the merger at cut two

Take one of the verified cut-two placements of the chain product.
Restrict the next two layers to this product. In the third layer,
mark both output wires of each comparison whose order varies on
the product. The remaining comparisons in that layer act by fixed
routes, disjoint from the marked tracks. The fourth must use an
effective comparison incident to a marked track. Otherwise its
effective comparisons can be relabelled through the fixed routes
and put in the same layer as the effective third comparisons.
The resulting one layer and the six layers after the fourth would
give a seven-layer merger. The same argument excludes the whole
third if it acts by fixed routing on the product.

The marking rule can be iterated. Mark all tracks at cut two.
At each subsequent layer, mark the outputs of effective comparisons
with at least one previously marked input. A track is marked
exactly when it ends a comparison dependency path that uses every
layer since the cut. If a layer has no marked output, the effective
prefix can be scheduled by dependency height in one fewer layer.
The unchanged suffix would then complete the forbidden merger.
On 347 fixed-third targets with a cut-two merger placement, the
resulting fourth scope has no single-sentinel scope contained in it.
The other signed count and catalogue tests can still imply it.

Try every chain order whose binary suffix words occur in each
independent cut-two block. Each choice gives a relabelled copy
of the same hard merger. The pilot evaluates the comparisons
with bitset columns for the 1,875 merger inputs. Intersection
and union give the lower and upper outputs. The two directed
differences determine whether a comparison is effective.
Replaying the full binary images independently gave the same
scope for each placement in these three controls.

| Fourth candidates under the earlier count rules and D(17) scopes | Chain orders | Excluded by the identity placement | Excluded by all placements |
| ---: | ---: | ---: | ---: |
| 10,499,334 | 64 | 110 | 123 |
| 22,740,267 | 64 | 142 | 142 |
| 10,610,260 | 128 | 290 | 434 |

Of these 699 excluded fourths, 697 reach the earlier projected
join and three pass it. The compression check reproduces the
entire restricted cut-four output on those three matchings.
For example, take the third and fourth matchings below.

```text
Third   0–1 2–4 3–5 6–16 9–10 11–15 13–14
Fourth  0–10 1–9 2–3 4–5 6–7 8–12 13–17
```

Use the four chain orders `1,0,3,2`, `5,4,6,7`, `8,10,9,11`
and `12,14,13,15`, and retain the order of the last pair.
The third layer's fixed swaps are `0–1 9–10 13–14`.
The fourth's fixed swaps are `2–3 4–5`, with `6–7` already
ordered. Pulling back the fourth's effective comparisons through
the third's routing gives the single matching
`2–4 3–5 6–16 11–15 1–9 0–10 8–12 14–17`.
The remaining fixed output permutation is the product of the
five listed swaps. Applying the compact matching and the fixed
permutation reproduces the result on all 1,875 merger inputs.

The control at layer five used the identity placement on 196
fourths of `n18-r0381`. The projected tests generated 11,185
fifths. The existing D(17) shared-track rule left 4,496, and
all 4,496 satisfied the merger requirement at the fifth.

The product also embeds after the saturated first layer by
combining eight of its sorted pairs into four chains and keeping
the last pair. This placement gives one layer of slack. At cut
four the real dependencies through layers two to four must have
height at least two, and at cut five they must have height at
least three. The control tested one order for each of the 945
pair groupings, then all 20,736 interleavings in the 16
groupings with the fewest height-two tracks at cut three.
Neither `11858` nor `8033` gained a fourth scope. On `11858`,
the two cut-one controls also supplied no extra fifth exclusion.

The three-wire path transfer also applies on any fixed cut-three
image where the two local paths agree pointwise. For a control on
`11858`, the alternate fourth can be excluded by the existing
D(17) scopes or preimage archive. Of 12,024 sampled nonperfect
residual fourths, 11,291 allowed at least one such alternate under
a condition on the fifth. In a replay of 96 selected fourths,
four of the 5,366 generated fifths met a condition. A full-width
check confirmed equal cut-five images in all four transfers.

A joint replay of the exact cut-four nine-wire and blind
ten-wire domains closes 34 of 131 sampled fourths before
enumerating their fifths. Cycle rules close another three,
and the three-wire paths close another two. Five of the
mixed contradictions use only four views and require no
ambient edge bans. The transfer pilot preserved selected
views by checking preimages of each signed narrow image.
It recovered 27 covered fourths beyond the first 128-rule
preimage archive, all in already screened batches.

An earlier application of the isolated three-wire path implication
gave no new exclusions in the 594-view merger join. The control
included 91 surviving fourths from `2–4` and 31 from `1–4` with
nonempty path clauses. It also reproduced the rejections of 192
other fourths from each orbit. The merger replay applies the rule
after constructing the cut-five image.

The bidirectional version also left all 368 projected fourths
of a later `1–4` snapshot in the early join. A control with 192
earlier rejections still rejected all 192. The reverse transfer
removes fifths in the suffix proof, where the additional cut-four
views are available.

Keep the search on `n18-r0381` until there is a standalone exclusion
that can be reproduced and costed. The 364 cases that skip size five
are a reduction of the two-layer cover. A closed third and an ordered
transfer also have separate proof obligations.

### Filtering implied fourth requirements

Each D(17) scope requires the fourth matching to use an edge in its
mask. A scope is implied by any required subset. The transport and
effective-third projection replays index the candidate masks by edge,
then intersect the bitsets of masks that omit each outside edge. This
finds subsets in one filter and preserves the previous scope order.
If a proposed subset is itself discarded, its own required subset
also implies the larger mask.

The old and new filters returned the same ordered scopes on the
recorded controls. For size-six thirds 8 and 11 of `n18-r0005`,
projected-scope filtering fell from roughly 0.30–0.33 seconds to
0.044–0.047 seconds. On three size-five thirds of `n18-r0101`,
it fell from 1.79–2.31 seconds to 0.13–0.15 seconds. These timings
cover scope filtering. The normal replay of third 8 reused all
295 saved fourth-search partitions and reproduced its one remaining
fourth and all 25 checked fifth exclusions.

### Releasing one wire before the fourth

An eleven-wire obstruction after the fourth can come from a
twelve-wire signed fiber before it. On that fiber, the fourth
comparisons between unordered wires determine the projected image.
Every other comparison gives fixed routing. Fix one output of
the projected layer and check that the remaining eleven-wire image
contains an archived D(17) exclusion with six layers left. The
same check then excludes every fourth with that projection.

Use an actual projected fourth to find the eleven-wire exclusion.
For each of its fixed positions, allow that position to vary and
trace the real wires back through the matching. Check the
twelve-wire fiber, the exact effective matching, and the output
restriction. This recovers families that could not be found by
requiring an eleven-wire preimage with the same fixed positions
throughout the layer.

| Fixed third | Saved fourths | Used for discovery | Held-out fourths excluded by the one-wire archive |
| --- | ---: | ---: | ---: |
| `n18-r0005`, size-six representative 12 | 260 | 96 | 67 |
| `n18-r0381`, representative 4038 | 1,256 | 96 | 50 |
| `n18-r0381`, representative 23761 | 8,429 | 96 | 683 |

For 23761 the counts cover a snapshot of the projected fourths.
The archived rules apply before the cut-four views and fifth
replay. Two-wire releases exclude another 29 held-out fourths
in that snapshot. The current archive records the one-wire
proofs in 61 signed source groups across the three thirds.
[Checked fourth projection archive](results/r0381-d17-fourth-families.json)

The normal size-six replay of `n18-r0005` representative 12
reused all 238 native partitions. With the new families, 97
fourths reach the cut-four D(17) bank, down from 170. The replay
closes the same remaining 69 fourths and 846 fifths.

### Rank bounds with no sixth-layer catalogue view

The fixed-third replay of `n18-r0381` representative 23761
reached a five-layer prefix with 415 outputs and no matching
sixth-layer catalogue view. The replay had treated the missing
view as an open case before consulting its rank bounds. The
same rank test applies with an empty collection of catalogue
constraints. It excludes the prefix using its full binary
image. The replay now makes that check before reporting an open
branch.

For each admissible final matching, retain the legal sixth
activity at each wire, including idleness when allowed. Form a
relaxed seventh-layer graph by allowing each pair of endpoints
to use any two compatible sixth activities. A wire that has no
sixth activity that permits idleness at the seventh must be
matched in that graph. Any genuine seventh matching must work
in the relaxed graph.

Pinning a sixth gate, or pinning a wire idle, restricts these
domains before the seventh-layer matching test. If the relaxed
graph has no matching covering its mandatory wires, the pinned
activity is impossible. A rejected gate is removed from both
endpoints. Repeating this argument also checks that the sixth
domains admit a matching covering their mandatory wires.

The existing local rank rules leave six possible final
matchings and 453 sixth matchings for the obstructing prefix.
The shared matching check excludes all six final matchings
before enumerating a sixth matching. The fixed-third replay
uses it for rank-only fifths with at most sixteen admissible
final matchings. Larger domains use the existing rank replay.
[Checked five-layer prefix](results/r0381-23761-rank-only-fifth.json)

An independent exhaustive matching check compared 300 small
graphs. Across 80 small rank controls, the new propagation
preserved all 3,142 feasible pairs of first and final matchings
accepted by the exact second-matching rank check.

### Replaying fourteen more partitions of target 8033

The exact two-layer start of target `8033` is `n18-r0169`.
The 14 smallest recorded native partitions outside the previous
164 checked suffix partitions cover 262,100 fourth candidates.
The native screen retains 294 fourths. After the cut-four views,
239 remain, and the existing D(17) and rank proofs exclude all
538 generated fifths. One of the 14 partitions has zero projected
fourths. The closure uses the same normalization as the complete
fixed-third replay, including moving a fifth comparison between
two fourth-layer idle wires into layer four.

The native request and partition plan were reconstructed from the
cover and the checked narrow catalogues. A fresh native run matched
the exact saved fourth lists, and the suffix results were stored
as standard receipts. A second native run with the current source
reproduced the same lists and reused all 13 nonempty tail receipts.
This gives at least 178 of the 442 partitions with complete proofs
for this fixed third.

Reusing the same native journal, the next 20 smallest unchecked
partitions cover 447,574 fourth candidates, with 1,413 projected
fourths and 1,119 after the cut-four views. The suffix replay
excludes all 4,226 generated fifths and writes 20 new receipts.
This brings the verified total to at least 198 of 442. The second
batch reuses the recorded native fourth lists after matching the
reconstructed request and plan. The archive includes their digests
for independent native replay.

The next 20 unchecked partitions cover 480,801 fourth candidates.
The native lists contain 4,208 projected fourths, and the cut-four
views leave 3,504. The suffix replay excludes all 23,024 generated
fifths and writes 20 new receipts. This brings the verified total
to at least 218 of 442 for fixed third `8033`. The archive records
54 of those partitions, with digests of the native lists used for
each and the corresponding suffix counts.

The next 15 unchecked partitions cover 601,911 fourth candidates.
The native lists contain 8,543 projected fourths, with 7,543 after
the cut-four views. The suffix replay excludes all 77,630 fifths.
Six fail the sixth-layer mate check and the other 77,624 close
before an exact sixth-layer join. At least 233 of 442 partitions
now have complete proofs for fixed third `8033`. The replay
archive contains 69 of those partitions.

These partitions exercise the optional singleton sixth catalogue.
The portable replay now supplies its expected row as a list,
which matches the exact catalogue representation used for
comparison. A fresh portable replay regenerated partition
`18483`, including its 38,729 native fourth candidates and
6,482 fifths, and wrote a new suffix receipt.

The next eight partitions cover 385,668 fourth candidates.
The native lists contain 8,346 projected fourths, and the
cut-four views leave 7,838. All 152,884 fifths close, including
43 that require the exact sixth-layer catalogue join.
The checked suffix receipts now cover 241 of 442 partitions
for fixed third `8033`. The portable archive contains 77 of
those partitions.

Six more partitions have complete suffix proofs. Their native
journal contains 428,721 fourth candidates and 7,877 projected
fourths. After the cut-four views, 7,375 remain, and all 131,236
fifths close. This brings the checked total for fixed third
`8033` to 247 of 442 partitions.

A fresh replay of partition `10605` matches its saved native
list of 1,396 projected fourths from 47,018 fourth candidates.
The cut-four views leave 1,192 fourths and the standard suffix
proof closes all 26,811 generated fifths. The archive and
standard receipt bring the checked total to at least 248 of
442 partitions for this fixed third.

Partition `20536` also has a complete proof after independently
regenerating all 31,404 native candidates and their 1,457
projected fourths. The cut-four views leave 1,223 fourths.
The suffix replay closes all 14,842 generated fifths, bringing
the checked total to at least 249 of 442 partitions.

The standard proof of partition `11265` regenerates 42,466
fourth candidates and their 1,504 projected fourths. The
cut-four views leave 1,295, and the suffix replay closes
all 40,216 generated fifths. At least 250 of 442 partitions
now have complete proofs.

The standard proof of partition `11067` independently
regenerates 36,857 fourth candidates and 1,519 projected
fourths. The cut-four views leave 1,345 fourths. The suffix
proof excludes all 20,811 generated fifths before an exact
sixth-layer join, bringing the checked total to at least
251 of 442 partitions.

Fresh replays of partitions `10678` and `11187` regenerate
93,223 fourth candidates and 3,139 projected fourths between
them. The cut-four views retain 2,879 fourths. The suffix
proofs exclude all 55,521 generated fifths before an exact
sixth-layer join, bringing the checked total to at least
253 of 442 partitions.

A fresh standard replay of partition `11035` regenerates
20,010 fourth candidates and 1,654 projected fourths.
After the cut-four views, the suffix proof excludes all
50,008 fifth matchings under the remaining 1,593 fourths.
At least 254 of the 442 partitions now have complete proofs.

The standard replay of partition `11034` regenerates
70,148 fourth candidates and 2,230 projected fourths.
The cut-four views leave 2,119 fourths, and the suffix
proof excludes all 32,585 fifth matchings before an exact
sixth-layer join. At least 255 of 442 partitions now have
complete proofs.

The cold replay of partition `11194` regenerates 55,872 fourth
candidates and 1,612 projected fourths. The cut-four views leave
1,511 fourths, and the suffix proof excludes all 29,226 fifth
matchings before an exact sixth-layer join. At least 256 of 442
partitions now have complete proofs.

The cold replay of partition `11341` regenerates 25,672 fourth
candidates and 1,827 projected fourths. The cut-four views leave
1,623 fourths, and the suffix proof excludes all 51,967 fifth
matchings before an exact sixth-layer join. At least 257 of 442
partitions now have complete proofs.

The cold replay of partition `11192` regenerates 96,863 fourth
candidates and 1,916 projected fourths. The cut-four views leave
1,797 fourths, and the suffix proof excludes all 24,670 fifth
matchings before an exact sixth-layer join. At least 258 of 442
partitions now have complete proofs.

The cold replay of partition `11502` regenerates 56,846 fourth
candidates and 2,416 projected fourths. The cut-four views leave
2,267 fourths, and the suffix proof excludes all 69,521 fifth
matchings before an exact sixth-layer join. At least 259 of 442
partitions now have complete proofs.

Partition `10834` also has a complete cold replay. Its 114,562
native candidates give 9,242 projected fourths, of which 8,770
pass the cut-four views. The suffix replay excludes all 361,485
fifth matchings, including seven by its rank test. At least 260
of the 442 partitions now have complete proofs.

[Partition archive](results/r0381-8033-checked-partitions.json)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/fixed_partition_replay.py \
  d18-search/results/r0381-8033-checked-partitions.json \
  --fourth-checkpoints /tmp/d18-fixed-thirds
~~~

### Compose signed restrictions across a matching

Take a signed cut-four fibre on any set of real wires. A fifth
matching acts on that fibre by its unordered real-real comparisons,
followed by a fixed wire permutation and the routing of constant
bits. A comparison of two comparable Boolean columns is either the
identity or a fixed swap on the whole fibre. A real wire compared
with a constant also has fixed routing. Disjointness lets us do
the effective real-real comparisons first.

Fix one output bit of the projected matching and delete its wire.
The comparator incident to that output, if present, can run first.
The remaining comparisons avoid the deleted wire and act on the
resulting smaller fibre. This can be repeated on another output.
If the resulting image contains a checked hard image with five
layers left, the projected matching is
forbidden on the original fibre. Every ambient fifth matching must
therefore avoid the forbidden rows on every placed fibre. An empty
join of these tables, the ordinary projected catalogues, and the
shared-track one-hit scopes excludes the whole fourth branch.

On the twelve busiest fourth branches of partition `11035`, the
ordinary catalogue and one-hit scopes combined with the new tables
exclude all twelve branches before listing their fifths. The
ordinary census lists 11,226 fifth matchings across these branches.
Ten-wire fibres close ten branches using 2,850 forbidden local
rows. The remaining two close with 1,061 forbidden rows on
eleven-wire fibres, each reduced to an existing nine-wire refutation
by fixing two output bits.

The same replay closes one sampled fourth in each of partitions
`10264`, `10834`, `11192`, and `11502`. The earlier shared-track
census left 137 fifths across these four branches. This adds 586
checked local rows to the proof archive. The separate complete
replays above cover the rest of partitions `10834`, `11192`,
and `11502`.

#### Join only the forbidden projections

Let `P` be a forbidden projection on an edge scope `S`. A matching
that takes every edge of `P` must also take an edge of `S ∖ P`.
The join checks this implication as it builds a partial matching.
When the trigger has been selected and no such extension remains,
that branch fails. Otherwise any available hit is a possible next
edge. This uses ambient edge sets and allows wider fibres with
the same nine-wire proof bank.

Twelve-wire fibres close the next twenty busiest fourth branches
of partition `11035` with 6,498 checked forbidden projections.
Of those local masks, 1,445 use more than 64 bits. Fixing three
output bits reduces each check to the same nine-wire bank. Together
with the ten- and eleven-wire proofs, this covers the 32 busiest
fourth branches, whose ordinary census contains 18,304 fifth
matchings. The replay lists none of those matchings.

On fixed third `4047`, twelve-wire fibres exclude three of eight
sampled fourth branches. Keeping the checked cuts and adding
thirteen-wire fibres excludes two more. Fixing four output bits
of a thirteen-wire projection again leaves a nine-wire check.
[Mixed-width archive](results/r0169-4047-signed-fifth-projections.json)

#### Apply the same cuts during rank propagation

A rank history specifies some required and absent fifth comparisons.
A forbidden projection whose trigger is already required now needs
an edge outside that trigger in its scope. If the history has
excluded every such edge, discard the history. This is the same
implication used by the matching join, applied before constructing
the projected second-layer rank formulas.

This closes a sixth branch of `4047`, whose earlier dense
nine-wire proof listed 792 fifths after its one-hit requirements.
The wider projections reduce the ordinary mate and idle domains
from 210 options to 94. Rank propagation leaves 30 possible final
matchings, then requiring consistent first and second histories
reduces that to 13. The projected rank formulas exclude all 13.

The branch with 146 fifths in the earlier replay closes by the
same guarded rank check after a split on wire 13. The 64 stored
nine-wire fibres and 220 twelve-wire cuts leave 86 mate and idle
options in the full branch. Wire 13 has eight possible activities
including idleness. Three of their families fail the local rank
activity test, and the other five fail the projected rank
formulas. The case split uses no full fifth matching.

#### Choose preimages with fewer effective comparisons

Suppose a matching `F` sends a cut-four image onto a set
containing a checked hard image `H`. Each word of `H` has a
set of possible preimages. For each of those choices, record
whether the input was increasing or decreasing at each
comparison of `F` with unequal outputs. Equal outputs impose
no orientation condition.

Choose a set `T` of comparisons allowed to vary in orientation.
For each hard output word, take its set of possible orientations
and forget the coordinates in `T`. These projected sets have
nonempty intersection exactly when one orientation outside `T`
works for every word of `H`. Any preimages chosen under this
common orientation make the comparisons outside `T` fixed
permutations. Checking the sets `T` in increasing size finds the
minimum number of effective comparisons needed by a support.
The implementation uses a bitset of orientations and applies
one-coordinate projections by closing the bitset under flips.

On the largest `4047` branch, the 51 initially learned hard
images give cuts covering 3,772 of the 12,800 saved fifths under
this minimum-trigger choice. Selecting each preimage independently
covered 1,068. The optimized supports also transfer 32 exclusions
to two nearby fourth branches, up from 20.

Continuing discovery gives 385 distinct oriented cuts. Together
with 1,326 earlier signed projection cuts, the 64 verified
nine-wire fibre catalogues, and the ordinary shared-track
requirements, they give an empty join on the largest branch.
The archive stores each hard reference, its anchor fifth, and
the fixed or free orientation of each comparison. Replay
reconstructs the support and verifies the hard image and
forbidden projection before checking the join. All eight
dense `4047` branches now have proofs that avoid listing fifths
during replay.

The resulting supports rule out 476 of 1,316 saved fifths on
the seven other dense branches. Reusing the same hard output
references and choosing fresh preimages on each neighboring
fourth increases that coverage to 665. The same labelled
references find no exclusions among 11,226 fifths in a
twelve-branch sample of fixed third `8033`.

To learn more oriented cuts, pass `--learn-preimages` with
`--discover`. Discovery can start with previously checked
fibre rows and oriented supports.

#### Carry fifth exclusions back through the fourth matching

For each checked fifth support on the largest `4047` branch,
choose preimages of its cut-four words in the cut-three
image. Use the same minimum-orientation test on the anchor
fourth. On the resulting support, 294 of the 385 anchor
fourths need zero effective comparisons and the other 91
need one.

A neighboring fourth with the same projected comparisons on
this cut-three support maps it to the checked fifth support
up to fixed swaps. Undo the anchor fourth's fixed swaps and
apply the neighboring fourth's fixed swaps. This transports
the fifth scope and forbidden pattern. Replay checks that
the transported support actually occurs in the neighboring
fourth image.

This rule excludes 1,000 of 1,316 saved fifths across the
seven neighboring branches. Direct placement of the same
supports excludes 476. On the branches with 792 and 146
saved fifths, the routed cuts, dense fibres and prior local
cuts leave 18 and 58 mate and idle options, respectively.
Each now replays with a single projected rank-formula check.

#### Reject fourth subtrees using six-layer refutations

For the fourth matching itself, the same orientation test
can use a checked eleven-wire D(17) image that requires
more than six remaining layers. In partition `11502`, a
sample of 800 fourths supplied supports that exclude 67
of 2,416 projected fourths beyond the old archive. Choosing
each preimage separately from the same refutations excludes
35. These placements add zero exclusions in the held-out
partition `10834`, including when relabelled by the
cut-three symmetries.

The native family screen can apply a previously checked cut
while extending a fourth. If the partial matching contains
the forbidden pattern, and no remaining comparison could
change its projection, every extension is excluded. The
optional `--prune-families` mode preserves the original
partition plan. It is available in the native executable
built with `CHECK_FOURTH_FAMILIES`. With the archived families on partition
`11502`, it visits 51,686 structural fourth candidates
instead of 56,846 and returns the same 2,390 projected
survivors as checking those families at the end. The two
runs took comparable wall time.

Relabelling entire ten- and eleven-wire tables into a held-out
sample removed 12 of 7,501 fifths and closed no additional fourth
branch. At cut three, a separate test on 384 fourths that survived
the existing cut-four checks found no new six-layer refutation
using the selected eleven-, twelve-, and thirteen-wire fibres.

Discovery samples feasible fifths to select useful local rows. The
saved proof records only signed placements and forbidden narrow
rows. Its replay reconstructs each fibre and checks the rows and
joins without sampling any full-width fifth.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/signed_fifth_projection_replay.py \
  --fourth-checkpoints /tmp/d18-fixed-thirds
~~~
