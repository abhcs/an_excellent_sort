# Signed-cut transfer to the other diamond starts

The 32 starts here are representatives 4–35 of the $(14,5)$ diamond branch.
The SAT-free proof of representatives 0–3 supplies synthetic prefixes and
refuted fourth-layer images. [Earlier signed-cut proof](diamond-cut-slices.md)

The fourth-layer screens leave 842,936 of the 26,084,158 normalized fourth
matchings across representatives 4–35. [Fourth-layer screens](diamond-frontier.md)

## Narrow suffix refutations close the diamond frontier

A signed slice at cut four can transfer a refutation of a particular
four-layer prefix. If a slice contains that prefix's image after a wire
map, a five-layer suffix for the diamond image would complete the
shorter-width prefix. The narrow prefix can be refuted by the rank-block
checker at depth nine. This uses the same signed-slice lemma as the
depth-eight cuts below, with a fixed-prefix certificate as its premise.
[Narrow suffix refutations](d17-residual-cover.md#refutations-transfer-at-cut-four)

After the earlier cuts, the 344,418 remaining fourth matchings lead to
121,741 terminal images. The new archive supplies a signed cut for each
terminal image, using ten wires for 121,126 images and nine wires for
615. The narrow witnesses use 505 distinct prefixes. Exact inclusions
and the previous idle-edge links close all **32** starts in this family.
Together with representatives 0–3, this closes all **36** diamond
starts without SAT. The new transfer uses the narrower five-layer
replays and needs no further fourteen-wire suffix replay.
[Narrow cut witnesses](results/diamond-narrow-cuts.json.gz)

## Cuts before suffix replay

For a fourth-layer image $Y$, keep nine or eleven real wires and fix
all other wires to a signed binary pattern. A mapped three-layer
synthetic image in that slice is enough to refute $Y$. A suffix sorting
$Y$ would sort the synthetic outputs with those fixed bits. Tracing the
sentinels and untangling the restricted suffix would complete the
synthetic prefix in at most eight layers. On nine wires the first three
layers have at most two comparators each. On eleven wires they have at
most four. The respective obstructions are the nine-wire sparse-start
bound and S11.

A strict inclusion transfers the whole fourth-layer image. If a wire
permutation with optional global complement sends a refuted image $Z$
from representatives 0–3 into $Y$, a suffix for $Y$ gives a suffix for
$Z$ by untangling. An added comparator on two idle wires gives a direct
inclusion when the smaller image is a proper subset. The coverage check
verifies the inclusions and exact equivalence maps on binary states.

| Cumulative rule | Fourths removed | Fourths left |
| --- | ---: | ---: |
| Earlier screens, starting point for this pass | 0 | 842,936 |
| Image equivalence and idle-edge links to old cases | 10 | 842,926 |
| Signed slices, 240 inherited synthetic prefixes | 466,734 | 376,202 |
| Signed slices, 537 additional synthetic prefixes | 498,155 | 344,781 |
| Strict inclusions of old fourth images | 498,518 | 344,418 |

Equivalence reduces the screened frontiers to 326,609 new classes, in
addition to the 23,146 seeded old classes. The signed-slice archive has
202,634 direct class witnesses. They use nine real wires in 139,742
cases and eleven in 62,892. The 230 strict inclusions remove another 363
fourths after propagating through equivalences and idle-edge links.
Together these cuts remove 59.14% of the screened fourths before any
new suffix replay. The 344,418 residual fourths require 121,741 distinct
terminal images after grouping and following the idle links.

For example, in representative 4 take the fourth matching
`(0,4) (1,3) (2,9) (5,7) (6,10) (8,13) (11,12)`.
Fix wires 0 and 6 to zero and wire 7 to one. The slice contains 224
states, including all 162 outputs of the following synthetic prefix.
The minimum goes to the first wire of each pair.

```text
(0,1) (2,3) (5,6) (7,8) | (0,2) (1,3) (5,7) (6,8) | (0,4) (1,9) (6,2) (7,10)
```

Map its wires $0,\ldots,10$ in order to
`2 4 9 3 10 8 1 11 12 5 13`. The inclusion rules out a five-layer
suffix by S11. This template also supplies direct witnesses for 358
other classes.

## SAT-free suffix replay

The rank-block replay refutes a fourth image by enumerating subsequent
matchings subject to shared final-block conditions. Each completed replay
also closes any class that transfers to that image. The recorded run
prioritizes starts with the fewest uncovered terminal images.
[Rank-block proof](diamond-rank-blocks.md)

The archive records 3,394 exact suffix refutations. Every replay
stops before layer seven. Another 239 strict maps use these refutations
as sources and close 272 additional fourths. This phase closes
33,276 fourths in total and settles representatives 26, 29, 32, 33 and 35.
The remaining 27 starts have 311,142 uncovered fourths covering
118,403 terminal images. No SAT solver is used in either phase.

| Representative | Screened fourths | Removed before suffix replay | Left before suffix replay | Left after recorded replay |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 17,046 | 11,748 | 5,298 | 5,298 |
| 5 | 21,472 | 13,832 | 7,640 | 7,639 |
| 6 | 15,453 | 11,385 | 4,068 | 4,028 |
| 7 | 20,538 | 13,499 | 7,039 | 7,036 |
| 8 | 14,868 | 10,250 | 4,618 | 4,602 |
| 9 | 19,140 | 12,252 | 6,888 | 6,883 |
| 10 | 29,506 | 21,866 | 7,640 | 7,640 |
| 11 | 26,390 | 18,801 | 7,589 | 7,583 |
| 12 | 34,752 | 20,086 | 14,666 | 14,666 |
| 13 | 28,197 | 17,073 | 11,124 | 11,120 |
| 14 | 11,560 | 8,671 | 2,889 | 2,821 |
| 15 | 15,725 | 10,427 | 5,298 | 5,289 |
| 16 | 27,080 | 20,292 | 6,788 | 6,788 |
| 17 | 19,846 | 14,626 | 5,220 | 5,216 |
| 18 | 30,578 | 19,212 | 11,366 | 11,366 |
| 19 | 20,535 | 14,175 | 6,360 | 6,356 |
| 20 | 15,364 | 9,760 | 5,604 | 5,588 |
| 21 | 15,129 | 9,466 | 5,663 | 5,663 |
| 22 | 31,714 | 19,568 | 12,146 | 12,144 |
| 23 | 29,774 | 18,154 | 11,620 | 11,620 |
| 24 | 72,804 | 39,538 | 33,266 | 32,910 |
| 25 | 48,680 | 22,930 | 25,750 | 25,742 |
| 26 | 13,028 | 5,448 | 7,580 | 0 |
| 27 | 26,726 | 11,620 | 15,106 | 15,026 |
| 28 | 45,488 | 23,044 | 22,444 | 22,116 |
| 29 | 11,420 | 6,610 | 4,810 | 0 |
| 30 | 44,258 | 19,730 | 24,528 | 24,144 |
| 31 | 40,136 | 22,412 | 17,724 | 17,404 |
| 32 | 13,416 | 8,350 | 5,066 | 0 |
| 33 | 25,024 | 17,032 | 7,992 | 0 |
| 34 | 44,240 | 19,364 | 24,876 | 24,454 |
| 35 | 13,049 | 7,297 | 5,752 | 0 |
| Total | 842,936 | 498,518 | 344,418 | 311,142 |

## Reproducing the checks

Run from `thin-layers/`. The old map is the one used for representatives
0–3. [Earlier class map](diamond-frontier.md#4-complete-certificates-for-the-four-prefix-frontier)

```sh
mkdir -p results/diamond-transfer-local
python3 hand/diamond_frontier.py {4..35} --matchings \
  > results/diamond-transfer-local/frontier.jsonl
python3 hand/diamond_classes.py results/diamond-transfer-local/frontier.jsonl \
  --prior-map results/diamond-prefix-lrat/matching-isomorphisms.json.gz \
  --witnesses results/diamond-transfer-local/classes.json.gz
python3 hand/diamond_transfer_replay.py --cuts-only
python3 hand/diamond_transfer_replay.py --cuts-only --narrow-cuts
python3 hand/diamond_transfer_replay.py --jobs 8
```

The archive holds the synthetic prefixes, signed maps, strict inclusions,
suffix replay counts, and per-start census. The checker rebuilds every
refuted image used by a cut and verifies the corresponding set relation.
[Transfer archive](results/diamond-transfer-cases.json.gz)

Recheck the SAT-free closure of representatives 0–3 with the original
signed-cut replay. [Original replay commands](diamond-cut-slices.md#census-and-replay)

Use `--finish PATH` to checkpoint more suffix refutations. Pass
`--representatives` followed by start indices to focus the search on
those starts and the terminal images needed to cover their fourths.

The discovery program uses counts by Hamming weight and wire to screen
candidate permutations. Those filters and the search budget affect which
witnesses it finds. Exact membership in the binary image is the proof
check.
