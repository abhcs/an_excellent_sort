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

For $D(18)$ this gives a necessary condition on every admissible
17-wire deletion. A full proof needs a structural reason all possible
residual orders fail the rank or compatibility conditions, or an
exhaustive description of the orders that need testing. The two
known orders give no coverage fraction for that obligation.
