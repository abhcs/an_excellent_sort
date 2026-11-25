# Cut-poset rules for the fourteen-channel diamond starts

The updated source branch records the exact residual lookup on all 787
exceptional-only $(12,3)$ classes. It also revises the token-search
estimate for the measured class to roughly 200 CPU-hours. These results
are in [the updated descent notes](efficient-prefixes.md#10-d17-the-same-strategy-probe).
The rules here instead use order information at the second and third cuts
of the $(14,5)$ diamond starts.

## 1. Replace a cut by a small network that enforces its order

Write $F(P)$ for the real vectors satisfying a poset $P$ on the cut wires.
If the reachable set contains $F(P)$, any remaining suffix must sort all
of $F(P)$. Let $R$ be an order-convex set of wires. This means that every
wire lying between two members of $R$ in $P$ is itself in $R$. Put a
negative sentinel on every strict predecessor of $R$ outside $R$ and a
positive sentinel on the other outside wires. These signs respect the
order, so the real entries can range over all of $F(P|_R)$. One can also
use any other choice of signs consistent with the order.

Suppose a comparator network on $R$ has output contained in $F(P|_R)$.
It can be used as the input prefix of the restricted suffix. The combined
network sorts $|R|$ arbitrary reals. This suffices even when the
replacement network imposes additional relations. The restriction and
replacement are at a cut. They do not require that the same pattern of
signs arises from fixing the inputs of the original prefix.

In diamond case 0, after layer two the image is exactly the product of
diamonds $(2;3,4;5)$ and $(6;7,8;9)$, pairs $(0,1)$ and $(10,11)$, and
singletons 12 and 13. The notation gives the minimum, the two middles,
and the maximum in each diamond. Each four-wire component sorts the rows
and then the columns of a square. Column sorting preserves row order
because minimum and maximum are monotone. Every vector satisfying both
orders is already fixed. This proves equality, and independence of the
components gives the product.

A signed slice of this product consists of smaller factors. Keeping
three real wires in a diamond gives a fork, because keeping both
extremes would require keeping both middles by convexity. The two gates
of a fork can be run in either order. Keeping two comparable wires
requires one gate. For each slice, run the third matching on the
replacement factors and apply the [deadline lemma](late-layer-rules.md#2-fourth-layer-deadlines)
to the fourth matching. A three-slot replacement followed by the
original five suffix layers contradicts one of these bounds.

| Reals | Capacities of the three slots | Premise at depth eight |
| ---: | --- | --- |
| 13 | $(6,6,6)$ | $D(13)\ge9$ |
| 12 | $(5,5,5)$ | $\mathrm{SS}(12,8,5,3)$, which descends to S11 by the track lemma |
| 11 | $(4,4,4)$ | S11 |
| 9 | $(2,2,2)$ | $\mathrm{SS}(9,8,2,3)$ |

## 2. Poset branches after a matching

For an input in $F(P)$ with distinct entries, a matching acts as one of
the fixed permutations obtained by choosing whether to swap each edge.
Fix one such permutation $\pi$. On the output wires impose $\pi(P)$
and every comparator's minimum-to-maximum order. Denote the transitive
closure by $Q_\pi$. If the orders cycle, this choice has no distinct-real
outputs. Otherwise its outputs are exactly $F(Q_\pi)$ on distinct reals.
For the reverse inclusion, apply $\pi^{-1}$ to the desired output. This
gives an input in $F(P)$, and its comparisons produce the desired
output because it satisfies the required gate orders. Thus the full
distinct-real image is the union of these acyclic poset families. The
same acyclic families cover the binary image by refining any binary
input to distinct values and thresholding its output.

Now slice a branch after layer three. If a synthetic prefix enforces
its order on nine reals and establishes a fixed order for every
real–real fourth edge, layer four can be absorbed into a fixed track
permutation. Comparisons with sentinels only route real tracks. For
the other comparisons the order of their two entries is predetermined,
so each either always swaps or always preserves its tracks. A synthetic
prefix with capacities $(2,2,2)$ would then sort nine reals in eight
layers with the original five-layer suffix, contrary to
$\mathrm{SS}(9,8,2,3)$.

A small set of template orders certifies this condition. Group entire
components of the induced real comparability graph into the template
blocks. In a chain block, take any linear extension. The only pair
left unordered inside a diamond block is its two middles, so their
order must be absent from the original branch. A fourth matching is
excluded if its real edges all lie inside these blocks and avoid the
unordered middle pair. The stated templates all have $(2,2,2)$
realizations.

| Template, with remaining wires free | Three-slot construction |
| --- | --- |
| One diamond and two pairs | Sort the rows and columns in slots 1 and 2, then compare the two pairs in slot 3. |
| A four-chain and one pair | Use the five-comparator four-sorter and compare the pair alongside its final middle gate. |
| A three-chain and three pairs | Use one chain comparator and one pair comparator per slot. |
| Two three-chains | Run two three-wire sorters in parallel. |

### Two explicit surviving fourth matchings

These examples survived the earlier 256-restriction fourth-layer
screen. Gate labels give the minimum-output coordinate first in a
synthetic schedule. A reversed labelled gate is allowed during the
construction and is removed by untangling the combined network.

**Representative 3.** The third matching is
`(0,3) (1,7) (4,8) (10,12) (11,13)`. Choose the poset branch that
swaps `(4,8)` and `(11,13)` on the way from the second cut to the third.
At the third cut put a negative sentinel on 10 and positive sentinels
on 5, 7, 8 and 9. The branch induces the real relations

$$0<1,\quad 0<3,\quad 2<3,\quad 6<4,\quad 11<13.$$

Consider the fourth matching
`(0,2) (1,3) (4,10) (5,6) (7,11) (8,13) (9,12)`.
Its only real edges are $(0,2)$ and $(1,3)$. Impose $0<2$ and $1<3$.
The resulting order is the diamond $(0;1,2;3)$, the chains $6<4$
and $11<13$, and free wire 12. It has the required schedule
`(0,1) (2,3) | (0,2) (1,3) | (6,4) (11,13)`. This absorbs the fourth
matching entirely.

**Representative 0.** The third matching is
`(0,3) (1,4) (7,8) (10,12) (11,13)`. Choose the branch that swaps
only `(11,13)`. Fix 0 and 10 negative and 4, 5 and 9 positive. The
remaining order is $2<3$, $6<7<8$, and $11<13$. For the fourth
matching `(0,7) (1,9) (2,8) (3,6) (4,13) (5,12) (10,11)` impose
$2<8$ and $6<3$, its only real edge orders. The schedule
`(6,3) (7,8) | (3,8) (11,13) | (2,3) (6,7)` enforces all of them.
Indeed, immediately after the first slot the values satisfy
$x_6\le x_3$ and $x_7\le x_8$. The second slot makes wire 8 the
larger of $x_3,x_8$. It bounds both $x_6$ and $x_7$ from above. In
the third slot the minimum of $x_6,x_7$ is at most the second-slot
value on wire 3, since $\min(x_6,x_7)\le\min(x_3,x_8)$. The third
slot only increases wire 3. The third-slot minimum on wire 2 is at
most the second-slot value on wire 3, which was at most wire 8.
The other required inequalities are comparison orders. This example
uses a five-wire factor beyond the four templates in the replay.

## 3. Fourth- and fifth-layer replay

The first four saved diamond representatives have the following counts.
The original pilot uses 256 signed input restrictions at each of 9 and
11 reals. The second-cut test uses all compatible sign choices at each
width in the table in §1. The last column applies the third-cut
templates to every survivor.

| Representative | Normalized fourth matchings | Original pilot | After second-cut schedules | After third-cut templates |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 820,684 | 55,164 | 30,330 | 29,770 |
| 1 | 819,840 | 47,594 | 19,985 | 19,649 |
| 2 | 824,228 | 54,746 | 23,388 | 23,066 |
| 3 | 818,707 | 22,570 | 14,064 | 13,646 |

A fifth-layer test closes one additional fixed fourth matching under
representative 3, namely
`(0,10) (1,2) (3,6) (4,7) (5,12) (8,11) (9,13)`.
This matching survives the fourth-layer screens. The deadline lemma
applies to any number of slots. Use it on the signed restriction of
the first four layers and test whether layer five fits. Four slots
leave four original suffix layers and a residual at depth eight.
Three slots give depth seven. The smaller-depth options used by the
test include $D(11)\ge8$, its width-12 consequence, and H9. At depth
eight the first-three-layer caps use the same sparse-start statements
as in §1. The remaining allowed cap in slot four is the ordinary
maximum matching size on the residual wires.

| Reals | Additional shorter profiles | Premise |
| ---: | --- | --- |
| 12 | $(6,6,6)$ | $D(12)\ge8$ by $D(11)\ge8$ |
| 11 | $(5,5,5)$ | $D(11)\ge8$ |
| 10 | $(5,5)$ or $(4,4,5)$ | $D(10)\ge7$ or $\mathrm{SS}(10,7,4,2)$, respectively |
| 9 | $(3,3,4)$ or $(2,4,4)$ | H9 and its first-layer refinement |
| 8 | $(2,2,2)$ | $\mathrm{SS}(8,7,2,3)$ |

The replay considers all 415,394 normalized fifth matchings. The
sampled signed cuts leave 199. The full cuts through width 9 then leave
zero. This is a finite matching certificate using only the earlier
depth and sparse-start bounds. The two preceding examples instead
give direct hand certificates for their individual fourth matchings. At
this stage all four third-layer representatives still have candidate
fourths. The certificates in §4 settle the complete four-prefix frontier.

Run from `thin-layers/` with Python's standard library.

```sh
python3 hand/diamond_frontier.py --hand-cases
python3 hand/diamond_frontier.py 0 1 2 3
python3 hand/diamond_frontier.py --fifth-case
```

## 4. Complete certificates for the four-prefix frontier

First group the 86,131 surviving fourth matchings by their reachable
binary images. A channel permutation and optional global bit complement
transfer any sorting suffix between equivalent images. The transfer is
by generalized comparators followed by untangling, so it preserves depth.
The replay uses a permutation invariant to select candidates, then
checks each recorded permutation on every state. The 23,146 invariant
buckets each give one verified image class. Some classes span more than
one third-layer representative.

One more reduction uses idle wires. Let $Y$ be the image after a
fourth matching $M$, and let $C$ compare two wires idle in $M$. Then
$M\cup\{C\}$ is a fourth matching with image $C(Y)$. If $C(Y)$ is
a strict subset of $Y$, any suffix sorting $Y$ also sorts $C(Y)$.
It therefore suffices to refute the enlarged matching. For example,
on representative 0, adding $(0,9)$ to
`(1,3) (2,6) (4,10) (5,7) (8,11) (12,13)` gives a strict subset of
321 states inside the original image of 342 states. The replay finds
1,177 such links between the image classes. Image size strictly
decreases along every link, leaving 21,969 independent classes for a
proof using only these reductions.

| Representative | Fourths after §3 | Image buckets within this representative | Fourths admitting a depth-nine completion |
| ---: | ---: | ---: | ---: |
| 0 | 29,770 | 6,424 | 0 |
| 1 | 19,649 | 1,100 | 0 |
| 2 | 23,066 | 8,984 | 0 |
| 3 | 13,646 | 6,818 | 0 |

To close the frontier, use the repository's exact six-layer suffix
encoding on each fixed three-layer prefix. It allows every first free
matching after deletion of redundant comparators, then applies the
usual last-two-layer normal form and encodes the comparisons on every
unsorted binary image. A completion of any fourth matching would give a
completion of the three-layer prefix and hence a satisfying assignment
in normal form. The formula ranges over all such fourth matchings, so
the UNSAT certificate does not rely on the §3 filters or the class
grouping.

CaDiCaL 2.1.2 generated LRAT proofs for all four formulas. An independent
`lrat-check` run verified each proof against the regenerated DIMACS file.
The [certificate index](results/diamond-prefix-certificates.json)
records the exact prefixes, formula sizes, and SHA-256 digests. The
compressed proof files and replay logs are in the local
`results/diamond-prefix-lrat/` directory. This closes the four tested
starts by a computational proof. The hand rules in §§1–3 cover the
stated subcases, and the other 32 exceptional diamond starts remain
outside this certificate result.

From `thin-layers/`, generate and group the hand-screened frontier, then
recheck the saved proofs with an LRAT checker.

```sh
python3 hand/diamond_frontier.py 0 1 2 3 --matchings > /tmp/diamond-fourths.jsonl
python3 hand/diamond_classes.py /tmp/diamond-fourths.jsonl
python3 hand/diamond_certificates.py check --checker /path/to/lrat-check
```

Use `diamond_certificates.py solve --solver /path/to/cadical --checker
/path/to/lrat-check` to regenerate and check the proofs. CNF encoding
and proof replay do not require Python SAT bindings.

## 5. Rank-block lemmas from the proof audit

[Joint rank-block constraints](diamond-rank-blocks.md) trace short
gate clauses in the four LRATs and derive a common matching bound
from probe transport. The finite SAT-free replay closes all
19,649 fourth matchings of representative 1 that survived §3.
The same lemmas refute one fixed fourth matching of each of
the other 32 diamond starts. Explicit probe banks give a shared-merge
contradiction at a fixed fifth matching of every diamond start.
A separate forward-cone witness excludes every layer-six choice
for wire 13 at a fixed fifth matching of representative 21.

## 6. Signed slices of the fourth-layer image

[Signed cut replacements](diamond-cut-slices.md) use the known
smaller-width bounds on actual fourth-layer images. The new poset
and binary slice witnesses remove 41,116 of the 65,756 remaining
fourth matchings before suffix replay. The completed replay gives
a SAT-free refutation of all four tested starts.
