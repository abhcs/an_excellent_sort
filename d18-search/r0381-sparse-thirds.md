# Complete sparse third-layer exclusions for n18-r0381

**The third layer of a depth-ten completion of n18-r0381 needs at
least four nonredundant comparisons and must use wires from at
least three of the original blocks.**
There are 417 third-layer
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
orbits supported on at most two original blocks.

## Four comparisons on two blocks

Four disjoint comparisons use eight wires, so two blocks must both
be squares. Every wire participates. A comparison inside a square
must join its two lower wires or its two upper wires, since the
two-layer image already orders each lower wire against each upper
wire. The number of cross-square comparisons is even.
Five or more comparisons use at least ten wires and necessarily
touch at least three blocks.

With zero cross-square comparisons, all four same-side pairs are
forced. With two cross-square comparisons, the internal pairs
use either the same side in both squares or opposite sides.
With four cross-square comparisons, the number of lower-to-lower
pairs is zero, one, or two. Swaps on each side, exchange of the
squares, and global duality give a single orbit for each case.

| Third matching | Fourth-layer orbits | Pass the fourth-layer rules | Have a common fifth matching | Fifth matchings |
| --- | ---: | ---: | ---: | ---: |
| `01 23 45 67` | 4,223,790 | 1,395,996 | 385 | 20,062 |
| `01 24 35 67` | 4,335,366 | 245,310 | 64 | 3,476 |
| `01 26 37 45` | 4,332,724 | 143,376 | 81 | 4,949 |
| `04 15 26 37` | 1,730,649 | 8,522 | 86 | 7,521 |
| `04 16 25 37` | 3,965,580 | 49,656 | 33 | 418 |
| `06 17 24 35` | 1,123,194 | 1,970 | 31 | 606 |
| **Total** | **19,711,303** | **1,844,830** | **680** | **37,032** |

In every enumerated fifth continuation, the sixth-layer rules force
a wire to be compared and eliminate all of its mates. This excludes
all six third-layer orbits.

## One internal comparison in each square

Each square has two possible internal comparisons, one on each side.
Permuting the squares and exchanging both sides simultaneously by
duality gives three orbits, according to whether two, three, or four
of the comparisons use the lower side. The common fifth-matching
check excludes all three.

| Third matching | Fourth-layer orbits | Pass the fourth-layer rules | Have a common fifth matching |
| --- | ---: | ---: | ---: |
| `01 45 89 (12,13)` | 1,447,247 | 56,476 | 0 |
| `01 45 89 (14,15)` | 5,757,763 | 222,256 | 0 |
| `01 45 (10,11) (14,15)` | 4,318,914 | 167,007 | 0 |
| **Total** | **11,523,924** | **445,739** | **0** |

## Two comparisons in one square and one each in two others

The two single-comparison squares use either the same side or
opposite sides. These give two orbits under the same symmetries.
The nine sixth-layer catalogues used for the two-block cases also
exclude every fifth continuation here.

| Third matching | Fourth-layer orbits | Pass the fourth-layer rules | Have a common fifth matching | Fifth matchings |
| --- | ---: | ---: | ---: | ---: |
| `01 23 45 89` | 17,015,395 | 1,816,311 | 183 | 4,058 |
| `01 23 45 (10,11)` | 16,997,454 | 1,812,283 | 144 | 5,447 |
| **Total** | **34,012,849** | **3,628,594** | **327** | **9,505** |

The remaining arrangement of four internal comparisons places two
in each of two squares. Its single orbit is the `01 23 45 67`
row in the two-block table. Thus every four-comparison third
layer needs a comparison between different original blocks.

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
[certificate](results/r0381-sparse-thirds.json.gz) has 112 narrow
fifth-layer catalogues. Each lists the first of six suffix matchings
that can complete its nine-wire image. They are replayed by reducing
the first matching by image symmetries and testing each remaining
five-layer suffix. The cases supported on at most two blocks and the
cases with at most three third-layer comparisons use the original 75
catalogues. Allowing one internal comparison in each square can
retain four comparisons on one slice, bringing in 37 more.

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
The certificate gives 131 further narrow catalogues for this step.
The checker uses slices whose images appear in those catalogues.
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

## Two-slice and three-slice witnesses

For 36,968 of the fifth matchings in the four-comparison table,
two signed slices both require the same wire to participate and
give it disjoint mate sets. The other 64 occur under two fourth
matchings of `01 23 45 67`. For each of these fifth matchings,
three signed slices of one nine-wire catalogue suffice.

The replay for these six third-layer classes uses just nine of the
sixth-layer catalogues. Eight already occur in the certificate for
the smaller third layers.

| Narrow prefix | First suffix matchings |
| --- | ---: |
| `01 / 18 23 45 67 / 01 46` | 24 |
| `01 / 23 45 67 / 02 13 46` | 4 |
| `01 / 18 23 45 67 / 13 46` | 3 |
| `01 23 / 18 45 67 / 02 46` | 1 |
| `01 / 18 23 45 67 / 37 46` | 4 |
| `01 23 / 13 45 67 / 38 46` | 3 |
| `02 / 12 45 67 / 05 16 38` | 4 |
| `01 23 / 02 18 45 67 / 04 26` | 10 |
| `∅ / 01 23 45 67 / 02 13 78` | 6 |

For example, take the following continuation.

```text
L3  01 23 45 67
L4  (0,6) (1,5) (2,16) (3,17) (8,9) (10,11) (12,13) (14,15)
L5  (0,10) (2,6) (3,16) (4,12) (5,9) (7,13) (8,14) (11,15)
```

Each cut-two cube below produces the cut-five image of
`01 / 18 23 45 67 / 01 46` on nine wires, up to a permutation
and optional duality. Its 24 first suffix matchings always compare
narrow wires 2, 5, and 7. The permutations map those three
requirements onto wide wire 10 as follows.

| Cut-two cube | Narrow wire at wide wire 10 | Possible mates of wide wire 10 |
| --- | ---: | --- |
| `00RR 00RR 00RR 00RR 0R` | 5 | $\{6,13,14,16\}$ |
| `00RR RR11 00RR 00RR R1` | 7 | $\{3,9,12,14\}$ |
| `00RR RR11 00RR RR11 0R` | 2 | $\{3,7,9,12,16,17\}$ |

Every pair of mate sets intersects. Their triple intersection is
empty, ruling out a common sixth matching.

```sh
python3 d18-search/r0381_sparse_thirds.py
```

The replay uses no SAT calls. To replay the six two-block cases,
select branches 409 through 414. Branches 415 through 417 cover
one internal comparison in each square. Branches 418 and 419
cover the other two internal cases.

```sh
python3 d18-search/r0381_sparse_thirds.py \
    --branch 409 --branch 410 --branch 411 --branch 412 --branch 413 --branch 414
```
