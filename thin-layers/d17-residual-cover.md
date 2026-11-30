# Smaller-width residuals for the D(17) descent

The case cover gives $D(17)\ge10$ through the sentinel descent, using
the established smaller-depth premises below. The saved ten-layer
sorter also passes all 131,072 binary inputs, giving $D(17)=10$.
[Seventeen-wire sorter](results/controls/sorter17_depth10.json)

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
family to 4,310. The positive completions are checked on all 2,048
binary inputs each.

## Compatibility of the fourth matching closes width 14

Consider a signed slice at cut three that contains an embedded
eleven-wire prefix image. Let $A$ be the set of pairs of free physical
wires that are unordered on that embedded image, so the image attests
both relative bit orders. In any hypothetical completion, let $M$ be its
fourth matching. The projection $M\cap A$ must be an allowed fourth
matching for the eleven-wire reference, mapped to the physical wires
of the slice.

Trace the fixed wires as sentinels through the fourth layer. A
comparison with a sentinel or on a pair ordered throughout the
reference image has a deterministic effect on the track map. Each
remaining real-real comparison gives one edge of $M\cap A$. Orienting
it min-first can interchange its two output tracks, which the suffix
wire map absorbs. Untangling then gives an eleven-wire completion with
that fourth matching. The earlier fourth-layer rules and the checked
five-layer refutations therefore constrain $M\cap A$. This applies to
slices whose reference has a valid depth-nine sorter.

Two projected matchings must agree on every edge in their common scope,
and their union must be a matching. The same test joins any number of
projections. Keep the edges selected so far and the scope on which their
presence or absence has been assigned. At the next slice, require
equality on the overlap before taking the union, and reject any shared
endpoints on distinct edges. After the last slice, further comparisons
can only use unassigned edges and unused wires.

For width-14 parent `(22, 51575)`, a slice using reference 106 leaves five
projected fourth matchings. A second slice, using reference 439, rules
out every joint choice. The first reference admits a depth-nine sorter.
Its five projections all contain $(0,8)$ and $(1,12)$. Of the 458
projections for reference 439, only the following numbers agree on the
30 common edges. Every agreement has a shared endpoint on distinct
edges.

| Other edges in the projection for 106 | Agreements |
| --- | ---: |
| $(3,10),(4,9),(5,6)$ | 0 |
| $(3,9),(4,10),(5,6)$ | 0 |
| $(3,6),(4,10),(5,9)$ | 1 |
| $(3,6),(4,9),(5,10)$ | 1 |
| $(3,6),(4,5),(9,10)$ | 2 |

The compatibility archive covers the 7,092 parents outside the earlier
4,310 transfer proofs, including all 36 diamond starts. The joined
catalogues have no compatible matching for 7,044 parents. Across the
last 48 parents, they leave 299 fourth matchings, each excluded by a
checked signed cut-four inclusion. [Fourth-matching archive](results/d17-fourth-compatibility.json.gz)

## Assembling the descent

The second-layer covers are checked on widths 11–14. At width 11 the
earlier fourth-layer rules close all 934 canonical three-layer prefixes
for $T_3(11,2)$, counting an empty third layer at each root. At width 12
the 3,749 exceptional children have exact image maps to the 787 saved
refuted prefixes or to a prefix with a good sentinel track. The checked
maps include one empty exceptional third layer. Signed slices on nine
or ten wires refute all 1,607 surviving width-12 fourth-image classes,
providing a second route to the width-12 bound. At width 13 the same
test covers all 27,582 exceptional children using the 6,238 saved
refutations and good-track prefixes. The witnesses give explicit wire
permutations and optional complements. [Exact exceptional image maps](results/d17-exceptional-image-covers.json.gz)

Good-track prefixes descend to the next smaller proved statement. This
gives $T_3(12,3)\ge10$, then $T_3(13,4)\ge10$, then $T_3(14,5)\ge10$.
The track lemma gives $D(17)\ge T_3(14,5)$. The proof uses the established
smaller bounds H9, its first-layer refinement, $D(11)\ge8$,
$\mathrm{SS}(9,8,2,3)$ and S11, along with the nine-real component
theorem. The descent checker also replays H9 on 50 prefixes and
$\mathrm{SS}(9,8,2,3)$ on 632 prefixes. [Sentinel descent](README.md#4-the-descent) · [Smaller-depth replay for S11](efficient-prefixes.md#92-an-independent-check-hash-free-fewer-facts)

## Replay

Run from `thin-layers/`. The base command checks all restriction
schedules and wire maps. `--frontier` recounts fourths and the extra
family's image invariants. `--cuts` and `--extra-cuts` check the signed
cuts and strict maps for the original and extra width-11 families. Both
options replay the narrower witness images before using their cuts.
They also check the fifth-matching intersections and positive
completions. `--alternate-cuts` checks the four new alternative
references. `--replay` adds the recorded eleven-wire fixed-fourth
refutations for each selected family. `--fourth-compatibility` uses the
checked narrow catalogues to close every exceptional width-14 parent.
`--descent-cover` verifies the second-layer covers, base, upper bound
and exact width-12 and width-13 exceptional image maps. It also checks
the signed cuts for the width-12 representatives. The first command
below replays the full case cover. The second uses the earlier
width-12 suffix checkpoint as an independent check. These commands use
no SAT solver.

```sh
python3 hand/d17_residual_replay.py --descent-cover --fourth-compatibility --replay 8
python3 hand/d17_component_replay.py --width 12 --verify --jobs 8 --checkpoint results/d17-component-width12.jsonl
```

The first command shares a native token backend across the cut archives.
Pass `--narrow-replay-cache DIR` to reuse completed native queries
across runs. Use the D(18) checkpoint directory's `narrow-replays`
subdirectory to share identical queries with the D(18) verifier.
The alternate-cut check also compares the reconstructed fourth
catalogues with the rows shared by the D(18) proof.
[Alternate fourth catalogues](results/d17-alternate-fourth-catalogues.json.gz)

[Earlier independent replay of the diamond starts](diamond-transfer.md#reproducing-the-checks)

[Transfer witnesses](results/d17-residual-covers.json.gz) ·
[Cuts for the first 50 references](results/d17-residual-cut11.json.gz) ·
[Cuts for the 52 extra references](results/d17-residual-extra-cut11.json.gz) ·
[Cuts for the four alternative references](results/d17-residual-alternate-cut11.json.gz)
