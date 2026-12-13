# Exact nine-wire covers of the two-layer starts

Each of the 411 two-layer starts is a union of signed nine-wire
images. Every narrow image is a product of sorted pairs and
independent wires. The suffix on eighteen wires must sort this
whole union using the same physical matching in each layer.

## Reduction before choosing the third matching

The first layer on $2m$ wires is perfect. In each pair,
put a low sentinel on its minimum port or a high sentinel on
its maximum port. The first comparison then leaves one real
value and keeps both input tracks in place. On binary inputs the two
choices cover respectively $\{00,01\}$ and $\{01,11\}$. Their
union is the entire first-layer image on that pair. Taking
products over the $m$ pairs covers the full first-layer image.
Applying the actual second layer to every member of the cover
therefore covers the full two-layer image.

On one such restriction, the second layer only compares some
disjoint pairs of real tracks. Its other comparisons route
values without changing the local real image. At width eighteen
the narrow image is thus one of five types, indexed by its
number of sorted pairs from zero through four. A signed
placement gives a map of its nine free tracks into the wide
image and a low-sentinel count $\ell$. Its output ranks lie in
the interval $[\ell,\ell+9)$. Under a shared subsequent matching,
the fixed values determine the real-track routes. The real-real
comparisons give the matching to apply to that narrow image.
Thus a proof about the first few narrow matchings can be
reused wherever that type occurs with the corresponding
placement and rank interval.

Sorting the wide image is equivalent to sorting every selected
member of the cover. The narrow comparison choices must be
projections of the **same** wide matchings. Independent
completions of the narrow images give only a necessary test.
This reduction retains the full eight-layer task for
each start.

## Coupling two adjacent rank orders

Choose a reference ordering of distinct ranks at the cut. It gives a
chain of Boolean rows by thresholding. Rename the wires at every layer
by the ranks in that reference execution. This is a fixed change of
labels for the entire program. At each comparison, its two reference
ranks name the comparator's inputs and keep their order at the outputs.
The resulting program uses standard comparisons on fixed rank labels.

A signed face whose two extreme rows lie on the reference chain
varies one interval of these labels. All lower labels are low
sentinels and all higher labels are high sentinels. Consequently its
restricted program consists exactly of the comparisons with both
labels in that interval. The same renaming works for all such faces.

There is one eight-layer program which sorts **every** interval of
at most nine ranks on any one reference chain. In each layer, compare
every even label $i$ with label $i+d$ when the latter exists. Use the
offsets $-7,1,-3,1,-1,3,1,-1$ in that order. Each layer is a matching.
An interval of nine ranks sees one of two matching patterns,
depending on the parity of its starting label. The
replay checks all 512 inputs in each phase. Shorter intervals follow
by signed padding. Thus, even imposing all nine-wire cube tests on
one reference chain cannot exclude a two-layer start.

Now exchange the consecutive reference ranks $p,p+1$ at the cut.
Every other value has the same order relative to those two ranks.
Until they are compared with each other, the two executions therefore
have the same ranks on all other ports, and the positions of these
two ranks are exchanged. In the second rank-labelled program, apply
this transposition to every comparison up through their first direct
comparison. That comparison leaves the two executions in the same
state. Every later comparison keeps its labels. This gives an exact
way to transfer an interval obligation across the exchange while
retaining the dependence on the common comparison schedule.

The complete cover has 1,597 pairs of blind nine-wire faces whose
signed arrangements differ by swapping one real and one sentinel.
They occur in **223 of the 411 starts**. Arrange the first face's
real interval so that the swapped real and sentinel are adjacent
across its boundary. The transposed reference chain then supports the
second face on the same rank interval. On the ten positions involved,
these are two cubes with eight common free coordinates. Their union
requires at least one of the two released ports to have the original
sentinel's Boolean value.

The periodic control passes the first cube and fails the second after
transport at every possible boundary and parity. The replay verifies
both full nine-wire cubes for one such pair from each of the 223
starts. This distinguishes the coupled condition from the tests on
one chain. Both cubes can be sorted by a full ten-wire sorter, so the
pair condition alone leaves the complete starts open.

[Ordinal window and face-exchange replay](ordinal_window_coupling.py)

~~~sh
PYTHONPATH=d18-search:thin-layers:thin-layers/hand \
  python3.12 -X faulthandler d18-search/ordinal_window_coupling.py
~~~

### Sorting connected groups of nearby faces

A cut-two wire can carry a real or one fixed sentinel polarity
throughout the half-blind family. To see this, at cut one a minimum
port can carry a low sentinel and a maximum port can carry a high
sentinel. A blind comparison joining two minimum ports has a low
sentinel at its minimum output and a low sentinel or real at its
maximum output. The maximum-port case is dual. A comparison between
opposite roles can place a low sentinel only at its minimum output
and a high sentinel only at its maximum output. Idle ports keep
their first-layer roles. Two signed faces therefore differ exactly
on the symmetric difference of their real sets, which has even size.

Join the blind faces when their signed arrangements differ in at
most a given number of positions. An alternative graph keeps only
the two-position exchanges that preserve the sign of the moved
sentinel. Consider each connected group as one simultaneous sorting
task. Wires carrying the same sentinel in every face of the group
can be placed at the output extremes in one fixed layout. With at
most twelve other wires, an eight-layer twelve-wire sorter handles
the entire group, fixing extra high sentinels when the group is
narrower.

There is also a one-layer reduction. Two varying wires of the same
polarity that never occur together as reals always carry their fixed
sign on at least one endpoint. Their comparison fixes its low output
for negative polarity or its high output for positive polarity.
Use disjoint such comparisons in one layer. Assign each newly fixed
output a low or high position in the layout, with its other endpoint
in the middle. If at most ten wires remain free, a seven-layer
ten-wire sorter completes the group. The replay checks the common
layout across all faces and verifies the compressed groups on their
Boolean rows.

| Allowed transition between faces | Starts where every group has an eight-layer sorter in a fixed layout per group | Remaining starts for the independent-group test |
| --- | ---: | ---: |
| One exchange of the same sentinel sign | 411 | 0 |
| At most two changed positions | 266 | 145 |
| At most four changed positions | 210 | 201 |
| At most six changed positions | 162 | 249 |

The same-sign graph has 2,830 connected groups. Only two, in
`n18-r0298` and `n18-r0392`, retain thirteen varying wires. Each
admits three disjoint pinning comparisons and then the ten-wire
sorter. Allowing up to four changed positions still leaves fewer
than 206 starts available to a proof by independent group depth.
Coupling the actual layouts and schedules of different groups is
a further obligation, as is sorting the rest of the cut-two image.
[Connected group replay](signed_face_groups.py)

~~~sh
PYTHONPATH=d18-search:thin-layers:thin-layers/hand \
  python3.12 -X faulthandler d18-search/signed_face_groups.py
~~~

## Computing the cover on alternating components

The first two layers decompose into paths and cycles of their
union graph. Both layers act independently on the components,
so their full image is a Cartesian product. We pick a cover
for each component once and take their product. The checker
first keeps placements with a private output row, then adds
the placement covering the most remaining rows until the
component is covered.

A placement has a private row precisely when its corner
is the unique ordered word before layer two that gives
the corner's second-layer output. The corner gives each
first pair $00$ or $11$ according
to its sentinel sign. If any preimage contains a mixed first
pair, either sign on that pair represents it, so the row
belongs to two placements. If there are two distinct corner
preimages, they themselves require distinct sign patterns.
Conversely a unique corner preimage selects exactly one sign
pattern. This accounts for every private row.

To recognize these corners, introduce one swap bit for each
second-layer comparison whose two incoming corner values
differ. Every preimage of the same second-layer word is
obtained by swapping some of these unequal pairs. Write
$s_a,s_b$ for the swap bits incident to the minimum and maximum
ports of a first pair, using zero for a port without such an
edge. To preserve the first-pair order, a $00$ corner requires
$s_a\le s_b$ and a $11$ corner requires $s_b\le s_a$.
Propagate the forced zeros backward along the implications.
If every bit is forced zero, the preimage is unique. Otherwise
assigning one to all remaining bits gives another preimage.
The test takes linear time in the number of comparisons
for each corner and needs no search over the Boolean image.

Private rows in all components give private rows in their
product. If the selected wide cover has exactly that many
placements, it is minimum within the one-sentinel-per-pair
family. This does not require a minimum-cover solver.

## Complete-cover replay

Across 411 starts, the checker retains **71,185** placements
out of the 210,432 possible. The sizes range from 32 to 510
with median 160. Private rows certify 47,014 mandatory
placements and the minimum cover size of 75 starts.
The 71,185 placements realize all 50 combinations of
sorted-pair count and low-sentinel count.

| Start | Selected nine-wire views | Mandatory |
| --- | ---: | ---: |
| `n18-r0381` | 32 | 32 |
| `n18-r0169` | 40 | 16 |
| `n18-r0000` | 135 | 16 |
| `n18-r0410` | 216 | 216 |

The independent wide replay takes the union of the actual
eighteen-wire images of the selected placements and checks
equality with the original two-layer image for every start.
It also checks the transport of each of the five narrow
templates. Direct row-ownership enumeration agrees with
the implication test on 53,914 placements over 170
distinct components.
For `n18-r0381`, all 32 selected placements are half-blind.
The other starts also need placements with real comparisons
in layer two.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/nine_wire_prefix_cover.py --verify
~~~

## Simultaneous comparison counts

For a half-blind view the [six-layer criterion](nine-wire-two-layer.md)
requires three effective comparisons at cut four. The
[five-layer preparation bound](proof-reuse-review.md#fifth-layer-saturation-from-the-preparation-count)
requires seven at cut five. Both bounds can be satisfied
simultaneously on every half-blind view of each of the 411
starts, by a separate common three-matching continuation
for each start. The witness replay removes deterministic
comparisons with exact Boolean columns and checks the two
counts on all 4,114 half-blind placements.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/nine_wire_prefix_cover.py --verify-budgets
~~~

## Joining rank constraints on the full cover of one start

In a bounded search beginning at the two-layer start
`n18-r0381`, one candidate for layers three through five
allows every one of the 32 narrow images to finish with
the projection of the same wide last layer. On five of
those images, the sixth-matching join has **192** possible
projections when the last layer is free. With the specified
last layer, every individual catalogue remains nonempty
and their join is empty. The replay verifies each transported
image and both joins. This excludes one candidate
combination of layers three through five and the last layer.
It also excludes any three-matching continuation that
recreates those five signed images at the same physical
ports with the same output-rank intervals and last layer.
The two-layer start remains open.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/terminal_matching_compatibility.py --early-join-control
~~~
