# Sparse nine-real restrictions and fourth-layer deadlines

These rules shorten the checked proof of $D(13)\ge9$ and extend the
[fourth-layer reduction](prefix-compression.md) in the descent for $D(17)$.
Their inputs are the small-width statements in the existing proof store.
The replays use explicit schedules, signed restrictions, and matchings.

## 1. Transfer at the same depth

The checked statement $\mathrm{SS}(9,8,2,3)$ excludes eight-layer sorters
on nine channels whose first three layers each have at most two gates.
Take a three-layer prefix of a putative depth-eight sorter. Fix enough
inputs to signed infinities to leave nine reals. If the retained gates
can be scheduled with capacities $(2,2,2)$, the five original suffix
layers would give the forbidden nine-real sorter.

To check a schedule, keep the order of every pair of retained gates
sharing a track. Any two schedules respecting these orders differ only
by commutations of disjoint gates. One proof is to move the first gate
of the new schedule to the front, past gates independent of it, and
repeat. This argument works for any number of slots and for generalized
orientations. As in the [sentinel descent](README.md#2-two-standard-facts),
untangling preserves the resulting layer sizes.

For example, ten-channel representative 1 has prefix
`23 45 67 | 02 35 46 | 07 13 24`. Put $-\infty$ on input 2. In track
labels the retained layers are `45 67 | 35 46 | 13 04`, which already
have the required sizes. This representative was outside the earlier
two-slot H9 screen.

Two of the 216 direct eleven-channel representatives have the same
certificate. The pairs below are in real-track labels.

| Representative | Inputs fixed | Retained layers |
| --- | --- | --- |
| 186 | $-1,-3$ | `67 89` / `(5,10) 79` / `(2,10) 47` |
| 214 | $-1,+3$ | `67 89` / `68 79` / `(2,8) (5,10)` |

The same-depth rule covers **4,203 of the 4,561** ten-channel token
representatives. This includes all 2,210 reached by the earlier H9
screen, plus 1,993 more.

## 2. Fourth-layer deadlines

Fix a signed restriction and a schedule of its first three layers in
$k$ slots with specified capacities. Let $b_j$ be the spare capacity in
slot $j$. For each retained fourth-layer edge $e$, let $r(e)$ be one plus
the latest slot using either of its real tracks, with an unused track
having last use zero. Since the fourth layer is a matching, the retained
edges are independent on the real tracks. Each can go into any slot from
$r(e)$ onward.

**Deadline lemma.** The fourth layer fits into that fixed schedule if and
only if for every $j=1,\ldots,k+1$,

$$\#\{e:r(e)\ge j\}\le \sum_{i=j}^k b_i.$$

Necessity follows because each of the counted edges can only use those
slots. For sufficiency, assign edges in decreasing order of release slot,
placing each in a free slot at or after its release. At the first failed
placement, all slots in the relevant suffix would already be occupied by
edges with releases in that suffix. Including the failed edge would
violate its inequality. The $j=k+1$ constraint excludes any release beyond
the allotted slots.

To form the retained edges at the fourth layer, discard gates touching a
sentinel. A real edge for which the cut functions are pointwise ordered
can also be removed. In the already ordered direction it is redundant.
In the opposite direction it is a fixed swap, so carry its track
permutation into the suffix. Orderedness can be checked on binary inputs
because any reversed real pair would violate a threshold instance. The
fourth layer is disjoint, so these removals are independent of the other
fourth edges. Both orientations of pointwise order matter in a signed
restriction.

### Application to D(13)

By absorbing an entire fourth matching into three slots, a depth-eight
completion would give a seven-layer residual sorter. Two slots would
reduce the depth to six. The replay uses these forbidden schedules.

| Reals | Capacities | Premise |
| ---: | --- | --- |
| 10 | $(5,5)$ | $D(10)\ge7$ |
| 10 | $(4,4,5)$ | $\mathrm{SS}(10,7,4,2)$ |
| 9 | $(3,3,4)$ or $(2,4,4)$ | [H9 and its first-layer refinement](../d18-search/d17_feedback_round10_order.md#2-a-seven-layer-nine-real-sorter-starts-with-at-least-three-gates) |
| 8 | $(2,2,2)$ | $\mathrm{SS}(8,7,2,3)$ |

For $\mathrm{SS}(10,7,4,2)$, fill the first layer to four gates. If
the second has four gates, at least one of the first layer's eight
sentinel landings meets it because only two wires are idle. If the
second layer is sparser, any first-layer sentinel suffices. The
nine-real restriction has at most three gates in each of the first two
layers, contrary to H9.

## 3. Landing transversals for D(17)

Use $\mathrm{SS}(9,8,2,3)$ again, now for a depth-nine completion.
Suppose a restriction to nine reals fits the first three layers into two
slots of capacity two. A fourth matching with at most two retained
edges would fit in a third slot. Therefore it needs at least three.
If there is at most one gate in the second slot, a fourth matching of
three retained edges also fits. One edge must avoid the at most two busy
tracks of the second slot. Move that edge into the second slot and
leave two in the third. In this case the fourth matching needs four
retained edges. If the second slot is empty, every matching of up to
four real edges splits between slots two and three.

The same original fourth matching has to meet these bounds for every
selected restriction. The following lemma generalizes the earlier
four-cycle certificate, and applies even when the restrictions use
different sentinel inputs.

**Transversal lemma.** Suppose $k$ sentinels on $n$ wires can land in all
transversals of $k$ disjoint pairs of wires. A fixed fourth matching has
at most $\lfloor n/2\rfloor-k$ real edges in at least one of those
restrictions.

Let the matching have $s$ gates and $\delta=n-2s$ idle wires. Construct the
bipartite graph from landing pairs to matching gates, joined when a pair
contains an endpoint of a gate. For any $j$ pairs, their $2j$ wires include
at least $2j-\delta$ used wires. They meet at least
$j-\lfloor\delta/2\rfloor$ gates. By Hall's deficiency bound one can
assign distinct gates to at least $k-\lfloor\delta/2\rfloor$ pairs,
provided this number is positive. In each assigned pair choose an
endpoint of its assigned gate, and complete the transversal arbitrarily.
It hits at least the assigned number of gates and leaves at most
$s-k+\lfloor\delta/2\rfloor=\lfloor n/2\rfloor-k$ real edges. If the
assignment bound is nonpositive, the original $s$ already meets the
conclusion.

For representative 688 at $(12,3)$ the prefix is
`34 56 78 | 03 15 27 | 34 56 78`. Give inputs 0, 1 and 2 all eight
sign assignments. A negative sentinel stays on its input wire. The
corresponding positive sentinel moves first through the low end of its
pair and then to the high end. The landing pairs are $(0,4)$, $(1,6)$
and $(2,8)$. The real comparisons are `34 56 78` in track labels under
every restriction. In a negative branch the second comparison on that
pair is redundant, and in a positive branch it meets the sentinel.
These three comparisons schedule in slots of sizes $(2,1)$, so every
restriction requires four retained fourth edges. The transversal lemma
gives an assignment with at most $6-3=3$ real edges and excludes the
prefix. The earlier eleven-real rule left this representative open.

## 4. Replay results

The fourth-layer test enumerates matchings and applies the proved
conditions to each. Counts refer to the saved representative files and
use their existing class links. A surviving matching still has to meet
all sorting requirements of the remaining layers.

| Target family | Representatives | Excluded by the rules here | Remain |
| --- | ---: | ---: | ---: |
| D(13), ten-channel token representatives | 4,561 | 4,203 | 358 |
| D(13), direct eleven-channel representatives | 216 | 2 | 214 |
| D(17), exceptional-only $(12,3)$ | 787 | 737 | 50 |
| D(17), exceptional-only $(13,4)$ | 6,238 | 4,232 | 2,006 |

For D(13), the 4,203 ten-channel exclusions replace the direct token
searches using the earlier nine-real bound and rescheduling. They account
for 289,326 eleven-channel classes via the recorded residual links. The
fourth-layer screen removes 1,929,706 of the 2,856,012 normalized
fourth matchings over the 214 direct representatives that survive the
same-depth transfer. At least one fourth matching survives for each of
the 358 ten-channel and 214 direct eleven-channel cases.

For D(17), the old fourth-layer rule closed 51 and 2,985 at the two
widths, respectively. The new cardinality and transversal tests close
733 and 4,232, including every old exclusion. The deadline test closes
four more at $(12,3)$ and was not run across the full $(13,4)$ family.
The eight sign choices of the hand example are a special instance of the
landing certificates. The replay finds 43 such nine-real transversal
exclusions at width 12, and at width 13 it finds 173 nine-real and 2,275
eleven-real transversal exclusions. The tally assigns each prefix to the
first rule that excludes it.

With 256 signed restrictions per target, the deadline test reduced the
fourth matchings of each of the first four $(14,5)$ diamond representatives.
It retains 55,164, 47,594, 54,746 and 22,570 fourth matchings respectively.
It excludes none of these four prefixes. The full $(14,5)$ family and the
remaining cases at both smaller widths still need additional arguments.

From `thin-layers/`, the replays run with the standard Python library. The
optional `--jobs` switch uses fork on platforms that support it.

```sh
python3 hand/late_layer_rules.py d13
python3 hand/late_layer_rules.py d17 --width 12 --deadlines
python3 hand/late_layer_rules.py d17 --width 13
python3 hand/late_layer_rules.py d17-diamonds
```
