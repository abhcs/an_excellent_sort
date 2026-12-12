# One matching obstruction for the preparation equality case

The [eight-comparison equality descent](eight-layer-preparation.md#four-shared-projections-of-the-seventeen-wire-equality-case)
reduces $C_8(17)=8$ to 141 sixteen-wire prefixes of sizes six
and eight, with seven further layers. A shared signed projection
test rules out 55 of those prefixes. The other 86 are covered
by three thirteen-wire images.

## Signed scopes on one common matching

Use the checked [D(17) sparse-start bounds](../thin-layers/d17-residual-cover.md)
$T_3(r,r-9)\ge10$ for $11\le r\le14$. The track lemma extends
the same bounds to 15 and 16 reals. A depth-nine completion can
therefore have at most two of its first three layers within
the cap $r-9$.

Choose up to five different first-layer pairs in the sixteen-wire
prefix. Fix one port in each to the signed infinity that stays
on its first-layer port. After projecting the preparation, a
comparison sharing a wire with the other preparation layer
keeps its place relative to that comparison. The independent
comparisons can be assigned to either preparation layer. Thus
we can check whether both layers fit the sparse-start cap without
choosing any part of the suffix.

If both projected layers fit the cap, the next matching must
have at least $r-8$ effective comparisons on this view. It
must also reach the [six-layer count](proof-reuse-review.md#the-sharp-six-layer-preparation-count-on-eleven-wires)
after adding its effective comparisons to the projected
preparation. A view with exactly $2r-18$ preparation comparisons
on $r\ge13$ reals must also meet every terminal preparation comparison. Otherwise
an untouched terminal comparison could move into the next
matching, contradicting the preparation lower bound.

All of these requirements are scopes on a single physical
matching. Each scope lists effective edge choices and the
minimum number that must be selected from it. Ordered gates
in a projection are accounted for by fixed routing. The test
does not give different matchings to different projections.

## Replay and remaining targets

For a proposed matching size $s$, a scope of quota $q$ permits
at most $s-q$ selections outside the scope. As the checker
extends a partial matching, it decreases the allowance in each
scope missed by the selected edge. An edge is forbidden if it
would exhaust an allowance below zero. At each step it chooses
an available wire and tries its remaining partners, allowing
that wire to be idle when the size still permits it. This is a
complete check of one matching under the joint scopes, without
a SAT solver or an exploration of six-layer continuations.

The replay refutes all depth-nine completions for **55 of the
141 sixteen-wire prefixes** in the equality reduction. For each
of the other prefixes it verifies a matching satisfying the
necessary scopes. The latter matchings certify feasibility of
the scopes and leave sorting open.

The projection cover of the 86 remaining prefixes is as follows.

| Components of the thirteen-wire image | Newly covered starts |
| --- | ---: |
| `0`, `00`, `012`, `012`, `0120` | 69 |
| `00`, `00`, `012`, `012`, `012` | 11 |
| `0`, `00`, `00`, `012`, `01212` | 6 |

The best pair of projections covers 84 of the 86 starts. Refuting
the three images for a seven-layer suffix would exclude the
seventeen-wire equality case and give $C_8(17)\ge9$. The 55
verified exclusions belong to this smaller-width equality case.
The 411 complete D(18) obligations remain open.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3.12 d18-search/preparation_equality_scopes.py
~~~
