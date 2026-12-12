# One seventeen-wire prefix condition for a D(18) majority

Any depth-ten completion of one of **206 of the 411** normalized
eighteen-wire starts would give a seventeen-wire sorter of depth at
most ten with these conditions, using zero-based wire indices.

| Layer | Required comparisons |
| --- | --- |
| 1, entire layer | `0–1  3–4  5–6  7–8  9–10  11–12  13–14` |
| 2, four of its eight comparisons | `0–2  8–9  12–14  15–16` |

The other four layer-two comparisons form a matching on
`1 3 4 5 6 7 10 11 13`. It omits `7–10` and does not repeat a
layer-one comparison. In particular, at least one of wires 7 and 10
must compare outside the two first-layer pairs linked by `8–9`.
Layers three through ten are unrestricted.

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
Of those, 206 have a placement that also omits `7–10`.
The census uses only the two original matchings and verifies the
wire map directly for each accepted placement.

This transfer cannot prescribe a fourth comparison outside the
deferred pair on a majority of starts. Across all 298 starts admitting
this kind of descent, there are 156 such partial prefixes up to
relabeling and duality. Any one reaches at most 157 starts. A larger
partial matching would contain four of these comparisons and obey the
same coverage bound.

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
