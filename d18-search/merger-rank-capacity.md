# Three-run mergers just below and at a power of two

For every integer $d\ge2$, merging three or more nonempty sorted
runs of total length $2^d-1$ or $2^d$ takes at least $d+1$
comparator layers. The proof uses the same rank-capacity inequality
for all run lengths.

## First-layer rank capacity

Let $r$ be the total length and $t=2^{d-1}$. After the first
layer, one wire can reach at most $t$ output positions. An entry
from a run of length $a$ can attain $r-a+1$ ranks at the input,
so it must be compared in the first layer if $a\le r-t$.

Suppose a first comparator joins entry $i$ of a run of length
$a$ to entry $j$ of a run of length $b$, with indices and ranks
starting at zero. Write $c=r-a-b$. Its minimum attains ranks
from $\min(i,j)$ through $i+j+c$. Its maximum attains ranks
from $i+j+1$ through $\max(i+r-a,j+r-b)$.
Put all other runs before both compared entries to attain the
greatest minimum rank, or after both to attain the least maximum
rank. The other two endpoints come from putting a whole run
first, or all but the chosen run first. Adjacent exchanges between
runs connect the interleavings and change an output rank by at
most one, giving all intermediate ranks.

Both intervals must have length at most $t$. In particular,
entry $i$ can compare with the run of length $b$ only if

$$
r-b-t\le i\le t-c-1.
$$

## The uniform obstruction

Write $r=2t-q$, where $q\in\{0,1\}$. If all runs have size
at most $r-t$, every wire needs a comparison. For $q=1$, the
total number of wires is odd. For $q=0$, the first entry of a
largest run needs another run of size at least $t$. The largest
run would then also have size at least $t$, leaving no room for
a third run.

Otherwise, a largest run $A$ has size at least $t$. Write $s$
for the sum of the other run lengths. Every entry outside $A$
must compare in the first layer. A comparison between two runs
outside $A$ would have $c\ge t$, making the minimum's rank
interval too long. All $s$ entries must therefore compare into
$A$.

The possible partner intervals in $A$ are nested as the other
run's length increases. Their union is the interval for the largest
other run, of length $b\le s-1$. Its size is at most
$\max(0,q-s+2b)$, even before clipping to $A$.
This is at most $s-1$. A matching needs $s$ distinct partners
and therefore cannot be the first layer.

At these same widths, if exactly two runs remain, every entry in
the shorter run must compare into the larger one. The common
eligible interval in the larger contains exactly $b$ positions
at $r=2^d$, where $b$ is the shorter length. All those positions
must be used. At $r=2^d-1$ there is at most one spare position.
For other widths, the same nested intervals give a Hall inequality
for each group of shorter runs with length at most $b$, whenever
the largest run has length at least $t$.

## Consequences for sorting prefixes

Fix signed infinities outside the real wires and track the
components of the retained real comparisons. The cut image contains
the product of independently sorted runs from those components
by the [component transfer](three-component-obstruction.md#seven-merger-shapes-suffice).
Consequently, at cut six of a depth-ten sorter on 18 wires,
**every restriction to 15 or 16 real wires must have at most two
components**. This strengthens the existing [connectivity rule
for 17 and 18 reals](two-run-connectivity.md) by covering two and
three deleted wires. With one layer to go before the cut, a
restriction with $k$ components requires at least $k-2$
comparisons between different components in that layer.

[The checker](merger_rank_capacity.py) computes these requirements
from the signed track components before choosing the next matching.
It normalizes the first-layer sentinel placements because exchanging
the two inputs of a first-layer comparator preserves its output
image up to renaming the real inputs. The same rule applies at any
width and with any $d\ge2$ remaining.

The nine saved six-layer prefixes in the component controls,
including the three alternate sixth layers, are connected under
all 7,140 restrictions to 15 or 16 reals. The known eleven-layer
sorter also passes those restrictions at cut seven with four
layers left. With three layers left, the same seven-layer prefix
would pass nine-real connectivity on all 710,828 normalized
placements and fail the seven-real test. Put low sentinels on wires
0, 1, 2, 6, and 10 and high sentinels on wires 8, 9, 11, 13,
16, and 17. The components at cut seven are the singletons
on wires 8 and 9 and the five-wire component
\(\{3,4,7,10,13\}\). The rule has yet to exclude a two-layer D18
start.

The following control is connected under all 37 restrictions
with zero or one sentinel. Fixing wire 0 low and wire 17 high
leaves three components of sizes 5, 5, and 6, so this prefix
needs at least five more layers.

~~~text
0–5  1–4  2–3  6–8   7–17  9–10  11–15  12–16  13–14
0–10 2–4  3–5  6–8   7–9   11–13 14–17  15–16
0–13 1–4  2–17 3–5   6–7   8–10  11–16  14–15
0–5  1–2  3–4  6–10  7–9   8–17  11–16  12–13  14–15
0–6  1–3  2–5  7–8   9–10  11–16 13–17  14–15
0–12 1–3  2–5  4–17  7–10  8–9   11–14  15–16
~~~
