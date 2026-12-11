# Restoring an extreme wire to a sorter

The depth bound $D(17)=10$ forces a deletion from any ten-layer
18-wire sorter to leave a depth-ten 17-wire sorter. The reverse
question is whether those ten layers have room to restore the deleted
wire. This gives an obstruction on an entire comparator order, before
choosing a schedule, a wide prefix, or any comparisons involving the
extra wire. [The lower bound on $D(17)$](https://arxiv.org/abs/1501.06946)

## Which restorations the obstruction covers

Fix an $n$-wire sorter $B$ and preserve the order of its comparisons on
each wire. Comparisons on disjoint wires may be rescheduled. Add one
wire $r$ and let each new comparator send the larger value to $r$.
This is the full inverse of deleting a maximum along a specified track,
for the resulting ordinary comparator order. To see this, follow the
maximum through a wider network and keep its track named $r$. At each
comparison with that track, send the minimum to the ordinary track.
Ordinary comparators may have reversed orientations after this
renaming. Untangle them by swapping ordinary track names past each
reversed comparator, using the same swaps in the wider network. The
output order is fixed and the input permutation preserves the sorting
property. Reflecting wires and complementing values handles deletion
of a minimum.

For an ordinary wire gap $e$ between successive gates $p$ and $q$,
write $E(p)$ for the earliest layer of $p$ and $L(q)$ for the latest
layer of $q$ allowed by the ordinary gate order and the target depth.
The new comparator can use that gap only in
$[E(p)+1,L(q)-1]$. At the beginning or end of a wire the missing
endpoint imposes only the corresponding depth limit.

## A single output rank can forbid restoration

Take a nonzero Boolean input $x$ of weight $k$ on the ordinary wires
and start $r$ at zero. Until $r$ captures its first one, the ordinary
values follow $B$. That first capture clears one occupied gap of
$B$. Afterward the new comparators leave the ordinary wires alone.
The ordinary output must now be the sorted vector of weight $k-1$.

Clearing a one can only decrease the output coordinatewise, and the
ordinary network conserves weight. Therefore exactly one of the
original $k$ output ones goes to zero. The capture is safe exactly
when that bit is the lowest occupied output rank $n-k$, using
zero-based indices. **If this rank cannot be cleared by erasing a
one at any gap with a legal time window, this one input rules out
every restoration.** The possible gaps depend on the order of the
ordinary gates and the target depth. The value and effect of an
erasure at a gap are invariant under rescheduling incomparable
ordinary gates.

The single-rank check uses one pass through $B$. At each wire, keep
the set of occupied gaps whose individual erasure would clear its
current value. Record an available gap when its wire holds a one.
When both inputs of a comparator are ones, the minimum propagates
the union of their sets and the maximum propagates their
intersection. With one input one, the maximum propagates that
input's set. Zero outputs have empty sets. Induction through the
gates gives exactly the clearable sites at the chosen output rank,
including when effects from the same site reach both comparator
inputs.

## Combining inputs and schedules

For any collection of input words, let $H_e$ be the words that
put a one in gap $e$ and $B_e\subseteq H_e$ the words for which
clearing that one leaves an inversion. If earlier new comparators
have captured the set $U$ of words, the next comparator in gap $e$
is safe precisely when $B_e\subseteq U$, and then the captured set
becomes $U\cup H_e$. A word whose first capture is unsafe can never
be repaired by later new comparators. A full restoration must
capture all nonzero words. Inputs with $r=1$ throughout already
sort because $B$ sorts.

The forward sieve keeps a gap at a time only if every word in
$B_e$ could be captured by some earlier retained slot compatible
with it. Compatibility uses the longest ordinary gate path
between the two slots and rejects any reversed dependency. This
permits several earlier slots to contribute even if they could
never all occur in one schedule. Induction on time shows that
every actual safe schedule survives. A missing word in the final
union certifies exclusion. A single-rank obstruction is the
one-word instance of this sieve.

When the sieve leaves every word covered, an exact search uses
the current layer, the set of completed ordinary gates, and $U$.
Ordinary comparisons ready at the same time have disjoint wires.
Each transition schedules a subset of them and at most one new
comparison on an idle wire. A history whose captured words are
contained in those of another history at the same layer and
ordinary gate set can be dropped. Every safe continuation of the
first history is safe from the second and captures at least the
same words. This is also why a new comparison that adds no
captured words may be skipped. Every positive result is checked
directly on the wider Boolean cube. A state limit leaves the
question open. [Checker](extreme_wire_lift.py)

## Controls at widths 13, 16, and 17

Two width-17 depth-ten gate orders fail restoration of either
extreme at depth ten. For both orders in both orientations, the
same eight-one input (bit mask `43820`, with ones on wires
`2, 3, 5, 8, 9, 11, 13, 15`) has no usable gap that can clear
output rank 9. For a minimum restoration the word is applied in
reflected and complemented coordinates. This eliminates every
ordinary gate schedule for these two orders. The first order is
the repository's [17-wire control](../thin-layers/results/controls/sorter17_depth10.json).
The second is the [74-comparison network file](results/dobbelaere17-74-10.json).
[Published network](https://bertdobbelaere.github.io/sorting_networks.html#N17L74D10)

~~~sh
export PYTHONPATH=d18-search:thin-layers:thin-layers/hand
for network in thin-layers/results/controls/sorter17_depth10.json \
               d18-search/results/dobbelaere17-74-10.json; do
  python3 d18-search/extreme_wire_lift.py "$network" --depth 10 --inputs 43820
  python3 d18-search/extreme_wire_lift.py "$network" --depth 10 --inputs 43820 --dual
done
~~~

The same method excludes a depth-nine restoration of the repository's
13-wire control in either orientation, with one-word certificates
`3` and `19`, respectively. Since $D(14)=9$, other 13-wire residual
orders can admit restoration.

For the [nine-layer Green 16-wire order](../thin-layers/hand/g16_d9_network.json),
every input has a safe gap at target depth ten and the sieve retains
full coverage. The exact search excludes restoration in both
orientations, with a peak of 4,328 states in each search. This also
excludes the Green order as a two-deletion residual of any
ten-layer 18-wire sorter. A deletion chain producing that order would
have to pass through a ten-layer restoration to width 17.

As a positive control, deleting the maximum starting at wire 0 from
the [18-wire depth-eleven network](results/dobbelaere18-78-11.json)
and running exact restoration at depth eleven recovers a verified
18-wire sorter. An independent enumeration of schedules agrees with
the exact search on 228 small input cases at widths two through four.

## Leaving the suffix and some preparation gates free

Fix an ordinary prefix specified by its scheduled layers and leave
the full augmented suffix free. At each prefix layer the extra wire
may be idle or compare with any ordinary idle wire. The state at a
cut is the whole Boolean image on the augmented width, including
both initial values of the extra wire. If two reachable images
satisfy $X\subseteq Y$, retain $X$. Every shared sequence of later
layer choices preserves inclusion, so a sorter for the descendant
of $Y$ would also sort the descendant of $X$. The retained images
form the inclusion-minimal frontier, and the checker keeps an
actual prefix for each. The same rule applies within an optional
ordinary layer. Choose the extra-wire comparison first, then
include or skip each template comparison disjoint from it. These
comparisons commute, so the resulting trace still occupies one layer.

At odd ordinary width $n$, a first template of $(n-1)/2$ pairs
also allows a cheaper saturation argument. Suppose the ordinary
first layer uses any subset of the template. Add all omitted pairs
disjoint from the extra-wire comparison. This preserves sorting
because additional disjoint first-layer comparisons can be
applied to the input before the original sorter. If the extra wire
contacts one endpoint of a template pair, join the other endpoint
to the template's idle wire. Otherwise pair the idle wire with
the extra wire, adding this comparison if necessary. This covers
every original first layer by one of $n$ perfect first layers.
The added comparisons leave the following scheduled layers intact.

With five layers left, these reductions rule out an 18-wire
depth-ten sorter extending either control's ordinary layers 3–5
when the ordinary first and second layers are any submatchings of
their respective templates. Both extreme orientations are covered.
The five-layer suffix is unrestricted. The proofs use the existing
common-final-matching constraints on two and three layers of rank
activities. [Rank activity proofs](three-layer-endings.md#rank-constraints-before-choosing-the-first-matching)

| Ordinary control | Orientation | Minimal images | Excluded by two-layer rank activities | Excluded by three-layer rank activities |
| --- | --- | ---: | ---: | ---: |
| Repository control | Maximum | 480 | 377 | 103 |
| Repository control | Minimum | 608 | 546 | 62 |
| Dobbelaere | Maximum | 1,081 | 821 | 260 |
| Dobbelaere | Minimum | 452 | 357 | 95 |

The checker agrees with an independent enumeration of every
allowed comparison path on 180 small fixed and 344 small optional
prefix configurations. Starting from the first eight ordinary
layers left by deleting a maximum from the known eleven-layer
sorter, it also recovers a verified depth-eleven sorter.
[Prefix image checker](extreme_wire_prefix.py)

~~~sh
export PYTHONPATH=d18-search:thin-layers:thin-layers/hand
for network in thin-layers/results/controls/sorter17_depth10.json \
               d18-search/results/dobbelaere17-74-10.json; do
  python3 d18-search/extreme_wire_prefix.py "$network" \
    --cut 5 --depth 10 --three-activity --saturate-first --optional 2
  python3 d18-search/extreme_wire_prefix.py "$network" \
    --cut 5 --depth 10 --three-activity --saturate-first --optional 2 --dual
done
~~~

## Leaving an arbitrary matching inside the network

Use both augmented inputs for each ordinary word of weight $k$,
with the extra bit zero in one and one in the other. After every
layer the two rows remain comparable and differ on exactly one
wire. At the sorted output their difference must be at rank $n-k$.
Encode several of these paired runs together, as one Boolean column
per wire. Propagate their possible states from the prefix and invert
their sorted targets through the suffix, using the same extra-wire
comparison for all rows of each fixed layer.

For a proposed input and output of the unspecified layer, any wire
that changes must either only lose ones or only gain ones. A changing
comparator joins a losing wire $a$ to a gaining wire $b>a$, and both
specified output columns must equal the AND and OR of the input
columns. These are exactly the edges of a bipartite graph. A matching
covering all changed wires exists if and only if the layer can realize
the proposed transformation. Unchanged wires can be left idle because
a comparator that changes any row changes that row at both endpoints.
This check treats all possible ordinary comparisons and extra-wire
contacts in the unspecified layer together.

An additional free final layer can be restricted to adjacent pairs.
Only pairs across the two target thresholds of some probe can change
a probe row. A free penultimate layer can likewise be restricted to
span three. This uses the standard ending normal form after deleting
redundant gates in the free layers. Inverting fixed and free layers
is safe to prune by the fact that one bits move only toward higher
wires. At the layer to be joined, each paired probe also has to be
individually compatible with some forward state. The final join then
requires a common forward state and a common matching for all probes.
[Ending normal form](https://arxiv.org/abs/1411.6408) · [Matching checker](extreme_wire_hole.py)

For example, the words `4094, 8958, 43820, 1725` rule out
every restoration of the repository control with layer seven and
the final layer free. Its 16 forward and 1,200 backward probe
states have no common matching. Exhaustive small-case enumeration
agrees with the checker on 3,816 one-layer-hole checks, 368 with
the last layer also free, and 1,324 with the last two layers free.

~~~sh
PYTHONPATH=d18-search python3 d18-search/extreme_wire_hole.py \
  thin-layers/results/controls/sorter17_depth10.json \
  --hole 7 --free-tail 1 --inputs 4094 8958 43820 1725
~~~

For $D(18)$ this gives a necessary condition on every admissible
17-wire deletion. A full proof needs a structural reason all possible
residual orders fail the rank or compatibility conditions, or an
exhaustive description of the orders that need testing. The two
control families give no coverage fraction for that obligation.

## Restoring an isolated first pair through a common order

An isolated first pair on seventeen wires leaves a fifteen-wire
sorter of depth at most ten when its low and high inputs are fixed
to signed infinities. The [two-layer descent](proof-reuse-review.md#descending-a-nonperfect-second-layer-to-an-isolated-pair)
reaches this situation from 298 D(18) starts. Fix the ordinary
fifteen-wire comparator order after the deletion. The following
test decides whether this order can restore the pair with neither
port comparing outside the pair until at least layer three.

Follow both extreme tracks through the original comparisons and
keep their names fixed. A contact with the low track sends the
smaller value there, and a contact with the high track sends the
larger value there. Untangle the ordinary comparators by transporting
each exchanged ordinary label through the rest of the network.
This preserves gate times. An increasing input fixes the untangled
ordinary network, so the final permutation of the ordinary ranks
must be the identity. Conversely, an extension of this order with
the two added wires at the ends gives a standard sorter if it sorts
all binary inputs.

The first comparison puts the added bits in one of the states
`00`, `01` or `11`. They remain ordered because only smaller values
move to the low track and only larger values move to the high track.
A later comparison between these two tracks has no effect.

* On `01`, both added wires are inert and the ordinary sorter runs
  unchanged.
* On `00`, the low wire is inert. The high wire must capture a one
  whenever an ordinary input has one. The first capture must clear
  its lowest occupied ordinary rank.
* On `11`, the high wire is inert. The low wire must capture a zero
  whenever any ordinary input bit is zero. The first capture must
  clear the highest ordinary zero rank to one. Reflection and
  complementation give the same test as for the high wire.

Thus the two sets of captures can be computed separately, but must
share one ordinary schedule. Each chosen contact has a fixed time
and a gap between two ordinary gates on its track. Two simultaneous
contacts must use different ordinary tracks and different added
wires. Between fixed contact times it suffices to require all the
ordinary gate path lengths. To see sufficiency, schedule each
ordinary gate at its earliest time consistent with its predecessors
and with the contacts preceding it. Any missed contact deadline
would give a path from the start or from another fixed contact
that violates one of the checked bounds. A conflict with the end
of the schedule gives the symmetric bound.

A pair of ordinary inputs gives a short obstruction when none of
the possible first safe contacts for the low input is compatible
with any first safe contact for the high input. More generally, the
search keeps the covered words for each sign and the still-compatible
slots. It tries the two contacts or idleness at each layer. To prune,
it propagates an optimistic capture set for each sign through all
remaining times, allowing every individually safe contact at a time
even if these contacts cannot be scheduled together. Missing a word
in this relaxation proves that the current choices cannot be extended.
If a search limit is hit, the order stays open.

The replay excludes all 76 normalized opposite-extreme deletions
of each of the two saved depth-ten seventeen-wire controls. It also
excludes all 16 singleton deletions of the Green sixteen-wire order,
using at most 33 shared search states per deletion. The small control
`01 | 12 | 01` can be restored in depth four with either single
addition and first contact at layer two. Both additions together
fail on a pair of input words because their first safe contacts
are incompatible. An independent direct enumeration agrees with
the paired test on 56 small cases. The positive control recovers
a depth-eleven eighteen-wire sorter with an isolated first pair
and verifies all its binary inputs.

These results constrain specific ordinary orders. The 298-start
exclusion still requires a reason that all possible fifteen-wire
orders from those starts fail the paired test.
[Paired checker](isolated_pair_lift.py) · [Control replay](check_isolated_pair_lift.py)

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/check_isolated_pair_lift.py
~~~
