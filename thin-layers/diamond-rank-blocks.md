# Joint rank-block constraints for diamond starts

The four checked LRAT proofs for representatives 0–3 suggest tracking
several output ranks through the same matching. The rules below follow
directly from probe transport and last-layer normal form. They apply
to any reachable binary cut, including those of the other 32 diamond
starts in [the case list](hand/case0_exceptional.json).

## What recurs in the LRATs

Trace the parent identifiers from the final empty clause and map
input clauses to their binary cut states. Also count distinct learned
clauses in that trace with four negative gate literals, one for each
of layers 4–7. Each such clause excludes a simultaneous gate choice
at that stage of the proof.

| Representative | Input groups touched | Four-layer gate clauses | Wire span at most 5 | Clauses excluding two disjoint fourth-layer gates |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 544 / 545 | 433 | 231 | 14 |
| 1 | 573 / 573 | 96 | 80 | 1 |
| 2 | 588 / 601 | 106 | 90 | 1 |
| 3 | 587 / 593 | 108 | 83 | 1 |

Wire span is the largest wire label minus the smallest. Both short
clause patterns occur in every trace, with zero literal-identical
clauses appearing in all four. The trace includes RAT antecedents
and records dependency counts. The [checked LRATs](diamond-frontier.md#4-complete-certificates-for-the-four-prefix-frontier)
supply the original computational refutations. The following lemmas
explain a form of joint obstruction that can be checked from binary
states alone.

## Common backward cones

A **probe** at cut $t$ consists of two reachable binary states $s$
and $s+e_i$ differing only on wire $i$, with $s_i=0$. When both states
are sorted, their differing bit lies at rank $k=n-1-|s|$. Write
$T_t(k)$ for the set of wires carrying such a probe for $k$. Any
chosen collection of probe pairs may be used in place of the full
collection.

The last layer in normal form partitions the ranks into singleton
idle wires and adjacent pairs joined by a final comparator. Call each
part $B$. The adjacent last-layer property is Lemma 4 in
[Sorting Networks: to the End and Back Again](https://arxiv.org/html/1507.01428v1#S3.SS1).
Put $W_B=\bigcup_{k\in B}T_t(k)$. Immediately before
the final layer, all probes for ranks in $B$ must be on the wires of
$B$. The backward cone of those $|B|$ wires at cut $t$ therefore
contains $W_B$, and taking one backward step at most doubles its size.
For $t\le D-1$,
$$|W_B|\le |B|\,2^{D-t-1}.$$
For example, at cut 5 of a depth-nine network the singleton and pair
bounds are 8 and 16. At cut 6 they are 4 and 8. A rank with more than
eight probe wires at cut 5 must have a final-layer partner.

## Several blocks must use the same matching

For a prospective matching $M$ in layer $t+1$, with $t\le D-2$, the
net contraction needed for block $B$ is at least
$$d_B = |W_B|-|B|\,2^{D-t-2}.$$
On a comparator $(a,b)$, the differing bit of a probe on either
endpoint goes to $a$ if the other endpoint holds a 1 and to $b$ if it
holds a 0. Define $G_B$ to contain edges with two endpoints in $W_B$
whose probes all go to the same end. Define $H_B$ to contain edges
with one endpoint in $W_B$ whose probes go to both ends. A merge
reduces the support size by one. A split increases it by one. The
other comparisons and idle wires leave the size unchanged. Since
comparators in a layer have disjoint endpoints, the same $M$ must
satisfy
$$|M\cap G_B|-|M\cap H_B|\ge d_B$$
for every block in the proposed last-layer partition.

Four consequences help check this condition.

1. **Single-block bound.** If $d_B>0$, the matching number of $G_B$
   must be at least $d_B$. Mark allowed singletons and adjacent pairs
   and tile the output path. If it has no allowed tiling, the cut
   has no completion.
2. **Shared merges.** A matching has at most $q=\lfloor n/2\rfloor$
   edges. For any subfamily $\mathcal I$ of $r$ blocks, each of the
   $r$ sets $M\cap G_B$ has size at least $d_B$. Taking their
   intersection inside $M$ gives
   $$\nu\!\left(\bigcap_{B\in\mathcal I}G_B\right)
      \ge \sum_{B\in\mathcal I}d_B-(r-1)q.$$
   Thus two blocks can be independently feasible and jointly
   impossible.
3. **Weighted merge bound.** Assign an edge weight equal to the
   number of positive-demand blocks it serves. Let $N_j$ be the
   wires incident to at least one edge of weight $j$ or more. At
   most $\lfloor |N_j|/2\rfloor$ selected edges contribute at
   threshold $j$. Summing over the thresholds bounds the total
   merges across the blocks from above, and $\sum_{d_B>0}d_B$
   bounds it from below.
4. **Saturated-block parity.** If $W_B$ has twice the next-cut
   capacity, every wire in $W_B$ must lie on a merge edge of $M$.
   Every saturated $W_B$ is then a union of edges of the same
   matching. Each nonempty membership signature across saturated
   blocks occurs an even number of times because the endpoints
   of an edge have identical signatures.

A finite check can also impose the net contraction inequalities
directly. Choose a block with outstanding positive demand $d$.
Every feasible matching must contain at least $d$ remaining merge
edges for it. Branch over disjoint choices of $d$ such edges and
update all demands for their merges and splits. Recur on the
unused wires. When all demands are nonpositive the selected edges
already satisfy the inequalities. This is an exact test of the
inequalities for the chosen probes and final partition. A subsequent
layer can create new reachable probes, so the replay recomputes the
full probe table at each cut.

## Forward cones constrain the same matching

Fix a proposed last-layer partition. Label each probe at a wire by
the block containing its destination rank. A wire at cut $u$ can
reach at most $2^{D-u-1}$ wires immediately before the final layer.
Each such wire belongs to one final block. The number of distinct
labels carried by any wire at cut $u$ is therefore at most
$2^{D-u-1}$. At cut $D-1$, every label on a wire must be its own block.

To test layer $t+1$, transport labels using the same 0 and 1
directions as in the backward test. Exclude any comparator that
would exceed the forward bound at either endpoint. A wire whose
labels exceed the bound while idle must be matched. The backward
contraction and these forward conditions must hold on one matching.
In the finite check, apply the permitted-edge restriction while
choosing merge witnesses. When all contraction demands are met,
branch on an unused wire that still requires a partner and update
the demands again for its edge.

In a sample of 256 fifth matchings per transferred fourth, the
backward test admitted four of 8,192. The forward condition rejects
all four. A required wire with a unique remaining mate forces an
edge. Reserve its endpoints and update the block demands, then
repeat. A required wire with no mate or a remaining demand above
the available matching number refutes the proposed final partition.
These local tests suffice on the four residual fifths.

| Representative | Final partitions passing the single-block test | Ruled out by shared pairs | Ruled out by a wire with no mate | Ruled out by a remaining merge demand |
| ---: | ---: | ---: | ---: | ---: |
| 11 | 13 | 6 | 7 | 0 |
| 21 | 4 | 0 | 4 | 0 |
| 24 | 13 | 0 | 13 | 0 |
| 25 | 13 | 0 | 6 | 7 |

For example, with final pairs starting at ranks 1, 3, 5, 7, 9, and
11 in representative 25, wire 3 forces its only mate 6. Wire 11
then forces mate 5. The block $(7,8)$ still needs four merges.
Its remaining permitted merge edges are confined to two disjoint
sets of five and three wires, allowing at most three merges.
The fixture gives the four fifth matchings for replay.

## A hand refutation on representative 4

Use min-first comparators and zero-based ranks. The three-layer
start is representative 4. Fix the next two matchings to

```text
L4: (0,13) (1,5) (2,9) (3,11) (4,7) (6,12) (8,10)
L5: (1,6) (3,7) (4,9) (8,12) (10,13)
```

The [probe bank](results/diamond-rank-block-cases.json) lists 35
pairs of binary inputs as integers, with wire 0 the least significant
bit. Apply the five layers to each input and record the differing
wire and the smaller output state. From these witnesses alone:

| Ranks | Probe wires at cut 5 | Consequence |
| --- | ---: | --- |
| 4 | 9 | Requires a partner in the final layer |
| 6 | 14 | Requires a partner in the final layer |
| 3, 4 | 9 | Both directions occur on every edge within the support. No merge, so the next-cut capacity of 8 is impossible |
| 4, 5 | 11 | Needs at least three layer-six merges |
| 6, 7 | 14 | Needs at least six layer-six merges |

Rank 4 must pair with 5 because the pair $(3,4)$ cannot fit.
Rank 6 must then pair with 7. Their demands sum to nine, so at
least two of the seven available layer-six comparators must merge
both blocks. The only common merge edges in the selected probe bank
are $(1,2)$ and $(1,4)$. They share wire 1. This refutes the fixed
fifth matching.

The same argument works at any start with two forced ranks
$a$ and $a+2$ and an impossible left pair $(a-1,a)$. It forces the
pairs $(a,a+1)$ and $(a+2,a+3)$. Their common merge graph must meet
the shared-merge bound. The fixture gives one explicit witness
bank for this argument on each of the 36 starts.

## A forward-cone refutation on representative 21

The [forward witness bank](results/diamond-rank-block-cases.json)
lists 65 probe pairs for the fixed fifth matching of representative
21. The probes force ranks 3, 5, 6, 8, and 10 to have final partners.
The bank gives ten or more wires for each of the first four ranks.
Rank 10 has eight wires and at most two layer-six merges, leaving
more than the singleton capacity of four. The pair $(5,6)$ has
12 wires and at most three layer-six merges, exceeding its capacity
of eight. Thus 5 must pair with 4 and 6 with 7. The other forced
ranks give pairs $(2,3)$, $(8,9)$, and $(10,11)$.

Group ranks 0 and 1 together and ranks 12 and 13 together for
counting labels. The true partition can split either extreme
group, which only increases the count. The probe bank gives the
following lower bounds after the prospective layer six.

| Choice for wire 13 | Wire that receives at least five block labels |
| --- | --- |
| Idle | 13 |
| Paired with 1, 3, or 5–12 | Min output |
| Paired with 0, 2, or 4 | Max output |

The forward limit at cut 6 is four labels per wire. Each choice
exceeds that limit, so the fifth matching cannot complete.

## Extending an idle pair

Let $X$ be the cut image and $C$ an active comparator with
$C(X)\subseteq X$. Every next matching $M$ leaving both endpoints
of $C$ idle commutes with $C$. Its extended image satisfies
$$ (M\cup\{C\})(X)=M(C(X))\subseteq M(X). $$
A suffix that sorts $M(X)$ also sorts the extended image. Thus
it suffices to consider matchings whose idle wires contain no
active image-stable comparator. The condition $C(X)\subseteq X$
is tested once per cut and applies to all next matchings. The replay
uses this reduction before the last two layers when indicated in
the fixed-fourth data.

## Fixed-fourth replay

The replay enumerates normalized suffixes for each fixed fourth
matching using the backward lemmas. The columns count fifths and
sixths that reach the corresponding cut after the checks during
matching construction, before the full joint test at that cut.
The fixture records the individual counts and which cases use
the image-stable comparator rule.

| Third-layer representatives | Fixed fourths refuted | Fifths reaching cut 5 | Sixths reaching cut 6 | Sevenths reaching cut 7 |
| --- | ---: | ---: | ---: | ---: |
| 0–3, across the screened frontier | 960 | 267,380,921 | 4,213,298 | 0 |
| 4–35, one per start | 32 | 13,245,783 | 25,443 | 0 |

For the chosen fourths of representatives 5 and 15, zero sixths
reached cut 6. For representatives 0–3, propagate the direct
refutations through the checked fourth-image maps and the
idle-comparator dominance links of
[the fourth frontier](diamond-frontier.md#4-complete-certificates-for-the-four-prefix-frontier).

| Representative | Fourths after the previous screen | Covered by this SAT-free replay | Still outside this replay |
| ---: | ---: | ---: | ---: |
| 0 | 29,770 | 434 | 29,336 |
| 1 | 19,649 | 19,649 | 0 |
| 2 | 23,066 | 178 | 22,888 |
| 3 | 13,646 | 114 | 13,532 |
| Total | 86,131 | 20,375 | 65,756 |

The 960 direct refutations cover 1,278 image classes after
dominance. For representative 1, the 882 independent cases
cover all 1,100 image classes and all 19,649 fourths left by the
previous rules. Together the cut-poset screen and the rank-block
replay close that entire three-layer start without SAT. The
earlier checked LRATs already close representatives 0–3. The later
[signed-cut replay](diamond-cut-slices.md) closes representatives
0, 2, and 3 without SAT. Full SAT-free coverage remains open for
the 32 transferred starts.

From `thin-layers/`, check the explicit probes, replay the fixed
fourths, and audit the local LRAT archives. Generate the class map
with `diamond_classes.py --witnesses` using the fourth frontier
[replay commands](diamond-frontier.md#4-complete-certificates-for-the-four-prefix-frontier).

```sh
python3 hand/diamond_block_replay.py --example
python3 hand/diamond_block_replay.py --scope transfer
python3 hand/diamond_block_replay.py --scope original --class-map results/diamond-prefix-lrat/matching-isomorphisms.json.gz
python3 hand/diamond_lrat_audit.py
```
