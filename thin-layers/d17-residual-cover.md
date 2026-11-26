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

## The width-13 exceptional family is closed

Each of the 6,238 saved width-13 exceptional-only representatives has a
12-wire restriction that fits either $(3,4,3)$ or $(3,3,4)$. The audited
cover uses 356 different restricted images. A second signed restriction
maps those 356 images to 50 width-11 prefixes using permutations and
global complement. Each second restriction schedules within one of
$(2,3,3)$, $(3,2,3)$ and $(3,3,2)$.

The earlier fourth-layer rules close one of the 50 prefixes. The other
49 have 209,804 fourth matchings in 73,904 exact image classes. The first
signed-cut pass and 521 fixed-fourth refutations left 33,644 terminal
images. The first nine-wire image bank reduces that count to 1,132.
A second bank of nine- and ten-wire images leaves 432 terminal images
before the recorded eleven-wire suffix replays. The fifth-matching
check below refutes 330 further classes, including six that had depended
on three terminal images with valid depth-nine completions.

The completed width-11 replays close 48 of the 50 references. References
106 and 115 have valid depth-nine completions. Of the 48 width-13
parents that used those two references, 45 have signed transfers to a
refuted reference and the remaining three close by the earlier
fourth-layer rules. Together these arguments close all 6,238 saved
width-13 exceptional classes without SAT.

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
sorters. The separate cut-four transfer now closes all 36 diamond
starts. [Diamond proof census](diamond-transfer.md)

All 623 width-12 references survive the earlier fourth-layer screens,
with 13,792,506 fourth matchings. On the 52 smaller references, the
same screens leave 631,732 matchings in 307,682 checked image classes.
The general $(3,4,4)$ lower bound remains open.
[Diamond proof census](diamond-transfer.md)

## Refutations transfer at cut four

Let $Y$ be the binary image of a fixed fourth matching. Any depth-nine
completion must sort $Y$ in five more layers. Choose free cut wires and
fix a binary word on the other wires. If this slice contains the image
of a shorter-width prefix after a wire permutation and optional global
complement, the same five layers give a completion of that prefix.
Trace the fixed wires as signed infinities through the suffix and
untangle the induced comparators on the free wires.

A two-layer prefix in this lemma yields a seven-layer completion.
On nine wires, the profiles $(3,3)$ and $(2,4)$ are forbidden by H9
and its first-layer refinement. The profile $(4,4)$ is forbidden on ten
wires by the one-sentinel consequence of H9. All profiles are forbidden
on eleven wires by $D(11)\ge8$. These two-layer witnesses exclude
6,608 classes in the 52-reference family, including four via ten wires.
Three-layer prefixes give the earlier depth-eight cuts, which exclude
10,217 further classes in this family.
[Seven-layer premises](late-layer-rules.md#application-to-d13)

The same transfer works with a specific four-layer prefix. We use
nine- and ten-wire signed restrictions of sampled fourth matchings to
find reusable images. Each such prefix is independently refuted at
depth nine by the five-layer rank-block and merger-clause checker. Its
image can then exclude any wider fourth matching that contains it in
a signed slice. The archive supplies a full wire map for each inclusion.

The first nine-wire bank adds 63,462 direct image exclusions for the
original 50 references and 242,272 for the 52 extra references. A bank
built from surviving cases adds 906 and 19,698 exclusions respectively.
For the extra family, the signed-cut total is 278,795 classes accounting
for 574,364 fourth matchings. Each strict same-width inclusion transfers
a five-layer refutation from its smaller image. Image size decreases
along the link, so the dependencies are acyclic. The 203,250 recorded
links reduce how many of the survivors require their own suffix check.

## Compatibility of the fifth matching

For a signed slice that contains the image of a narrow four-layer
prefix, record all its first suffix matchings that can extend to a
five-layer sort. Keep every matching of nonredundant comparators in
that layer, including the ones with idle wires. The suffix search can
still apply idle-comparator dominance at later layers.

Any eleven-wire fifth matching induces a matching on the slice's free
wires. Retain its edges whose endpoints are unordered on the narrow
image. Edges involving a fixed wire or an ordered pair act
deterministically and can be absorbed into the wire map. Changing
comparator orientation on a retained edge only permutes its two
outputs. Undo those permutations in the remaining suffix. The retained
edges must therefore be one of the narrow prefix's recorded matchings.
This condition is imposed separately for every signed slice of the same
eleven-wire image. A fifth matching must pass all of them. Any survivors
can be fixed before the four-layer replay.

In a 208-class pilot, up to five nine-wire slices reduce 2,119,816
candidate fifths to 126. They close 175 classes, including 172 where
each tested slice on its own admits a five-layer completion. In a
separate check using one slice and a fixed-fifth replay, 2,030 refuted
residual fifths close 72 sampled classes. A second one-slice sample
across 50 references refutes another 148 cases and finds two valid
completions. The archive keeps 310 fourth-image refutations from these
tests. With the recorded eleven-wire replays, the extra family has
18,979 terminal images among 28,450 classes and 56,359 fourth matchings.

Four exact width-11 prefixes in the extra family, references 308,
324, 408 and 557, admit depth-nine sorters. The original transfer
selected those targets for 464 width-14 parents, including five diamond
starts. All 464 have checked alternative signed transfers. The search
examined four new reference images for six of the transfers. Across
those images, signed cuts exclude 8,028 of 10,591 fourth-image classes.
Adding 850 strict inclusions leaves 1,713 terminal images before the
fifth-matching check. In a sample of 48, that check refutes 47 classes
and finds a valid depth-nine completion for reference 603. The two
parents in this group using 603 now transfer to reference 328.

The 15 width-14 parents that used references 106 and 115 also have
checked alternatives. Fourteen transfer to a reference refuted by the
width-13 work. The last now transfers to reference 345. This brings
the number of width-14 parents closed through the first reference
family to 4,310. The extra family and the new references still require
refutations. The positive completions are checked on all 2,048 binary
inputs each.

## Replay

Run from `thin-layers/`. The base command checks all restriction
schedules and wire maps. `--frontier` recounts fourths and the extra
family's image invariants. `--cuts` and `--extra-cuts` check the signed
cuts and strict maps for the original and extra width-11 families. Both
options replay the narrower witness images before using their cuts.
They also check the fifth-matching intersections and positive
completions. `--alternate-cuts` checks the four new alternative
references. `--replay` adds the recorded eleven-wire fixed-fourth
refutations for each selected family. These commands use no SAT solver.

```sh
python3 hand/d17_residual_replay.py
python3 hand/d17_residual_replay.py --frontier
python3 hand/d17_residual_replay.py --cuts --extra-cuts
python3 hand/d17_residual_replay.py --replay 8 --extra-cuts --alternate-cuts
```

[Transfer witnesses](results/d17-residual-covers.json.gz) ·
[Cuts for the first 50 references](results/d17-residual-cut11.json.gz) ·
[Cuts for the 52 extra references](results/d17-residual-extra-cut11.json.gz) ·
[Cuts for the four alternative references](results/d17-residual-alternate-cut11.json.gz)
