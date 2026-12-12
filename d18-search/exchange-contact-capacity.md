# Joint capacity for equal-weight exchanges

Fix a Boolean row $x$ at a cut. For a wire $u$, a comparator
suffix sends the single bit difference between $x$ and
$x\mathbin{\triangle}\{u\}$ along one path. At a comparison it
takes the minimum output when the other reference input is one,
and the maximum output when that input is zero. The reference
bit at the current wire of the path always equals $x_u$.

Take two origins $u,v$ with opposite bits in $x$. The image
of $x\mathbin{\triangle}\{u,v\}$ equals the image of $x$
exactly when the two individual paths meet at a comparison.
Until they meet, each comparison sees at most one difference
and routes it as in the corresponding individual trace. At
a meeting the two inputs have opposite bits, and exchanging
them leaves both outputs unchanged. Differences of opposite
sign can disappear only at such a meeting.

Thus if $x$ and the exchanged row both have to sort, the two
individual paths have to meet. At a cut, draw a graph on the
wires with an edge for each opposite-bit exchange whose row
is also present. The degree $d_u$ counts the required partners
of origin $u$.

## Capacity across several origins

Number the remaining $t$ layers from $0$ through $t-1$. At the
start of layer $j$, at most $2^j$ origins can share a wire.
They have the same reference bit. For one origin, the total
number of different opposite partners it can meet is at most
$H=2^t-1$. If it needs $d_u$ partners, its slack is
$s_u=H-d_u$.

At layer $j$, write $B_j=H-2^j$. An origin with $d_u>B_j$
must compare with an opposite-bit wire in that layer, and
that partner wire must carry at least $d_u-B_j$ origins.
The other layers can supply at most $B_j$.

For each such $u$, let $q_u$ be the number of nonnegative
integers $i$ with $2^i\le s_u$. The paths from two same-bit
origins can join only at a comparison between wires of that
bit. Origin $u$ cannot use such a comparison in layer $i$
when $2^i>s_u$. Otherwise it would lose too much contact
capacity. At layer $j$, a wire carrying $u$ can therefore
carry at most $e_u=2^{\min(j,q_u)}$ origins.

Fix one bit value and a threshold $h\ge1$. Each wire
carrying at least one origin of that bit with $d_u\ge B_j+h$
must meet a wire carrying at least $h$ opposite origins.
On any one such wire, the weights $1/e_u$ of these
origins sum to at most one. Its total group size is at most
the smallest $e_u$ of its members. Consequently the
comparison partners in layer $j$ must together carry at
least
$$
\sum_{h\ge1}
\left\lceil
\sum_{u:\,x_u=b,\;d_u\ge B_j+h} \frac{1}{e_u}
\right\rceil
$$
opposite origins. The partner groups are disjoint because a
layer is a matching. Exceeding the number of opposite bits
in $x$ rules out every suffix with $t$ layers.

If $d_u=H$, the first comparison of that origin must
meet one of its required partners. Every layer already uses
all available capacity on distinct required partners.
Intersect the mate sets from every reference row that
saturates a given wire. One first matching must meet all the
intersected requirements. These mate restrictions can also
be intersected with rank-based matching restrictions.

## Controls

On $2^t+1$ wires, use a reference row with zeros at 0 and 1
and include its exchanges of either zero with any one.
Each zero has degree $2^t-1$. The two zero paths must remain
separate and each needs $2^{t-1}$ partners in the last layer.
There are only $2^t-1$ opposite origins, so $t$ layers are
impossible. The bound is sharp for this image. Compare 0
and 1 while combining the one-side wires by a balanced
minimum tree. The tree takes $t$ layers and leaves all
one-side paths at wire 2. Then compare 1 and 2. The
reference row stays sorted, and all the required exchanges
meet at this last comparison.

A seven-wire control has two reference rows with one-sets
$\{1,2,3\}$ and $\{4,5,6\}$. Include the three exchanges
between wire 0 and a one of each reference. With two layers
left every reference passes the stage capacity bounds
separately. Both reference rows saturate wire 0, giving
disjoint sets of possible first mates.

For the [shared D(18) prefix](common-isolated-prefix.md), a
legal eight-layer preparation has a 150-row cut image.
Two layers remain. Every exchange degree is at most three,
so the individual degree test passes on every row. One
reference row has four ones and three zero-side origins
with degrees 3, 3, and 2. The first two require separate
groups of size two in the last layer. The third requires
one more partner and cannot join either saturated group.
The five required opposite origins exceed the four
available. This excludes every ending of the control
prefix.

The replay checks the meeting criterion against direct
Boolean evaluation of all opposite exchanges of all
three-layer schedules on widths two through four. It also
checks twelve cuts of known seventeen- and eighteen-wire
sorters, the exact five-layer construction, and the
incompatible mate control.

~~~sh
PYTHONPATH=d18-search:thin-layers:thin-layers/hand \
  python3.12 -X faulthandler d18-search/exchange_contact_capacity.py
PYTHONPATH=d18-search:thin-layers:thin-layers/hand \
  python3.12 -X faulthandler d18-search/common_isolated_prefix_limits.py
~~~
