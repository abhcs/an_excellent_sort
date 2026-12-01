# Three runs on seventeen inputs need six merger layers

Any comparator network that merges three nonempty sorted runs of
total length at least seventeen needs at least six layers. The
proof reuses the hand merger bounds at five and nine reals. The
remaining finite checks use matchings and rank intervals without
SAT.

## Restricting a run and descending one layer

Keep a contiguous interval in each run. Put low sentinels before
it and high sentinels after it. The suffix restricted to those
intervals must merge the retained runs. This proves upward
closure in the run lengths. It also shows that a merger of more
than three runs inherits the bound whenever its runs can be
grouped into three nonempty ones. A sorted list on a group gives
sorted lists on its individual runs.

The same restriction can be made with the first merging layer
still unknown. All nine-real intervals meeting all three runs
must retain at least one comparator of this layer between
different runs. Otherwise its four-layer suffix would merge
three nine-real runs, contrary to the [nine-real hand proof](three-component-obstruction.md).
Across all seventeen reals, the first matching must already
connect the three runs. If they remained disconnected, the
four-layer suffix would have to merge two sorted groups on more
than sixteen reals, contrary to the [two-run bound](two-run-connectivity.md).

Each restriction gives a set of comparator edges of which the
first matching must use at least one. The checker chooses an
unmet restriction and tries only its still-available edges,
removing incident edges and marking all other restrictions
satisfied by the same choice. A memoized state consists of the
remaining requirements and available edges. The rank-interval
bound can also make a source wire mandatory or rule out an edge
before the matching check. These conditions alone close eleven of
the twenty-four unordered shapes at total width seventeen.

## Descending across the same second matching

After a possible first matching, route the sentinels through it
and join the real groups touched by its retained comparisons.
Four layers remain. With three layers left, a restriction to
nine reals must be connected, and a restriction to five reals
must have at most two components. Thus the second matching must
connect the remaining groups on every nine-real restriction,
and must join at least two whenever a five-real restriction
still has three. These group demands refer to the same physical
second matching. On three groups, requiring that each group has
an incident comparison is equivalent to connectivity. With two,
one crossing comparison suffices.

Calculate the rank intervals on the full run product as well.
An idle wire at the second layer may attain at most eight ranks.
For a second comparator, its minimum and maximum must each
attain at most eight. The optional whole-matching check uses
[rank activity](rank_activity.py) to test whether these second
activities can share one third matching and a possible final
layer. The arguments allow an oriented merger suffix. The
orientation of a fixed layer can be normalized by routing its
outputs before the next layer, and the rank reachability bounds
refer to sorted output ranks.

## Backward rank cones

Let $d$ layers remain at a cut and choose a block $B$ of a
normalized final matching. A block is a pair of neighboring
ranks or one idle rank. Let $S_B$ be the cut wires that can hold
a rank from $B$. Just after the first remaining layer, at most
$K=|B|2^{d-2}$ wires can reach $B$. Every first-layer block
meeting $S_B$ must send a wire to those $K$ positions, and the
first-layer blocks are disjoint. Consequently the first matching
needs at least $|S_B|-K$ comparisons entirely within $S_B$.
Each comparison inside $S_B$ is the one way to cover two of its
wires with a single first-layer block.

If $|S_B|=2K$, all wires of $S_B$ must be paired internally.
Two such saturated sets must have an even intersection since
both are unions of edges of the same matching. This is the
backward counterpart of the [forward cone parity rule](rank-parity-feedback.md).
The [checker](backward_rank.py) scans the final rank positions
for adjacent pairings allowed by these bounds. It can also
require that any pair in the first matching have the same
membership in all saturated sets.

For example, the first matching
$(0,16),(1,7),(2,12),(3,8),(4,14),(6,13),(9,15),(10,11)$
on consecutively placed runs of lengths $5,6,6$ passes the
initial restriction test. At the next cut, ranks 8 and 9 each
have sixteen possible source wires. Their union has size
seventeen, so neither can be idle and they cannot be paired
together. This forces the final pairs $(7,8)$ and $(9,10)$.
Their backward source sets omit wires 15 and 6 respectively.
The two sets have an odd intersection of size fifteen, ruling
out this first matching before choosing the second.

## Exact finite replay

| Test | Shapes excluded |
| --- | ---: |
| First-matching scopes | 11 |
| Two-layer scopes and backward quotas | 11 |
| Two-layer scopes with shared rank activities | 2 |
| Total | 24 |

The second-matching replay examines 84,144 first matchings on
the shape $1+6+10$ and 192 on $5+6+6$. The shared-rank check is
needed in this replay only for $1+1+15$ and $1+2+14$. It examines
42 and 140 first matchings respectively. All calculations use
the same scope generator.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/merger_interval_descent.py --verify-seventeen
~~~

The matching subroutine also agrees with exhaustive enumeration
on 224 small scope graphs. An independent calculation checks
576 backward quota families. The known eleven-layer eighteen-wire
sorter satisfies the backward quotas at every cut from two
through nine, with its actual first and final matchings.

## Consequence for D(18)

In a depth-ten sorter on eighteen inputs, at cut five the full
prefix and every one-sentinel restriction have at most two
interaction components. Their cut images contain a product of
independently sorted lists by the [component transfer](three-component-obstruction.md#seven-merger-shapes-suffice).
If there are three or more components, group them into three
and truncate to seventeen reals. The remaining five layers
would merge that seventeen-real family, which the descent
excludes. At cut four, a restriction with $c$ components needs
at least $c-2$ comparisons between components in the fifth
layer. The existing [scope checker](merger_rank_capacity.py)
collects these demands before any fifth matching is chosen.

The same truncation argument lifts the earlier nine-real
obstruction to every restriction with at least nine reals and
four layers left. The cut-five result excludes a planted
five-layer prefix with three components of sizes 16, 1 and 1
that passes the component replacement bound on all its near-full
restrictions. It leaves the eight named cut-five prefixes in the
[formula-bound controls](rank-formula-bound.md#finite-checks) open,
and adds no complete two-layer closure.

The planted control leaves wires 16 and 17 idle throughout.
Its five layers on 0 through 15 are below.

~~~text
0–9  1–15 2–6  3–13 4–7  5–10 8–11 12–14
0–15 1–12 2–13 3–4  5–6  7–8  9–14 10–11
0–4  1–11 2–10 3–9  5–15 6–12 7–13 8–14
0–14 1–9  2–6  3–10 4–15 5–11 7–13 8–12
0–1  2–3  4–12 5–13 6–7  8–10 9–15 11–14
~~~
