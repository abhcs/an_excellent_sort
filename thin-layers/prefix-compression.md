# Compressing signed restrictions of sparse prefixes

The checked proof of $D(13)\ge9$ uses a hand descent followed by a finite,
SAT-free token search. The two-layer scheduling lemma below replaces 2,210
of its 4,561 ten-channel token refutations by the earlier H9 theorem.
The same scheduling lemma and a fourth-layer matching obstruction exclude
51 of the 787 saved exceptional representatives at $(12,3)$ and 2,985 of
the 6,238 at $(13,4)$ in the descent for $D(17)$. These are prefix-class
exclusions under the existing class equivalence, with explicit hand proofs
for examples at both widths.

## 1. Two-layer scheduling

Give each free input its original wire index as a track label. Fix all
other inputs to signed infinities. At a real–sentinel comparator, the real
track moves to the output opposite the sentinel. At a real–real comparator,
record the two incoming track labels in min/max order and leave their labels
in place. This gives an oriented sequence of real comparators and a map
from original cut wires to real tracks or sentinels.

A comparator on two real tracks can be deleted when it always leaves their
values in place. If it always swaps them, delete it and interchange the
track labels at its two output wires. Both order relations can be checked on
the entire restricted binary cube. Thresholding commutes with comparisons,
so an order violation on real inputs would also give a binary violation.
The hand examples below require neither deletion rule.

For the remaining ordered sequence of real comparisons, say a gate has a
predecessor or successor when an earlier or later gate shares one of its
tracks. Gates on disjoint tracks commute. The sequence can be rescheduled
into two matchings of capacities $a$ and $b$ precisely when

- no gate has both a predecessor and a successor,
- at most $a$ gates have a successor and at most $b$ have a predecessor,
- there are at most $a+b$ gates in total.

Indeed, a shared-track pair has to keep its order in a schedule obtained by
commuting disjoint gates. Gates with successors go first, gates with
predecessors go second, and all remaining gates are disjoint from every
other gate. Assign these remaining gates to the available slots. This
characterizes schedules obtained by commutation of the retained gates.

The map at the cut is unchanged by this scheduling. Append the original
suffix on those tracks, with its sentinel comparisons removed. Untangling
the resulting generalized sorter preserves every layer size, as in
[the original sentinel descent](README.md#2-two-standard-facts).

### Application to D(13)

H9 excludes depth seven on nine channels with at most three comparators in
each of the first two layers. If a three-layer prefix on ten or eleven
channels admits a restriction to nine reals with a $(3,3)$ schedule, a
depth-eight completion would leave five suffix layers on those nine reals.
Together with the two scheduled layers this contradicts H9.

For example, take ten-channel representative 0, with prefix
`23 45 67 | 02 | 05 46`. Place $-\infty$ on input 0. The surviving sequence
is `23 45 67 | 46`, which schedules as `45 67 | 23 46`. This particular
prefix needs no token search once H9 is available.

The replay finds $(3,3)$ schedules for 2,210 of the 4,561 refuted
ten-channel representatives. The stored independent class witnesses link
170,972 eleven-channel classes to these representatives. The 216 direct
eleven-channel representatives still require their existing arguments.
The H9 premise here is the checked SAT-free theorem in
[the branch's proof](README.md#84-smaller-proofs-a-fact-store-and-covers).
The replacement does not require rerunning the token search on the 2,210
representatives.

## 2. Absorbing a fourth layer

Suppose a signed restriction to $r$ reals lets the first three layers be
rescheduled into two layers of sizes $p,q\le a$. Let $M$ be the fourth
matching on the original wires and let $m$ count its real–real gates in
this restriction. Let $e$ count the $M$ gates between real tracks idle in
the second rescheduled layer.

Up to $\min(e,a-q)$ of these gates commute into the second layer. If
$m-\min(e,a-q)\le a$, the original four layers have become three on $r$
tracks, each of size at most $a$. A depth-$d$ completion contradicts
$\mathrm{SS}(r,d-1,a,3)$ when that sparse-start statement is available.
A gate idle at both earlier layers can also move into the first if $p<a$.

At most $2q$ of the $m$ disjoint real edges touch the second layer's $2q$
busy tracks, so $e\ge m-2q$. In particular, if $2q\le a$ and
$\lfloor r/2\rfloor\le 2a-q$, the fourth layer can always be absorbed.
Indeed, if $m>a$ there are at least $m-a$ eligible edges and at least
$m-a$ free slots in the second layer.

For $D(17)$ use $r=11$, $a=4$, $d=9$. The premise is S11, the
SAT-free sparse-start result used for $D(13)$. Then every restriction
admitting a $(4,4)$ schedule puts the following requirements on the
**same** original fourth matching $M$.

- $M$ must have exactly five real–real edges under the restriction.
  Otherwise the matching itself fits in a third layer of size four.
- For each two-layer schedule with $q=3$, $M$ has no edge inside the set of
  real cut wires idle in the second layer. Such an edge could move earlier.
- If $q\le2$ for any schedule, the prefix is excluded regardless of $M$.
- If $p<4$, $M$ has no edge between two real tracks idle in both earlier
  layers. Such an edge could move into the first layer.

In the edge conditions, idle **tracks** are mapped back to their physical
cut wires before taking the union of the forbidden edges. An edge between
two sentinels uses one gate of the original matching and contributes zero
real–real gates. Thus if $|M|=s$, at most $s-5$ edges of $M$ can meet each
sentinel landing set.

### Twelve channels: an independent set of seven

Representative 11 of the $(12,3)$ file is

```
34 56 78 | 01 23 46 | (3,5) (4,9) (10,11)
```

Put $+\infty$ on input 3. It lands on cut wire 6. In track labels the
retained layers are `56 78 | 01 24 | (4,5) (6,9) (10,11)`. Put tracks
`56` and `24` in the first rescheduled layer, and `(4,5)` and `(6,9)` in
the second. The three isolated gates `(0,1)`, `(7,8)`, `(10,11)` can be
split with any one in the second layer and the other two in the first.
In every schedule the second layer uses the physical cut wires
$\{3,4,5,9\}$ together with the endpoints of the chosen gate.

Write $I=\{0,1,2,7,8,10,11\}$. Every pair of wires in $I$ is idle in the
second layer for at least one of these three schedules. Therefore no edge
of the residual fourth matching can lie inside $I$. There are only four
real cut wires outside $I$, so at most four residual edges are possible.
The five-edge requirement excludes the prefix.

### Thirteen channels: a cycle of sentinel landing pairs

At width $2m+3$, suppose a family of restrictions to $2m+1$ reals forces
$m$ real–real gates in the same next matching. Let $G$ be the graph of
their two-sentinel landing pairs.

- A matching of size $m$ would have to leave every vertex of $G$ idle.
  It has only three idle wires.
- A matching of size $m+1$ has one idle wire $v$. Every edge of $G$ missing
  $v$ must itself be in the matching. Both its endpoints are used, and two
  distinct gates incident to them would leave fewer than $m$ real gates.

Consequently, a four-cycle in $G$ suffices. It uses four vertices, and
deleting any one wire leaves two adjacent edges of the cycle.

For representative 1 of the $(13,4)$ file, the original prefix is

```
23 45 78 (9,10) | 01 26 (3,11) (4,12) | 03 18 56 79
```

Use inputs 0 and 2 for the two sentinels. The following are schedules in
real-track labels, with `-` and `+` denoting the sentinel signs.

| Signs on 0, 2 | Cut wires | First layer | Second layer |
| --- | --- | --- | --- |
| `--` | $\{0,2\}$ | `45 78 (9,10) (3,11)` | `(4,12) 18 56 79` |
| `-+` | $\{0,11\}$ | `45 78 (9,10) 36` | `(4,12) 18 56 79` |
| `+-` | $\{2,8\}$ | `45 78 (9,10) (3,11)` | `(4,12) 13 56 79` |
| `++` | $\{8,11\}$ | `45 78 (9,10) 36` | `(4,12) (1,11) 56 79` |

The landing pairs form the cycle $0,2,8,11,0$. S11 supplies the five-gate
premise, and the cycle excludes the prefix by hand.

### Replay on the saved families

The screen tries every placement and sign of the sentinels and every
two-layer schedule of the retained prefix. It enumerates arbitrary fourth
matchings subject to the resulting necessary conditions, branching on the
least remaining wire's partner or leaving it idle. A successful matching
in this test is only a witness to the necessary conditions. The census
uses the representatives in [the existing D(17) descent](efficient-prefixes.md#10-d17-the-same-strategy-probe).

| Family | Representatives | Excluded | Matching survives | No two-layer schedule |
| --- | ---: | ---: | ---: | ---: |
| Exceptional-only $(12,3)$ classes | 787 | 51 | 541 | 195 |
| Exceptional-only $(13,4)$ classes | 6,238 | 2,985 | 2,639 | 614 |
| $(14,5)$, exceptional children of case 0 | 36 | 0 | 0 | 36 |

The fourth-layer rule gives no exclusions for the tested diamond starts
at width 14. The lower bounds for the three upper sparse-start statements
in the descent remain open by this route.

### The four SAT leaves logged for the base statement

The earlier proof of $\mathrm{SS}(11,9,2,3)$ records four needed SAT facts
in its [checker log](logs/descent_chain_t11_check.log). The four child
prefixes are listed in the [descent log](logs/descent_chain_t11.log), with
first- and second-layer labels defined by the [cover file](results/l2classes_11_2.json)
and the ordering in [the case driver](ss_cases.py). They admit the following
hand replacements, using the checked SAT-free H9 and S11 premises.

In case 0, the three children have first two layers `34 67 | 01 25`.
Their third layers are `02 89`, `04 89`, and `08 (9,10)`. Fuse the
disjoint first two layers into a four-gate matching. The third layer then
has two gates in the second slot. With $r=11$, $a=4$, and $q=2$, the
fourth layer always absorbs, contradicting S11 in a depth-nine sorter.

In case 1, the child is `34 67 | 01 23 | 34 58`. Fix inputs 0 and 2 to
sentinels. The signs on input 0 choose cut wire 0 or 1. A negative
sentinel on 2 stays there and makes the second `34` redundant. A positive
sentinel moves through wire 3 to wire 4 and removes the second `34` from
the real comparisons. In each case the real gates in the first three
layers are the disjoint track pairs `34 67 58`, so they fit in one layer.
If the fourth layer had at most three real gates, the residual would sort
nine reals in depth seven with a $(3,3)$ start, contrary to H9. Thus all
four restrictions require four real gates. Their landing pairs form the
cycle $0,2,1,4,0$, so the odd-width landing-pair lemma with $m=4$ gives
the contradiction.

These arguments replace the four logged SAT leaves. The earlier prover
derivation for the rest of the base statement has not been rebuilt with
these substitutions.

## 3. Larger widths

There is a corresponding even-width landing-pair obstruction. At width
$2m+2$, suppose restrictions to $2m$ reals force a perfect residual
matching of $m$ gates. Two distinct landing pairs sharing one wire suffice
for a contradiction. An original matching of size $m$ has only two idle
wires and would have to leave all three landing wires idle. An original
matching of size $m+1$ has no idle wires and would have to contain both
overlapping pairs. For example, at width 18 this is a conditional test
using $\mathrm{SS}(16,9,7,3)$ and two schedules of the first three layers
with capacities $(7,7)$. The sparse-start premise would force eight
real–real gates in layer four. That premise is open in the branch, so this
application does not establish a D(18) exclusion.

A separate necessary condition at width 18 uses only the published
$D(17)\ge10$. For each one-sentinel restriction, assign each retained real
gate the earliest layer respecting shared-track dependencies. Mark the
cut wires holding a track of a gate assigned to layer 3. A depth-ten
18-channel sorter must have a real–real fourth gate touching a marked
wire, for **every** restriction. Otherwise all retained gates in the
first four layers have earliest layer at most 3. Scheduling them there
and appending the six-layer residual suffix would sort 17 reals in nine
layers. This condition applies to any four-layer window, computing track
labels from the sentinel positions at the start of that window and using
only dependencies inside it. Its published premise is the depth-optimality
result of [Codish et al.](https://arxiv.org/abs/1507.01428).

The replay compresses the whole restricted prefix by earliest scheduling.
None of the 205 saved four- and five-layer prefixes from the Green-filter,
halves, and beam families gains a layer under this screen.

## Reproduction

From `thin-layers/` run the following with Python 3.10 or later. The D(17)
and D(18) commands include excluded representative indices, zero-based in
each source file.

```sh
python3 hand/prefix_compression.py d13
python3 hand/prefix_compression.py d17
python3 hand/prefix_compression.py d18
```
