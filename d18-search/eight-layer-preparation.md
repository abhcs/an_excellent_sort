# What a smaller preparation can prove with eight layers left

Let $C_d(r)$ be the least number of comparisons in an arbitrary
preparation that admits a $d$-layer sorting suffix on $r$ wires.
The [checked seven-layer bound](proof-reuse-review.md#seven-comparisons-in-arbitrary-preparation-layers)
is $C_7(r)\ge 2r-18$ for $r\ge13$. The first layer of an
eight-layer suffix can add at most $\lfloor r/2\rfloor$ gates.
Hence a preparation of fewer than $2r-18-\lfloor r/2\rfloor$
gates needs more than eight remaining layers.

## The forced-order graph limits a direct signed projection

Fix any subset of cut-two wires to extremes. On the $r$ free
wires, keep an edge for each pair whose relative order is fixed
throughout the original two-layer image. The signed slice
inherits all these orders, for every choice of the signs.

Suppose a smaller preparation has an image contained in that
slice, up to a relabelling. Each order edge has to stay inside
one connected component of the smaller preparation's comparison
graph. Two separate components admit independently constant
inputs, which can violate either directed order. If the induced
order graph on the $r$ real wires has $c$ components, the
comparison graph therefore has at most $c$ components and needs
at least $r-c$ comparisons. This bound applies even to a
different preparation that takes arbitrarily many layers.

The replay computes the order graph from the exact Boolean
columns of each of the 411 two-layer starts. For a specified
number of deletions, it minimizes $r-c$ over every choice of
free wires. Inside each component it enumerates only the
deleted vertices. It combines the minimum costs across
components by the total number of deletions.

| Real wires | Largest preparation count ruled out by the current $C_8$ bound | Minimum order-component cost across the cover |
| ---: | ---: | ---: |
| 13 | 1 | 2 |
| 14 | 2 | 4 |
| 15 | 4 | 6 |
| 16 | 5 | 9 |
| 17 | 7 | 11 |
| 18 | 8 | 13 |

Thus the present scalar bounds cannot rule out any start by
placing one smaller preparation inside one signed cut-two slice.
A lower bound sensitive to the shape of the image or shared
comparisons between several views still has room to apply.

## Four shared projections of the seventeen-wire equality case

The bound above gives $C_8(17)\ge8$. Suppose equality holds.
The eight preparation comparisons have a reused wire. Otherwise
they fit in one layer, contrary to $D(17)=10$. Put a signed
sentinel on a reused wire, choosing its sign to keep it there
at its first comparison. It also meets the next comparison on
that wire. Thus on sixteen reals there are at most six retained
preparation comparisons and at most eight suffix layers.

The same lower bound gives $C_8(16)\ge6$ and $C_8(15)\ge5$.
The projected six preparation comparisons must be disjoint.
If one wire were reused, deleting a second signed singleton
would leave at most four comparisons on fifteen reals. The
first projected suffix layer then needs eight comparisons,
since $C_7(16)\ge14$. The equality case thus supplies a
six-by-eight two-layer prefix of a sixteen-wire depth-nine
sorter. Its perfect second matching cannot repeat a first
comparison, which would leave fewer than fourteen effective
preparation comparisons before the last seven layers.

There are four first-layer singleton ports. Since the second
matching is perfect, they are the endpoints of exactly two
alternating paths. All other components are alternating cycles.
The replay lists the possible path and cycle words, using
$1,2$ for first-layer minimum and maximum ports and $0$ for
singletons. Component reversal, cycle rotation, and the global
order dual give 141 shapes.

In each shape, choose three distinct first-layer pairs and
delete one port from each, with no two deleted ports on the
same second comparison. Use the sentinel sign that stays on
the designated port through the first matching. This removes
three comparisons from each layer and gives a three-by-five
preparation on thirteen wires. Any fixed routing in the second
layer is carried by the wire labels. The output orientations
in the second matching can be absorbed in a relabelling. After
choosing a standard representative, untangling the suffix
leaves no terminal permutation, since it must fix every sorted
binary word in the representative's image.

There are 45 projected shapes from these deletions. Four suffice
for all 141 hosts.

| Components of the thirteen-wire projection | Rows | Additional hosts covered |
| --- | ---: | ---: |
| `0`, `00`, `012`, `012`, `0120` | 1,200 | 114 |
| `00`, `00`, `012`, `012`, `021` | 1,125 | 21 |
| `0`, `00`, `00`, `012`, `01212` | 1,170 | 4 |
| `0`, `00`, `00`, `0120`, `1221` | 1,152 | 2 |

Here `1221` is a path with a first-layer pair at each end.
Among these same projections, any three cover at most 139 hosts.
The four-image reduction leaves every one of the seven remaining
matchings open. Refuting the four would raise $C_8(17)$ to nine.
The probes with a 22-second limit per image were all inconclusive.
This equality reduction leaves the 411 full D(18) obligations open.

The [shared signed matching check](preparation-equality-scopes.md)
subsequently refutes 55 of these sixteen-wire hosts and covers
the remaining 86 by three thirteen-wire images.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3.12 d18-search/eight_layer_preparation.py
~~~
