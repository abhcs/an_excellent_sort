# Replacing independent components at both ends of a sorter

Restrict a proposed depth-\(d\) sorter to \(r\) arbitrary real inputs
by fixing signed infinities at the other inputs. At a cut after
\(t\) layers, let \(C\) range over the connected components of the
retained prefix on its logical real tracks. Write \(h(C)\) for the
dependency depth of its comparisons and \(U(m)\) for the depth of
any known sorter on \(m\) wires. Then

$$
D(r)\ \le\ d-t+\max_C\min\{h(C),U(|C|)\}.
$$

The maximum is over components of the same restriction. A long
dependency path in one component and a large number of inputs in
another can both be insufficient.

## Replacing a component

The signed restriction leaves generalized comparisons on logical
tracks and fixed wire routing, as in the [sentinel pruning
lemma](../depth-hand-proofs/README.md#1-four-elementary-tools).
Comparisons of different components are disjoint and can be
scheduled in parallel. Within a component, scheduling comparisons
on their wire dependencies takes \(h(C)\) layers.

Alternatively, untangle just that component's generalized
comparisons. This gives an ascending network followed by a
fixed permutation. Every sorted input to the ascending network
is fixed, so its reachable set contains all sorted vectors on
the component. Replace it with a sorter of depth \(U(|C|)\) and
keep the fixed output permutation. The new prefix image is
contained in the old prefix image. Its suffix therefore still
sorts. Taking the shorter construction separately for each
component proves the inequality.

The same bound holds at the output end. In an untangled
restricted sorter, each suffix component must deliver its own
multiset to its output wires in order. Sorting that component
with a smaller network gives the same output on every state
reaching the suffix. If disjoint initial and terminal segments
have shortened depths \(p\) and \(q\), and the intervening segment
has \(m\) layers, then \(D(r)\le p+m+q\). Replacing the initial
segment first preserves the domain on which the terminal
replacement must work.

## Applying the bound before choosing a layer

For each signed restriction let \(L(r)\) be a proved lower bound
on \(D(r)\). After layer \(t\), a single component must have
both dependency depth and sorting depth upper bound at least
\(L(r)-(d-t)\). To express the size condition before choosing
layer \(t\), add the sizes of the largest existing components
until they can reach the required size. If that takes \(k\)
components, layer \(t\) must contain at least \(k-1\)
cross-component comparisons.

For a depth-ten candidate on 18 wires, the full network and
every one-sentinel restriction need a component with at least
five wires and dependency depth at least four at cut four.
At cut five the same size is required with dependency depth
at least five. At cut six the thresholds are seven wires and
depth six. All 13- through 16-real restrictions also need a
component of at least five wires and depth at least four at
cut five.

The depth values through 17 are collected in the
[smaller-width proof notes](../sorting-networks-depth/results/depth-lower-bounds-small-n.md#1-notation).
Only upper bounds are used to replace components, so explicit
sorters suffice there. The [depth-seven ten-wire
network](https://bertdobbelaere.github.io/sorting_networks_extended.html#N10L31D7)
and [depth-eight twelve-wire
network](https://bertdobbelaere.github.io/sorting_networks_extended.html#N12L40D8)
supply the two even-width upper bounds used for later cuts.

The [checker](component_depth_bound.py) implements the prefix
bound and the next-layer crossing scopes. Its exact mode
reuses the existing functional removal of comparisons with
fixed order. The structural mode counts every retained
real-real comparison and so gives an upper bound on the
replacement depth. The crossing scopes were empty on 26
sampled D18 thirds when testing the following layer with 13
through 18 reals. This result identifies a limit of the size
condition on those particular frontiers.

## Separating control

On the following five-layer prefix, the four-wire component
has dependency depth five, while the fourteen-wire component
has depth four. Replacing the four-wire component with a
depth-three sorter makes the prefix fit in four layers.
Any depth-ten completion would give an eighteen-wire sorter
in nine layers and contradict \(D(17)\ge10\) by monotonicity.

~~~text
0–1  4–5  6–7  8–9  10–11 12–13 14–15 16–17
1–2  5–6  7–8  9–10 11–12 13–14 15–16
2–3  4–6  5–7  8–10 9–11  12–14 13–15 16–17
1–2  4–7  5–8  6–9  10–12 11–14 13–16 15–17
0–1
~~~
