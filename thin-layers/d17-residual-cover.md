# Smaller-width residuals for the D(17) descent

The width-12 exceptional frontier is closed. This pass applies signed
restrictions and exact image equivalence at cut three to the two wider
families in the descent. [Width-12 proof](d17-component-frontier.md)

## Transfer at cut three

Fix signed infinities on selected inputs and trace them through the first
three layers. Comparisons touching an infinity act deterministically on
the real tracks. A real comparison whose two input functions are ordered
can be removed, with a fixed track swap when needed. The remaining
comparisons may be rescheduled in three slots as long as the order of
comparisons sharing each track is preserved. Any two such schedules
are related by commuting disjoint comparisons.

A depth-nine completion of the original prefix yields six further
layers on the real tracks. Any exact equivalence of the restricted
binary image, including global complement, preserves the existence of
such a suffix. Untangling preserves layer counts. In normal orientation
all sorted binary words are fixed, so every output rank has the usual
position. [Signed-prefix scheduling](late-layer-rules.md)

## Width 13 reduces to 50 width-11 cases

Each of the 6,238 saved width-13 exceptional-only representatives has a
12-wire restriction that fits either $(3,4,3)$ or $(3,3,4)$. The audited
cover uses 356 different restricted images. A second signed restriction
maps those 356 images to 50 width-11 prefixes using permutations and
global complement. Each second restriction schedules within one of
$(2,3,3)$, $(3,2,3)$ and $(3,3,2)$.

The earlier fourth-layer rules close one of the 50 prefixes. The other
49 have 209,804 fourth matchings in 73,904 exact image classes. Signed
slices exclude another 8,947 classes, accounting for 24,894 fourths.
Strict image inclusions then link 31,088 surviving classes to smaller
images, leaving 33,869 terminal images before suffix replay. Each link
transfers a five-layer refutation from its smaller fourth image. Strict
inclusion decreases image size, so the dependencies are acyclic.

The 521 recorded suffix refutations close three further references.
Four width-11 references and 67 width-13 parents are now closed by this
route. The remaining 33,644 terminal images are the replay workload for
the width-13 transfer.

The profiles are used to find specific images. A blanket exclusion of
$(3,3,2)$ is false, since splitting the second layer of a depth-eight
11-sorter with first two sizes $(3,5)$ gives that profile at depth nine.
[Splitting control](efficient-prefixes.md#2-what-cannot-settle-them)

## Width 14 has a common width-12 target

The saved S14 census lists 11,402 exceptional third-layer children
from 42 second-layer roots. Rebuilding the canonical listings at those
roots reproduces the indexed children. Every saved child has a checked
12-wire restriction schedulable within **$(3,4,4)$**. A depth-nine
lower bound for this one profile would therefore close the entire saved
width-14 exceptional family, including all 36 diamond starts.

| Smaller restriction | Checked wider children |
| --- | ---: |
| 12 wires, $(3,3,3)$ | 224 |
| 12 wires, $(3,4,3)$ | 3,482 |
| 12 wires, $(3,3,4)$ | 3,482 |
| 12 wires, $(3,4,4)$ | 11,402 |
| 13 wires, $(4,4,4)$ | 2,588 |

The rows overlap. The 224 children reaching $(3,3,3)$ are closed by
the completed width-12 proof and its existing width-11 descent premise.
The 2,588 reaching the width-13 profile can use a future full width-13
bound. Separately, signed binary slices at cut three give 4,311 exact
transfers into the same 50 width-11 references used for width 13. This
includes the 224 already closed by width 12 and the 2,588 with the
one-sentinel width-13 route. No diamond start is in those 4,311.
The other 7,091 wider children have checked signed cuts to 623
width-12 reference images. A second signed restriction sends those 623
images to **52 additional width-11 cases**, using three slots of capacity
three. Direct signed-image checks also transfer all 7,091 children to
those 52 cases. The two wider families therefore reduce to 102 specific
width-11 cases in total. The 52 additional images still require specific
refutations because the unrestricted $(3,3,3)$ profile admits depth-nine
sorters. Nine diamond starts already have separate SAT-free proofs.

All 623 width-12 references survive the earlier fourth-layer screens,
with 13,792,506 fourth matchings. The same screens applied to the 52
smaller references leave 631,732 matchings in at least 307,244 image
classes, counted by an invariant of exact image equivalence. This is
still the larger outstanding frontier. The general $(3,4,4)$ lower
bound remains open. [Diamond proof census](diamond-transfer.md)

## Replay

Run from `thin-layers/`. The base command checks all restriction
schedules and wire maps. `--frontier` recounts fourths and the extra
family's image invariants. `--cuts` checks the signed cuts and strict
maps for the original width-11 family. `--replay` adds the recorded
suffix refutations. These commands use no SAT solver.

```sh
python3 hand/d17_residual_replay.py
python3 hand/d17_residual_replay.py --frontier
python3 hand/d17_residual_replay.py --cuts
python3 hand/d17_residual_replay.py --replay 8
```

[Transfer witnesses](results/d17-residual-covers.json.gz) ·
[Width-11 signed cuts](results/d17-residual-cut11.json.gz)
