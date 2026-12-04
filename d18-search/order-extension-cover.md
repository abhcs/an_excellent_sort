# Enlarging the order graphs used in the D(18) prefix proof

The stationary 201-row support has exact sorting depth six. The
[previous rank replay](effective-rank-prefix.md#all-single-comparison-variants-of-the-stationary-support)
rules out five layers even after one effective comparison. A verified
six-layer sorter starts with just the two disjoint comparisons
$(0,3)$ and $(11,17)$. Thus two effective comparisons are necessary
and sufficient in the first layer of a six-layer sorter for this
support. A shared-wire dependency cannot be forced on this support
alone. [Six-layer witness](results/stationary-support-depth6.json)

We can instead restrict the support to smaller row sets whose
five-layer rank obstruction survives. Adding order relations shrinks
the image. When the smaller image still needs six layers, its larger
comparison graph excludes more ways to schedule a prefix.

## When a matching preserves the order image

Write $F(P)$ for the Boolean up-sets of an increasingly labelled
poset $P$. For a matching $M$, the condition for an output wire to
be one is one of three formulas. An idle wire uses its own input.
A minimum uses the conjunction of the two inputs. A maximum uses
their disjunction. Each formula has one or two minimal sets of
inputs that suffice to make it one.

For any order relation $a\preceq_P b$, consider a minimal set $S$
that makes output $a$ one. The smallest input up-set containing it
is $\uparrow S$. If some minimal set for output $b$ lies inside
$\uparrow S$, then $b$ is one whenever that choice makes $a$ one.
Otherwise $\uparrow S$ itself is a witness that the comparison
layer violates the order. Checking the minimal sets for every
relation is therefore an exact preservation test using only
the order graph and the matching.

Whenever $M$ preserves $F(P)$, its output image is exactly
$F(P\cup M)$. Each output satisfies the old relations and the new
matching relations. Conversely every row satisfying both sets is
fixed. In particular, this image is contained in the image of
**every submatching** of $M$ on $F(P)$. Even a submatching that
fails the preservation test still fixes every row of $F(P\cup M)$.
If the full image has a lower-bound certificate, the one certificate
excludes all the submatchings at the same remaining depth.

A single incomparable comparison $(a,b)$ preserves the poset exactly
when every strict predecessor of $a$ precedes $b$ and every strict
successor of $b$ succeeds $a$. The general test has more reach than
applying this single-edge criterion separately. On the stationary
support the matching $\{(0,11),(10,15)\}$ preserves the order even
though a comparison in it fails the test on its own. The changes at
the two comparisons supply the necessary order together.

## Joining order extensions before choosing three matchings

Fix one of the stored placements through each of the 411 two-layer
starts. Let $P$ be the original 89-pair order. For every verified
extension $Q$ of $P$ with no five-layer completion, the same placement
survives the first two layers. Layers three through five cannot all
compare labels ordered by $Q$. This requirement remains valid even
if those layers make several effective comparisons on the original
support. They can leave the smaller support unchanged.

The different supports use the same label placement and the same
label transport. Thus a continuation that preserves several orders
compares only edges common to their graphs. With $m(H)$ the number
of matchings in a comparison graph $H$, there are $m(H)^3$ labelled
continuations using only that graph, since each deterministic layer
leaves a placed copy of the same relations. The matching count can
use all matchings or only perfect ones. Inclusion-exclusion combines
the extended orders. For each intersection graph, subtract the count
already covered by the original zero- or one-comparison proof,
restricted to that graph. This avoids repeating exclusions across
supports and across the earlier certificate.

The three checked extensions have 104, 101 and 91 comparable pairs
and 150, 153 and 177 rows, respectively. They retain the same
placements on all 411 starts. The 91-pair extension has four chains
of sizes 3, 5, 5 and 5, and a four-element antichain. The original
order has a five-element antichain. This extension therefore
adds a four-chain family to the proof as well as enlarging the
comparison graph. The joint count increases the excluded labelled
perfect three-layer continuations at each stored placement from
58,510,966,254,203,132 to 212,734,836,493,168,354, before symmetry
reduction or other exclusions.

The same supports give fifth-layer requirements after a concrete
fourth matching. A support that occurs in the full cut-four image
must be changed by the fifth matching. For the switched fourth of
the [Green example](effective-rank-prefix.md#combining-the-conditions-on-the-three-layer-green-prefix),
these scopes join the earlier Green dependency-chain and stationary
two-comparison requirements. All three supports occur in the full image.
Of the 15,488,760 fifth matchings using only nonredundant comparisons,
the joint rules exclude 4,817,687, an increase of 82,667. The
remaining fifth matchings still need a completion proof.

Direct propagation agrees with the order-preservation test on 700
small poset images, including the returned violation witnesses and
the submatching inclusions. Exhaustive three-layer comparison on
40 small supports agrees with the joint matching counts.

~~~sh
export PYTHONPATH=d18-search:thin-layers:thin-layers/hand
python3 d18-search/effective_rank_prefix.py --stationary-six
python3 d18-search/order_extension_cover.py d18-search/results/stationary-order-extensions.json
~~~
