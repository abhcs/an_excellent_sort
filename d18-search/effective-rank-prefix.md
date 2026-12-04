# Required chains of effective comparisons before the suffix

A hard prefix image can constrain comparisons even after some of its
rows change. Track which comparisons actually change that image, then
schedule those comparisons by dependency. A lower bound on the hard
image gives a lower bound on the length of an effective dependency
chain in a wider preparation.

## Compressing the effective comparisons

Give the coordinates of a Boolean support $W$ labels $0,\ldots,n-1$.
Place the labels on the physical wires in any permutation. At each
physical comparison, send the lower label to the minimum-output wire
and the higher label to the maximum-output wire. In label coordinates
the operation is then an ordinary comparison on those two labels.
This description holds whether the comparison sees the same order on
every row or sees different orders on different rows.

A comparison is effective if it changes some current row in label
coordinates. A comparison that leaves every row fixed can be erased
from the sequence on the labels. Continue to transport the labels on
the physical wires even at an erased comparison. The resulting image
in label coordinates is exactly the image obtained from the effective
sequence alone. The actual prefix image contains its placed copy.

Keep the order of the effective comparisons incident to each label.
Comparisons on disjoint labels commute. Schedule each comparison at
one plus the maximum of the latest times on its two labels. The
preparation thus fits in $h$ layers, where $h$ is the length of a
longest dependency chain. If $W$ needs $b$ sorting layers and the
actual remaining suffix has $d$ layers, then $h+d\ge b$. Otherwise
the compressed preparation followed by the relabelled suffix would
sort $W$ in fewer than $b$ layers. The sorted rows in $W$ fix the
output order after untangling, as in the
[stationary rank proof](stationary-rank-prefix.md#rank-tests-on-subsets-and-relabelled-images).

For the archived `e18_4` image, $b\ge7$. Consequently, a depth-ten
sorter has effective height at least two by cut five in **every**
placement of this image. Align its perfect first matching with the
candidate's first matching. The first layer is then ineffective on
the reference rows, and the height after layer two is at most one.
This alignment was replayed on all 411 two-layer starts. For each
of the checked placements, layers three through five must create
two effective comparisons that share a label in time order.

At a cut where the height is one, the next matching raises it if and
only if it uses an effective comparison incident to a label already
used by an effective comparison. This is a single matching scope.
It is computed from the current columns and the current placement,
without choosing the next matching. Several surviving placements
give scopes that the same matching has to hit.
[Archived unrestricted `e18_4` exclusion](README.md#the-solver-netsatpy)

## All single-comparison variants of the stationary support

The [201-row stationary support](stationary-rank-prefix.md#comparison-orders-independent-of-their-schedule)
has 89 ordered pairs. An effective comparison made while this image
remains unchanged must use one of its 64 incomparable pairs. If the
preparation uses just one effective comparison, its image at cut five
is exactly the corresponding one-comparison variant, up to placement.

All 64 variants fail the five-layer rank test. The ordinary rank
activity check closes 56. Maximal-first normalization closes the
other eight. That normalization is available because these are full
comparator-prefix images in their own right. For any comparison
poset, repeatedly sweep through the defining standard comparisons.
A changed Boolean word strictly increases the sum of the indices
of its ones. After a bounded number of sweeps every word respects the
poset, and every word that already respected it stayed fixed. Hence
the order's full set of up-sets is a comparator-prefix image. Append
one comparison to get the corresponding variant. Its absolute
preparation depth is irrelevant to a suffix lower bound.

The zero-comparison image was already refuted. Thus for each recorded
stationary placement through layers one and two, every depth-ten
completion must make **at least two** effective comparisons in
layers three through five on that support. This count condition
and the Green dependency-chain condition refer to different
supports. Both apply to the same physical matchings.

The [six-layer tight witness and order extensions](order-extension-cover.md)
show that two disjoint effective comparisons can suffice on this
support. The extended orders exclude additional continuations at
all 411 starts.

This excludes a family of entire three-layer continuations at each
start, without enumerating them. For either all matchings or perfect
matchings, let $q$ be the count using only comparable labels of the
stationary support. For an incomparable edge $e$, let $a_e$ be the
count of matchings whose only effective comparison is $e$. Compute
$a_e$ by counting matchings on the comparable graph with the two
endpoints of $e$ removed. Let $q_e$ be the comparable matching count
after applying $e$ to the support. All of these counts are invariant
under a placement of the labels. The number excluded at each start
by the zero- and one-comparison certificates is

$$
q^3+\sum_e a_e(q^2+qq_e+q_e^2).
$$

There are 58,510,966,254,203,132 labelled perfect three-layer
continuations of these forms for each stored placement. The count
precedes symmetry reduction and other exclusions.

## Combining the conditions on the three-layer Green prefix

The `e18_3` image contains two disjoint three-dimensional Boolean
lattices and a sorted pair. There are twelve distinct ways to place
the hard four-dimensional Green image inside it, after quotienting
by automorphisms of the reference order.

Indeed, each eight-element Boolean lattice must map order-preservingly
into the sixteen-element one. The image of an eight-element lattice
lies between the images of its bottom and top. An interval of dimension
less than three has too few positions. An interval of dimension four
would use both the bottom and top of the sixteen-element lattice,
leaving the other eight-element lattice with an interval of dimension
at most two. The two images therefore fill opposite three-dimensional
faces. After a common choice of coordinates there are six relative
axis permutations and two orders of the faces. The independent pair
uses the reference pair.

The checker counts the fourth matchings that lie entirely in the
comparability graph of at least one of these placements. It tracks
the set of still-valid placements while choosing disjoint edges. This
counts each matching once. The known six-layer obstruction rules out
**8,782,680 labelled fourth matchings**, including 51,068 perfect
ones, before any fifth matching. These are counts for `e18_3` alone.

For an example outside those fourths, start with the fourth matching
of `e18_4` and replace $(1,9),(2,10)$ by $(1,10),(2,9)$. All twelve
Green placements have height one through the switched fourth and
each supplies a fifth scope. The stationary support still has zero
effective comparisons at this cut, so the same fifth matching must
also make at least two effective comparisons on that support.

| Fifth-matching family | Total | Excluded by Green scopes | Excluded by both proofs |
| --- | ---: | ---: | ---: |
| All matchings | 997,313,824 | 630,536,024 | 646,989,437 |
| Perfect matchings | 34,459,425 | 15,539,595 | 15,876,358 |
| Only nonredundant comparisons on the full cut image | 15,488,760 | 4,620,764 | 4,735,020 |

The final column counts the union of excluded families, including
fifths with zero or one stationary-effective edge. These conditions
still leave open fifth matchings. The independent checks compare
the compressed trace and height scopes with direct simulation,
and compare the matching counts with exhaustive small matchings,
including the joined exception budgets.

~~~sh
export PYTHONPATH=d18-search:thin-layers:thin-layers/hand
python3 d18-search/effective_rank_prefix.py
python3 d18-search/effective_rank_prefix.py --single-exception
python3 d18-search/effective_rank_prefix.py --single-exception-counts
python3 d18-search/effective_rank_prefix.py --green-three
python3 d18-search/effective_rank_prefix.py --switched-fourth
~~~
