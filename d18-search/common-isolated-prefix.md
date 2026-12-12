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
