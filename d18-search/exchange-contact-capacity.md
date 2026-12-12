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

## Contacts reduce the size of a later group

Let $P$ be the set of virtual origins on one wire before
layer $j$. Trace the groups forming $P$ backward.
A same-bit comparison merges two groups, so it adds their
deficits $2^i-|P_i|$ at layer $i$ to obtain the deficit at
layer $i+1$. An idle wire or an opposite-bit comparison
keeps one group and increases its deficit by $2^i$.
The total charge from all such events in the history of
$P$ is $2^j-|P|$.

An earlier opposite-bit comparison can expose at most
$2^i$ origins of $P$ at layer $i$. Thus **at most
$2^j-|P|$ origins in $P$ can have met an opposite origin
before layer $j$**. Also, if a set $U$ of same-bit
origins has joined one wire by layer $j$, its paths have
met at most $2^j-|U|$ distinct opposite origins before
then. Use the same backward accounting with the groups
restricted to $U$.

Write $L=2^{t-1}$. An origin with at least $L$ required
partners must have a contact in the final layer. If a set
$U$ of those origins shares one wire by then, put
$D_U=|N(U)|$, the size of the union of its required mate
sets. There are at most $L-|U|$ earlier contacts with
distinct opposite origins, so the final partner group
needs at least $p_U=D_U+|U|-L$ origins. If $p_U>L$, the
group is impossible.

Suppose two compulsory groups $U,V$ use distinct final
comparisons. If the actual partner group of $V$ has size
$p$, the paths of $U$ can meet at most $L-p$ of those
origins before the final layer. They cannot use $V$'s
partner group in that layer. This bounds the total for
$U$ by $N-\max(0,2p_V-L)$, where $N$ is the number of
opposite origins. A violation forces $U$ and $V$ to
share their final comparison. Start with singleton
groups and repeatedly join forced pairs, recomputing
the partner demands after each join.

On a seventeen-wire test image, the reference row has
zeros at 0, 1, and 2. Include its exchanges with any of
the fourteen ones except one different one for each
zero. The three zero origins each need thirteen partners.
Each needs at least six in its final group if four layers
remain. Separate final comparisons would limit either
one to $14-(12-8)=10$ partners. All three therefore
need the same comparison, but meeting fourteen partners
with three joined origins exceeds the capacity of sixteen.
The earlier capacity and mate tests pass on every row.
A five-layer suffix sorts the image.

## Adjacent output boundaries

With an adjacent last matching, the sorted reference row
allows only one opposite-bit comparison in that layer.
It is the edge joining its last zero to its first one.
If any origin has at least $2^{t-1}$ required partners,
that edge is compulsory. All compulsory origins of one
bit in the reference row must share its one input wire.
Two consecutive reference weights can therefore force
incompatible final comparisons. The [normal form for
sorting a full comparator-prefix image](three-layer-endings.md)
allows the adjacent last matching in the shared proof.

This gives a requirement that can be stated directly at
cut two. Choose a reference row with eight exchange
partners for some origin. Track those individual paths
through layers three to six. If none has met the origin
and no two partners have joined the same wire, there are
still eight distinct exchanges at cut six. With four
layers left their final boundary is compulsory. In every
permitted cut-two image of the shared target, at least two
distinct weights have such a star at a boundary the final
matching must omit. Each of those weights requires a
contact or a coalescence in its reference trace by layer
six. One physical comparison can help more than one
trace. This is a necessary condition from the shared
start, and its incompatibility remains open.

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

Two further preparations of the shared start are rejected
at layer seven. One has a 275-row image and requires that
two origins share their final comparison even though their
partner requirement does not fit. The other has a 147-row
image and requires both `4–5` and `5–6` in the last
matching. Both pass the original exchange checks, and
the second passes the forced-group check without the
adjacent-last condition.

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
  python3.12 -X faulthandler d18-search/common_isolated_prefix_limits.py --root
~~~
