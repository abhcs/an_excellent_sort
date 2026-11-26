# Complete sparse third-layer exclusions for n18-r0381

**The third layer of a depth-ten completion of n18-r0381 needs at
least four nonredundant comparisons.** There are 417 third-layer
orbits with zero through three comparisons. The single-sentinel test
excludes eight. The replay covers every fourth matching for the
remaining 409.

| Comparisons in the third layer | Third-layer orbits replayed | Fourth-layer orbits | Pass the fourth-layer rules | Have a common fifth matching |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 47 | 442,492,634 | 221,387 | 0 |
| 3 | 362 | 10,310,786,580 | 12,988,865 | 119 |

The 119 fourth orbits admit 2,462 fifth matchings in total under the
shared fifth-layer constraints. The shared sixth-layer constraints
exclude all of them.

| Remaining third-layer orbits | Fourth-layer orbits | Reach the fifth-matching check | Survive that check |
| --- | ---: | ---: | ---: |
| 13 supported on at most two blocks | 54,374,974 | 82,220 | 0 |
| 34 supported on three or four blocks | 388,117,660 | 139,167 | 0 |
| **47 total** | **442,492,634** | **221,387** | **0** |

The first 13 two-comparison third matchings are listed below. Wire
numbers start at zero. The replay archive lists every third matching
used in the two rows above.

| Third matching | Fourth-layer orbits | Reach the fifth-matching check | Survive that check |
| --- | ---: | ---: | ---: |
| `01 23` | 1,010,426 | 17,813 | 0 |
| `01 45` | 3,065,403 | 6,042 | 0 |
| `01 67` | 3,060,408 | 5,959 | 0 |
| `0–16 1–17` | 1,169,215 | 832 | 0 |
| `0–16 2–17` | 951,836 | 691 | 0 |
| `0–17 2–16` | 1,018,404 | 1,248 | 0 |
| `04 15` | 1,640,396 | 1,456 | 0 |
| `06 17` | 1,583,987 | 641 | 0 |
| `04 16` | 10,533,942 | 5,734 | 0 |
| `04 26` | 4,447,259 | 1,194 | 0 |
| `06 24` | 4,717,510 | 4,724 | 0 |
| `01 24` | 10,656,383 | 21,458 | 0 |
| `01 26` | 10,519,805 | 14,428 | 0 |
| **Total** | **54,374,974** | **82,220** | **0** |

Together with the direct single-sentinel exclusions of `01 2–16`
and `01 2–17`, these rows cover all 15 two-comparison third-layer
orbits supported on at most two original blocks. Thus a
two-comparison third layer must touch at least three of the original
four squares and final pair, counting the pair as one block.

## Covering the fourth layer

Start with the [two-layer image of n18-r0381](r0381-third-cover.md).
For a fixed third matching, use the subgroup of the two-layer image
symmetries that preserves the matching as a set of edges. Orient
each mapped comparator min-first, exchanging its output tracks
where necessary. This gives symmetries of the cut-three image. The
verifier checks the generator actions on that binary image and counts
the fourth orbits using Burnside's lemma. It then generates the
canonical fourth matchings that meet the two rules below.

Two rules reduce the fourth-layer census.

1. Fix one sentinel at an input. Schedule the nonredundant
   comparisons of the signed three-layer prefix respecting their
   track dependencies. A fourth matching must make a nonredundant
   comparison that touches a real track at height three. Otherwise
   the restricted prefix and the fourth matching fit into three
   layers, leaving six layers to sort seventeen reals. This would
   contradict $D(17)=10$.
2. Use any of the 32 half-blind nine-wire restrictions of the
   two-layer prefix. Its third and fourth layers must together
   retain at least three comparisons, by the
   [nine-wire two-layer criterion](nine-wire-two-layer.md). Before
   the fourth layer, the only ordered real-real pairs in the narrow
   image are the pairs compared in the third. A fourth comparison
   repeating one of those pairs contributes nothing.

For either rule, if a partial matching still needs $k$ edges from a
specified scope, the remaining edges in that scope must touch at
least $2k$ unused wires. The enumeration drops the branch when this
condition fails.

## Joining the fifth and sixth matchings

For each surviving fourth matching, trace the half-blind
restrictions through the third and fourth layers. Each produces a
two-layer nine-wire image with a physical wire map. The
[certificate](results/r0381-sparse-thirds.json.gz) has 75 narrow
fifth-layer catalogues. Each lists the first of six suffix matchings
that can complete its nine-wire image. They are replayed by reducing
the first matching by image symmetries and testing each remaining
five-layer suffix.

The ambient fifth matching would have to project to an allowed
narrow matching on every slice. The checker deletes edges forbidden
by any slice and restricts the mates of wires that a slice always
matches. It then checks every possible matching of the remaining
edges. During this search each projected edge has been decided once
the earlier of its endpoints has been processed. A partial matching
can be dropped as soon as no catalogue entry agrees with its decided
edges. Edges outside all scopes can be omitted for the existence
test.

For each fourth orbit with a common fifth, the verifier enumerates
every compatible matching on the full nonredundant ambient edge
graph, including edges outside the scopes. It traces each of the 32
half-blind restrictions through that fifth matching. Now five layers
remain, so the same projection rule constrains the sixth matching.
The certificate gives 130 further narrow catalogues for this step.
In every compatible fifth case, the catalogues force some physical
wire to participate in the sixth layer and eliminate every possible
mate for it. No backtracking at the sixth layer is needed.

For example, one surviving fifth belongs to the following continuation.

```text
L3  (0,1) (2,3) (4,5)
L4  (0,4) (1,5) (2,16) (3,17) (6,7) (8,9) (10,11) (12,13) (14,15)
L5  (0,2) (3,16) (4,6) (5,7) (8,12) (9,15) (10,14) (11,13)
```

Two nine-wire catalogues both require wire 6 to be compared in the
sixth layer. Its possible mates are $\{3,13,14,15,16,17\}$ in one
and $\{2,5,11\}$ in the other.

```sh
python3 d18-search/r0381_sparse_thirds.py
```

The replay uses no SAT calls.
