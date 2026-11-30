# The two-run merger depth bound and signed connectivity

Merging two nonempty sorted runs of total length $r$ takes at
least $\lceil\log_2 r\rceil$ layers.

## First comparison in a two-run merger

Write the two runs as $a_0<\cdots<a_{m-1}$ and
$b_0<\cdots<b_{n-1}$. Use zero-based final ranks.
For a first-layer comparison between $a_i$ and $b_j$,
the two attainable rank intervals are

| Output | Least rank | Greatest rank |
| --- | ---: | ---: |
| Minimum | $\min(i,j)$ | $i+j$ |
| Maximum | $i+j+1$ | $\max(i+n,j+m)$ |

For the minimum, list the first $i$ entries of $A$ and first
$j$ entries of $B$ before either compared entry to attain
$i+j$. Starting with either run attains the lower endpoint.
The same arrangement, with the two compared entries next,
attains $i+j+1$ for the maximum. Placing a whole run before
the compared entry of the other run attains the upper endpoint.
The intervening ranks are attained by the
[adjacent-rank interleaving argument](merger711-hand-reduction.md#rank-intervals-and-two-layers-of-routing).

Suppose $d$ layers suffice and put $t=2^{d-1}$. Each of the
two intervals must have length at most $t$. In particular,
an entry $a_i$ can be used in the first layer only if
$m-t\le i\le t-1$.

If $m+n>2t$, choose the names so $m>t$. Every $b_j$ can finish
in $m+1$ positions, so leaving it idle in the first layer
would exceed the $t$ positions reachable in the remaining
$d-1$ layers. Comparisons within either run are redundant.
Thus all $n$ entries of $B$ need distinct first-layer partners
in $A$. There are at most $\max(0,2t-m)<n$ eligible positions.

## Connectivity before the end

Take a signed restriction with $r$ arbitrary reals and $d$
layers left. If its retained interaction graph has more than
one component, partition the components into two nonempty
groups. Use the [component transfer](three-component-obstruction.md#seven-merger-shapes-suffice)
to relabel the tracks and untangle within the groups. The
prefix fixes every input already sorted inside both groups,
so the last $d$ layers must merge two sorted runs of total
length $r$. It follows that **if $r>2^d$, the retained
interaction graph must be connected**.

For a proposed depth-ten sorter on 18 wires, this applies to
the full prefix and every one-sentinel restriction at cut six.
At cut seven it applies to all signed restrictions with at
least nine reals. When a cut before the next matching has
$c$ components, that matching must supply at least $c-1$
cross-component comparisons to meet the connectivity rule.

The rank argument also gives a requirement at cut five.
If a pair is separated from the other sixteen wires, the
prefix image contains a $16+2$ merger family. Each value
in the pair can finish in seventeen positions. The four
layers following layer six can reach only sixteen positions,
so both pair wires must compare outside the pair in layer six.

The same rank-capacity argument gives a [uniform three-run
bound](merger-rank-capacity.md) at $2^d-1$ and $2^d$ reals.
In a depth-ten sorter on eighteen wires it requires every
15- and 16-real restriction to have at most two components at
cut six.

The [replay](two_run_connectivity.py) checks the rank intervals
on nine two-run families and tests the connectivity condition
on the known eleven-layer sorter on eighteen wires. The
rank and component arguments use no computational premise.

```sh
python3 d18-search/two_run_connectivity.py
```
