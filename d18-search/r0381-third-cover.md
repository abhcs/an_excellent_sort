# A complete third-layer cover for case n18-r0381

The two-layer image of `n18-r0381` is exactly the union of its 32
first-two-blind nine-wire images. Thus a common eight-layer suffix
for those restrictions would sort the entire two-layer image.

## The image is a product of small posets

The prefix acts independently on four consecutive four-wire blocks
and a final pair. On a four-wire block it compares `01 23 / 03 12`.
After two layers every lower-side value on wires 0 and 1 is at most
every upper-side value on wires 2 and 3. On binary data this says
either that the lower two wires are both zero or that the upper two
wires are both one. Each family occurs by putting two same-sign
extremes at the inputs so that both layers are blind. The two choices
give the cubes `00RR` and `RR11`, with intersection `0011`.
The final pair similarly has image `0R` or `R1`. The five independent
choices give $2^5=32$ signed restrictions covering all
$7^4\cdot3=7{,}203$ binary states.

## Third-layer census

The image is invariant under permutations of the four blocks and
independent swaps on each of their eight two-element sides. Global
duality reverses the two sides in each block and reverses the final
pair. These operations give a group of $4!\cdot2^8\cdot2=12{,}288$
symmetries. Applying a symmetry to the third matching may reverse
individual comparator orientations. Carry their fixed output
permutation into the suffix to transfer the completion.

Deleting redundant third comparisons leaves 136 possible edges.
There are **443,430,336** matchings on these edges and **98,740**
orbits under this group. The empty matching is included.

| Third-layer comparisons | Orbits | Excluded by a single sentinel |
| ---: | ---: | ---: |
| 0 | 1 | 1 |
| 1 | 5 | 5 |
| 2 | 49 | 2 |
| 3 | 362 | 0 |
| 4 | 2,308 | 0 |
| 5 | 9,797 | 0 |
| 6 | 25,876 | 0 |
| 7 | 36,453 | 0 |
| 8 | 21,486 | 0 |
| 9 | 2,403 | 0 |

The generator visits edges in increasing order. If a permutation
decreases a partial matching, the first edges of any mapped extension
are at most those of the mapped partial matching. Thus that branch
cannot contain the least matching of an orbit. The independent
Burnside count groups symmetries into conjugacy classes. For each
representative permutation a fixed matching is a union of complete
edge orbits with disjoint endpoints, which a vertex-subset recursion
counts.

The eight exclusions use $D(17)\ge10$. For each one-sentinel
placement, prune deterministic comparisons and schedule the retained
real comparisons as early as their track dependencies allow. A
third matching must retain some comparison that touches a track of
height two. If it does not, the restricted prefix fits in two
layers, and the seven remaining layers would give a depth-nine
sorter on seventeen wires.

The [matching replays](r0381-sparse-thirds.md)
exclude the other 47 classes with at most two comparisons and all
362 classes with exactly three. They also exclude all six
four-comparison classes supported on two of the original blocks
and the five other four-comparison classes that stay within
the blocks. The other 98,312 third-layer classes remain open
under this cover.

```sh
python3 d18-search/r0381_third_cover.py
```

## Adding comparisons on idle wires

Let $X$ be the image before the third matching. A comparison
on two idle wires can be added whenever some orientation of
it maps $X$ into $X$. The added comparisons commute with the
original matching, because they have disjoint endpoints.
Consequently the augmented image is contained in the original
third-layer image, with the output wires of any reversed
comparisons exchanged. Apply the original sorting suffix with
those input wires permuted and untangle its comparators. This
gives an ascending network which sorts into a fixed output
order. Its action on the already sorted inputs forces that
order to be the natural one.

For `n18-r0381`, the augmentable nonredundant pairs are the
eight same-side pairs in the squares and the 64 pairs joining
a lower wire to an upper wire of a different block. A
same-side swap preserves the image. A comparison between
blocks preserves it when it lowers the lower-side wire and
raises the upper-side wire. The verifier checks both orientations
of every nonredundant pair directly.

If an augmented matching leaves both lower and upper wires
idle, the idle wires must all be in the same block. Within a
square at most one idle wire is allowed on each side. If only
one role is idle, there can be at most one idle wire per block.
The number of idle wires is even, so in every case there are
at most four. Thus a hypothetical depth-ten completion gives
one with a third matching of at least seven comparisons that
admits no further addition.

| Comparisons in a maximal augmented third matching | Orbits |
| ---: | ---: |
| 7 | 894 |
| 8 | 10,639 |
| 9 | 2,403 |
| **Total** | **13,936** |

The same argument can use the actual image after the chosen
third comparisons. An unused pair can be added if some orientation
of its comparator preserves that image. Comparisons on disjoint
wires commute, so this is still an augmentation of the third
matching. It removes 42 more orbits from the exclusion search.
It suffices to exclude the remaining 13,894 orbits, comprising
874 with seven comparisons, 10,617 with eight, and 2,403 with nine.

### Transferring thirds to earlier two-layer starts

For a proof across the full two-layer cover, order its cases by
case ID and suppose a depth-ten completion starts in the first
case that admits one. Choose an isolated four-wire component of
layers two and three. Condition on the exterior wire assignment at
cut one. Replace the two local layers by matchings whose image in
every fiber is contained in the old image after one fixed output
permutation. The exterior comparisons stay fixed and act on the
same exterior word. Suffix transfer gives a completion of the
replacement prefix.

If the replacement cut-two image is equivalent to an earlier
cover case, it gives a completion there. This contradicts the
choice of the first case. The verifier checks equivalence to the
earlier cut-two image and inclusion on the full cut-three image.

For example, take the third that compares `0–1 2–3 4–5 6–7
8–9 10–11 12–13 14–15`. On wires `0, 1, 2, 3`, replace
second `0–3 1–2` and third `0–1 2–3` by second `0–2 1–3`
and third `1–2`. Both versions send the product of the two
sorted pairs to local binary masks `0, 8, 12, 14, 15`.
The new second layer yields the cut-two image of `n18-r0171`
up to a permutation.

| Earlier start | Size seven | Size eight | Size nine | Total |
| --- | ---: | ---: | ---: | ---: |
| `n18-r0169` | 32 | 166 | 0 | 198 |
| `n18-r0170` | 0 | 78 | 0 | 78 |
| `n18-r0171` | 18 | 546 | 158 | 722 |
| `n18-r0346` | 75 | 809 | 214 | 1,098 |
| **Total** | **125** | **1,599** | **372** | **2,096** |

The same replacement works on six wires that form one component
or a union of components. A local output permutation must work
for every cut-one fiber. To find it, compare the number of zeros
and ones on each wire at each weight in each fiber. An inclusion
can map a wire only to one with room for both counts. The
verifier tries the surviving permutations and checks the full
image inclusion.

For example, use third `0–1 2–4 3–5 6–10 8–9 12–13 14–16`.
On wires `12–17`, replace second `12–15 13–14` and third
`12–13 14–16` by second `14–16 15–17` and third `12–17 15–16`.
Map the six local output positions in order to
`14, 17, 12, 13, 15, 16`. The 14 resulting cut-three words
are contained in the original 16. The new second gives the
cut-two image of `n18-r0171` up to a permutation.

| Earlier start | Further size-seven transfers | Further size-eight transfers | Further size-nine transfers | Total |
| --- | ---: | ---: | ---: | ---: |
| `n18-r0161` | 6 | 30 | 3 | 39 |
| `n18-r0162` | 1 | 29 | 8 | 38 |
| `n18-r0169` | 61 | 377 | 72 | 510 |
| `n18-r0170` | 9 | 23 | 0 | 32 |
| `n18-r0171` | 140 | 241 | 0 | 381 |
| `n18-r0216` | 8 | 101 | 32 | 141 |
| `n18-r0377` | 2 | 1 | 0 | 3 |
| **Total** | **227** | **802** | **115** | **1,144** |

The four- and six-wire rules transfer 3,240 of the 13,894
third orbits. The ordered cover keeps 522 seven-comparison,
8,216 eight-comparison, and 1,916 nine-comparison thirds when
`n18-r0381` is the first possible start. The earlier cases
are still part of the cover.

```sh
python3 d18-search/r0381_third_cover.py --earlier-starts
```

### Using different realizations of the same cut-two image

Each four-wire diamond of `n18-r0381` has three useful two-layer
realizations. In the local wire order `0, 1, 2, 3`, all three
produce the same seven binary masks
`0, 4, 8, 12, 13, 14, 15`.

| Choice | First layer | Second layer |
| --- | --- | --- |
| 0 | `0–1 2–3` | `0–3 1–2` |
| 1 | `0–2 1–3` | `0–3 1–2` |
| 2 | `0–3 1–2` | `0–2 1–3` |

Replacing any of the four diamonds preserves the entire cut-two
image, since the diamonds and the sorted pair are independent.
The same third therefore gives the same cut-three image in all
these realizations. Different first and second matchings can expose
different local replacements into earlier starts.

The replay tries the following four realizations in order on the
orbits that survive the preceding earlier-start rules. It verifies
equality of the full cut-two images and checks every new transfer.

| Choices on the four diamonds | Further size-seven transfers | Further size-eight transfers | Further size-nine transfers | Total |
| --- | ---: | ---: | ---: | ---: |
| `2, 2, 2, 2` | 115 | 1,748 | 524 | 2,387 |
| `1, 2, 1, 2` | 66 | 617 | 147 | 830 |
| `0, 0, 1, 2` | 18 | 198 | 46 | 262 |
| `2, 0, 0, 0` | 6 | 58 | 9 | 73 |
| **Total** | **205** | **2,621** | **726** | **3,552** |

The replay then tries the other 76 realizations from the three
choices on each diamond. They transfer another 80 seven-comparison,
939 eight-comparison, and 240 nine-comparison thirds.
Across all 81 realizations, 8,051 of the 13,894 orbits transfer to
earlier cases. If `n18-r0381` is the first possible start, the
remaining census has 237 seven-comparison thirds, 4,656
eight-comparison thirds, and 950 nine-comparison thirds.

```sh
python3 d18-search/r0381_third_cover.py --equivalent-prefixes
```

### Eight- and ten-wire earlier-start transfers

The same fiber inclusion works on an isolated eight- or ten-wire
component of layers two and three. Matchings on eight wires are
enumerated in full. On ten wires, each replacement layer must
retain all but at most two of its old comparisons. At each binary
weight every candidate destination needs room for both the ones
and the zeros of its proposed source wire. The verifier searches
the resulting permutation domains and checks the resulting
inclusion against the entire 18-wire cut-three image. It also
checks equivalence of the revised cut-two image to the earlier
cover case.

For `n18-r0381`, start with the frontier after the four- and
six-wire rules on all 81 diamond realizations. Try the original
realization and the four additional realizations listed above
at each wider support size.

| Third comparisons | After four and six wires | After eight wires | After ten wires |
| ---: | ---: | ---: | ---: |
| 7 | 237 | 178 | 144 |
| 8 | 4,656 | 3,725 | 3,213 |
| 9 | 950 | 718 | 516 |
| **Total** | **5,843** | **4,621** | **3,873** |

The wider supports transfer 1,970 additional orbits. The
ordered proof can omit all 10,021 transferred branches once
earlier cover cases have been excluded.

```sh
python3 d18-search/r0381_third_cover.py --wide-earlier-starts
```

### Applying the shared second comparisons before a rewrite

Let $B$ and $B'$ be the old and proposed second matchings.
Let $S$ contain every endpoint of $B\mathbin{\triangle}B'$
and its mate in the old third matching $T$, if it has one.
Then $T$ has no comparison crossing the boundary of $S$.
All second comparisons with an endpoint outside $S$ belong
to both $B$ and $B'$. Apply every shared comparison to the
first-layer image before constructing the fibers on $S$.
They commute with the remaining second comparisons in both
networks because both second layers are matchings.

Condition on each exterior word of this new image. Replace
the two remaining local matchings if the revised local
output image lies inside the old one for every fiber, under a
single permutation of $S$. The exterior third comparisons
act on the same word on both sides. The inclusion therefore
holds at cut three of the full networks. This works when
$S$ covers only part of a long alternating component of
$B\cup T$.

For example, on $(10,13,14,16,17)$ in the original realization
of `n18-r0381`, the old second comparison `13–14` becomes
`13–16 14–17`. The old third compares `10–14 13–16` there.
Use `10–16 13–14` and swap output wires 14 and 16. The new
second image is equivalent to `n18-r0169`. The six local
fibers, with exterior values fixed after the shared second
comparisons, give the following inclusion check. Each mask
stores a set of binary words as bits, numbering the five wires
in the order above from least to most significant.

| Input fiber | Old output | Revised output after the swap |
| --- | --- | --- |
| `0x0a0a000a` | `0x30300030` | `0x20300030` |
| `0x0f0f000f` | `0x31310031` | `0x30310031` |
| `0x88880088` | `0xa0202020` | `0xa0200020` |
| `0xaaaa00aa` | `0xb0302030` | `0xb0300030` |
| `0xcccc00cc` | `0xf0303030` | `0xf0300030` |
| `0xffff00ff` | `0xf1313031` | `0xf1310031` |

The verifier considers edits of at most two old second
comparisons. For `n18-r0381`, the eight edits leading to
`n18-r0169` replace one comparison of a diamond by two that
join its endpoints to the final pair. Across the five
realizations, these edits transfer 3,388 of the 3,873
retained thirds, including all 144 of size seven. After
transfers specifically to `n18-r0169`, 288 size-eight
and 197 size-nine thirds remain. The same replay then tries
the other earlier cases. On the original prefix realization
that step transfers another 236 branches, leaving 118 of
size eight and 131 of size nine. The realization with choice
`(2,2,2,2)` transfers 22 more size-eight branches to
`n18-r0161`. The choice `(1,2,1,2)` transfers another seven,
leaving 89 size-eight and 131 size-nine thirds. Applying
`(0,2,2,1)` next transfers nine more size-eight branches to
`n18-r0161`. The realizations `(2,0,0,0)` and `(1,1,2,0)`
transfer another eight and one to that case. This leaves 71
size-eight and 131 size-nine thirds before the fourth-layer
replays. If `n18-r0381` is the first possible start, its third
matching needs at least eight comparisons.

```sh
python3 d18-search/r0381_third_cover.py --wide-earlier-starts --shared-second
```

### Tracking the obligations for a standalone exclusion

The two-layer cover reduces the search to representative images on
the same eighteen wires. A recursive suffix problem is specified by
its wire count, layers remaining, and image up to output permutation and
duality. A signed restriction gives a child on fewer wires. An
impossible child excludes its parent. A child's catalogue can also
give necessary conditions on the next matching. A parent matching
must induce an allowed choice in every child, so an empty join
across their shared wires proves exclusion.

Image inclusion gives another reduction at the same width and depth.
If a mapped image $Y$ lies inside $X$, any suffix for $X$ would also
sort the mapped $Y$. Thus a fixed-image exclusion for $Y$ can close
every such $X$. It can be used independently of the history by which
the parent was normalized.

A standalone exclusion of `n18-r0381` has to account for all
13,894 normalized thirds. Each transfer replaces one obligation
with the exclusion of a specific prefix at its destination. The
output records that prefix and the wire permutation that embeds
its cut-three image into the original image. A replay can use any
exclusion of that image to close the original branch, including
an exclusion reused from another transfer.

To identify repeated targets, carry each target third to the
representative of its destination cut-two image and take its
orbit under that image's symmetries. Any changed comparison
orientation acts as a fixed swap on the third-layer output.
Thus targets in the same orbit need one suffix proof. In the
3,388 shared-second transfers to `n18-r0169`, this gives
2,996 distinct target thirds.

The generator checks that the transferred thirds and the 202
direct thirds partition the normalized census. A transfer
conditioned on a fourth layer in a later replay also needs
an exclusion of its specified destination prefix.

The image cover also tries adding comparisons on third-idle
wires. Two disjoint comparisons that each preserve the cut
image in some orientation preserve it when composed in
those orientations. They can be added in the same layer.
This gives a direct link even when the target reached by
either single addition is absent from the proof inventory.
When the resulting image is strictly smaller and equivalent
to another target, that target suffices for both.
Every equivalent realization can supply such a link. The
verifier checks each image inclusion and works up in order of
increasing image size, so each smaller target has already been
assigned a destination. Any reachable checked lemma takes
precedence over an open target. The verifier composes the
output maps and checks the final inclusion against every
source third.

For example, one seven-comparison target has third matching
`0–1 2–4 3–5 6–8 7–10 11–14 15–16`. Adding `9–17` and
`12–13` to its actual cut-three image reduces it from
2,723 to 2,155 states. A checked wire map takes an existing
nine-comparison target into that smaller image. The same
suffix proof can therefore close both targets.

The full census has 13,393 listed target prefixes and 12,845
distinct cut-three images up to permutation and duality.
The paired additions increase the strict links from 660 to
704 and add outgoing links from four more images, for a
total of 527. The resulting cover assigns the 13,894 source thirds to 12,318
proof targets. Eighteen fixed lemmas already exclude twenty
source thirds. One of those sources has a smaller open
target as well as a route to a checked lemma.

```sh
python3 d18-search/r0381_third_cover.py --standalone-obligations /tmp/r0381-obligations.json
python3 d18-search/r0381_obligation_cover.py /tmp/r0381-obligations.json /tmp/r0381-covered-targets.json
```

Each entry in the resulting `targets` list specifies three
fixed layers. Copy an entry to a JSON file and use
`signed_branch_replay.py --fixed-third` to check it. This
replay may maximize the fourth matching and each subsequent
matching. It allows fourth comparisons on two third-idle
wires and uses no rule that moves a comparison into the third
or rewrites the third itself.

The cover looks for published fixed-prefix lemmas under exact
image equivalence. Each `fixed_lemmas` entry gives the name of
one replay and an output map from its image to the target
image. Every source pointing to that target can use the same
lemma. Recheck a named lemma once with
`signed_branch_replay.py --fixed-lemma NAME`. To update an
existing image cover after adding lemmas, run
`r0381_obligation_cover.py --reuse-fixed-lemmas` with the
old cover and the desired output file. Rebuilding from the
original obligations can also find routes to the new lemmas
through intermediate images.
Pass `--fourth-checkpoints DIR` to include completed
fixed-third receipts from the same proof implementation.
Rechecking the cover with the completed `11858` receipt
and the archived strict inclusions verifies 20 targets
and 24 source thirds.

### The completed suffix proof for target 11858

All 379 native partitions of the [fixed three-layer
target](results/r0381-11858-fixed-third.json) are closed.
The normalized enumeration covers 17,644,535 fourths.
The projected join leaves 447,467. The archive, catalogue
and cut-four checks leave 226,634 for fifth enumeration.
The suffix checks exclude all 28,589,904 fifths.

The target has 2,155 binary outputs after layer three.
The listed wire maps embed all of them into the
corresponding `n18-r0381` cut-three images. They fix
wires 0 through 12 and preserve the bit values.

| Third of the source | Destinations of wires 13 through 17 | Source image size |
| --- | --- | ---: |
| `0–1 2–4 3–5 6–8 7–10 11–14 12–17 15–16` | `15 13 14 17 16` | 3,059 |
| `0–1 2–4 3–5 6–8 7–10 9–14 11–15 12–13` | `16 13 15 17 14` | 2,850 |
| `0–1 2–4 3–5 6–8 7–10 9–14 11–17 12–16` | `13 16 17 15 14` | 2,989 |
| `0–1 2–4 3–5 6–8 7–10 9–14 11–15 12–17` | `16 13 15 17 14` | 3,047 |

Any seven-layer suffix sorting a listed source image
would sort the embedded target image. The one target
proof therefore excludes all four fixed source thirds.
For the third row the archive also verifies a map into
its current 2,572-state proof target. The fourth row
is routed directly to `11858` using its source image.
The verifier checks the maps against the actual binary
images and requires a completed proof of the 2,155-state
target before using them.
[Stored maps](results/r0381-fixed-image-inclusions.json)

```sh
python3 d18-search/signed_branch_replay.py \
  --fixed-third d18-search/results/r0381-11858-fixed-third.json \
  --fourth-checkpoints /tmp/d18-11858-fourths
```

The saved proof used the native fourth executable from
the earlier replay. The current verifier reproduces its
request byte for byte and reproduces the partition plan.
The terminal audit reads the matching native and suffix
receipts. The ordinary replay command can regenerate
the proof with the current executables.

### The completed suffix proof for target 7574

The [fixed three-layer target](results/r0381-7574-fixed-third.json)
has 2,361 binary outputs. The audit regenerates the exact
fourth request and all 374 partition IDs. There are 10,711,008
fourth candidates and 36,028 projected survivors. The checked
cut-four views leave 11,749 fourths. The audit verifies the
receipt for each of the 229 nonempty partitions, covering all
247,977 fifth matchings.

The image cover embeds this target in three source images of
`n18-r0381`. The maps fix wires 0 through 11 and preserve the
bit values. Each row lists the destinations of wires 12 through 17.

| Third of the source | Destinations | Source image size |
| --- | --- | ---: |
| `0–1 2–4 3–5 6–8 9–12 10–17 13–16 14–15` | `12 13 16 14 15 17` | 2,826 |
| `0–1 2–4 3–5 6–8 9–16 10–14 12–13 15–17` | `16 12 13 15 17 14` | 2,838 |
| `0–1 2–4 3–5 6–8 9–16 10–14 12–13` | `16 12 13 17 15 14` | 3,210 |

The cover checker verifies all three strict inclusions against
the source images and uses the completed target receipt for
each. Together with the earlier fixed proofs, this covers
27 source thirds through 21 proved targets.

```sh
python3 d18-search/signed_branch_replay.py \
  --fixed-third d18-search/results/r0381-7574-fixed-third.json \
  --fourth-checkpoints /tmp/d18-r0381-fourths
```

### Two standalone exclusions sharing a fixed prefix

In `n18-r0169`, fix the third matching
`0–4 1–5 2–8 6–9 10–12 11–13 14–15 16–17`.
Its 2,874 cut-three states embed into two source images of
`n18-r0381` by a single wire swap in each case.

| Third of the source | Swap on the target image | Source image size |
| --- | --- | ---: |
| `0–4 1–5 2–8 6–9 10–12 11–13 14–16` | 16, 17 | 3,716 |
| `0–4 1–5 2–8 6–9 10–12 11–13 14–16 15–17` | 15, 16 | 3,232 |

The fixed-prefix replay tests 1,879,156 fourth matchings.
The projected fifth test leaves 383, and the cut-four
views leave 356. They admit 8,195 fifth matchings.
Signed mate contradictions exclude 8,184 and the rank
test excludes the other 11. The same target therefore
excludes both source thirds with their first three layers fixed.

```sh
python3 d18-search/signed_branch_replay.py --r0381-fixed-transfer
```

Another fixed target of `n18-r0169`, with third matching
`0–1 2–4 3–5 6–8 7–9 10–12 11–16 13–17`, also covers two
sources in the full image cover. The replay screens 5,081,284
fourths. Of the 1,465 that pass the projected fifth test,
1,087 survive the cut-four views. They admit 25,472 fifth
matchings. Mate contradictions exclude 25,309 and the rank
test excludes 163.

```sh
python3 d18-search/signed_branch_replay.py --fixed-lemma n18-r0169-third-4045
```

### Reusing the full D(13) bound at cut four

Suppose a signed slice of the cut-four image contains a
wire-permuted or dual image of a two-layer network on thirteen
wires. A six-layer suffix would sort that image after routing
the fixed extremes out of the remaining layers. Prepending the
two reference layers would then give an eight-layer sorter on
thirteen wires. This contradicts the
[independently checked bound](../thin-layers/efficient-prefixes.md#92-an-independent-check-hash-free-fewer-facts)
$D(13)\ge9$.

The same witness can exclude a family before constructing
their cut-four images. Take one signed cut-three preimage of
the reference under a seed fourth. Record the seed's effective
comparisons on this support. A real pair is effective exactly
when both input orders occur on the support. Every fourth
whose intersection with those unordered pairs agrees with
the seed's has the same effect on the support up to wire
permutation. Other comparisons only route real tracks or
fixed extremes.

The checker replays six supports on five size-five thirds.
Each support has 468 to 623 words. The six patterns retain
at most two effective comparisons, and three retain none.
Together they exclude 1,245,517 matchings in the shifted
fourth-edge graphs. Of those, 2,545 also satisfy the earlier
count bounds and the two-layer path-shift test. All 2,545 are
on `n18-r0047`, whose size-five proof already used the narrow
catalogues. These counts precede the projected catalogue join.

```sh
python3 d18-search/d13_fourth_families.py
```

### Reusing eleven-wire exclusions from D(17) at cut four

After the fourth layer of a hypothetical depth-ten sorter,
six layers remain. The [original D(17) residual proof](../thin-layers/d17-residual-cover.md#the-width-13-exceptional-family-is-closed)
excludes six-layer completions of 48 particular eleven-wire
images. If a signed slice of a cut-four image contains any
of these narrower images, the six-layer wide suffix would
give a six-layer suffix on that image. Tracing the seven
fixed wires as signed extremes and untangling preserves the
depth bound.

For the fixed third named `n18-r0381-third-23880`, consider
the fourth `0–3 1–17 2–5 4–16 6–15 7–11 8–9 10–14 12–13`.
Fix ones on wires `11 14 16` and zeros on `0 2 8 9`.
In the free-wire order `5 6 10 12 3 7 15 1 17 13 4`,
the slice contains D(17) reference 82. Its three layers
are `1–2 5–6 7–8 / 2–6 4–8 / 0–2 3–9 7–10`.
The verifier applies this map to every state in the
eleven-wire image.

| Fixed-prefix lemma | Fourths after the earlier cut-four views | Excluded by D(17) | Fourths for the fifth replay |
| --- | ---: | ---: | ---: |
| `n18-r0381-third-23880` | 5 | 2 | 3 |
| `n18-r0381-third-24063` | 45 | 34 | 11 |
| `n18-r0381-third-35105` | 71 | 27 | 44 |
| `n18-r0169-shared-transfer` | 356 | 214 | 142 |
| `n18-r0169-third-4045` | 1,087 | 505 | 582 |
| **Total** | **1,564** | **782** | **782** |

The fixed-prefix replay checks each image inclusion before
using the exclusion. The D(17) proof supplies the narrower
facts, whole-image witness checks supply the transfers, and
the fifth replay handles the remaining fourths. A fresh replay of
the original archive verified its 217 narrower suffix templates,
619 recorded suffix refutations, and all 48 closed references.

```sh
python3 thin-layers/hand/d17_residual_replay.py --cuts --replay 4
python3 d18-search/signed_branch_replay.py --fixed-lemma n18-r0169-third-4045 --d17-cut-bank
```

### Requiring an effective fourth comparison on a hard eleven-wire slice

The same narrow exclusions can apply one layer earlier. Suppose a
signed slice at cut three contains an embedded eleven-wire image
from the D(17) bank. Call two of its real wires unordered if
both relative orders occur in the embedded image. If the fourth
matching contains no comparison between unordered real wires,
every fourth comparison has a fixed effect on the embedded
image. A comparison of two ordered reals is an identity or a
fixed swap. A comparison with a signed extreme routes a real
wire independently of its value. The resulting cut-four image
therefore still contains the hard narrow image, in a new wire
order and with the fixed values routed accordingly. The six
remaining layers cannot sort it.

Each checked embedding thus supplies a set of fourth comparisons
from which at least one must occur. The verifier packs 64 such
requirements into each word. Selecting an edge covers every
requirement containing it. The fourth enumerator checks this
condition before constructing the projected fifth problem.

The following counts apply the fixed-third comparison rules
before fourth symmetries, path rewrites, and projected fifth
tests. The last row is tested with its third fixed, and its
separate ordered replay closes it. These are counts of
candidate matchings.

| Third | Candidates | Candidates with the D(17) requirements |
| --- | ---: | ---: |
| `n18-r0381-third-23880` | 12,947,915 | 6,486,993 |
| `n18-r0381-third-24063` | 10,672,812 | 4,603,299 |
| `n18-r0381-third-35105` | 12,012,936 | 6,139,618 |
| `n18-r0169-shared-transfer` | 17,791,516 | 9,045,987 |
| `n18-r0169-third-4045` | 21,710,011 | 11,105,583 |
| `0–1 2–4 3–10 6–14 7–15 8–9 11–16 12–17` | 29,670,985 | 13,420,691 |
| **Total** | **104,806,175** | **50,802,171** |

```sh
python3 d18-search/signed_branch_replay.py --fixed-lemma n18-r0381-third-23880 --d17-early-cuts
```

For the fixed third `0–4 1–5 2–8 3–14 6–15 9–12 10–16 13–17`
of `n18-r0381`, the bank supplies 2,231 extra fourth comparison
requirements. The replay keeps the third fixed and retains
951,444 fourth candidates after those requirements and
symmetry tests. All fail the projected fifth test. The
exclusion can be used at any equivalent cut-three image
with seven layers left.

Eleven more thirds of `n18-r0381` close with the third fixed
under the same requirements.

| Third | Additional scopes | Fourth candidates | Projected survivors | Survivors after cut-four views |
| --- | ---: | ---: | ---: | ---: |
| `0–4 1–6 2–8 3–9 7–14 10–15 11–16 12–17` | 3,193 | 1,182,727 | 0 | 0 |
| `0–1 2–6 3–16 4–8 5–17 7–12 10–14 11–15` | 1,953 | 2,043,497 | 1 | 0 |
| `0–1 2–6 3–7 4–8 5–17 9–12 10–13 14–16` | 2,046 | 2,943,243 | 0 | 0 |
| `0–1 2–6 3–16 4–10 5–11 7–14 8–15 12–17` | 3,061 | 2,506,645 | 3 | 3 |
| `0–1 2–4 3–6 5–8 7–16 10–14 11–15 12–17` | 1,941 | 2,850,005 | 0 | 0 |
| `0–1 2–6 3–7 4–10 8–17 11–14 12–13 15–16` | 1,792 | 5,664,438 | 60 | 35 |
| `0–1 2–4 3–16 5–10 6–14 7–15 8–17 11–12` | 2,980 | 2,067,951 | 1 | 1 |
| `0–1 2–4 3–10 5–17 6–7 8–12 9–13 14–16` | 1,897 | 5,288,419 | 6 | 6 |
| `0–4 1–5 2–8 6–14 7–15 9–12 10–16 13–17` | 2,295 | 381,577 | 6 | 0 |
| `0–1 2–4 3–10 6–14 7–15 8–9 11–16 12–17` | 1,715 | 5,712,225 | 52 | 28 |
| `0–1 2–4 3–5 6–10 7–16 8–14 11–15 12–17` | 3,087 | 3,117,363 | 0 | 0 |

For the row with three survivors, the D(17) cut-four bank excludes one of the
three fourths. The remaining two admit eleven fifth matchings,
all excluded in the suffix replay.
For the row with 35 survivors, the cut-four bank excludes 11 fourths.
The other 24 admit 267 fifth matchings. The cut-five bank excludes
all 267, including 162 by the checked family projections.
For the row with six survivors, the cut-four bank excludes three of
them and the cut-five bank excludes all eleven fifths of the other
three fourths.
For `n18-r0381-third-21759`, the cut-four bank excludes 16 of
28 surviving fourths. All 24 fifths on the other twelve fourths
are excluded at cut five, eight by the checked projection families.

For `n18-r0381-third-59270`, the common fifth-matching test
excludes all six projected survivors. Five of the six also
have direct eleven-wire cut-four refutations. Reference 10
from D(17) refutes four, and reference 89 refutes one.

The remaining fourth is
`0–1 2–9 3–8 4–5 6–7 10–12 11–17 13–16 14–15`.
Eight signed views suffice for its common-fifth contradiction.
The reference numbers index the two-layer `templates` in the
[sparse-third archive](results/r0381-sparse-thirds.json.gz).
The other template is the product of four sorted pairs.
Each row checks image inclusion with the indicated real wire
order and fixed ones. The last column counts compatible unions
of the projected fifth matchings through that row.

| Reference | Real wires | Fixed ones | Complement | Compatible unions |
| --- | --- | --- | --- | ---: |
| 4 | `4 5 10 9 3 11 6 12 7` | `8 14 15 16 17` | no | 601 |
| 4 | `5 4 8 12 11 9 7 3 6` | `14 15 16 17` | yes | 616 |
| Four pairs | `3 8 4 5 6 7 12 16 11` | `14 15 17` | no | 552 |
| Four pairs | `3 8 4 5 11 17 12 6 16` | `7 14 15` | no | 441 |
| Four pairs | `4 5 6 7 11 17 12 3 16` | `8 14 15` | no | 203 |
| Four pairs | `5 3 6 7 9 11 10 12 13` | `8 14 15 16 17` | no | 65 |
| 60 | `9 12 6 14 7 4 15 11 5` | `3 8 16 17` | no | 38 |
| 1 | `4 1 11 0 12 7 9 10 6` | `3 5 8 14 15 16 17` | yes | 0 |

For `n18-r0381-third-23566` the only surviving fourth is
`0–3 1–17 2–5 4–16 6–7 8–9 10–12 11–13 14–15`.
Each of its three possible fifths contains
`0–12 1–3 4–6 5–9 7–10 8–11 13–17`. The following cut-five
inclusions check the three cases. Real wires are listed in narrow
template order. Wires outside the real and fixed-one lists are
fixed to zero.

| Additional fifth comparison | D(17) template | Real wires | Fixed ones | Complement |
| --- | ---: | --- | --- | --- |
| none | 2927 | `12 16 6 7 9 14 17 11 13` | `10 15` | yes |
| `14–16` | 2991 | `4 9 7 11 13 12 17 6 14` | `10 15 16` | no |
| `15–16` | 2927 | `12 15 6 7 9 14 17 11 13` | `10 16` | yes |

```sh
python3 d18-search/signed_branch_replay.py --fixed-lemma n18-r0381-third-58149 \
  --fixed-lemma n18-r0381-third-63963 --fixed-lemma n18-r0381-third-40077 \
  --fixed-lemma n18-r0381-third-34527 --fixed-lemma n18-r0381-third-40423 \
  --fixed-lemma n18-r0381-third-7058 --fixed-lemma n18-r0381-third-35340 \
  --fixed-lemma n18-r0381-third-23566 --fixed-lemma n18-r0381-third-19501 \
  --fixed-lemma n18-r0381-third-59270 --fixed-lemma n18-r0381-third-21759 \
  --fixed-lemma n18-r0381-third-5344
```

### Replay cost and reuse

A fixed-prefix batch can replay each nine-wire catalogue and compile
each verifier once. Narrow-image lookups and unchanged cut-three
data are shared, and the fifth replay reuses the nine-wire fibers
already extracted for its surviving fourths. The native fifth
enumerator takes up to 64 requests under one catalogue header.
On 65 fourths from `n18-r0169-third-4045`, separate and batched
requests produced the same 373 fifths. Enumeration took 49.41
seconds separately and 4.0 seconds in a batch and its final
request. The timing excludes preparation of the signed views.

At cut four, a checked signed image can often close several matchings
in exactly the same position. The bank tries the last 128 successful
maps before searching for a new one. On the five fixed-prefix cases
above, this closes the same 782 fourths and avoids a fresh signed
search for 352 of them. Each reused proof is checked against the
current whole image. The five reduced suffix replays close all
36,606 remaining fifth matchings, compared with 43,044 fifths
before the eleven-wire exclusions.

Exact wide-image grouping replaces 13,894 source thirds by 12,318
targets. In the full grouping, 11,107 targets each cover one
source. The narrow proof banks offer reuse even when the wide
images are unrelated. A trial using exact fourth projections of
only the two-layer ancestors of the 48 D(17) references excluded
zero of the 1,564 sampled fourth survivors. The direct cut-four
image inclusions and the cut-three comparison requirements above
both give stronger coverage in these cases.

For `n18-r0381-third-23880` the packed test and the ordinary
scope enumerator give exactly the same count of 6,486,993.
The count-only passes took 21.0 and 97.3 seconds respectively
in one run, with the 27.8-second scope setup shared. This
isolates the cost of testing the extra requirements. Full-run
timing also includes the projected fifth tests and suffix replay.

### Reusing nine-wire exclusions from D(17) at cut five

The original D(17) cut archive supplies 207 nine-wire images
with five layers left. The fifth replay tries to embed one
of these images in a signed slice before it prepares any
sixth-layer catalogue. It checks the whole-image inclusion
for every witness, including reused witnesses. Ten- and
eleven-wire archive images supply additional cuts if a
fifth survives the usual sixth-layer tests.

For the five fixed-prefix replays in the cut-four table,
the nine-wire archive excludes all 36,606 fifth matchings.
Of these, 30,124 reuse an embedding already checked in the
same fixed-prefix replay. No sixth-layer catalogue is built.

For an example that survived the older catalogue test, in the third branch
`0–1 2–4 3–5 6–8 7–9 10–12 11–16 13–17 14–15`, use the fourth
`0–10 1–14 2–6 3–7 4–5 8–9 11–15 12–17 13–16` and fifth
`0–13 1–16 2–3 4–8 5–9 6–7 10–11 12–14 15–17`.
The cut-five slice with wire 17 fixed to one and the other
nonreal wires fixed to zero contains the 84-state image of
template 3005 in the original D(17) width-11 cut archive.
Its nine real wires in template order are
`11 12 14 7 5 8 9 16 15`. That narrower template has a checked
five-layer refutation. Thus this particular fifth is excluded
by a direct signed image inclusion.

```sh
python3 d18-search/signed_branch_replay.py --d17-cut-bank \
  --fixed-lemma n18-r0381-third-23880 --fixed-lemma n18-r0381-third-24063
```

### Fifths that preserve the same signed projection

Fix a signed fiber $A$ of a cut-four image. Let $E(A)$ be
the pairs of free wires whose two relative orders both occur
in $A$. Suppose a fifth matching $M$ sends $A$ to an image
containing a checked nine-wire refutation from D(17).
Every fifth matching $M'$ with
$M'\cap E(A)=M\cap E(A)$ gives the same image on the nine
real tracks up to a permutation. The common comparisons
between unordered reals act identically. All other comparisons
on the fiber are identities, fixed swaps or routes past
sentinels. These effects are independent of the real values.
Thus the local matching $M\cap E(A)$ is a forbidden projection
for the whole family of fifths, with the same five layers left.

To find $A$, trace the known output placement backward through
$M$. A comparison between a real and a fixed value has two
possible real input positions. A comparison with fixed
outputs 0 and 1 has two possible input orders. The verifier
tests these placements and checks that the entire narrow
refutation occurs in $M(A)$ for one of them. A replay can
then apply the same proof to another fifth by comparing its
projection onto $E(A)$.

In a 712-fifth replay, 125 such families exclude 437 later
fifths before their individual output images are computed.
An independent replay supplies the checked families as
extra nine-wire catalogues, with each forbidden projection
removed from its row set. This reduces the number of fifths
generated by the join on the 26 fourths that have family
proofs. Each remaining fifth is excluded by a direct archive
inclusion.

| Fixed-prefix lemma | Fourths | Checked families | Fifths before the cuts | Fifths generated |
| --- | ---: | ---: | ---: | ---: |
| `n18-r0381-third-23880` | 3 | 4 | 12 | 0 |
| `n18-r0381-third-35105` | 8 | 44 | 282 | 42 |
| `n18-r0169-shared-transfer` | 7 | 44 | 282 | 55 |
| `n18-r0169-third-4045` | 8 | 33 | 135 | 9 |
| **Total** | **26** | **125** | **711** | **106** |

```sh
python3 d18-search/d17_fifth_family_replay.py
```

### Carrying a fifth projection across fourth matchings

Let $B$ be a signed fiber of the cut-three image and let $E(B)$
be the pairs for which both strict orders occur. Suppose two
fourth matchings $F_0$ and $F_1$ have the same intersection with
$E(B)$. On $B$ their common unordered comparisons act identically.
Each other comparison is an identity or a fixed transposition,
including routes involving sentinels. Write $P_i$ for the fixed
transpositions in $F_i$. They are disjoint from its unordered
comparisons, so $F_1(B)=P_1P_0^{-1}(F_0(B))$.

Let $A\subseteq F_0(B)$ be a signed set whose image under a seed
fifth $G_0$ contains a checked five-layer refutation. Put
$P=P_1P_0^{-1}$. The target fourth contains $P(A)$. Any fifth $G_1$
with $G_1\cap E(P(A))=P(G_0\cap E(A))$ excludes the target in
five remaining layers. The common unordered comparisons on
the two sources agree after relabelling. If a relabelling
reverses a comparison's direction, exchange its two outputs.
Those exchanges commute with the other comparisons in the
matching. All remaining effects are fixed routes, so the
result contains the same hard image up to permutation.

The source can also be reduced before storing the projection.
Keep one preimage under $G_0$ for each word of the embedded
refutation. The selected set still gives the full refutation.
Its unordered scope can only shrink, so the corresponding
forbidden projection can cover more fifths.

For target `11858`, set `15,16` to one, leave
`4,7,8,10,11,12,13,14,17` free, and set the other cut-three
wires to zero. The fiber has 144 states. In the checked example,
both fourths have the single unordered comparison `7–14`
on this fiber and produce 128 states. One fourth swaps `4,5`
on the fiber. The other also swaps `15,17`. The seed fifth
contains the dual of D(17) reference 2915 on real wires
`10,8,11,17,13,14,12,5,7` in reference order. The comparison
`5–10` is the only unordered comparison of the seed fifth on
its source. The target fifth has the transported projection and
inherits the 104-state exclusion. The checker verifies the entire
transported fiber and the seed inclusion.

```sh
python3 d18-search/d17_fifth_family_replay.py --cross-fourth-example
```

### Transferring after one fourth comparison

Let $X$ be the old cut-three image and $Y$ the revised image
after its output permutation. If the fourth matching contains
a comparison $e$, it suffices to show that $Y$ lies in the
union of $X$ and its image under swapping the endpoints of
$e$. The two words in each swap orbit have the same image
under $e$, so $e(Y)\subseteq e(X)$. The remaining fourth
comparisons act on both sides of the inclusion. This gives the
earlier-start contradiction even when $Y$ is larger than $X$.
The verifier applies the test to local conditional fibers and
checks every claimed inclusion again at full width.

For the third `0–4 1–5 2–8 3–9 6–12 7–13 10–14 11–15`,
one such fourth comparison is `2–16`. Replace `8–11` in
layer two by `8–17 11–16`, replace `11–15` in layer three
by `15–16`, and map outputs
`11,15,16` to `16,11,15`. This transfers to `n18-r0169`.
There are 16 fourth comparisons with witnesses in this branch.
Closing those prohibitions under verified cut-three symmetries
and applying the fourth rules reduces the canonical fourth count
from 15,164 to 5,560. The projected fifth test excludes all 5,560.

The projected fifth test excludes every remaining fourth
for four thirds in the ordered frontier.

| Third | Prohibited fourth comparisons | Canonical fourth candidates |
| --- | --- | ---: |
| `0–4 1–10 2–16 5–17 6–12 7–13 8–14 9–15` | `1–2 2–10 12–17 13–17` | 657,827 |
| `0–1 2–4 3–16 5–17 6–8 7–12 10–14 11–15` | `1–3 8–17 12–17` | 2,008,617 |
| `0–4 1–10 2–12 3–13 5–17 6–8 7–9 11–14 15–16` | `2–15 3–15 8–17 9–17` | 872,359 |
| `0–4 1–5 2–8 6–14 7–15 9–12 10–16 13–17` | `2–10 8–10` | 445,849 |

Two further size-eight thirds reach the sixth-layer test. Each
surviving fifth has a sixth-layer contradiction from at most
two signed views.

| Third | Fourth candidates | After projected fifth test | After cut-four fibers | Fifths excluded | Sixth catalogues |
| --- | ---: | ---: | ---: | ---: | --- |
| `0–1 2–4 3–16 6–10 7–11 8–14 9–15 12–17` | 1,323,942 | 8 | 7 | 297 | 8, 87, 130 |
| `0–1 2–4 3–5 6–8 7–16 10–14 11–15 12–17` | 1,798,340 | 7 | 3 | 13 | 8, 78 |

The size-nine third `0–4 1–5 2–8 3–12 6–9 7–16 10–14 11–15 13–17`
needs no individual fourth prohibitions. The screen tests
1,204,808 fourths, with 16 surviving the projected fifth test
and 14 surviving the cut-four fibers. Of the 49 fifths,
43 have two-view sixth-mate contradictions. Four more have
the same incompatible pair of projections into catalogue 118.
The last two share a contradiction using two placements of
catalogue 119 and one of catalogue 92.

The size-nine third `0–1 2–4 3–16 5–8 6–14 7–15 9–17 10–12 11–13`
forbids `1–3 12–17 13–17` by earlier-start transfers.
Of 1,729,729 fourth candidates, three pass both fifth-layer
tests. Their four fifths have sixth-layer mate contradictions
using catalogues 79 and 87.

```sh
python3 d18-search/signed_branch_replay.py --r0381-fourth-transfers
```

The scan of the 227 thirds after the first two shared
second-layer sweeps finds 384 individual prohibitions in 201
branches. Of these branches, 85 have size eight and 116 have
size nine. Each witness transfers to `n18-r0169` when its
fourth comparison is present.

### Transferring after two fourth comparisons

For a disjoint pair of fourth comparisons $e,f$, replace the
single swap orbit by the orbit under both swaps. Its members
have the same output under $e;f$. Inclusion in that closure
therefore excludes a fourth matching that uses both comparisons.

For the size-nine third
`0–4 1–5 2–8 3–9 6–12 7–16 10–14 11–15 13–17`,
one pair is `6–7 12–16`. Replace `12–15` in layer two
by `12–17 15–16`, replace `7–16 11–15` in layer three
by `7–15 11–16`, and swap outputs 15 and 16. The two
fourth comparisons make the revised image a subset of
the original and transfer the branch to `n18-r0169`.

Two realizations give 14 prohibited pairs, or 18 under
cut-three symmetry. With the fourth scope counts and
four-wire path rule, this reduces 284,997 canonical fourths
to 263,371. The other structural rules and the projected
screen leave eight fourths. The richer signed projections
then give 12 candidate fifths. Eight have a two-view
mate obstruction and the other four have incompatible
projected rows. Seven sixth-layer catalogues suffice for
the entire replay.

```sh
python3 d18-search/signed_branch_replay.py --r0381-fourth-pairs
```

### Including another third comparison in a fourth-layer transfer

The support $S$ of a conditional rewrite can include another
whole third comparison or a third-idle wire in addition to
the changed second endpoints and their third mates. It stays
closed under the old third matching, so the same exterior-fiber
proof applies. In the enlarged supports the verifier tries
fourth patterns that touch at least one added wire.

For the size-nine third
`0–4 1–5 2–8 3–9 6–14 7–15 10–12 11–16 13–17`,
this finds 101 paired prohibitions in the first two
realizations, compared with 30 before enlarging the support.
After symmetry and the two single-comparison prohibitions,
the number of applicable paired prohibitions rises from four
to six. The structural fourth count falls from 376,453 to
375,016. The projected screen tests 282,236 fourths after
the other structural rules. It leaves 97, and the cut-four
checks leave 84. The richer signed projections admit 1,552
fifth matchings. The sixth-layer mate tests reject 1,540
and the catalogue join rejects the other 12.

```sh
python3 d18-search/signed_branch_replay.py --r0381-expanded-fourth-pairs
```

Add `--count-only` to verify the paired prohibitions and
structural counts before running the suffix replay.

### Combining fourth transfers with the sixth rank test

For the size-nine third
`0–1 2–4 3–5 6–8 7–16 9–17 10–12 11–13 14–15`,
two realizations give four prohibited fourth comparisons and
59 prohibited pairs. After symmetry and removal of pairs
that contain a prohibited comparison, ten pairs remain.
The fourth scopes, path rule and transfers reduce the structural
census from 5,504,637 to 3,698,193. The other fourth rules
leave 3,396,926 candidates for the projected screen. Of those,
696 pass and 621 remain after the additional cut-four fibers.

The surviving fourths admit 11,495 fifth matchings. Signed
sixth-layer views exclude 11,491 by requiring a wire and ruling
out every mate. For the other four, carry the required wires
and forbidden edges into the
[sixth activity test](#rank-activity-in-the-last-five-merger-layers).
In each case the rank constraints remove every activity at a wire.
The replay uses the same rank test for the merger and for this
third with comparisons between different blocks.

For the size-nine third
`0–2 1–6 3–7 4–10 5–17 8–12 9–13 11–16 14–15`,
the two realizations give twelve paired prohibitions, or fourteen
after symmetry. The fourth scopes, path rule and paired transfers
reduce the structural census from 4,502,195 to 4,263,831.
After the remaining structural rules, 3,816,122 fourths enter the
projected screen. It leaves 2,412, and the cut-four fibers leave
1,227. They admit 28,253 fifth matchings. Sixth-layer mate
contradictions exclude 27,731. The local rank test excludes 482
and checking sixth matchings for a compatible seventh excludes
the last 40.

For `0–1 2–4 3–5 6–8 7–9 10–12 11–16 13–17 14–15`, the
individual fourth comparisons `6–11`, `7–11` and `14–17`
give transferred branches. The projected screen tests 7,779,361
fourths, leaves 1,376, and the cut-four fibers leave 1,256.
They admit 25,332 fifth matchings. Mate contradictions exclude
25,027, and the rank checks exclude the other 305.

The same replay excludes three size-eight thirds under the
maximal-third and earlier-third rules within `n18-r0381`.

| Third | Fourth candidates | After projected fifth test | After cut-four fibers | Fifths excluded by mates | Fifths excluded by rank |
| --- | ---: | ---: | ---: | ---: | ---: |
| `0–1 2–4 3–16 5–17 6–10 7–14 8–12 9–13` | 2,415,006 | 1 | 1 | 2 | 0 |
| `0–1 2–4 3–16 6–8 7–9 10–14 11–15 12–17` | 1,689,598 | 26 | 16 | 324 | 0 |
| `0–1 2–6 3–7 4–10 5–17 8–12 9–13 14–16` | 2,263,098 | 40 | 22 | 296 | 1 |

All three rows also have fixed-third exclusions. The fixed
replays check 2,755,922, 2,058,960 and 2,731,771 fourth
matchings respectively. Mate contradictions exclude all
161 and 3,401 fifths for the first two rows. For the third
row they exclude 5,793 fifths, and the rank test excludes
the other 22.

For the single fifth reaching the rank test in the last row,
the signed views and shifted-edge rule leave 30 sixth comparisons.
Combining those restrictions with the rank bounds eliminates
every sixth activity at wire 0.

The third `0–1 2–4 3–16 5–10 6–14 7–15 8–17 11–12`
has three fourth comparisons that transfer to an earlier start.
All 3,232,054 remaining fourths fail the projected fifth test.
The third `0–1 2–4 3–5 6–10 7–16 8–14 11–15 12–17`
also has three fourth comparisons that transfer, and all
5,150,428 remaining fourths fail the same test.

Six further size-eight thirds use the same rules.

| Third | Transferred fourth comparisons | Fourth candidates | After projected fifth test | After cut-four fibers | Fifths excluded by mates |
| --- | ---: | ---: | ---: | ---: | ---: |
| `0–1 2–6 3–16 4–10 7–11 8–14 9–15 12–17` | 3 | 5,110,346 | 5 | 3 | 5 |
| `0–1 2–4 3–16 6–10 7–11 8–12 13–17 14–15` | 2 | 8,100,335 | 1 | 1 | 2 |
| `0–1 2–4 3–5 6–8 9–12 10–16 13–17 14–15` | 3 | 9,568,520 | 2 | 2 | 9 |
| `0–1 2–6 3–7 4–10 8–17 11–14 12–13 15–16` | 2 | 9,269,893 | 5 | 3 | 22 |
| `0–1 2–4 3–10 5–17 6–7 8–12 9–13 14–16` | 1 | 9,296,961 | 7 | 7 | 25 |
| `0–1 2–4 3–10 6–14 7–15 8–9 11–16 12–17` | 1 | 9,660,940 | 7 | 0 | 0 |

The projected fifth test alone excludes the remaining fourths
of six more size-eight thirds.

| Third | Transferred fourth comparisons | Fourth candidates |
| --- | ---: | ---: |
| `0–1 2–6 3–16 4–8 5–17 7–12 10–14 11–15` | 2 | 2,719,979 |
| `0–1 2–6 3–7 4–8 5–17 9–12 10–13 14–16` | 2 | 4,594,713 |
| `0–4 1–5 2–8 3–14 6–15 9–12 10–16 13–17` | 2 | 1,275,112 |
| `0–4 1–6 2–8 3–9 7–14 10–15 11–16 12–17` | 2 | 1,973,663 |
| `0–1 2–6 3–16 4–10 5–11 7–14 8–15 12–17` | 2 | 4,203,329 |
| `0–1 2–4 3–6 5–8 7–16 10–14 11–15 12–17` | 1 | 4,496,051 |

```sh
python3 d18-search/signed_branch_replay.py --r0381-fourth-rank
```

### Two views with disjoint sixth-layer projections

For the third `0–4 1–5 2–10 3–11 6–14 7–15 8–12 9–13`,
the replay leaves 37,572 canonical fourths. The projected
fifth test leaves 12 and the cut-four tests leave six.
They admit 472 fifth matchings. For 468 of them a pair of
views forces a wire to compare and rules out all its mates.

The other four fifths have the same fourth
`0–8 1–9 2–3 4–5 6–7 10–14 11–15 12–16 13–17`.
Their common fifth comparisons are
`2–6 3–7 4–16 5–17 8–9 10–11 12–13`, with
`0–1` and `14–15` independently optional. Use these two
signed products at cut three for all four.

| View | Real wires | Positive wires | Sorted pairs | Sixth catalogue |
| --- | --- | --- | --- | ---: |
| A | 2, 3, 4, 5, 8, 9, 12, 16, 17 | 6, 7, 10, 11, 13, 14, 15 | `8–12 16–17` | 60 |
| B | 2, 3, 4, 5, 8, 9, 12, 13, 17 | 6, 7, 10, 11, 14, 15 | `8–12 9–13` | 57 |

After routing the fourth and fifth and restricting to legal
sixth comparisons, A has nine rows and B has eleven. On their
common edge scope, every A row consists of `3–16`, one edge
from `2–4 2–8 4–8`, and one from `5–9 5–13 9–13`.
Every B row containing `3–16` also contains one of
`2–13 4–13 2–9 4–9`, in the common scope. Thus the two rows
could never be the projections of the same sixth matching.

### Augmentation across the full D(18) cover

Make a graph of all augmentable nonredundant pairs of a two-layer
image. The idle wires of a maximal augmented third matching form
an independent set in this graph. If the largest independent
set has size $\alpha$, a maximal third matching therefore has at
least $\lceil(18-\alpha)/2\rceil$ comparisons. This gives the
following lower bounds for the search by augmentation.

| Comparisons required after augmentation | Two-layer cases |
| ---: | ---: |
| 4 | 2 |
| 5 | 134 |
| 6 | 272 |
| 7 | 3 |
| **Total** | **411** |

The two cases with a bound of four are `n18-r0173` and
`n18-r0177`. Each has one eligible set of ten idle wires.
Their 33 and 31 labelled size-four matchings all pass the
single-sentinel test. Checking augmentation on the actual
third-layer images leaves 24 and 31, in three and seven
symmetry classes respectively.

### Moving a fourth comparison into the third layer

Fix a two-layer case and choose a depth-ten completion with as many
nonredundant third comparisons as possible. Delete redundant fourth
comparisons. If a fourth comparison uses two wires idle in the third
layer, it commutes with all third comparisons and with the other fourth
comparisons. Move it to the third layer. Its input values are the same,
so it is nonredundant there as well. This contradicts maximality.
Therefore every fourth comparison in this choice of completion uses
at least one wire used in the third layer.

Write $U$ for the wires used in layer three and $R$ for the real
wires after a first-two-blind nine-real restriction. Set $h=|R\cap U|$
and let $k$ be the number of third comparisons within $R$. A signed
comparison in layer three may move a real value to another wire in
$U$, so the number of real wires in $U$ stays $h$. The restricted
fourth layer can contribute at most $h$ real comparisons, since
each must use a different real wire in $U$. By the
[nine-wire two-layer criterion](nine-wire-two-layer.md), $k+h\ge3$.
In particular, $h=2$ forces the third layer to pair those two real
wires. An $h$ of zero or one rules out the whole set $U$.

In each of `n18-r0173` and `n18-r0177`, a first-two-blind nine-real
restriction has all its real wires in the unique eligible idle set
for a size-four third matching. This rules out all 64 labelled
matchings in those two cases. Thus it suffices to search third layers
with **at least five comparisons in every two-layer case**.

In the 136 cases that can still have five comparisons after
augmentation, there are 858,764 labelled size-five candidates.
The layer-shift test reduces them to 481,915 candidates in 107
cases. All these candidates also pass the single-sentinel test
on layer three. For the other 304 cases, the search can start at
six comparisons or more.

```sh
python3 d18-search/augmentation_cover.py --size-five
```

### Moving a four-wire path into the third layer

Suppose a third comparison joins the middle two vertices of an
alternating four-wire path. Its two fourth comparisons join each
middle vertex to a different third-idle wire. The path is isolated
in layers three and four. Fix the cut-two word on all other wires
and take its fiber on the four path wires.

Replace the local third comparison by two comparisons that are
nonredundant on the cut-two image, and choose a new local fourth
matching. If the new two-layer image of every fiber lies in the
old image after one fixed permutation of the four outputs, a
depth-ten completion of the old prefix gives one of the new
prefix. The comparisons off the path are unchanged and act only
on the fixed outside word. To reuse the suffix, carry the output
permutation through its comparators. Each comparator puts its low
value on the lower physical wire and updates the correspondence
to the original suffix. The final image is a permutation of the
sorted binary chain. Since the resulting ascending network fixes
that chain, its final output is already in the required order.
The new third has one more comparison, so maximality prohibits
the two original fourth comparisons from occurring together.

For `n18-r0002`, replace third `9–15` and fourth
`9–10 11–15` by third `9–10 11–15` and fourth `9–11`.
The four distinct fibers have identical images under the two
choices. For `n18-r0116`, replace third `8–10` and fourth
`8–9 10–11` by third `8–9 10–11` and fourth `8–10 9–11`,
then exchange outputs 9 and 10 before comparing the images.
Both checks can be made using four-wire words. The verifier also
checks the inclusion on the full 18-wire images.

```sh
python3 d18-search/two_layer_path_shift.py
```

The fourth-matching search can apply this rule before the omission
test and catalogue join. The conflicts depend on the cut-two
image and third matching, so they are computed once per third.

```sh
python3 d18-search/signed_branch_replay.py --case n18-r0116 --path-shift
```

Three sampled size-five thirds of `n18-r0002` and three sampled
size-six thirds of `n18-r0116` have 38,808,688 fourth candidates
after the count rules. Adding the path conflicts leaves
30,384,889 before the omission test and catalogue join.
On the two individual branch replays, the count-stage totals
fall from 642,630 to 322,504 in `n18-r0047` and from
1,379,815 to 989,810 in `n18-r0116`. The full signed replay
excludes the remaining fourths in both branches.

### Reordering the third and fourth on four wires

Among depth-ten completions with a maximum-size third matching,
choose the earliest third in the order used to select the orbit
representatives. Then maximize the fourth size with that third
fixed. The fourth augmentation arguments stay valid because they
keep the third fixed. For `n18-r0381` the order is lexicographic on
the sorted edge list. A census that first chooses an idle-set
representative can then minimize the matching mask on the other
wires. The replacements below preserve the third's idle set.

Suppose two third comparisons and their local fourth comparisons
form an isolated path or cycle on four wires. A cycle prescribes two
fourth comparisons. A path prescribes one fourth comparison and
requires both endpoints of the path to be idle in the fourth.
Replace the two third comparisons by an earlier perfect matching
whose comparisons are nonredundant at cut two. If a new local
fourth gives inclusion in every conditioned fiber after a fixed
output permutation, the suffix transfer from the [four-wire path
rule](#moving-a-four-wire-path-into-the-third-layer) gives a
completion with an earlier third of the same size. Thus the
original fourth pattern is forbidden.

For example, on wires `0, 1, 4, 5` of `n18-r0381` start with third
`0–4 1–5`. If the fourth uses `0–1 4–5`, interchange the two local
matchings. If the fourth uses only `4–5` and leaves 0 and 1 idle,
use the same replacement. The two selected pairs of cut-two wires
belong to distinct diamonds. In each diamond, the conditioned pair
is either fixed to zero or free. In wire order `0, 1, 4, 5`, the
four fiber masks are `0001`, `000f`, `1111`, and `ffff` in hex,
with bit $j$ denoting the binary word $j$. For the first three
fibers all three choices have output masks `0001`, `1101`, and
`1101` respectively. On the free fiber the original cycle and
replacement both give `d501`, which is contained in the original
path's `f701`.

Across eight seven-comparison thirds of `n18-r0381`, the previous
rules leave 16,248,549 fourth matchings. The cycle condition leaves
15,799,365, and the path condition leaves 15,594,078. The verifier
checks each replacement on the full 18-wire image and reproduces
the counts before the projected fifth test.

```sh
python3 d18-search/signed_branch_replay.py --fourth-rewrite-census
```

### Quotienting fourth matchings by cut-three symmetries

An automorphism of the actual cut-three image can relabel the
fourth matching while keeping the third fixed. The automorphism may
also complement all bits. Transport the suffix by the permutation
and optional complement, then untangle its comparisons. Each
cut-three image contains every sorted binary word. For a pair
of wires, an ascending comparison is nonredundant precisely when
both unequal orders occur in the image. Relabeling and complement
preserve this property. The transported fourth therefore has the
same number of nonredundant comparisons.

For a fixed third, choose the lexicographically first fourth of
maximum size among completions. It must be the first matching in
its orbit under the cut-three automorphisms. The preceding fourth
rules also apply to this choice. An automorphism can move a candidate
outside the graph allowed by those rules. If the candidate completed,
its image under the automorphism would also complete and therefore
satisfy the same necessary rules. The quotient uses generators
checked on the full cut-three image.

The quotient can also prune a partial fourth matching. Suppose the
first differing edge of the partial matching and its image belongs
to the image. If none of the remaining permitted edges is at or
before that edge, adding comparisons cannot prevent the image from
being earlier. The branch has no canonical extension.

An extra symmetry already occurs in the six-wire component on wires
`12–17` with third `12–17 14–16` in `n18-r0381`. Number those six
wires from zero. Its cut-three words, written as decimal masks, are
`0, 8, 16, 24, 26, 32, 40, 48, 52, 56, 57, 58, 59, 60, 61, 62, 63`.
Exchanging local coordinates 1 and 2 and coordinates 3 and 5
preserves this list. At cut two the same permutation exchanges a
wire in a diamond with a wire in a sorted pair.

For three seven-comparison thirds of `n18-r0381`, the remaining fourth
counts after path and cycle rewrites are 616,782, 795,610, and
1,710,594. The quotient leaves 79,159, 101,575, and 428,055,
respectively. All three exact projected fifth joins are empty.
The new symmetry exchanging 14 and 16 also reduces the fourth
search for third `0–4 1–6 2–8 5–10 9–12 13–16 14–17`.
All 652,049 canonical fourths fail the projected fifth join.

Three eight-comparison thirds also close at the projected fifth join.

| Third | Canonical fourths |
| --- | ---: |
| `0–6 1–10 2–12 3–16 4–11 7–13 8–14 15–17` | 6,222,882 |
| `0–1 2–6 3–10 4–11 5–17 8–12 9–14 13–16` | 13,589,264 |
| `0–1 2–4 3–10 5–11 6–8 7–9 12–17 14–16` | 2,334,901 |

For the eight-comparison third
`0–4 1–5 2–8 3–9 6–10 7–11 12–17 14–16`, the order-32
cut-three group leaves 21,646 canonical fourths. Nineteen
admit a projected fifth, yielding 101 fourth-and-fifth pairs.
At most two signed sixth-layer views exclude each pair.
The replay uses only catalogue references
1, 8, 78, 87, and 130 from the archive of three-layer nine-wire
images, numbered from zero. In one witness, two placements of
reference 1 require wire 8 to choose a mate from $\{4,7\}$ and
$\{6,12\}$, respectively.

```sh
python3 d18-search/signed_branch_replay.py --r0381-dense-thirds 7
python3 d18-search/signed_branch_replay.py --r0381-dense-thirds 8
```

### Signed views fixed by a partial fourth matching

Fix some fourth comparisons and let $E$ be the edges still
available to extend that matching. A signed view is fixed if all
edges of $E$ leave its real comparison mask and its real-wire map
unchanged. Every fourth extension then produces the same projected
image on those real wires. If the fixed views require a fifth-layer
mate for some wire and exclude every possible mate, they rule out
the entire family of extensions. The test can begin with all
ambient fifth edges allowed.

For third `0–4 1–5 2–10 3–14 6–16 8–12 9–13`, take the
partial fourth `2–3 4–11 5–17 6–10 7–16 12–15 13–14`.
Its four idle wires are `0, 1, 8, 9`. They are all fixed to
the negative extreme in each of the following cut-three views.
Comparisons on those wires leave both views unchanged.

| Negative extremes | Positive extremes | Sorted pair | Allowed fifth mates of 13 |
| --- | --- | --- | --- |
| 0, 1, 4, 5, 6, 8, 9 | 14, 15 | 2–10 | 3, 10, 11, 12, 17 |
| 0, 1, 8, 9 | 2, 10, 11, 14, 17 | 6–16 | 2, 4, 5, 6, 7 |

Both projections force wire 13 to compare, using two placements
of two-layer catalogue reference 3. The mate sets are disjoint.
This excludes all ten extensions, including the empty extension.

The replay tries up to 32 fixed views per partial matching.
It reduces 79,159 canonical fourth candidates to 48,924 in the
seven-comparison example and 21,646 to 19,316 in the eight-comparison
example above with 19 projected survivors. The projected survivor
lists agree with the unrestricted replay. The extra check is
optional because scanning fixed views can offset the time saved.

```sh
python3 d18-search/signed_branch_replay.py --r0381-fixed-views
```

### Third branches using 33 and 34 signed views

For third `0–4 1–5 2–8 6–9 10–12 11–13 14–16`, the
32 half-blind views and one additional cut-three product
suffice. The extra product fixes wires `0, 1, 2, 4, 5, 6,
10, 11` to the negative extreme and wire 16 to the positive
extreme. The nine real wires have only the relation
$x_{14}\le x_{17}$.

For third `0–4 1–5 2–10 3–14 6–16 8–12 9–13`, add
the following two products to the 32 half-blind views.

| Negative extremes | Positive extremes | Sorted pairs |
| --- | --- | --- |
| 0, 1, 2, 8, 9, 12 | 7, 14, 16 | 6–17, 13–15 |
| 8, 9, 12 | 3, 5, 7, 10, 14, 16 | 0–4, 6–17, 13–15 |

The replay checks the products' inclusion in the cut-three
images and uses the small bases for the signed fourth comparison
bounds and the projected fifth test. With the existing fourth
matching rules and symmetry quotient, the 33-view replay excludes
all 147,255 fourth candidates and the 34-view replay excludes
all 102,774.

```sh
python3 d18-search/signed_branch_replay.py --r0381-small-basis
```

### Moving a six-wire path into the third layer

The fiber argument also applies when two third comparisons and
three fourth comparisons form an isolated alternating path on
six wires. A local replacement with three nonredundant third
comparisons rules out the simultaneous occurrence of the three
old fourth comparisons if the new image lies inside the old image
on every cut-two fiber. The six-wire replay uses fixed output
positions.

In the last size-five branch of `n18-r0002`, the local third
`0–4 1–9` and fourth `0–1 2–4 7–9` allow `2–7` to be added
to the third. Consider a cut-two word inverted on `2–7`. Wire 4
is zero because it lies below wire 7 in its diamond. If wire 0
is zero, set wire 2 to zero and wire 7 to one in the original
cut-two word. If wire 0 is one, set wire 0 to zero and wire 7
to one, leaving wire 2 at one. Each edited word still satisfies
the diamond inequalities. The second edit lets the original
fourth comparison `2–4` send a one to wire 4, reproducing the
one sent there by the augmented third comparison `0–4`. The
original path on the edited word has the same output as the
augmented path on the starting word. Words already ordered on
`2–7` need no edit.

The replay finds 23 six-wire patterns after the four-wire rule.
It checks every replacement on the full 18-wire image and counts
69,588 fourth matchings containing at least one of the patterns,
leaving 5,567,432 of 5,637,020.

```sh
python3 d18-search/signed_branch_replay.py --r0002-last-third
```

### Adding a third comparison while retaining the fourth

Let $Y$ be the cut-three image, $e$ a nonredundant comparison
on two third-idle wires, and $P$ part of the fourth matching.
If $P(e(Y))\subseteq P(Y)$, every extension of $P$ to the
fourth matching preserves this inclusion by applying its
other comparisons to both sides. Adding $e$ yields a
larger third and a depth-ten completion whenever the old
prefix has one. If $e$ is reversed, carry the output swap
through the fourth and the suffix to obtain ascending
comparisons. Thus a maximal third forbids $P$.

Two words have the same image under the disjoint comparisons
of $P$ exactly when one is obtained from the other by
swapping some of its pairs. It suffices to check that every
word in $e(Y)\setminus Y$ belongs to the closure of $Y$ under
these swaps. One comparison in $P$ gives a forbidden fourth
edge, and two give a forbidden pair of edges.

For the `n18-r0379` third `0–17 2–16 3–13 4–12 6–10 7–9`,
let $e$ compare `1–11` and $P$ compare `3–11`. With the outside
wires fixed, write the three local bits in order $1,3,11$.
The four distinct cut-three fibers containing an inversion on
$e$ are listed below.

| Local words |
| --- |
| `000 001 010 011 100 110 111` |
| `000 001 010 011 110 111` |
| `000 010 011 100 110 111` |
| `010 011 110 111` |

Adding $e$ to word `100` and then applying $P$ gives `001`,
which $P$ already obtains from `010`. Starting at `110`
gives `011`, already present in every listed fiber.
Thus `3–11` is forbidden for this third.

Across eight six-comparison thirds of `n18-r0379`, the
count and path rules leave 170,129 fourth matchings.
The retained-fourth rule leaves 120,094 using one comparison
and 115,013 using up to two. This removes 55,116 fourths
before signed replay. The verifier checks each inclusion
directly on the full image, including reversed additions.

```sh
python3 d18-search/signed_branch_replay.py --r0379-retained-additions
```

### Replacing third comparisons while retaining the fourth

Let $X$ be the cut-two image, $T$ the old third matching, and
$T'$ a third matching that changes comparisons only on a set
$S$ closed under both matchings. Let $P$ be a specified part
of the fourth on $S$. If a permutation $\pi$ of $S$ satisfies
$$P(\pi T'(X))\subseteq P(T(X)),$$
then every fourth containing $P$ can finish the replacement
by applying its remaining comparisons to both sides. The
permutation is the identity off $S$. Each remaining fourth
comparison may use any wire outside the endpoints of $P$.
The inclusion excludes $P$ when $T'$ has more nonredundant
comparisons, or when $T'$ has as many and is lexicographically
earlier. The verifier checks the local cut-two fibers first and
then verifies the inclusion on the full image.

For a size-eight third in `n18-r0381`, let wires 5 and 13 be
third-idle and let the third compare `12–17`. If the fourth
uses `13–17`, replace that third comparison by
`5–17 12–13` and keep the fourth. The following masks give
all local fibers on $(5,12,13,17)$ and the two images after
the specified fourth. Bit $j$ denotes binary word $j$ with
the first wire least significant.

| Cut-two fiber | Old image | Revised image |
| --- | --- | --- |
| 0100 | 0100 | 0100 |
| 0101 | 0101 | 0101 |
| 0300 | 0300 | 0300 |
| 0303 | 0303 | 0301 |
| 5500 | 5500 | 5100 |
| 5555 | 5501 | 5501 |
| ff00 | ff00 | f300 |
| ffff | ff03 | f701 |

For a size-nine third containing `2–4 3–5`, the fourth
comparison `2–5` permits `2–3 4–5` in the third.
Swap outputs 3 and 4 before the fourth comparison. On
$(2,3,4,5)$ the conditioned pairs of each diamond give
the following four masks.

| Cut-two fiber | Old image | Revised image |
| --- | --- | --- |
| 0008 | 1000 | 1000 |
| 000f | 1111 | 1011 |
| 8888 | f000 | b000 |
| ffff | f511 | f511 |

Beyond the individual earlier-start prohibitions, the rule
gives 74 fourth edges across 58 of the 66 size-eight thirds
and 60 edges across 27 of the 126 size-nine thirds in the
earlier census. These edge counts
precede the cut-three symmetry quotient and the other
fourth rules.

| Third used for the count | Canonical fourths before | After these rewrites |
| --- | ---: | ---: |
| `0–1 2–4 3–16 6–10 7–11 8–14 9–15 12–17` | 1,634,861 | 1,533,387 |
| `0–1 2–4 3–5 6–8 7–9 10–12 11–16 13–17 14–15` | 8,048,959 | 6,762,005 |

The first count is on a branch independently excluded by the
signed replays above. In the second branch the two instances of
the size-nine rewrite forbid four fourth comparisons.

```sh
python3 d18-search/signed_branch_replay.py --r0381-retained-third-rewrites
```

### Fourth comparisons that make an idle pair augmentable

Fix the cut-three image $X$ and a small part $P$ of the fourth
matching. Suppose a comparison $e$ disjoint from $P$ is
nonredundant on $X$ and preserves $P(X)$ in one orientation.
Any other fourth comparisons that avoid the endpoints of $e$
commute with $e$, so they preserve this image inclusion.
If those endpoints stay idle, adding $e$ gives a larger fourth
with the same third and a subset of the old cut-four image,
up to the output swap for a reversed comparison. A maximal
fourth containing $P$ therefore uses at least one endpoint of $e$.

For the last size-five third of `n18-r0002`, the fourth
comparison `4–11` makes `0–1` augmentable. If a cut-two word
gives an inversion at `0–1` after the third, its bits at wires
0, 1 and 4 were one, and its bit at wire 9 was zero.
When wire 11 is one, lower wire 0 and raise wire 9 in the
cut-two word. When wire 11 is zero, lower wires 0 and 4 and
raise wires 9 and 11. Both edits keep the diamond inequalities.
The original third and the fourth comparison `4–11` on
the edited word reproduce the result of the added `0–1` on
the starting word. Words already ordered at `0–1` need no edit.

| Branch | After the path rules | After one trigger comparison | After up to two trigger comparisons |
| --- | ---: | ---: | ---: |
| `n18-r0002`, third `0–4 1–9 5–16 8–12 13–17` | 5,567,432 | 5,171,428 | 5,138,268 |
| `n18-r0002`, third `0–8 1–13 3–15 4–12 5–11 7–9` | 1,837,268 | 1,719,994 | 1,710,808 |
| `n18-r0116`, third `0–9 2–17 3–14 4–16 6–7 8–11 12–13` | 6,903,221 | 6,690,979 | 6,658,597 |

The same rule excludes 800,248 fourth matchings across these
branches. The six-comparison `n18-r0002` branch then leaves
12 fourths after the projected fifth test. Additional signed
products at cut four exclude all 12.

```sh
python3 d18-search/signed_branch_replay.py --fourth-augmentation-census
python3 d18-search/signed_branch_replay.py --r0002-six-third
```

### Replacing one third comparison with two

The same fiber argument applies with layer four omitted.
Take the endpoints of one third comparison and two third-idle
wires. If a nonredundant two-comparison matching on those four
wires gives a subset of each old cut-three fiber after a fixed
output permutation, the suffix transfers through that
permutation. The original third matching is therefore excluded
from a search with a maximum-size third. The two replacement
comparisons and the new permutation leave every other third
comparison unchanged.

For example, in `n18-r0116`, when `2–4` is present and 3
and 5 are idle, replace `2–4` by `2–3 4–5`. Map its
four outputs `2,3,4,5` to `3,5,2,4` respectively. The
resulting local image lies in the original image on each
cut-two fiber. The proof checker also compares the corresponding
18-wire images for an explicit third matching.

Across the 6,089 size-five representatives that survive the
idle signed slices, the rule leaves 5,224. It rules out all
size-five representatives of four additional starts.

| Two-layer start | Size-five representatives excluded |
| --- | ---: |
| `n18-r0001` | 11 |
| `n18-r0026` | 60 |
| `n18-r0115` | 26 |
| `n18-r0214` | 86 |

It also excludes every size-five representative in three
previously reduced starts. Combining the size-five exclusions
raises the count of starts that can begin at six comparisons
or more to **371 of 411**.

```sh
python3 d18-search/augmentation_cover.py --replacement-orbits
```

The rule also excludes all six-comparison thirds in
`n18-r0116` and `n18-r0342`, so those searches can start
at seven comparisons.

| Two-layer start | Size-six representatives | Survive replacement | Labelled size-seven matchings before replacement | Survive replacement |
| --- | ---: | ---: | ---: | ---: |
| `n18-r0116` | 421 | 0 | 7,880,634 | 1,684,752 |
| `n18-r0342` | 544 | 0 | 8,012,496 | 3,797,666 |
| `n18-r0379` | 557 | 360 | 9,125,182 | 8,472,399 |

The labelled counts start from static augmentation. For
each idle set, the replay removes a comparison from the
available graph if some pair of idle wires supports its
replacement. The matching count then uses the resulting graph.

```sh
python3 d18-search/dense_third_census.py --replace-six --case n18-r0116 --case n18-r0342 --case n18-r0379
python3 d18-search/dense_third_census.py --count-replacements --case n18-r0116 --case n18-r0342 --case n18-r0379
```

The targeted size-six count also reduces 451,448 labelled
candidates to zero across `n18-r0041`, `n18-r0114`,
`n18-r0117`, `n18-r0132`, and `n18-r0134`. Each of
these five already requires at least six comparisons by static
augmentation. Together with `n18-r0116`, `n18-r0342` and
the three static size-six exclusions below, this gives at
least ten starts whose searches can begin at seven comparisons.

```sh
python3 d18-search/dense_third_census.py --count-replacements --size 6 --case n18-r0041 --case n18-r0114 --case n18-r0117 --case n18-r0132 --case n18-r0134
```

The full labelled census applies the rule to all 411 starts.

| Third comparisons | After static augmentation | After one-layer replacements |
| ---: | ---: | ---: |
| 6 | 172,335,832 | 101,508,597 |
| 7 | 6,853,847,263 | 5,519,667,383 |
| 8 | 31,964,182,782 | 30,903,471,868 |
| 9 | 4,838,237,579 | 4,838,237,579 |

Among the original 364 starts that already skipped size five,
the size-six count falls from 111,218,205 to 72,880,627.
Six further starts have no size-six candidate.

| Start | Size-six candidates excluded |
| --- | ---: |
| `n18-r0334` | 43,778 |
| `n18-r0337` | 41,743 |
| `n18-r0345` | 19,554 |
| `n18-r0371` | 23,424 |
| `n18-r0372` | 21,642 |
| `n18-r0406` | 43,540 |

All six are in the original 364, so the replacement census
lets **16 starts** skip both size five and size six.

```sh
python3 d18-search/dense_third_census.py --count-replacements
```

#### One replacement on an alternating path

Label six tracks in path order. The first layer compares
`0–1 2–3 4–5`. The second compares `1–2 3–4` and leaves
track 0 idle. Each listed comparison sends its minimum to
the earlier track. A third comparison `0–t` can be replaced
by `0–4 1–t` when tracks 1 and 4 are idle, both new
comparisons are nonredundant, and the two comparisons
against `t` send their minima to tracks 0 and 1, respectively.
The output map exchanges tracks 0 and 1.

To see the inclusion, write the three sorted first-layer
pairs as $(a,A)$, $(b,B)$ and $(c,C)$. Write
$u=\min(A,b)$, $v=\max(A,b)$, $w=\min(B,c)$ and
$z=\max(B,c)$. The second layer leaves $(a,u,v,w,z)$
on tracks 0 through 4. It can also leave
$(u,\min(a,z),v,w,\max(a,z))$ with the same values
elsewhere. Choose the sorted first-layer pairs
$(u,v)$, $(\min(a,z),\max(a,z))$ and $(w,C)$.
They are ordered because $u\le v$ and $w\le c\le C$.
The second layer gives the claimed result since $a\le A\le v$
and $w\le z$. The first-layer output on track 5 is still
$C$, so any second-layer comparison on track 5 keeps
its inputs. Applying the original `0–t` to this other
cut-two state gives the replacement output with tracks 0
and 1 exchanged. The other third comparisons are disjoint
from that exchange and the four replacement tracks.

In `n18-r0254`, all 17 size-five representatives left by
the earlier reductions have tracks 1 and 4 idle and use
`0–t` with $t\in\{9,13,17\}$. The same path proves each
replacement. The replay checks the relevant fiber inclusion
and finds no remaining third to send to the fourth search.

In `n18-r0011`, three of the four remaining size-five
representatives admit one-to-two replacements. The earlier
signed views and fifth-matching join close all 29,754 fourth
candidates of the last representative.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0254
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0011 \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

### Three further size-five frontiers

The following replays start from the complete size-five orbit
census. They apply the idle signed slices, one-to-two replacement,
and paired augmentation before the fourth search.

| Start | Thirds after the idle slices | Thirds reaching replay | Fourth candidates | Fourths reaching fifth enumeration in the original replay |
| --- | ---: | ---: | ---: | ---: |
| `n18-r0006` | 71 | 16 | 1,463,946 | 0 |
| `n18-r0010` | 37 | 28 | 22,978,469 | 2 |
| `n18-r0038` | 38 | 15 | 461,256 | 0 |

The two `n18-r0010` tails generate 24 fifth matchings.
Each leaves a compulsory sixth-layer wire without a common
mate in two signed views. The catalogue proof uses only
three already checked nine-wire catalogues, numbered 0,
8 and 45 in the sixth-layer atlas. For eight fifths, two
placements of catalogue 8 force wire 9 to pair with wire 2
and wire 13, respectively.

A fresh native replay reproduced all 28 `n18-r0010`
fourth counts, the two projected survivors and the
24-fifth proof.

The same preimage of D(17) eleven-wire reference 17
closes both fourths at cut four. The archived
315-word support at cut three varies on wires
`1,2,4,5,6,7,10,11,12,15,16` and fixes wires
`3,9,14,17` high. Its other wires are low. Among the
48 unordered pairs of this support, each fourth uses only
`6–12`. Applying that comparison to the support gives a
relabelled copy of reference 17. All other fourth comparisons
act by fixed routing on the support, so the same signed
exclusion applies to both. The verifier uses this projection
before constructing cut-four fibers.
[Stored preimage proof](results/r0381-d17-fourth-preimages.json)

The same 315-word proof has five checked placements on fixed
third `11858` and eight on `8033`. On the journaled fourths
left by the earlier projection families in these controls,
the placements exclude 35 and 163, respectively. Applying
each of those actual fourths to its placed support gives
reference 17 up to relabelling and constant bits. The archive
records only the new placements, and the verifier checks
the common eleven-wire refutation once.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0010 \
  --fourth-checkpoints /tmp/d18-r0010-fourths
```

The same command accepts either of the other case names and
reuses completed fourth-search partitions if the replay is
interrupted. The restart control on `n18-r0038` reused all 882
partitions and reproduced the 461,256-candidate census.
The earlier `n18-r0011` and `n18-r0254` signed
proofs already contributed to the total. Counting each start
once, these three additional proofs bring the total that can
begin at size six to 380 of 411.

### The size-five frontiers of n18-r0156 and n18-r0110

The size-five census gives 1,680 labelled thirds after the
initial tests. Maximality leaves 576, in 26 symmetry classes.
All 26 pass the idle signed slices, the one-to-two replacement
and paired augmentation. The existing six-wire replacement
removes seven representatives. In each witness, the two old
comparisons and two new comparisons form an alternating
four-cycle, and the third new comparison joins the two idle
wires. The replay checks the relabelled image of the new
matching against the entire original cut-three image.

For example, on wires `3,10,11,12,13,15`, replace
`3–10 11–13` with `3–11 10–13 12–15`. Swapping
output wires 10 and 11 puts the new image inside the old
one. The other three third comparisons stay in place.

The same rules cover `n18-r0110`. Its 3,368 labelled thirds
leave 352 maximal thirds in 44 symmetry classes. The idle
signed slices leave all 44. The one-to-two replacement and
paired augmentation leave 24. The six-wire replacement
removes two more.

| Start | Thirds reaching the signed join | Fourth candidates | Projected survivors |
| --- | ---: | ---: | ---: |
| `n18-r0156` | 19 | 805,514 | 0 |
| `n18-r0110` | 22 | 982,618 | 0 |

The existing signed nine-wire catalogue join closes size
five for both starts. This gives 382 of the 411 starts a
lower bound of six on the third matching size in the
ordered search.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0156 \
  --rich-size-five n18-r0110 \
  --fourth-checkpoints /tmp/d18-size-five-replays
```

### The size-five frontiers of n18-r0198, n18-r0153 and n18-r0148

The initial tests give 407 labelled thirds. Maximality
leaves 96, in 24 symmetry classes. The idle slices and
the local replacement rules leave all 24. The nine-wire
mate and omission tests alone reject all 267,511 fourth
candidates. The replay uses only these two projected
tests, skipping the eleven-wire bounds and exact catalogue
join.

For `n18-r0153`, the initial count is 1,554 labelled thirds.
Maximality leaves 122, in 61 symmetry classes. The idle slices
leave all 61, and the local replacements reduce them to 29.
The signed catalogue join rejects all 655,534 fourth candidates
for these representatives.

For `n18-r0148`, 730 labelled thirds leave 154 maximal thirds
in 77 symmetry classes. The idle slices leave all 77, and the
local replacements leave 31. The signed join rejects all
1,808,458 fourth candidates for these thirds. The three replays
bring the count of starts at size six or higher to 385 of 411.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0198 \
  --rich-size-five n18-r0153 \
  --rich-size-five n18-r0148 \
  --fourth-checkpoints /tmp/d18-size-five-replays
```

### The size-five frontiers of n18-r0031 and n18-r0073

The initial tests give 9,120 labelled thirds. Maximality
leaves 1,008, in 35 symmetry classes. The idle signed
slices leave all 35. Paired augmentation removes three
classes. The signed replay excludes all 15,666,310 fourths
of the remaining 32 thirds.

For `n18-r0073`, 6,184 labelled thirds leave 2,884 maximal
thirds in 150 symmetry classes. The idle signed slices
leave 93. The one-to-two replacement leaves 46, paired
augmentation leaves 38, and the six-wire replacement
leaves 33. The signed replay excludes all 3,815,500
fourths of those thirds. Together these two replays give
387 of 411 starts a lower bound of six on the third
matching size in the ordered search.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0031 \
  --rich-size-five n18-r0073 \
  --fourth-checkpoints /tmp/d18-size-five-replays
```

### The size-five frontiers of n18-r0311 and n18-r0025

Maximality leaves 423 of the 645 labelled thirds, in 63
symmetry classes. The idle slices and one-to-two replacements
leave all 63 classes. Paired augmentation leaves 45,
and a six-wire replacement eliminates one more. The
projected fifth test rejects all 395,072 fourth candidates
of the remaining 44 thirds.

For `n18-r0025`, maximality leaves 2,208 of 5,064 labelled
thirds, in 52 symmetry classes. The signed idle test
leaves all 52 classes. The replacements and paired
augmentations leave 51. The projected fifth test rejects
all 4,234,776 fourth candidates and reuses all 112
checked nine-wire catalogues. These two replays give
389 of the 411 starts a lower bound of six on the third
matching size in the ordered search.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0311 \
  --rich-size-five n18-r0025 \
  --fourth-checkpoints /tmp/d18-size-five-replays
```

### A shared fourth obstruction in n18-r0000

For the third `0–6 1–7 2–11 3–15 10–14`, the native
replay counts 1,711,446 fourth candidates. The projected
screen leaves eleven, and the cut-four fibers leave three.
All three admit the same preimage of the complemented
D(17) reference 53.

The checked support has 336 words on the real wires
`4,5,7,8,9,11,12,13,15,16,17` and fixes the other
wires low. Each of the three fourths uses just `12–15`
among the 48 unordered pairs of the support. The other
comparisons act by fixed routing there. The proof archive
checks the single effective comparison against the D(17)
reference once and applies it to all three fourths.
This closes that third in the size-five replay.
[Stored preimage proof](results/r0381-d17-fourth-preimages.json)

### The size-five frontier of n18-r0000

Of 64,752 labelled thirds, 21,600 are maximal and give
44 symmetry classes. The signed idle test retains all
44. Local replacements and paired augmentation leave
35. The checked replay enumerates 24,786,166 fourths.
The projected join leaves 812. Archived D(17) projections
exclude 284 before the cut-four fiber checks. Those
checks leave 161.

The older replay checked the cut-four fibers first and
left 274 fourths. Of those, the archive excludes 113.
Thirty-three placements apply 16 distinct narrow
supports to seven thirds and exclude 110 of the 113.
Twenty-eight placements need no effective comparison,
and five need one. Six of the narrow supports apply to
more than one third. Applying the archive in either
order leaves the same 161 fourths. The cut-four D(17)
bank excludes another ten.

The remaining 151 fourths give 1,659 fifths. The checked
nine-wire cut-five exclusions cover every one. A support
already checked on one fourth is available on another
when all of its input words occur in the new cut-four
image. Transferring those supports reduces fresh support
checks from 233 to 77 on this replay.

### The size-five frontiers of n18-r0155 and n18-r0048

For `n18-r0155`, maximality leaves 732 of 3,000 labelled
thirds, in 61 symmetry classes. All 61 enter the signed
fourth replay, which rejects 2,604,649 candidates. For
`n18-r0048`, maximality leaves 1,320 of 1,464 labelled
thirds, in 24 classes. Idle slices leave 22. The
replacements and paired augmentation leave eight,
whose 4,658 fourths all fail the projected join.
This shortens the earlier `n18-r0048` proof, which screened
24,880 fourths across 14 thirds. The new exclusions for
`n18-r0155` and `n18-r0000` bring the size-five count
to 391 of 411.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0000 \
  --rich-size-five n18-r0155 --rich-size-five n18-r0048 \
  --fourth-checkpoints /tmp/d18-size-five-replays
```

### The size-five frontier of n18-r0037

Maximality leaves 488 of 3,000 labelled thirds, in 64
symmetry classes. All 64 pass the idle signed slices.
The replacements and paired augmentation leave 50.
Their 31,341,109 fourth candidates all fail the projected
join using the checked nine-wire catalogues. This raises
the count of starts that can skip size five to 392 of 411.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0037 \
  --fourth-checkpoints /tmp/d18-size-five-replays
```

### The size-five frontier of n18-r0029

Maximality leaves 888 of 5,376 labelled thirds, in 59
symmetry classes. The idle signed slices retain all 59.
Replacements and paired augmentation leave 52. The
projected join rejects all 25,203,247 fourth candidates
using the 112 checked nine-wire catalogues. The count
of starts that can skip size five reaches 393 of 411.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0029 \
  --fourth-checkpoints /tmp/d18-size-five-replays
```

### The size-five frontier of n18-r0065

Maximality leaves 150 of 365 labelled thirds, and all
150 symmetry representatives pass the idle signed
slices. The replacements and paired augmentation leave
60. The checked nine-wire catalogues exclude all 401,828
fourth candidates in the projected join. The count of
starts that can skip size five reaches 394 of 411.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0065 \
  --fourth-checkpoints /tmp/d18-size-five-replays
```

### The size-five frontier of n18-r0136

Maximality leaves 1,424 of 3,000 labelled thirds. All 107
symmetry representatives pass the idle signed slices. The
replacements and paired augmentation leave 62. The checked
nine-wire catalogues exclude all 2,615,553 fourth candidates
in the projected join. The count of starts that can skip size
five reaches 395 of 411.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0136 \
  --fourth-checkpoints /tmp/d18-size-five-replays
```

### The size-five frontier of n18-r0024

Maximality leaves 1,632 of 3,000 labelled thirds. All 68
symmetry representatives pass the idle signed slices and
the replacement and augmentation tests. The checked nine-wire
catalogues exclude all 7,655,241 fourth candidates in the
projected join. The count of starts that can skip size five
reaches 396 of 411.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0024 \
  --fourth-checkpoints /tmp/d18-size-five-replays
```

### The size-five frontier of n18-r0036

Maximality leaves 632 of 5,376 labelled thirds. All 81
symmetry representatives pass the idle signed slices.
The replacements and augmentation tests leave 77. The
checked nine-wire catalogues exclude all 42,064,429 fourth
candidates in the projected join. The count of starts that
can skip size five reaches 397 of 411.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0036 \
  --fourth-checkpoints /tmp/d18-size-five-replays
```

### The size-five frontier of n18-r0027

Maximality leaves 12,784 of 31,104 labelled thirds, in 126
symmetry classes. The idle signed slices leave 116. The
replacement and augmentation tests leave 92. The checked
nine-wire catalogues exclude all 9,166,407 fourth candidates
in the projected join. The count of starts that can skip size
five reaches 398 of 411.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0027 \
  --fourth-checkpoints /tmp/d18-size-five-replays
```

### The size-five frontier of n18-r0022

Maximality leaves 1,019 of 4,175 labelled thirds, in 267
symmetry classes. All 267 pass the idle signed slices.
Replacement and paired augmentation leave 107 thirds.
The checked nine-wire catalogues exclude all 9,716,412
fourth candidates in the projected join. The count of
starts that can skip size five reaches 399 of 411.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0022 \
  --fourth-checkpoints /tmp/d18-size-five-replays
```

### The size-five frontier of n18-r0003

Maximality leaves 20,520 of 30,480 labelled thirds, in 152
symmetry classes. The idle signed slices leave 140.
Replacement and paired augmentation leave 129 thirds.
The checked nine-wire catalogues exclude all 28,985,421
fourth candidates in the projected join. The count of
starts that can skip size five reaches 400 of 411.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0003 \
  --fourth-checkpoints /tmp/d18-size-five-replays
```

### The size-five frontier of n18-r0004

Maximality leaves 2,240 of 5,376 labelled thirds. All 144
symmetry representatives pass the idle signed slices. The
replacement and augmentation rules leave 136 thirds, and
the signed replay closes all 136.

| Fourth-layer request | Thirds | Fourth candidates | Projected fourths | Fifths excluded |
| --- | ---: | ---: | ---: | ---: |
| Ordinary | 36 | 36,580,105 | 83 | 141 |
| Early D(17) scopes | 100 | 23,690,827 | 383 | 31 |

The fourth checks leave 27 fourths across the two groups.
The checked D(17) cut-five projections exclude all 172 of
their fifth matchings. Several cut-four projections share
one proof across pairs of fourths differing at `0–1`.
The audit matches every completed replay to its third in
the full normalized census. This gives **401 of 411** starts
that can skip size five.
[Shared D(17) projections](proof-reuse-review.md#reuse-in-the-size-five-verifier)

```sh
python3 d18-search/r0004_size_five_scopes.py \
  --ordinary-checkpoints /tmp/d18-size-five-replays \
  --scoped-checkpoints /tmp/d18-r0004-scoped \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

### The size-five frontier of n18-r0105

Maximality leaves 1,224 of 3,000 labelled thirds. All 156
symmetry representatives pass the idle signed slices. The
replacement and augmentation rules leave 154 thirds.
The shared cut-two D(17) scopes and projected catalogue join
exclude all 3,132,713 fourth candidates across these thirds.
The census audit matches each completed replay to its
representative. This gives **402 of 411** starts that can skip
size five.

```sh
python3 d18-search/r0004_size_five_scopes.py --case n18-r0105 --carry-cut-two \
  --scoped-checkpoints /tmp/d18-r0105-scoped \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

### The size-five frontier of n18-r0005

Maximality leaves 2,600 of 5,376 labelled thirds. All 167
symmetry representatives pass the idle signed slices. The
replacement and augmentation rules leave 156 thirds.

The shared cut-two D(17) scopes and the projected catalogue
join screen 31,069,218 fourth candidates across the complete
census. The join leaves 394 fourths, the signed cut-four
views leave 70, and the D(17) cut-four bank leaves 33.
The D(17) cut-five bank excludes all 169 fifths of those
33 fourths. The audit reconstructs the normalized census
and matches all 156 complete replays to their thirds.
This gives **403 of 411** starts that can skip size five.

```sh
python3 d18-search/r0004_size_five_scopes.py --case n18-r0005 --carry-cut-two --occupancy-join \
  --scoped-checkpoints /tmp/d18-r0005-scoped \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

### The size-six frontier of n18-r0005

The normalized frontier has 49,614 thirds. Four- and six-wire
replacements on nine realizations transfer 276 of them to
earlier starts. Eight- and ten-wire replacements transfer
another 65, and shared second comparisons another 115.
The earlier destinations are `n18-r0000`, `n18-r0001`,
`n18-r0003`, and `n18-r0004`.

The six-wire enlargements send 458 of the remaining thirds
to size-seven proof obligations. Thus 48,700 thirds remain
after both transfer passes. The destinations still need
suffix proofs.

The ordered replay excludes representatives 0 through 7.
All eight were retained by both transfer passes. The
15,287,508 fourth candidates reduce to 248 in the projected
join, 132 after the signed cut-four views and 74 after the
D(17) cut-four bank. The D(17) cut-five bank excludes all
647 fifths. It reuses checked projections for 579 of them.

```sh
python3 d18-search/dense_third_census.py --earlier-six-frontier \
  --wide --shared-second --case n18-r0005
python3 d18-search/r0004_size_five_scopes.py --case n18-r0005 --size 6 \
  --project-cut-two --occupancy-join --indices 0 7 \
  --scoped-checkpoints /tmp/d18-r0005-scoped \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

### The size-five frontier of n18-r0140

Maximality leaves 672 of 1,680 labelled thirds. All 336
symmetry representatives pass the idle signed slices. The
replacement and augmentation rules leave 281 thirds.
The shared cut-two D(17) scopes and projected catalogue
join exclude all 7,253,685 fourth candidates across those
thirds. The census audit matches each completed replay to
its representative. This gives **404 of 411** starts that
can skip size five.

```sh
python3 d18-search/r0004_size_five_scopes.py --case n18-r0140 --carry-cut-two --occupancy-join \
  --scoped-checkpoints /tmp/d18-r0140-scoped \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

### The size-five frontier of n18-r0099

Maximality leaves 1,200 of 3,000 labelled thirds in 300
symmetry classes. All 300 pass the idle signed slices and
the replacement and augmentation tests. The shared cut-two
D(17) scopes and projected catalogue join exclude all
6,074,359 fourth candidates across those thirds. The census
audit matches all 300 completed replays to their representatives.
This gives **405 of 411** starts that can skip size five.

```sh
python3 d18-search/r0004_size_five_scopes.py --case n18-r0099 --carry-cut-two --occupancy-join \
  --scoped-checkpoints /tmp/d18-r0099-scoped \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

### The size-five frontier of n18-r0101

Maximality leaves 1,416 of 3,000 labelled thirds in 354
symmetry classes. All 354 pass the signed idle rules and the local
replacements. The shared cut-two D(17) scopes and projected join
exclude all 7,317,987 fourth candidates. The audit matches the
checked matching to every entry in the normalized census.
This gives **406 of 411** starts that can skip size five.

```sh
python3 d18-search/r0004_size_five_scopes.py --case n18-r0101 --carry-cut-two --occupancy-join \
  --scoped-checkpoints /tmp/d18-r0101-scoped \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

### The size-five frontier of n18-r0142

Maximality leaves 606 of 1,680 labelled thirds in 303
symmetry classes. All 303 survive the signed idle rules and the local
replacements. The shared cut-two D(17) scopes and projected join
exclude all 8,465,487 fourth candidates. The census audit matches
every replay to the normalized representative.
This gives **407 of 411** starts that can skip size five.

```sh
python3 d18-search/r0004_size_five_scopes.py --case n18-r0142 --carry-cut-two --occupancy-join \
  --scoped-checkpoints /tmp/d18-r0142-scoped \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

### The size-five frontier of n18-r0139

Maximality leaves 894 of 3,000 labelled thirds in 447
symmetry classes. Signed idle rules and local replacements leave 438
representatives. The shared cut-two D(17) scopes and projected join
exclude all 10,813,914 fourth candidates. The census audit matches
each replay to its normalized representative.
This gives **408 of 411** starts that can skip size five.

```sh
python3 d18-search/r0004_size_five_scopes.py --case n18-r0139 --carry-cut-two --occupancy-join \
  --scoped-checkpoints /tmp/d18-r0139-scoped \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

### The size-five frontier of n18-r0015

Maximality leaves 1,976 of 3,000 labelled thirds in 494
symmetry classes. All 494 survive the signed idle and replacement
screens. The checked cut-two D(17) transport and projected join
exclude all 25,637,353 fourth candidates. The audit regenerates the
third census and matches every row to its normalized representative.
No fifth-layer replay is needed.
This gives **409 of 411** starts that can skip size five.

```sh
python3 d18-search/r0004_size_five_scopes.py --case n18-r0015 --carry-cut-two --occupancy-join \
  --scoped-checkpoints /tmp/d18-r0015-scoped \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

### The size-five frontier of n18-r0016

Maximality leaves 2,288 of 3,000 labelled thirds in 572
symmetry classes. All 572 survive the signed idle and replacement
screens. The checked cut-two D(17) transport and projected join
exclude all 29,655,632 fourth candidates. The audit regenerates the
third census and matches every row to its normalized representative.
No fifth-layer replay is needed.
This gives **410 of 411** starts that can skip size five.

```sh
python3 d18-search/r0004_size_five_scopes.py --case n18-r0016 --carry-cut-two --occupancy-join \
  --scoped-checkpoints /tmp/d18-r0016-scoped
```

### The size-five frontier of n18-r0018

Maximality leaves 1,976 of 3,000 labelled thirds in 494
symmetry classes. All 494 survive the signed idle and replacement
screens. The checked cut-two D(17) transport and projected join
exclude all 25,941,756 fourth candidates. The audit regenerates the
third census and matches every row to its normalized representative.
No fifth-layer replay is needed.
This completes the size-five exclusions for all 411 two-layer starts.
The size-six and larger frontiers still need separate proofs.

```sh
python3 d18-search/r0004_size_five_scopes.py --case n18-r0018 --carry-cut-two --occupancy-join \
  --scoped-checkpoints /tmp/d18-r0018-scoped \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

### The size-six frontier of n18-r0004

The static idle tests and local replacements leave 832,968
labelled six-comparison thirds in 54,181 symmetry classes.
Actual-image augmentation leaves 50,802, and paired augmentation
leaves 50,424. Whole-image equivalence identifies 42 redundant
representatives in this census.

In the ordered cover, the four- and six-wire replacements
transfer 427 thirds to earlier two-layer starts. Eight-wire and
ten-wire replacements transfer another 222 and 137, respectively.
Applying shared second comparisons before the rewrite transfers
1,021 more. In total, these rules assign 1,398 obligations to
`n18-r0000`, 101 to `n18-r0001`, and 308 to `n18-r0003`.
The destinations still require their own suffix proofs.

The fourth replay caches the normalized census across batches.
It orders size-six thirds by their edge masks, using the same
order for symmetry representatives and the fourth-conditioned
rewrites. The cut-two D(17) placements are shared across its
thirds.

The ordered replay closes size-six representatives 0 through 3.
The D(17) cut-four bank excludes all 58 fourths sent to it for
representative 0. It leaves one fourth for representative 2 and
nine of 21 for representative 3. For representative 1, the signed
views and the cut-four bank leave 118 of the 981 projected fourths.
The D(17) cut-five bank excludes all 968 fifths for representative 1,
both fifths of representative 2, and all 46 of representative 3.
In 880 of these exclusions the bank reuses an already checked projection.

With effective cut-two projections enabled, the ordered replay also
closes representatives 4, 5, 6, and 8. The fourth screen for
representative 4 leaves 405 projected survivors, of which 85
remain after the signed views and the D(17) cut-four bank.
The cut-five bank excludes all 752 fifths and reuses checked
projections for 686 of them. For representative 5 the cut-four
bank excludes all eight remaining fourths. For representative 6
the cut-five bank excludes both remaining fifths. Representative 8
has no projected survivors.

```sh
python3 d18-search/dense_third_census.py --earlier-six-frontier \
  --wide --shared-second --case n18-r0004
python3 d18-search/r0004_size_five_scopes.py --size 6 --carry-cut-two --occupancy-join \
  --scoped-checkpoints /tmp/d18-r0004-scoped \
  --narrow-replay-cache /tmp/d18-narrow-replays --indices 0 3
```

### Reusing six-wire enlargements at size six

A six-wire replacement uses two third comparisons and two idle
wires. For every assignment of the exterior wires at cut two,
apply the old and new matchings to the conditional six-wire
image. One output permutation on the support puts the new image
inside the old one in every fiber. The exterior third comparisons
are disjoint from the support, so applying them preserves this
inclusion. The new third has seven comparisons, and any
seven-layer suffix that sorts the old image transfers to the
new one.

Two of the replacements have a direct proof from the shape of
the conditional fibers. Label the support `a,b,c,d,e,f`, with
each triple satisfying its first two coordinates below its third.
Suppose a fiber is a product of a down-set in the first triple's
poset image and an up-set in the second triple's image. The three
comparisons `a–d b–e c–f` send the triples to their coordinatewise
minimum and maximum. Both still satisfy the triple inequalities.
The minimum stays in the down-set and the maximum stays in the
up-set. In these outputs, `a <= d` and `b <= e <= f`, so the old
matching `a–d b–f` fixes every output. This proves the required
inclusion in each fiber. If the second triple's up-set is also
invariant under swapping `d` and `e`, that swap gives the same
inclusion for the old matching `a–f b–d`. The fiber conditions
hold for 716 transfers of `n18-r0004` and 382 transfers of
`n18-r0105`.

The verifier tests eight stored local replacements on each
eligible support. It indexes the third matchings by which edges
they contain and which wires they leave idle. A checked support
therefore transfers every matching that contains the two old
edges and leaves the two other support wires idle.

| Start | Normalized size-six thirds | Thirds transferred to size seven | Distinct destination thirds |
| --- | ---: | ---: | ---: |
| `n18-r0004` | 50,424 | 959 | 525 |
| `n18-r0005` | 49,614 | 460 | 266 |
| `n18-r0105` | 60,063 | 691 | 450 |
| `n18-r0040` | 694 | 17 | 17 |

The first six replacements reproduce all 959 witnesses found in
the exhaustive search for `n18-r0004`. Of those, 931 are additional
to the 1,807 earlier-start transfers. The same replacements transfer
545 thirds in `n18-r0105`. The exhaustive local search finds two
more replacements there, which account for the other 146 transfers.
The audit checks each source-to-destination inclusion on the full
binary image. The destinations remain obligations at size seven.

The replay reports the destination and output permutation
for each transferred third and omits its fourth search. The
original size-six indices are preserved.

```sh
python3 d18-search/r0004_size_five_scopes.py --size 6 --transfer-size-six \
  --scoped-checkpoints /tmp/d18-r0004-scoped --indices 938 938
```

### A size-seven proof shared by size-six thirds of n18-r0105

The [fixed size-seven target](results/r0105-shared-size-seven-third.json)
has 2,763 cut-three binary outputs. Its 474 fourth-matching
partitions cover 4,394,981 fourth candidates. The projected
catalogue join leaves four fourths and the signed cut-four
views exclude all four. The receipt audit reproduces the exact
partition plan and checks the saved suffix proof of the one
partition with projected survivors.

The image of this target embeds in two size-six thirds of
`n18-r0105`. The checker verifies the full image inclusions.
One fixed-third proof therefore excludes both source thirds.

| Size-six representative | Third | Target output map | Source image size |
| ---: | --- | --- | ---: |
| 648 | `0–16 1–15 2–12 3–13 5–10 6–8` | Identity | 3,376 |
| 673 | `0–16 1–13 2–12 3–15 5–10 6–8` | Swap 13 and 14 | 3,380 |

The [second fixed size-seven target](results/r0105-second-shared-size-seven-third.json)
has 2,681 cut-three outputs. Its 423 partitions cover 10,124,635
fourth candidates. Four pass the projected catalogue join.
Each has a [signed cut-four obstruction](results/r0105-second-cut-four-catalogue-cores.json).
The four obstructions use 24, 9, 15 and 9 signed nine-wire
views. Their supports have 794, 574, 746 and 414 binary words
on 18, 16, 18 and 12 varying wires, respectively. Ordinary
pairwise pruning empties a view in each case, even when the
wide fifth matching may use any pair. The complete replay
checks all partitions and the four suffix receipts.

The 414-word obstruction also has a signed preimage at cut
three. Only `5–8` and `9–10` act effectively on that
preimage in the seed fourth. The other 56 unordered pairs
on its support are absent from the seed. Any fourth with
the same projection gives the same obstruction up to
routing. This describes 46,085 fourths on the fixed-third
edge graph, including 2,102 that pass the count bounds
and the D(17) one-hit tests.

The 12-wire obstruction needs only one four-comparison
exclusion in addition to the triple projections of the
catalogues. Allow a local four-comparison matching whenever
each of its triples occurs in some four-comparison row.
For rows of size at most three, check the whole matching.
This relaxation leaves a nonempty domain in every view.
Forbid `0–3 1–7 2–8 4–6` in reference 4 and one
pairwise sweep empties a domain. The 95-state image of
this row is equivalent to D(17) reference 2890 in the
five-layer bank. The output map complements the words
and sends the reference wires to `6 7 3 0 8 5 1 4 2`.
The checker verifies that image inclusion and builds the
relaxed catalogues directly.
Re-embedding the same 414-word obstruction certifies 47
saved fourths in 14 other two-layer starts. Each placement
checks the full image inclusion, with a new signed assignment
and wire map where needed.

Nineteen of these placements on eight starts also have
checked cut-three preimages. Eleven seed fourths act by
fixed routing on their preimages. Those eleven families
give a direct requirement for the fourth to compare an
unordered pair. The 19 families exclude 9,247 fourths
after the count and path-shift tests, including 700 that also
pass the D(17) scopes. These are counts before the projected
catalogue join in already resolved size-five frontiers.

The 2,681 outputs are a strict subset of both of these
size-six images under the identity map.

| Size-six representative | Third | Source image size |
| ---: | --- | ---: |
| 669 | `0–12 1–15 2–16 3–13 5–10 6–8` | 3,299 |
| 677 | `0–12 1–13 2–16 3–15 5–10 6–8` | 3,283 |

The [third fixed size-seven target](results/r0105-third-shared-size-seven-third.json)
has 2,730 cut-three outputs. The full 435-partition audit
matches the native request to its plan and checks all
7,557,398 fourth candidates. None passes the projected
catalogue join. This gives two more strict inclusions.

| Size-six representative | Third | Target output map | Source image size |
| ---: | --- | --- | ---: |
| 885 | `0–12 1–15 2–16 3–13 5–11 6–8` | Identity | 3,353 |
| 892 | `0–12 1–13 2–16 3–15 5–11 6–8` | Swap 13 and 14 | 3,331 |

The [fourth fixed size-seven target](results/r0105-fourth-shared-size-seven-third.json)
has 2,717 cut-three outputs. Its 435 partitions cover
8,681,177 fourth candidates and the projected join rejects
all of them. The audited target image is a strict subset of
both size-six images with the identity wire map.

| Size-six representative | Third | Source image size |
| ---: | --- | ---: |
| 2955 | `0–8 1–15 2–16 3–13 5–10 6–12` | 3,345 |
| 2964 | `0–8 1–13 2–16 3–15 5–10 6–12` | 3,333 |

The [fifth fixed size-seven target](results/r0105-fifth-shared-size-seven-third.json)
has 2,774 cut-three outputs. Its 478 partitions cover
4,358,896 fourth candidates. The projected join leaves 21
and the cut-four views leave eight. The checked suffixes
exclude all twelve fifths of those eight fourths.

A [single cut-three support](results/r0105-fifth-shared-tail.json)
also proves all twelve exclusions. It has 84 states on
varying wires `4 7 9 10 12 13 15 16 17`. Every fourth
routes the support without a comparison between unordered
wires. Under that routing, each fifth has just one effective
comparison, joining the original tracks 4 and 12. All twelve
pairs of layers give the same signed copy of D(17) reference
3005, which has a checked five-layer exclusion.

| Size-six representative | Third | Target output map | Source image size |
| ---: | --- | --- | ---: |
| 5032 | `0–8 1–15 2–12 3–13 5–10 6–16` | Identity | 3,389 |
| 5043 | `0–8 1–13 2–12 3–15 5–10 6–16` | Swap 13 and 14 | 3,394 |

The [sixth fixed size-seven target](results/r0105-sixth-shared-size-seven-third.json)
has 2,784 cut-three outputs. The 476 checked partitions
cover 11,201,500 fourth candidates. Six pass the projected
join. One passes the cut-four views and has no possible fifth.

| Size-six representative | Third | Target output map | Source image size |
| ---: | --- | --- | ---: |
| 5019 | `0–12 1–15 2–8 3–13 5–10 6–16` | Identity | 3,420 |
| 5041 | `0–12 1–13 2–8 3–15 5–10 6–16` | Swap 13 and 14 | 3,407 |

The [seventh fixed size-seven target](results/r0105-seventh-shared-size-seven-third.json)
has 2,809 cut-three outputs. The audit matches all 484
partitions to the replay request and checks their 10,143,755
fourth candidates. Eleven pass the projected join. One passes
the cut-four views and has no possible fifth.

| Size-six representative | Third | Target output map | Source image size |
| ---: | --- | --- | ---: |
| 2930 | `0–16 1–15 2–8 3–13 5–10 6–12` | Identity | 3,453 |
| 2959 | `0–16 1–13 2–8 3–15 5–10 6–12` | Swap 13 and 14 | 3,443 |

The [eighth fixed size-seven target](results/r0105-eighth-shared-size-seven-third.json)
has 2,869 cut-three outputs. Its 470 checked partitions cover
7,282,867 fourth candidates, all excluded by the projected
join.

| Size-six representative | Third | Target output map | Source image size |
| ---: | --- | --- | ---: |
| 5223 | `0–12 1–15 2–8 3–13 5–11 6–16` | Identity | 3,526 |
| 5238 | `0–12 1–13 2–8 3–15 5–11 6–16` | Swap 13 and 14 | 3,511 |

```sh
python3 d18-search/signed_branch_replay.py \
  --fixed-third d18-search/results/r0105-shared-size-seven-third.json \
  --fixed-third d18-search/results/r0105-second-shared-size-seven-third.json \
  --fixed-third d18-search/results/r0105-third-shared-size-seven-third.json \
  --fixed-third d18-search/results/r0105-fourth-shared-size-seven-third.json \
  --fixed-third d18-search/results/r0105-fifth-shared-size-seven-third.json \
  --fixed-third d18-search/results/r0105-sixth-shared-size-seven-third.json \
  --fixed-third d18-search/results/r0105-seventh-shared-size-seven-third.json \
  --fixed-third d18-search/results/r0105-eighth-shared-size-seven-third.json \
  --fourth-checkpoints /tmp/d18-fixed-thirds
python3 d18-search/r0105_cut_four_catalogue_cores.py --second-target
python3 d18-search/r0105_cut_four_catalogue_cores.py --second-target --count-transferred-families
python3 d18-search/r0105_cut_four_catalogue_cores.py --shared-fifth-tail
```

The [archived maps](results/r0381-fixed-image-inclusions.json)
let the ordered size-six replay use the completed fixed-third
receipt before trying an enlargement or enumerating fourths.
The receipt control closes representative 648 directly. With
an empty receipt directory the same source still transfers to
size seven.

```sh
python3 d18-search/r0004_size_five_scopes.py --case n18-r0105 --size 6 \
  --fixed-third-checkpoints /tmp/d18-fixed-thirds \
  --scoped-checkpoints /tmp/d18-r0105-scoped --indices 648 648
```

### Cut-four catalogue cores for the shared n18-r0105 target

Each [core](results/r0105-cut-four-catalogue-cores.json) is a union
of signed copies of verified nine-wire images. A common fifth
matching must project to a row of each copy's catalogue. Pairwise
row pruning deletes a row if it has no matching-compatible row
in another catalogue. In each core it empties a catalogue while
allowing every ambient comparison.

| Core | Varying wires | Binary states | Signed views | Pruning sweeps |
| ---: | ---: | ---: | ---: | ---: |
| 0 | 15 | 578 | 9 | 1 |
| 1 | 16 | 753 | 36 | 2 |
| 2 | 18 | 914 | 67 | 3 |
| 3 | 16 | 635 | 11 | 2 |

In core 0, wires 0, 1 and 3 are fixed low. In the archived
view order, the eighth catalogue is the first to empty.
The row counts in the first eight catalogues at that point
are `29, 35, 12, 14, 11, 8, 7, 0`. The ninth catalogue
contributes to the pruning of the third catalogue.

The checker verifies that a core embeds in each of eight cut-four
images of the shared target. Four are the projected survivors
from its fixed-third replay. Three more omit `1–2` from the
respective fourths. The eighth exchanges wires 1 and 2 in the
fourth that uses `1–3 2–6`. These inclusions transfer the
catalogue contradictions to the variants.

```sh
python3 d18-search/r0105_cut_four_catalogue_cores.py \
  --narrow-replay-cache /tmp/d18-fixed-thirds/narrow-replays
```

### The six-comparison frontier of n18-r0169 in the ordered cover

The cut-two augmentation graph permits at most six idle wires,
so the search starts at six third comparisons. Local replacements
leave 71,232 labelled thirds in 33 symmetry classes.
Actual-image augmentation leaves 32 classes.

The earlier-start rule transfers eight of those thirds to
`n18-r0040`, one to `n18-r0089`, and one to `n18-r0127`.
For the remaining 22 classes, the 16 half-blind views suffice
in 19 classes. Two classes use one additional signed product each.
The last class uses two. The replay uses the selected views for
both the fourth comparison bounds and the projected fifth test.
It excludes all 3,337,234 canonical fourths in that census.

| Third | Negative extremes | Positive extremes | Sorted pairs |
| --- | --- | --- | --- |
| `0–15 1–13 2–12 4–10 5–9 6–8` | 0, 1, 2, 5, 13, 15 | 7, 8, 10 | 6–11 |
| `0–10 1–9 2–15 4–13 5–12 6–8` | 0, 1, 2, 4, 5, 6 | 11, 14, 16 | 9–10, 12–17 |
| `0–15 1–10 2–13 4–9 5–8 6–12` | 0, 1, 2, 4, 5, 6, 8, 15 | 11 | 9–10 |
| `0–15 1–10 2–13 4–9 5–8 6–12` | 0, 1, 2, 4, 5, 6, 9, 15 | 11 | 8–10 |

The ten transferred classes also have direct proofs using the same
signed nine-wire catalogue test with 58 to 112 views per class.
The fourth-matching reductions preserve the two-layer start.
The catalogue test rules out a projected fifth for each of the
1,887,629 canonical fourths left after those reductions.
The two replays together exclude all
32 size-six thirds across 5,224,863 canonical fourths. This gives
`n18-r0169` a lower bound of seven third comparisons independently
of the earlier starts.

```sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/r0169_size_six_standalone.py \
    --narrow-replay-cache /tmp/d18-fixed-thirds/narrow-replays
```

### The size-seven frontier of n18-r0169

The independent idle sets split size-seven matchings into
orbits under the cut-two symmetries. For each idle-set
representative, enumerate perfect matchings on its complement
and retain one per orbit of its stabilizer. One-layer replacements
leave 7,540,632 labelled matchings in 2,670 orbits. Actual-image
augmentation leaves 2,648 representatives, all of which pass
the paired augmentation test.

The same idle-set orbit decomposition sizes the larger tiers.
For each admissible idle-set representative, Burnside's lemma
averages the number of perfect matchings fixed by each element
of its stabilizer. A fixed matching is a disjoint union of whole
edge orbits. To count them, choose the first unmatched wire and
sum the counts obtained by removing each eligible edge orbit
that covers it. The count of the empty matching is one.

| Third comparisons | Idle-set orbits | Labelled thirds after local replacements | Third orbits after local replacements | After actual-image and paired augmentation |
| ---: | ---: | ---: | ---: | ---: |
| 7 | 3 | 7,540,632 | 2,670 | 2,648 |
| 8 | 5 | 63,681,390 | 23,349 | 23,325 |
| 9 | 1 | 11,589,764 | 4,917 | 4,917 |

The canonical layer enumerator builds these representatives
directly. Within a fixed idle set it appends edges in increasing
order. If a symmetry lowers a partial matching, the image of
any extension has a first segment at most as large as the image
of that partial matching. The extension cannot be canonical.
The verifier checks the number of representatives for each idle
set against the independent fixed-matching count before applying
augmentation. The same construction applies to other starts.

```sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/dense_third_frontier.py --case n18-r0169 \
    --output /tmp/r0169-dense-third-frontiers.json
```

Applying shared second comparisons before a rewrite transfers
824 of these representatives to `n18-r0040`, 490 to
`n18-r0127`, and 173 to `n18-r0161`, leaving 1,161
size-seven representatives before direct replay.
For a standalone proof, the image cover checks these transfers
and the direct obligations together. This groups all 2,648
source thirds into 2,646 distinct cut-three images. The checked
fixed-prefix proof bank supplied no exclusions in that trial.

The replays exclude three of these thirds, leaving 1,158
size-seven branches.

| Third | Canonical fourth candidates | Survive projected fifth test |
| --- | ---: | ---: |
| `1–7 2–11 3–10 5–16 6–9 13–17 14–15` | 53,334 | 0 |
| `1–11 2–7 3–6 5–10 8–17 9–16 14–15` | 139,837 | 0 |
| `1–9 2–7 3–6 5–8 10–17 11–16 14–15` | 67,234 | 6 |

The six fourths of the last third admit 14 fifth matchings.
Each has a two-view sixth-layer mate contradiction, using
only the catalogues numbered 8 and 78.

All three thirds also have proofs with all three prefix
layers fixed. The replays check 424 fourth partitions per
third and save reusable suffix exclusions. The image cover
matches all three results to their size-seven obligations.

| Fixed third | Canonical fourth candidates | Survive projected fifth test | Survive signed cut-four exclusion and fifth matching test |
| --- | ---: | ---: | ---: |
| [631](results/r0169-fixed-size-seven-third-631.json) | 54,358 | 1 | 0 |
| [2017](results/r0169-fixed-size-seven-third-2017.json) | 142,325 | 0 | 0 |
| [2096](results/r0169-fixed-size-seven-third-2096.json) | 121,564 | 12 | 0 |

For 631, signed nine-wire catalogues leave a single fourth,
`0–1 2–3 4–5 6–8 7–13 9–16 10–11 12–14 15–17`.
Its cut-four image contains the six-layer D(17) obstruction
209. Put ones on wires 10, 11 and 16, zeros on wires 0, 4, 7
and 12, and put the eleven reference wires in order on
`6, 1, 5, 2, 3, 14, 8, 15, 17, 13, 9`.

```sh
python3 d18-search/dense_third_census.py --case n18-r0169 --earlier-seven-frontier
python3 d18-search/signed_branch_replay.py --rich-seven n18-r0169
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/signed_branch_replay.py \
    --fixed-third d18-search/results/r0169-fixed-size-seven-third-631.json \
    --fixed-third d18-search/results/r0169-fixed-size-seven-third-2017.json \
    --fixed-third d18-search/results/r0169-fixed-size-seven-third-2096.json \
    --fourth-checkpoints /tmp/d18-fixed-thirds --jobs 1
```

### Enlarging a third on an isolated component

The cut-two image is a product over the components of the
first two layers. If a third matching stays inside one such
component on all its wires, its effect there is independent
of its effect on the other wires. A local image inclusion,
after a permutation on the component, therefore gives an
inclusion on the full eighteen-wire image. A seven-layer
suffix proof for the smaller image excludes the original
third as well.

The [local catalogue](local_third_image_cover.py) checks the
third matchings on each component of up to six wires once.
It prefers a replacement with more comparisons and then a
smaller image. It checks the full image inclusion again after
identifying the destination among the normalized thirds.

The six-wire cycle in `n18-r0169` has first layers
`0–1 2–3 4–5` and `0–5 1–2 3–4` in local coordinates.
Replace the third `1–3 4–5` by `0–1 2–3 4–5`, and map the
new outputs in order to `1, 3, 0, 2, 4, 5`. The comparison
`4–5` is common to both choices. The table gives the binary
masks on wires 0 through 3, with wire 0 as the low bit, after
fixing the two outputs of that shared comparison.

| Outputs on 4 and 5 | Original third image | Mapped enlarged third image |
| --- | --- | --- |
| 00 | 0, 4 | 0, 4 |
| 01 | 0, 4, 5, 12 | 0, 4, 12 |
| 11 | 0, 4, 5, 8, 12, 13, 14, 15 | 0, 4, 5, 12, 13, 14, 15 |

This sends 29 of the 23,325 normalized size-eight thirds of
`n18-r0169` to size-nine thirds already in its frontier.
The destinations are distinct, and their suffix exclusions
are proof obligations. The same six-wire factor occurs 56
times in 50 starts of the two-layer cover. The exchange
applies whenever the third uses the displayed comparisons
on an isolated copy of the factor.

```sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/local_third_image_cover.py \
    /tmp/r0169-dense-third-frontiers.json /tmp/r0169-component-cover.json
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/r0381_obligation_cover.py \
    /tmp/r0169-component-cover.json /tmp/r0169-component-checked.json \
    --reuse-fixed-lemmas --fourth-checkpoints /tmp/d18-fixed-thirds
```

### Five-layer exclusions on twelve and thirteen wires

The size-nine destination `n18-r0169/4667` has 14,149
fourth matchings after the projected fourth screen. Its
suffix replay reaches a fifth whose cut-five image contains
no sixth-layer view in the replay's catalogues. The five
fixed layers leave the two groups of 12 and six wires
independent. The image contains a signed restriction to seven
reals in the first group and five in the second.

The [reference](results/r0169-4667-first-fifth-slice.json)
has 156 states, the product of a 26-state seven-wire image
and a sorted run of five. The five-layer token replay on
these 12 wires visits 22,653 first and 427,603 second suffix
matchings. None reaches a third suffix matching. The
signed placement uses wires `2, 4, 3, 5, 6, 7, 8, 13, 14,
15, 16, 17` in order, with ones on 9, 10, and 11 and
zeros on 0, 1, and 12.

Pull one preimage per reference state through the fifth
matching to get a cut-four support. A pair is unordered
on that support if both strict orders occur. Two fifth
matchings with identical projections to the unordered pairs
produce the same support image up to fixed output swaps.
Thus the exclusion applies whenever the cut-four image
contains the support and the fifth has the prescribed
projection. The seed projection has one required edge,
`3–5`, among 49 unordered pairs. Its other fifth
comparisons leave the support unchanged or act as fixed
swaps. This one placement excludes 6,191 of the 1,496,173
fifths of the seed fourth that pass the projected join and
the shared-track test.

The [first replay](fifth_slice_families.py) checks the narrow
exclusion once and transports the support under 48 signed
symmetries of the cut-three image. Its placements exclude
34,505 of the projected fifths of the seed fourth. They
apply to 191 of the 14,149 recorded fourths and exclude at
least 53,059,707 active fifth matchings before the projected
join. The earlier count takes one family per fourth to
avoid counting overlaps and may overlap with the projected
exclusions.

The next surviving fifth has a
[195-state signed restriction on thirteen wires](results/r0169-4667-second-fifth-slice.json).
Its token replay reaches 62,869 first and 28,857 second
suffix matchings, then excludes them all. Together the
twelve- and thirteen-wire families exclude 48,116 of the
1,496,173 fifths that passed the projected and shared-track
tests for the seed fourth.

### Repairing missing rows with one fifth comparison

Let $H$ be a signed placement of a checked hard image and let
$X$ be the cut-four image. A partial fifth matching $A$ rules
out all its extensions that avoid additional unordered pairs
of $H$ if $A(X)$ contains $H$ up to swaps within $A$. Every
other selected pair is disjoint from $A$ and has a fixed order
on $H$, so it acts on the contained copy as a fixed wire
permutation. The same smaller reference proof applies to the
whole family.

If $H\subseteq X$, the partial matching can be empty. Otherwise,
consider an edge $e$ on which $H$ has a fixed order. Comparing
$e$ repairs the inclusion exactly when every row of $H\setminus X$
differs on $e$ and its endpoint swap belongs to $X$. These are
the two possible preimages of that row up to orienting $e$ to
agree with $H$. Each fourth image can supply different preimages.

The [checker](fifth_reference_deficits.py) indexes the fourths
containing each row as a bitset. For a fixed placement and edge,
each reference row gives the union of its bitset and the bitset
of its swapped preimage if that swap changes the row. Intersect
those unions and require that the edge is active. One index of
the 14,149 recorded fourths of `n18-r0169/4667` gives 464
repairs on 242 fourths from 96 signed placements of the two
narrow references. The index took about seven seconds to build,
and the repair queries took about 0.02 seconds after indexing
in the timing run.

On 200 of these fourths, neither of the older fixed-preimage
support banks applies. The [archive](results/r0169-4667-fifth-reference-deficits.json.gz)
stores one family per fourth, with required and forbidden edges
chosen so the family is disjoint from all earlier exclusions
from those two banks. These families contain 99,990,392 extra
active fifth matchings before joining signed catalogue views.
The join retains 9,688, of which 6,706 also pass the existing
D(17) shared-track rule. The checker replays the full projected
fifth set for 45 of the fourths. One has a single fifth left
after the older checks. Its repair excludes that fifth and
closes the normalized fourth without a suffix replay.

This is an independent exclusion within the already closed
fixed third `n18-r0169/4667`. On a sample of 24,807 projected
fourths of `n18-r0169/4047`, the same placements give one
additional family before the signed catalogue join, which
leaves zero fifths from that family.

```sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/fifth_reference_deficits.py --projections \
  --fourth-checkpoints /tmp/d18-fixed-thirds
```

Pass `--fourth-journal` the fourth checkpoint for `4667` to
recompute the repair census. The hard-image exclusions can be
checked with `python3 d18-search/rank_tail_replay.py --references`
using the same Python path.

### Learning and reusing short repairs across fourths

For any partial matching $A$ whose pairs have a fixed order
on $H$, a row $h\in H$ can be pulled back by swapping any
subset of the pairs on which $h$ differs. The swaps commute.
The repair succeeds exactly when one of these preimages
belongs to $X$ for every $h$. In the bitset index, take the
union of up to four preimage bitsets per row for a two-edge
repair, then intersect across reference rows. Exclude indices
where either of its single edges already suffices. The same
preimage rule checks longer prescribed repairs.

The 96 original placements on `n18-r0169/4667` give 895
two-comparison repairs. They reach 276 fourths where no
zero- or one-comparison repair from these placements applies.
The [archive](results/r0169-4667-double-reference-deficits.json.gz)
chooses one disjoint additional family on each of 319 fourths.
It certifies 2,707 fifths after the signed join, and 1,322
after the D(17) shared-track check. These are disjoint from
the earlier archived families, which gave 6,706 at the same
stage.

On `n18-r0169/4047`, the original placements yield ten
two-comparison families, all eliminated by the signed join.
Start instead with fifths that survive both existing screens.
Search their cut-five images for the same two narrow references.
For each inclusion, keep a smallest subset of its fifth
comparisons that restores every reference row. In a pilot of
309 fifths from 103 fourths, twelve fifths supply such a
placement. The smallest repair lengths range from one to
five. Signed symmetries of the cut-three image expand the
learned set to 32 placements. The fourth index checks these
placements on all 24,807 archived projected fourths, finding
566 families on 182 fourths, including families with longer
prescribed repairs. [Stored families](results/r0169-4047-adaptive-reference-deficits.json.gz)

The signed join leaves 1,141 distinct fifths in the union
of those families. Of these, 928 pass the shared-track rule.
They lie on 18 normalized fourths. The remaining 4,560 fifths
across those fourths have 1,917 distinct cut-five images.
The rank tests reject every one before choosing a sixth
matching. Thus all 18 fourths close without SAT, and the
fixed third still has other fourth obligations. The counts
are for the archived projected sample at this third.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/fifth_reference_deficits.py --adaptive --projections \
  --fourth-checkpoints /tmp/d18-fixed-thirds
~~~

Use `--two-comparisons` in place of `--adaptive` to replay
the separate two-comparison certificate for `4667`. Its
`--fourth-journal` mode reproduces the two-comparison census.

### Transferring exclusions within a signed orbit

At any cut, a signed symmetry $g$ of a Boolean image
carries a matching $F$ on its unordered wire pairs to
another matching $gF$. Sorting each pair in min-first
order introduces at most a fixed swap of that pair's
outputs. Thus the images after $F$ and $gF$ differ
by a signed wire permutation and have the same remaining
depth requirement.

If a necessary screen has checked every matching on an
active graph, restrict to symmetries of the cut image that
also preserve that graph. Whenever an orbit has a member
missing from the screen's survivor list, that member's
exclusion applies to the whole orbit. For every other
orbit, the remaining tail needs to be checked once. The
rule also applies after an additional checked slice screen.

The seed cut-four image has 24 such signed symmetries.
They transfer 581,783 of its 1,448,057 remaining fifths
to earlier exclusions. The other 866,274 give 62,248
representatives. The older D(17) banks and sixth-layer
checks exclude all of these representatives. The seed
fourth is perfect, so its fifth matching has no edges
forbidden by the layer-shift convention. Its cut-four
image needs at least seven further layers.

Its 720-state image is contained directly in two other
journal fourths, with images of 873 and 1,026 states. Their
fourths omit `10–11` and `4–5 6–7` respectively from the
seed matching. The six-layer exclusion transfers to both.
Other fourth-matching obligations of `n18-r0169/4667`
remain open.

```sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/fifth_slice_families.py \
    --replay-seed-fourth --closed-fourth-cache /tmp/d18-fixed-fourths
```

Pass `--fourth-journal` the native fourth checkpoint for
this fixed third to replay the coverage count and check the
two additional image inclusions. Omit `--replay-seed-fourth`
to verify just the two narrow exclusions and their support
rules.

### Applying the closed fourth after a shared fifth comparison

The [swap-orbit transfer](#transferring-after-one-fourth-comparison)
also applies when the earlier cut has a completed proof.
Let $X$ be the closed cut-four image, $Y$ another cut-four
image, and $A$ a partial fifth matching. If $A(X)\subseteq A(Y)$,
every fifth containing $A$ is excluded on $Y$. Its other
comparisons are disjoint from $A$. Applying them to both
sides preserves the inclusion, and any completion would
also complete $X$.

The [checker](closed_fourth_fifth_lifts.py) reuses the
completed six-layer exclusion on $X$ and verifies five
inclusions by applying the shared comparisons to the full
images. The two individual comparisons and three pairs
exclude 17,655,920 matchings in the active fifth graphs
before the projected join. This count includes matchings
the projected join can also exclude.

The perfect fourth
`0–1 2–3 4–8 5–9 6–7 10–11 12–14 13–16 15–17`
uses `5–8` as the trigger. Of its 992 fifths after the
projected and shared-track screens, the signed families
and the trigger exclude 176. The signed orbit rule excludes
another 75 and reduces the rest to 201 representatives.
The existing D(17) checks exclude all 201. Three other
fourths with eight comparisons also close in the normalized
replay.

The other perfect fourth replaces `8–9 10–11` in the
seed by `8–10 9–11` and uses `8–11 9–10` as the
two-comparison trigger. The signed families exclude 4,269
of its 540,833 projected fifths. The signed orbit rule
transfers another 182,581 to earlier exclusions and leaves
99,509 representatives. The D(17) checks exclude them
all. Both perfect fourths have no six-layer completion.
Together with the seed and its two direct image transfers,
the checked proofs cover eight recorded fourths of
`n18-r0169/4667`.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/closed_fourth_fifth_lifts.py \
    --closed-fourth-cache /tmp/d18-fixed-fourths \
    --replay-target 0 --replay-target 1 --replay-target 2 \
    --replay-target 3 --replay-target 4
~~~

### Replaying the two-edge neighbors of the perfect fourths

The journal has 27 other perfect fourths that differ in
exactly two comparisons from at least one of the three
closed perfect fourths. The [checker](closed_fourth_fifth_lifts.py)
replays all 27 using the same checked slices, shared fifth
comparisons, and signed orbit rules. All 27 are excluded,
and a second run reuses their completed receipts.

The 30 proved perfect images have direct inclusions into
three other journal images. Two were already covered by
the first seed. The new inclusion excludes the fourth
`0–1 2–4 3–5 8–10 9–11 12–14 13–16 15–17`.
Including the three normalized eight-comparison replays,
this proof bank now covers 36 recorded fourths of
`n18-r0169/4667`.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/closed_fourth_fifth_lifts.py \
    --closed-fourth-cache /tmp/d18-fixed-fourths \
    --replay-target 0 --replay-target 2 --neighbor-journal "$journal"
~~~

Set `journal` to the native fourth checkpoint for this
fixed third.

### Reusing a perfect fourth after switching two comparisons

Let $X$ be a cut-four image with no six-layer completion,
and let $Y$ be a neighboring cut-four image. Suppose a
partial fifth $B$ on $X$ and a trigger $A$ on $Y$ satisfy
$p(B(X))\subseteq A(Y)$ for an output permutation $p$.
Require $p$ to map the occupied wires of $B$ onto those
of $A$. Any remaining comparisons of a fifth containing
$A$ are then disjoint from the trigger. Pulling them back
through $p$ yields a matching disjoint from $B$, with each
reversed comparator accounted for by a fixed output swap.
A completion of this fifth on $Y$ would complete $X$.

The [switch checker](local_fourth_switches.py) takes each
closed perfect fourth and its images under verified signed
symmetries of cut three. For a switch of two comparisons,
the source and target fourths share all comparisons outside
four wires. Apply those shared comparisons first and group
the four-wire words by their outside assignments. The
checker tests one permutation across all the resulting
fibers, then verifies the inclusion on the complete
eighteen-wire images. This permits different partial fifths
on the source and target.

The 30 proved perfect fourths have 147 literal switch
neighbors and 300 recorded neighbors after signed
symmetries. Checking all available source switches gives 399
conditional rules at 205 of those neighbors. The largest
rule at each neighbor excludes at least 347,803,848 active
fifth matchings in aggregate before the projected join.
The projected join can also exclude members of these
families. The switch replays exclude all 205 fourths
using the combined rule bank. Direct image inclusion from
these proved fourths also excludes
`0–1 2–4 3–5 8–11 9–10 12–14 13–16 15–17`.
Together with the earlier proofs, this covers 242 of the
14,149 recorded fourth candidates for this fixed third.

The second round uses the 205 newly proved perfect fourths
as sources. Their signed switches reach 1,174 more recorded
fourths and give 1,315 rules on 625 of them. The largest
rule per target covers 698,668,936 active fifth matchings
in aggregate before the projected join. The combined rule
bank closes all 625 targets, and direct inclusion also
excludes `0–1 2–3 4–5 6–7 10–12 11–17 13–14 15–16`.
This brings the total to 868 of the 14,149 recorded fourths.

The third round uses those 625 perfect fourths as sources.
Their signed switches reach 2,407 more candidates and give
2,131 rules on 980 of them. The largest rules cover at least
792,144,632 active fifth matchings before the projected join.
The replays close all 980 fourths. The three rounds and
their direct transfers bring the total to 1,848 of 14,149.

One replay process shares the compiled screens, checked
narrow catalogues, and signed witnesses across the fourths.
Completed replay receipts are reused with the same proof
inputs. New receipts depend on the fifth rules that apply
to the specific cut-four image.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/closed_fourth_fifth_lifts.py \
    --closed-fourth-cache /tmp/d18-fixed-fourths \
    --replay-target 0 --replay-target 2 \
    --neighbor-journal "$journal" --switch-replays 980 --switch-rounds 3
~~~

### Excluding whole fourths from eleven-wire preimages

Take a checked eleven-wire exclusion in the image of a
fourth and pull back one representative of each witness
word through that fourth. Let $S$ be the resulting support
in the cut-three image. Record the fourth's projection to
the pairs that occur in both strict orders on $S$. On
every other pair the comparison acts by a fixed identity
or swap. A fourth with the same projection therefore has
the same image on $S$ up to fixed output swaps and inherits
the six-layer exclusion. The same argument applies after
a signed relabeling of $S$ contained in the cut-three image.

The [certificate](results/r0169-4667-fourth-preimage-families.json)
keeps 153 eleven-wire witnesses. Their checked preimages
give 5,082 forbidden fourth projections in 3,219 scopes.
These exclude 4,156 of the 14,149 recorded fourths without
entering layer five. The count includes 244 fourths from
the earlier closures. The combined coverage is 5,760
fourths of `n18-r0169/4667`, leaving 8,389.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/fourth_preimage_families.py "$journal"
~~~

Pass the certificate to `closed_fourth_fifth_lifts.py`
with `--fourth-projection-proof` to use the perfect fourths it
closes as sources for further switches.

### Local edits and fourths with idle wires

The local transfer also applies when the fourths differ
on two, three, or four wires, including wires idle on
either side. The fourths share all comparisons outside
the edited wires. The fifth triggers can have different
sizes as well. In the inclusion
$p(B(X))\subseteq A(Y)$, it suffices that every wire used
by $B$ maps to a wire used by $A$. The rest of a fifth
containing $A$ avoids all these wires when pulled back
through $p$. Its comparisons can therefore share a layer
with $B$. This version needs an unconditional exclusion
of $X$, which the eleven-wire projection proofs provide
even when the source fourth has idle wires.

There is a recursive way to get more such source proofs.
A normalized replay tests fifths whose comparisons touch
a wire used by the fourth. If an omitted comparison on
two idle wires is redundant, delete it. Otherwise move it
to the fourth, which it is disjoint from. An unconditional
exclusion of every fourth augmented by one such comparison
therefore makes the normalized proof unconditional. A
verified signed image of an augmented fourth suffices too.
Process larger matchings before smaller ones to reuse
these exclusions.

On the 8,389 open fourths remaining after the projection
proofs and earlier replays, the local edit verifier finds
3,569 conditional fifth rules on 2,656 fourths, including
1,533 with eight comparisons. The replay closes all
[1,533 eight-comparison targets](results/r0169-4667-size-eight-local-edit-targets.json.gz).
For 622 of them every omitted comparison is redundant.
Checking the augmented fourths against the earlier
unconditional proofs, including signed relabelings,
raises the unconditional total to 1,056. The combined
coverage is **7,293 of 14,149** fourths, leaving 6,856.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/closed_fourth_fifth_lifts.py \
    --closed-fourth-cache /tmp/d18-fixed-fourths \
    --replay-target 0 --replay-target 2 --neighbor-journal "$journal" \
    --fourth-projection-proof d18-search/results/r0169-4667-fourth-preimage-families.json \
    --switch-targets d18-search/results/r0169-4667-size-eight-local-edit-targets.json.gz \
    --local-edits --switch-replays 1533
~~~

### Joining local exclusions before enumerating fifths

For a one- or two-edge fifth trigger, add a narrow
catalogue of the proper submatchings of that trigger.
This requires the same projection to omit at least one
trigger edge. Its join with the transported cut-three
catalogues can have an empty domain without listing
any fifth matching.

On the 1,123 scoped open perfect fourths from the local
edit census, the cut-three catalogues alone retain a
fifth in every case. Adding the local trigger catalogues
excludes [48 fourths](results/r0169-4667-local-edit-early-join-targets.json)
on the full nonredundant edge graph. All 48 proofs replay
without enumerating fifths. The combined coverage is now
**7,341 of 14,149**, leaving **6,808** for this fixed third.

To check these proofs, use the same command with the
48-target file, `--early-join`, and `--switch-replays 0`.

### Complete fixed-third exclusion for n18-r0169/4667

The exhaustive fourth screen checks 479 partitions and
387,918 candidates, leaving 14,149 projected fourths. The
7,293 prior exclusions, 48 early local joins, and 6,808
fourths handled by the grouped suffix replay are disjoint
and cover this entire list. The grouped replay closed all
6,808 in about six minutes without a new SAT solve.
This excludes a seven-layer suffix for the fixed third
[4667](results/r0169-fixed-size-nine-rep4667.json).

The [standalone verifier](batch_fixed_third_replay.py)
checks the full fourth screen and both narrow fifth
supports. The D(17) preimages exclude 4,156 fourths.
The verifier checks one perfect seed fourth before using
its conditional fifth exclusions. It then checks the
remaining 9,992 fourths in batches. In a batch, one
surviving fifth stands for other surviving fifths in
the same cut-four image orbit. Rechecked narrow proofs
and shared suffix tests serve multiple fourths.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/batch_fixed_third_replay.py \
    d18-search/results/r0169-fixed-size-nine-rep4667.json \
    --fourth-checkpoints /tmp/d18-fixed-thirds \
    --projection-proof d18-search/results/r0169-4667-fourth-preimage-families.json \
    --fifth-support d18-search/results/r0169-4667-first-fifth-slice.json \
    --fifth-support d18-search/results/r0169-4667-second-fifth-slice.json \
    --seed-lifts d18-search/results/r0169-4667-closed-fourth-fifth-lifts.json
~~~

#### Reusing the proof through the six-wire factor

The cut-three image is a product of a twelve-wire image
and a six-wire image. On another start with the same
twelve-wire preparation, keep that factor fixed and
test the six-wire third matchings locally. If the
reference six-wire image embeds in a candidate factor
by an output permutation, the product contains the
full reference image. A seven-layer sorter for the
candidate would then also sort the reference.

The six-wire scan found 120 labelled matchings across
five starts. After quotienting by verified cut-two
symmetries and applying the existing augmentation
screens, the seed exclusion covers the following
additional thirds.

| Start | Size eight | Size nine |
| --- | ---: | ---: |
| `n18-r0169` | 1 | 0 |
| `n18-r0170` | 3 | 0 |
| `n18-r0171` | 2 | 0 |
| `n18-r0381` | 3 | 1 |
| `n18-r0382` | 4 | 2 |
| Total | 13 | 3 |

These 16 thirds have 15 distinct signed cut-three
images. All 16 [inclusion witnesses](results/r0381-fixed-image-inclusions.json)
replay on the full eighteen-wire images. The reference
has 2,352 rows, and the target images have 2,744 to
3,332. The additional proof reuse closes individual
thirds within these starts.

#### Reusing the batched proof in the standalone cover

A bounded permutation scan tried the reference on 43,158
distinct fixed prefixes from the standalone `n18-r0381`
cover and the size-seven through size-nine frontiers of
`n18-r0169`. All three returned maps were checked on the
full Boolean images. The new match is target `1849` in the
standalone cover. Its image is the reference image after
swapping wires 13 and 14. Combining this map with the
three existing source maps closes one size-nine third and
two size-eight thirds of `n18-r0381`. The size-nine third
is already among the sixteen transfers above. The two
size-eight thirds add strict inclusions into 3,136- and
3,332-row images. Thus the proof covers eighteen additional
fixed thirds in total.

The [batch proof bank](batch_fixed_third_bank.py) records a
fixed-third receipt only after the full checker succeeds.
It keeps these receipts under the batch verifier and witness
hashes, alongside the ordinary replay cache. The first pass
with populated checkpoints reused all 9,992 suffix checks.
Subsequent image covers can use the completed receipt and
recheck only the image maps. On the standalone `n18-r0381`
inventory with 12,322 targets, registering this proof raised
the reuse count from 18 to 19 targets and from 20 to 23
source thirds.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/batch_fixed_third_bank.py \
    --fourth-checkpoints /tmp/d18-fixed-thirds \
    --cover "$standalone_cover" --output "$checked_cover"
~~~

#### Placing hard images before choosing the third matching

Let $H$ be an image that admits no seven-layer suffix.
If a relabelled copy of $H$ already lies in the cut-two
image, mark the wire pairs on which both strict Boolean
orders occur in $H$. A third matching that avoids the
marked pairs acts on $H$ by fixed swaps. The cut-three
image then contains a relabelled copy of $H$, which cannot
be sorted in the seven remaining layers. Every allowable
third matching must therefore hit the marked edge set.
This argument works at any cut where the new layer would
leave exactly the forbidden suffix depth.

A bounded search using 30 checked fixed-third images found
176 placements across 86 of the 411 starts. On the recorded
placements, the rule excludes 6,063 labelled third matchings
with at least five comparisons, all of which pass the
single-sentinel scopes. Existing augmentation and exchange
screens leave 29 labelled matchings in 24 symmetry classes.
Eleven of those classes already match the earlier proof
bank, including the two transfers just added through target
`1849`. The other thirteen have new, directly verified
cut-three image inclusions.

| Reference proof | Starts with additional exclusions | Additional size-eight thirds |
| --- | --- | ---: |
| `n18-r0169/4667` | `n18-r0096`, `n18-r0097`, `n18-r0112`, `n18-r0113`, `n18-r0224`, `n18-r0343` | 12 |
| `n18-r0169-third-4045` | `n18-r0382` | 1 |

Retaining the first verified placement per proof and start
gave thirteen new cut-three transfers. Together with the two
additions above, that batch closed 15 fixed thirds.

#### Multiple placements of the same hard image

A bounded permutation search on the twelve starts with a
placement of `n18-r0169/4667` found 1,563 distinct edge sets.
Many are equivalent under cut-two image symmetries. Group the
scopes by that symmetry before checking any third matching.
In a separate test, allowing one mixed comparison on each of
the 30 hard images gave one further transfer to a known
obstruction, out of 3,819 tests. If that comparison is present,
its remaining disjoint comparisons must hit the new hard
image. This supplied four conditional scopes at cut two.

The combined replay checked 8,400 labelled matchings from
71 scope orbits. Sixty matchings passed the existing sentinel
and augmentation screens, in 49 normalized classes. The
previous proof bank covers 28 of those classes. The other
21 are now excluded by strict image inclusions from
`n18-r0169/4667`.

| Start | Additional size-eight thirds | Additional size-nine thirds |
| --- | ---: | ---: |
| `n18-r0096` | 4 | 0 |
| `n18-r0097` | 2 | 0 |
| `n18-r0112` | 1 | 0 |
| `n18-r0224` | 6 | 4 |
| `n18-r0343` | 2 | 2 |

All 21 new exclusions come from unconditional placements.
The [retained cut-two maps](results/r0169-cut-two-proof-placements.json)
give 31 hitting requirements on 12 starts. The batch proof
bank checks each map on the full image before exporting its
edge set. The [cut-three witnesses](results/r0381-fixed-image-inclusions.json)
also let the standalone image cover reuse all 21 exclusions.

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/batch_fixed_third_bank.py \
    --fourth-checkpoints /tmp/d18-fixed-thirds --third-scopes "$scopes"
~~~

#### Carrying hard images through a partial third matching

Let $X$ be a cut-two image and let $P$ be a specified subset
of the third matching. Suppose $P(X)$ contains a signed copy
of an image $H$ with no seven-layer completion. Every
completion of $P$ must use a comparison between two unoccupied
wires that take both orders on the copy of $H$. Indeed, $P$
commutes with all other comparisons of the third. If those
comparisons are ordered on $H$, they carry it by fixed swaps
to the cut-three image, where only seven layers remain.
The same argument works at any cut with the corresponding
remaining depth.

This gives a recursive test. After choosing a comparison
that meets the current requirement, apply it to the partial
image and look for another known hard image. Each successful
placement constrains the rest of the same matching. The
placement can use any proof in the bank.

A bounded search with one and two specified comparisons
tested six starts. In `n18-r0382`, five seven-comparison thirds
give new strict inclusions after the two-comparison test.
The same test gives one eight-comparison inclusion in
`n18-r0244`. Four transfers in `n18-r0381` lead to two
targets already excluded in the standalone cover. A second
pass adds one effective comparison to the successful
two-comparison placements and checks the resulting images.
This gives eight more seven-comparison exclusions in
`n18-r0382`. All fourteen new image maps were checked on
the full cut-three images. An independent ordered census
confirmed that the thirteen `n18-r0382` maps remove distinct
representatives from its smallest open tier, leaving 22,640
of the 22,653 seven-comparison thirds that survived the
augmentation tests. [Checked image maps](results/r0381-fixed-image-inclusions.json)

#### Sharing preimage placements across cut-two images

Choose a set $S$ of preimages in a cut-two image whose
outputs under a third matching contain a signed copy of a
checked seven-layer obstruction. Let $U(S)$ contain the wire
pairs that take both strict orders on $S$. The effect of
any third matching $T$ on $S$ is determined up to fixed
swaps by $T\cap U(S)$. Every other comparison in $T$ acts
either as the identity or as a fixed swap on $S$. A
matching with the same intersection therefore gives another
placement of the obstruction. Placing $S$ under a signed
relabelling of the cut-two image transports the intersection
test as well.

The 317 cut-two prefixes in the standalone cover group into
15 representatives by checked image equality up to signed
relabelling. A bounded discovery run used 152 preimage
supports, found 550 placements on the representatives,
and expanded them to 5,839 rules. It screened 56,845
distinct thirds from the standalone cover and the dense
`n18-r0169` inventory. Direct image checks verified three
new strict inclusions in the standalone cover. Two source
thirds, rows `743` and `2119`, now use checked proofs.
Target `739`, which covers row `743`, is closed. Target
`702` remains referenced by one other source third. The
cover has 27 settled source thirds and 12,301 referenced
open targets.

The cut-two grouping shares placement searches. The 12,322
original cut-three target patterns remain distinct after
transport to the representatives. To check the grouping
and the output wire maps on a standalone cover, run

~~~sh
PYTHONPATH=thin-layers:thin-layers/hand \
  python3 d18-search/cut_two_image_quotient.py "$standalone_cover"
~~~

### Reducing the six-comparison frontier of n18-r0040

Static augmentation permits at most seven idle wires, so the
third matching needs at least six comparisons. After local
replacements, 398,208 labelled matchings give 753 representatives.
Actual-image and paired augmentation leave 694.

The four cut-two components have 3, 3, 5, and 3 equal-image
realizations with the same layer sizes. The verifier enumerates
them on their own wires, takes the 135 products, and checks
each product against the original 18-wire image. Four- and
six-wire rewrites then transfer 215 thirds to earlier starts.
Trying the original and the last product realization transfers
41 more thirds on eight wires and 12 on ten, leaving 426.
Applying the shared second comparisons first transfers another
24 to `n18-r0023`, leaving 402.
The checked six-wire enlargements transfer seven of those 402
to size seven, leaving 395 before the signed replays.

For example, in the third
`0–17 1–15 2–14 4–11 5–9 6–8`, replace the second comparisons
`0–3 1–2` by `0–2 1–3`. On the same eight-wire component
replace the third comparisons `0–17 1–15 2–14` by
`0–15 1–14 2–16 3–17`. The output permutation maps
`0,1,2,3,14,15,16,17` to `1,2,0,3,15,16,14,17`.
The replacement transfers to `n18-r0007`.

```sh
python3 d18-search/dense_third_census.py --case n18-r0040 --earlier-six-frontier --wide --shared-second
```

The signed replays below exclude three size-six thirds. The
first two are among the 402 retained after the transfers.

| Third | Fourth candidates | After the projected fifth test | After cut-four fibers |
| --- | ---: | ---: | ---: |
| `0–15 1–13 2–12 3–7 4–17 6–10` | 508,370 | 0 | 0 |
| `0–16 1–11 2–15 4–14 5–9 6–8` | 1,268,566 | 0 | 0 |
| `0–11 1–9 2–14 4–5 6–12 8–15` | 1,150,437 | 2 | 1 |

For the last third, the remaining fourth is
`0–4 1–17 2–8 3–14 5–13 6–10 7–12 9–11 15–16`.
The shared fifth catalogue has 43 candidates. The same three
signed products at cut three suffice for all of them.

| View | Real wires | Positive wires | Sorted pairs |
| --- | --- | --- | --- |
| A | 3, 6, 7, 9, 11, 13, 14, 15, 16 | 10, 12, 17 | `11–13` |
| B | 3, 6, 7, 9, 11, 13, 14, 16, 17 | 10, 12 | `11–13 16–17` |
| C | 3, 4, 5, 9, 10, 11, 14, 15, 16 | 6, 7, 12, 13, 17 | `4–5 9–10` |

After routing through the fourth and fifth matchings, A and B
require wire 6 to compare and cover all its forbidden mates in
31 of the fifths. A and C give the corresponding contradiction
on wire 4 in the other 12. The replay uses three sixth-layer
catalogues for these checks.

```sh
python3 d18-search/signed_branch_replay.py --r0040-six-pilots
```

### The six-comparison frontier of n18-r0379

The cut-two augmentation graph permits at most six idle wires,
so the search starts at six third comparisons. Local replacements
leave 10,844 labelled size-six matchings in 399 symmetry classes.
Actual-image augmentation leaves 360 classes.

The richer signed cut-three views exclude every one of those
360 thirds without SAT. Before the retained-fourth rule, the
count and path rules leave 19,431,573 fourth matchings in total.
The projected fifth test rejects all of them. The standalone
replay below also applies the retained-fourth rule. It excludes
all 12,589,256 remaining fourth candidates at the projected fifth test.

`n18-r0379` can start at seven third comparisons, raising the
number of such starts to **17 of 411**.

At size seven, the 158 admissible idle sets form 38 orbits.
For each idle-set representative, enumerate perfect matchings
of the remaining wires and use only symmetries that fix the
idle set. The verifier checks that the replacement graphs
transport under every symmetry and weights the labelled count
by the idle-set orbit size. The 8,472,399 labelled thirds give
322,500 symmetry classes. Actual-image augmentation leaves
315,140. The projected fifth tests for eight pilot thirds
reject all 15,921,931 fourth candidates.

```sh
python3 d18-search/signed_branch_replay.py --r0379-size-six
python3 d18-search/dense_third_census.py --idle-orbit-frontier --size 7 --case n18-r0379
```

### Adding two idle comparisons together

Let $Y$ be the cut-three image and let $c$ and $d$ be two
disjoint comparisons on idle wires. For each comparison,
consider the words it sends outside $Y$ when applied alone.
If $c$ sends a word outside $Y$, then $d$ must act on that
word for the joint addition to succeed, and conversely. Once
both inclusions hold, the only remaining check is that the
words inverted on both comparisons return to $Y$ after both
swaps. These three tests give the exact joint-image test.

The third `0–4 1–5 8–12 9–16 13–17` of `n18-r0002` can
add `2–6` and `3–7` together. Each comparison sends some
words outside the old cut-three image by itself. Together
they complete the componentwise comparison of two four-wire
diamond blocks. The two blocks are identical and their
images are closed under coordinatewise minimum and maximum.
The complete comparison preserves their product. Its output
is already ordered on `0–4` and `1–5`, so the completed
cut-three image is contained in the original cut-three image.
The checked sizes are 2,430 before the addition and 1,620
after it. The larger third matching contradicts maximality.

Among 5,149 representatives in the 40 cases still open at size
five after the other reductions, the paired rule removes 172.

```sh
python3 d18-search/joint_third_augmentation.py
python3 d18-search/augmentation_cover.py --joint-orbits
```

This extends to two independent isomorphic cut-two blocks with
a common binary image $B$ closed under coordinatewise minimum
and maximum. Suppose the third compares some aligned coordinates
of the two blocks in a consistent direction, and all their other
coordinates are idle. Add the missing aligned comparisons. On
these blocks the completed third maps $(x,y)$ to
$(x\wedge y,x\vee y)$, which belongs to $B\times B$ and is
fixed by the original partial comparison. The original third
therefore produces every output of the completed third, with
the same comparisons on the other blocks. Maximality rules out
the partial comparison whenever some aligned comparison can be
added nonredundantly.

For the six-comparison frontier of `n18-r0002`, one-layer
replacements leave 943,824 labelled thirds in 1,486 symmetry
classes. Actual-image augmentation leaves 1,473. The diamond
block rule excludes another 80, leaving 1,393. All 80 complete
an aligned componentwise comparison by adding two idle comparisons.

```sh
python3 d18-search/dense_third_census.py --six-frontier --case n18-r0002
```

### Replacing two third comparisons with three

Choose two third comparisons and two idle wires. A perfect
matching on those six wires can replace the two comparisons
if its output maps into the old output on every cut-two fiber
with the other twelve wires fixed. The remaining third
comparisons are outside the six wires and act identically on
both sides of each inclusion. Each added comparison must be
nonredundant on the cut-two image.

For `n18-r0156`, take third `0–6 1–7 3–10 11–13 14–16`.
Replace `3–10 11–13` by `3–11 10–13 12–15` and swap
output wires 10 and 11. In the local wire order
$(3,10,11,12,13,15)$, there are four distinct fibers.
Each mask represents a set of local binary words as bits.

| Input fiber | Old output | Mapped new output |
| --- | --- | --- |
| `5501050100000000` | `5501050100000000` | `5501010100000000` |
| `5501550100000501` | `5501050100000501` | `5501050100000001` |
| `ff030f0300000000` | `dd050d0500000000` | `dd05050500000000` |
| `ff03ff0300000f03` | `dd050d0500000d05` | `dd050d0500000005` |

The enlarged third has 2,898 output states, all mapped into the
old 3,453-state image. This rule eliminates seven of the 26
size-five representatives of `n18-r0156` that survive the
earlier structural checks.

```sh
python3 d18-search/two_layer_path_shift.py
python3 d18-search/augmentation_cover.py --six-wire-orbits
```

### Larger third matchings

The larger-layer census fixes an independent idle set in the
augmentation graph. It counts perfect matchings on the remaining
wires by choosing a mate for the least unmatched wire. The recursion
can also carry the set of single-sentinel requirements still unmet.
For every size from six through nine the single-sentinel test leaves
the static augmentation counts unchanged.

| Third comparisons | Labelled matchings across the 411 starts |
| --- | ---: |
| 6 | 172,335,832 |
| 7 | 6,853,847,263 |
| 8 | 31,964,182,782 |
| 9 | 4,838,237,579 |

These counts precede symmetry reduction and any check that uses the
actual third-layer image. The three starts with zero size-six
candidates are `n18-r0170`, `n18-r0381`, and `n18-r0382`.
The 364 starts whose search can begin at six or more comparisons
account for 111,218,205 of the labelled size-six candidates.
The smallest positive size-six count in that group is 8,894 in
`n18-r0116`. Actual-image augmentation leaves 4,912 labelled
matchings there, which give 421 symmetry representatives.

```sh
python3 d18-search/dense_third_census.py
```

### Augmentation on the actual third-layer image

Testing augmentation on the actual third-layer image leaves
142,663 labelled candidates. This rules out every remaining
size-five third in `n18-r0152`. The two-layer image symmetries
reduce the other 106 cases to 12,974 representatives. Each
symmetry carries a candidate to the representative and transfers
the suffix through the fixed output permutation of its comparators.

```sh
python3 d18-search/augmentation_cover.py --size-five-orbits
```

### Signed slices after the third layer

The same comparison bound applies to a signed slice taken directly
in the third-layer image. Suppose the fiber on nine real wires
contains the image of a matching of $q$ comparisons. Prepend that
matching to the restricted seven-layer suffix to obtain an
eight-layer nine-wire sorter. If $h$ of the nine real wires were
used in the third layer, its fourth layer can contribute at most
$h$ real comparisons. Hence $q+h\ge3$. This uses image inclusion
for every binary assignment in the matching image, so the slice
can fix signed extremes directly at cut three.

For example, in `n18-r0213` the four possible size-five third
matchings are listed below. Fix the indicated extreme wires and
leave wires $0,5,8,9,12,13,14,16,17$ real. In each row the entire
family with $x_{16}\le x_{17}$ occurs in the third-layer image.
Only wire 0 among those nine is used by the third matching.
Thus $q+h=2$ in every row.

| Third matching | Negative extremes | Positive extremes |
| --- | --- | --- |
| `01 23 4–6 7–10 11–15` | 4, 6, 7 | 1, 2, 3, 10, 11, 15 |
| `01 23 4–10 6–15 7–11` | 4, 6, 10 | 1, 2, 3, 7, 11, 15 |
| `01 23 4–11 6–10 7–15` | 4, 6, 10 | 1, 2, 3, 7, 11, 15 |
| `01 23 4–11 6–15 7–10` | 4, 6, 7 | 1, 2, 3, 10, 11, 15 |

For a third matching of size five, there are eight idle wires.
The verifier tests nine-real slices with all eight idle wires
and at most one sorted pair, or seven idle wires and a full
cube. A fiber contains a full cube if it has 512 distinct states.
It contains a one-pair matching image if it has all 384 distinct
states that are ordered on that pair.

The 11 cases with one through 106 size-five candidates start with
493 labelled matchings. Augmentation on the actual third image
leaves 284, and the idle signed slices leave 77. All 77 belong to
`n18-r0059` and `n18-r0254`. The other nine cases can start the
exclusion search at six comparisons, bringing that total to
**313 of the 411 two-layer cases**.

```sh
python3 d18-search/augmentation_cover.py --idle-slices 106
```

Increasing the cap from 106 to 500 checks 29 cases. Of 5,216
labelled thirds, 2,627 pass augmentation on the actual image and
488 pass the idle signed slices. The five-comparison option closes
in 21 of those cases.

Across all cases, applying the idle signed slices to the 12,974
representatives leaves 6,089 representatives in 57 cases. The
other 50 of the 107 cases are closed at size five, including the
one already closed by actual-image augmentation.

```sh
python3 d18-search/augmentation_cover.py --idle-orbits
```

### Shared fifth-layer mates

Choose a completion with as many nonredundant third comparisons
as possible and, subject to that, as many fourth comparisons as
possible. Every fourth comparison touches a wire used in layer
three. Every pair that can augment the fourth matching on the
third-layer image has at least one endpoint used in layer four.

For each signed nine-real fiber of the third image, the replay
looks for a full cube or a matching image of one or two comparisons.
Such an image has at least 288 states. When $q$ comparisons give
that image, a candidate fourth matching must add at least $3-q$
nonredundant comparisons within the real wires. The replay also
imposes the original half-blind tests and the single-sentinel
scopes on the fourth matching.

For a fourth matching that passes these tests, route each signed
fiber through it. Each resulting nine-wire image that occurs in the
[fifth-layer catalogue](half-blind-fifth.md) imposes restrictions
on the same physical fifth matching. If one view requires a wire
to compare, its mate must come from that view's allowed set.
Other views can reduce that set, including to the empty set.
The listed fourth matchings are excluded by this mate test or
by the combined four-comparison views and slice bounds below.
For seven of the cases, the replay selects only the symmetry
representatives that survive the idle signed slices.

| Two-layer case | Labelled maximal size-five thirds | Thirds replayed | Have a candidate fourth | Fourth matchings excluded |
| --- | ---: | ---: | ---: | ---: |
| `n18-r0011` | 1,104 | 4 | 4 | 165,890 |
| `n18-r0045` | 96 | 6 | 6 | 193,327 |
| `n18-r0046` | 648 | 30 | 30 | 2,170,455 |
| `n18-r0048` | 1,320 | 22 | 14 | 24,880 |
| `n18-r0059` | 60 | 60 | 36 | 55,074 |
| `n18-r0068` | 284 | 26 | 26 | 6,654,250 |
| `n18-r0109` | 68 | 17 | 17 | 701,811 |
| `n18-r0195` | 36 | 36 | 12 | 55,632 |
| `n18-r0254` | 17 | 17 | 6 | 1,008 |
| `n18-r0391` | 37 | 21 | 21 | 938,322 |

In `n18-r0254`, two signed views already suffice for each fourth
matching. One forces a wire to compare and the other rules out
all of its mates. Together with the idle-slice replay, the ten
exclusions leave 5,913 size-five representatives in 47 two-layer
cases. The other **364 of the 411 cases** can start the search
at six comparisons or more.

```sh
python3 d18-search/signed_fourth_cover.py
```

### Three- and four-pair signed slices at cut three

A nine-real product with three or four sorted pairs at cut
three imposes no positive lower bound on the number of fourth
comparisons through the comparison-count rule. It still
constrains the fifth matching. Route its real values through
the fourth comparison layer and use the resulting two-layer
nine-wire image to look up the fifth-layer catalogue. The
earlier two-layer atlas covers these additional inputs to the
projected join.

For the two size-five thirds of `n18-r0002` that were open at this stage, the
original views leave 138 and 188 fourth matchings in separate
samples of 1,024. The richer views eliminate all of these
survivors. The omission test alone leaves 133 and 186
respectively. Among the first 32 old survivors of each
sample, pairwise row pruning with at most 20 projected
catalogues rules out 27 and 24.

For the last size-five third of `n18-r0002`, namely
`0–4 1–9 5–16 8–12 13–17`, the count and path rules
leave 5,567,432 fourths. The projected fifth test leaves 40.
The extra cut-four fibers exclude 38. Each of the remaining two
fourths forces the same fifth matching
`1–7 2–6 3–11 4–5 9–16 10–14 12–15 13–17`.
The same two signed cut-three products give a sixth-layer
contradiction for both fourths. One requires wire 9 to take a
mate from $\{5,12,13,14\}$ and the other requires its mate to
belong to $\{3,7\}$.

| Real wires at cut three | Positive wires | Sorted pairs | Sixth catalogue |
| --- | --- | --- | ---: |
| 2, 3, 5, 6, 9, 10, 14, 15, 17 | 7, 11, 16 | `2–3 5–17 14–15` | 91 |
| 2, 3, 4, 5, 6, 9, 10, 12, 14 | 7, 11, 13, 15, 16, 17 | `2–3 4–6 12–14` | 111 |

This closes the size-five search for `n18-r0002`, bringing the
number of starts that can begin at six or more comparisons to
**372 of 411**.

For `n18-r0329`, the 570 labelled size-five candidates give 108
maximal matchings in 11 symmetry classes. All 11 pass the idle
slices and the one-layer and paired replacement checks. For their
fourth matchings, use the path and retained-comparison rules,
cut-three symmetries, and the signed views fixed by a partial
matching. The remaining 18,218 fourth matchings all fail the
projected fifth test. Thus **373 of 411** starts can begin at
six or more third comparisons.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0329
```

For `n18-r0007`, the 9,504 labelled size-five candidates give 4,896
maximal matchings in 18 symmetry classes. All 18 pass the idle
signed-slice test, and the replacement and paired-augmentation rules
leave 17. Using the same fourth-layer rules as for `n18-r0329`,
the projected fifth test rejects all 1,816,409 candidate fourth
matchings. This raises the count of starts that can begin at six
or more third comparisons to **374 of 411**.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0007
```

For `n18-r0039`, the 3,976 labelled size-five candidates include 180
maximal matchings in 25 symmetry classes. The replacement and paired
augmentation rules leave 17. The fourth replay tests 5,164,670
candidates and leaves five fourth matchings, all from the third
`0–4 1–10 5–14 8–12 13–16`. They admit 22 fifth matchings in total.

The same two signed products at cut three exclude all 22.

| View | Real wires | Positive wires | Sorted pairs |
| --- | --- | --- | --- |
| A | 2, 3, 5, 6, 9, 11, 12, 15, 16 | 7, 14, 17 | `2–3 9–11` |
| B | 2, 5, 6, 9, 10, 11, 12, 15, 16 | 3, 7, 14, 17 | `9–11` |

After routing the products through layers four and five, view B
forces `2–10` and view A excludes it in 18 cases. In the other
four, view A forces `3–10` and view B excludes it. The replay
uses sixth-layer catalogues 10 and 82 and the singleton
catalogue from the merger proof. The count of starts
that can begin at six or more third comparisons is now **375 of 411**.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0039
```

For `n18-r0012`, the 2,760 labelled size-five candidates include 720
maximal matchings in 45 symmetry classes. The local replacements
leave six. All 909,375 fourth matchings in their census fail the
projected fifth test. This raises the count of starts that can
begin at six or more third comparisons to **376 of 411**.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0012
```

For `n18-r0013`, the 23,256 labelled size-five candidates include
3,392 maximal matchings in 63 symmetry classes. The idle slices
leave 56, and the local replacements leave 18. The projected
fifth test excludes all 2,182,814 fourth matchings in their
census, bringing the count of starts that can begin at six or
more third comparisons to **377 of 411**.

```sh
python3 d18-search/signed_branch_replay.py --rich-size-five n18-r0013
```

The richer views close three seven-comparison thirds of
`n18-r0116`. The fourth counts below include the path-shift
rule.

| Third comparisons | Fourth candidates | After the projected fifth test |
| --- | ---: | ---: |
| `0–8 3–14 4–12 5–7 6–15 9–17 11–13` | 1,230,415 | 0 |
| `0–8 1–14 2–7 4–12 5–10 6–16 11–15` | 1,387,882 | 0 |
| `0–9 2–17 3–14 4–16 6–7 8–11 12–13` | 6,975,721 | 4 |

The four surviving fourths of the last third have 24 possible
fifths between them. Across all 24, one sixth-layer view forces
wire 11 or 12 to take a mate from $\{2,3,4,7,8,9\}$. The
second view requires all six of those prospective mates to
compare inside its real support, which contains neither wire
11 nor wire 12. The same two signed cut-three products yield
the two views after routing through each fourth and fifth.

The current replay closes the same four fourths one layer earlier.
It checks signed inclusions of nine-wire catalogue images in their
cut-four outputs. The four fourths use two distinct sets of
transported rows, with two fourths per set. Allowing every ambient
fifth comparison, the two joins give these partial-matching counts.

```text
462  178   74   30  12  0
601  662  404  106  57  8  0
```

The verifier checks each signed placement and reuses each empty
join on both fourths. A full replay verified the original census
of 9,594,018 fourth candidates across these three thirds.
[Shared catalogue joins](results/n0116-nine-wire-joins.json)

```sh
python3 d18-search/signed_branch_replay.py --rich-seven n18-r0116
```

### Joining nine-wire views with five sorted pairs on ten wires

A ten-real product of five sorted pairs at cut four needs a
six-layer merger. Fixing either the low endpoint of a pair
to zero or its high endpoint to one leaves four sorted pairs
and one singleton. The first matching of the merger must
project into the nine-wire four-pair catalogue for each of
the ten choices. A comparison against the fixed endpoint can
route a real wire and contributes no real-real comparison.

The ten projection requirements leave 225 matchings with
four nonredundant comparisons and 544 with five. Permuting
the input pairs and applying common duality reduce them to
12 cases. Exact five-layer tail replay leaves four cases,
giving 75 matchings with four nonredundant comparisons and
80 with five. In every row, two input pairs are compared
componentwise in the first merger layer.

Lift these rows to the physical fifth wires and require them
to agree on overlap with the nine-wire fifth catalogue rows.
Both sets of rows must use disjoint comparisons. The same
two ten-wire and two nine-wire products exclude three fourths
of the `n18-r0002` third `0–8 1–13 3–15 4–12 5–11 7–9`.
One ten-wire and five nine-wire products exclude each of three
fourths of the third `0–13 1–17 3–15 4–8 5–11 7–9`.

| Third | Joined partial fifth matchings after each product |
| --- | --- |
| `0–8 1–13 3–15 4–12 5–11 7–9` | 155, 27, 2, 0 |
| `0–13 1–17 3–15 4–8 5–11 7–9` | 155, 41, 19, 14, 3, 0 |

Each contradiction also follows from a single sweep that
deletes rows without a compatible row in another view. The
verifier checks the signed product inclusions and replays
the narrow catalogues without SAT.

For the second third above, the count and path rules leave
2,365,686 fourth matchings. The projected fifth test leaves
582, and additional cut-four views leave 165. The mixed join
excludes three of the 165 and reduces the fifth census from
6,640 to 6,544. Six nine-wire sixth catalogues, numbered 10,
13, 78, 89, 90 and 130, suffice for the mate test to exclude
every remaining fifth, closing this six-comparison third.

```sh
python3 d18-search/ten_wire_pair_catalogue.py
python3 d18-search/signed_branch_replay.py --r0002-dense-six-third
```

### Common fifth comparisons on overlapping real sets

Suppose two signed views with real sets $A$ and $B$ each
permit at most $u_A$ and $u_B$ omitted real endpoints. At
least $|A\cap B|-u_A-u_B$ wires of the intersection
have an effective mate in both views. Each such wire has
the same mate in both, and that mate lies in the intersection.
The number of common effective comparisons is therefore at
least $\lceil(|A\cap B|-u_A-u_B)/2\rceil$.

For `n18-r0379` with third `0–13 2–17 3–16 4–12 6–10 7–9`,
six fourth matchings survive the omission test after the
retained-fourth rule. Each is excluded by two or three
signed views of the same product of three sorted pairs.
The single 90-row nine-wire catalogue suffices for all six.
A single pairwise pruning sweep empties a domain in each case.

For two of the fourths, the two decisive projections share
wires $0,1,2,12,14$. Both require four effective fifth
comparisons, so at least two must agree inside the
intersection. Among the catalogue rows, only the following
two-comparison patterns occur in both projections.

| Shared fifth comparisons | Remaining common wire matched in both views |
| --- | --- |
| `0–12 1–2` | 14 |
| `0–2 1–12` | 14 |
| `0–14 1–12` | 2 |
| `0–12 1–14` | 2 |

In each row the remaining wire would need another common
mate, but the other four common wires are already paired.
The proof uses the two projected catalogues directly.

The same six fourths also admit a proof using
[S11](../thin-layers/README.md#names-used-here). At cut three
they share an eleven-real product with four sorted pairs.
Starting with those four comparisons gives an eleven-wire
network of depth eight if the seven-layer suffix completes
the product. After projecting the fourth and deleting
comparisons within an already sorted pair, at most four
comparisons remain. A reversed comparison within a pair
only changes the output labels. S11 therefore requires five
effective comparisons in the projected fifth layer.

The eleven real wires after each of the six fourths are
$\{1,2,3,6,7,8,11,12,13,14,15\}$. They may omit only one
real endpoint. Two or three nine-wire views from the same
three-pair catalogue each permit only one omission as well.
Their budgets are compatible by themselves and incompatible
with the eleven-wire budget. The replay checks this using
the catalogue's possible mates and the comparison minima.

The compiled fourth screen applies the eleven-wire budgets
to survivors of the nine-wire omission test, before joining
the full fifth catalogues. Each candidate fourth routes the
signed eleven-real product and supplies its own comparison
count. A fourth with five real comparisons outside the
product's sorted pairs imposes no budget through this rule.

| Third of `n18-r0379` | Survive nine-wire omissions | Survive with S11 |
| --- | ---: | ---: |
| `0–13 2–17 3–16 4–12 6–10 7–9` | 6 | 0 |
| `0–9 2–10 3–4 6–7 12–16 13–17` | 15 | 0 |
| `1–9 2–17 3–12 5–13 6–16 7–11 10–15` | 1,448 | 1,401 |
| `0–16 1–5 3–12 4–15 7–9 8–17 10–13` | 1,425 | 836 |
| `1–7 2–8 3–6 5–16 9–11 10–15 13–17` | 5,665 | 3,378 |

Across the eight size-seven pilots, S11 excludes 2,923 of
the 39,451 fourths that pass the nine-wire omission test.

```sh
python3 d18-search/signed_row_cover.py --r0379-fifths
```

### Fifth-layer obstructions shared by fourth-matching families

Only fourth comparisons that change a real value or move its
physical position can change a signed projection. If two
fourth matchings agree on those edges for every selected
product, the resulting real images and their wire positions
coincide. Comparisons between fixed values may change which
extremes occupy the other positions. The same fifth-row
contradiction therefore applies to either matching.

In two size-five branches of `n18-r0002`, a small set of views gives a contradiction
after one sweep of pairwise row pruning. Fixing the selected
edges inside their joint scope leaves the following numbers
of fourth matchings under the count and path-shift rules.

| Third comparisons | Signed views | Edges in scope | Selected edges in scope | Fourths excluded together |
| --- | ---: | ---: | ---: | ---: |
| `0–4 1–5 8–12 9–16 13–17` | 7 | 61 | 3 | 414 |
| `0–4 1–9 5–16 8–12 13–17` | 4 | 54 | 4 | 190 |

The checker also applies all covered fourth matchings to
the recorded products and compares their real images directly.

```sh
python3 d18-search/n0002_projection_cores.py
```

### Three-pair signed slices at cut four

At cut four only six layers remain. If a nine-real fiber contains
the image of three independent sorted pairs and three free wires,
prepend those pairs to the restricted suffix. This gives a
seven-layer nine-wire sorter. By the
[nine-real peak condition](d17_feedback_round10_order.md#2-a-seven-layer-nine-real-sorter-starts-with-at-least-three-gates),
layer five must give the view four nonredundant comparisons.
Thus precisely one wire in the real set lacks a mate in that set.
Comparing one of the already sorted pairs would leave two such
wires, so every one of those pairs is forbidden in layer five.

For a family of these views, assign each wire the set of views it
belongs to. An edge contributes one missing mate in the symmetric
difference of its endpoints' view sets. An idle wire contributes
one missing mate in each of its own views. The nonempty
contributions must partition the views.

There is a two-view obstruction when the real sets are
$S\cup\{a,b\}$ and $S\cup\{c,d\}$, with $|S|=7$ and disjoint
two-element tails. Suppose the first view already sorts $(a,b)$
and the second already sorts $(c,d)$. Each view must compare one
of its tail wires to a wire in $S$ to reach four comparisons.
Each such comparison uses the other view's one allowed missing
mate in $S$. Hence there is exactly one comparison from each
tail to $S$. The other five common wires must all pair within
$S$, which is impossible.

For a concrete example, use `n18-r0047` with the third matching
`0–1 2–5 4–14 9–11 15–16` and the fourth matching
`0–3 1–6 2–7 4–10 5–11 8–9 12–15 13–14 16–17`.
Put the signed extremes at the inputs shown below. Tracing the
real wires to their output positions gives the listed pairs.
The first view retains the comparison on output wires 16 and 17
in layers one and four. The second view compares output wires
10 and 15 in layer two. Both views compare 1 and 6, and 8 and 9,
in layer four. The common real set is $\{1,2,3,6,8,9,13\}$.

| Negative inputs | Positive inputs | Sorted pairs at cut four |
| --- | --- | --- |
| 4, 8, 10, 14, 15 | 1, 3, 7, 13 | `1–6 8–9 16–17` |
| 4, 8, 12 | 1, 3, 7, 11, 15, 17 | `1–6 8–9 10–15` |

The first-layer and peak bounds also apply when the smaller
value in one of the sorted pairs is on the higher-numbered
wire. An oriented pair with smaller value at $a$ forbids
the inversion $x_a=1,x_b=0$. A disjoint matching's image lies
in the fiber exactly when the inversions of its comparisons
cover every missing binary word. The verifier branches on a
missing word and chooses an oriented pair that forbids it.

In `n18-r0011`, 778 fourths survive the shared mate check.
Signed fibers with at most two sorted pairs rule out 298, and
the peak bound rules out 480. The corresponding numbers in
`n18-r0045` are 16, 12, and 4. In `n18-r0109` they are
15,493, 994, and 14,499.

### Combining views that require four fifth-layer comparisons

The missing-mate partition applies to every nine-real view
whose catalogue entries all have four comparisons. Every real
wire except one must have a mate in its real set. An edge
internal to the real set must appear in some catalogue entry.
Even a comparison redundant in the restricted image would
use two real wires and leave too few for the four required
comparisons. Intersect these edge restrictions across the
views, then test whether the remaining graph has a matching
whose cross-view edges and idle wires allocate exactly one
missing mate per view.

The replay first applies the mate test on the physical graph
in which each fifth comparison touches a wire used in layer
four. This follows from choosing a lexicographically maximal
completion and shifting any comparison with two idle endpoints
to the earlier layer. The compiled enumeration chooses an
unmet fourth-layer scope and partitions its completions by
the first edge they add to that scope. Once every count is
met, the remaining edges are used to list all matching
extensions. The two cases below close at size five under the
missing-mate partition without inspecting fresh cut-four fibers.

| Two-layer case | Fourth matchings passing the shifted mate test | Pass the combined four-comparison views |
| --- | ---: | ---: |
| `n18-r0046` | 5,500 | 0 |
| `n18-r0068` | 134 | 0 |

### Four signed views with different comparison minima

A nine-real view requiring $q$ effective comparisons can omit
at most $9-2q$ real endpoints. An idle wire or a comparison
to a fixed wire spends one omission. A redundant comparison
between two real wires spends two.

Suppose two nine-real views each require four comparisons and
their real sets differ by a triple on each side. If all three
wires of one triple are compulsory in their own view, that triple
must use a comparison to the intersection by parity. This spends
the other view's sole omission. Its own exclusive triple must
then use a comparison to the intersection as well. There is
exactly one such comparison per triple, and every wire in the
union must have a mate in the union.

For `n18-r0047`, take the third and fourth matchings
`05 19 2–11 4–14 15–16` and
`01 23 4–10 59 6–14 7–15 8–16 11–12`, respectively.
The four cut-four views below suffice to exclude this choice.

| View | Real wires at cut four | Minimum fifth comparisons |
| --- | --- | ---: |
| A | 1, 3, 6, 7, 8, 10, 12, 13, 14 | 4 |
| B | 1, 2, 3, 5, 6, 8, 10, 14, 15 | 3 |
| C | 1, 3, 8, 12, 13, 14, 15, 16, 17 | 4 |
| D | 1, 2, 3, 6, 7, 8, 10, 11, 15 | 3 |

The joint mate domains are $3\mapsto\{13,14\}$,
$7\mapsto\{1,6,8,10,12\}$, and
$15\mapsto\{13,14,16,17\}$. All of $15,16,17$ are
compulsory in C, so the triple rule applies to A and C.

1. View D already omits 3 and 15 because their mates lie
   outside D. The two wires of D outside $A\cup C$ are 2 and
   11. They must pair, since omitting both would give D at
   least four omissions.
2. View B now omits 2 and 5. Besides 2, the only B wire outside
   $A\cup C$ is 5, and its potential mates in B are already
   paired in the union or used by $2$–$11$. If 3 pairs with
   13, B also omits 3. If 3 pairs with 14, B instead omits
   15, whose sole mate in B would be 14.
3. All three omissions in B are now spent. Since 7 lies
   outside B, it cannot pair with 1, 6, 8, or 10. It must
   pair with 12. This is the sole comparison between A's
   triple and the intersection, so 6 must pair with 10.
   The pair $6$–$10$ is already ordered in D. Its two
   omissions in addition to 3 and 15 exceed D's allowance.

The replay verifies the signed image inclusions and regenerates
the three nine-wire catalogues used for these premises. The
argument uses the mate restrictions of the four views directly.

```sh
python3 d18-search/four_view_omissions.py
```

### Screening fourth matchings with joint omission budgets

In a partial fifth matching, let $F$ be the unprocessed wires.
The remaining budget for a view with real set $R$ has parity
$|F\cap R|\bmod 2$. Processing an odd number of real ends
spends one omission, and processing two either spends two
or gives an effective comparison. For the views with minima
three or four the remaining budget is at most three. Its
parity and one bit recording an extra pair of omissions
therefore determine it exactly.

Write $p$ for the bit set of views with odd remaining budgets
and $b$ for the views that can spend an extra pair. A move
spends one omission in the views $S_1$ and two in $S_2$.
It is feasible when $S_2\cup(S_1\setminus p)\subseteq b$.
Remove those bits from $b$ and toggle $S_1$ in $p$.
Memoize rejected states by $(F,b)$, since $F$ determines $p$.
The compiled screen uses the shifted mate graph and up to
46 views, preferring the four-comparison views.

#### An odd-component obstruction in one signed view

In a nine-real view, let $G$ consist of the effective
comparisons allowed by both the catalogue and the wide
mate graph. If the view needs at least $m$ comparisons,
its projected fifth can leave at most $9-2m$ real wires
unmatched in $G$. For any set of real wires $S$, write
$q(G-S)$ for the number of odd components after deleting $S$.
Each odd component either has a matching edge to $S$ or
contains an unmatched wire. At most $|S|$ components can
use a matching edge to $S$. The fourth is excluded whenever
$q(G-S)>|S|+9-2m$.

On four size-five thirds of `n18-r0198`, 2,331 fourths
pass the mate test and fail the joint omission test.
One view with $S$ empty excludes 1,878 of them, and one
view with a single wire in $S$ excludes another 70.
Trying two-wire sets adds no exclusions on these four thirds.
On two size-five thirds of `n18-r0156`, the empty-set
bound excludes 2,101 of the 2,576 fourths that pass the
mate test and fail the joint omission test. Sets of size
one or two add no exclusions in that control.

#### A matching capacity bound for two signed views

Let $E_A$ and $E_B$ be the two sets of effective comparisons
still permitted by the catalogue rows and the wide mate
graph. Let $F$ be a proposed fifth matching. The two
projected sizes count each comparison in their union once
and each common comparison one extra time:

$$
 |F\cap E_A|+|F\cap E_B|
 = |F\cap(E_A\cup E_B)|+|F\cap(E_A\cap E_B)|.
$$

Both terms on the right are matchings. On either graph
their size is bounded by the sum of $\lfloor |C|/2\rfloor$
over its connected components $C$. If the two bounds
sum to less than the catalogue minima, the fourth
cannot extend.

For the first `n18-r0198` third, one example has fourth
`0–2 1–3 4–12 5–7 6–14 8–11 9–16 10–15 13–17`.
Two placements of catalogue 3 each require four effective
fifth comparisons. One placement of catalogue 2 supplies
additional mate restrictions. The union graph has
nontrivial components on `1,4,13` and `3,7,8,12,14,16`,
and the shared graph has just the second component.
Their capacities sum to $4+3=7$, short of eight.
The replay checks all three signed views and both
catalogues.

```sh
python3 d18-search/four_view_omissions.py --two-view-capacity
```

#### Counting comparisons in three signed views

For a collection of signed views, let $H_j$ contain the
effective comparisons permitted in at least $j$ views.
Every fifth matching has a sum of projected sizes equal
to $\sum_j |F\cap H_j|$. Bound each term by the component
capacity of $H_j$. A sum below the catalogue minima
excludes the current fourth.

On the second `n18-r0198` third, one example has fourth
`0–9 1–3 2–13 4–7 5–10 6–12 8–11 15–16`.
Three placements of catalogue 2 require four comparisons
each. Three more placements of the same catalogue impose
the mate restrictions. The nontrivial components of
$H_1$, $H_2$ and $H_3$ have sizes 11, 7 and 7, respectively.
Their total capacity is $5+3+3=11$, below the required 12.
The verifier checks the six signed slices and reuses the
single catalogue proof.

```sh
python3 d18-search/four_view_omissions.py --three-view-capacity
```

An instrumented replay of all 24 size-five thirds of
`n18-r0198` applies these bounds after the shifted mate
test. Each third reproduces its archived fourth count.

| First exclusion | Fourths |
| --- | ---: |
| Shifted mate graph | 264,096 |
| One view, with up to two wires deleted | 2,924 |
| Two views | 344 |
| Three views | 147 |
| Surviving fourths | 0 |

This gives a size-five proof using component capacities
and the checked nine-wire catalogues. The production
size-five replay uses the joint omission test.

#### Replay totals

| Third matchings screened | Fourths passing count rules | Pass the shifted mate check | Pass the joint omission check |
| --- | ---: | ---: | ---: |
| `n18-r0047`, all 13 size-five representatives after the idle-slice check | 21,176,211 | 2,083,532 | 234,724 |
| `n18-r0116`, third `0–8 1–14 2–13 4–7 6–16 10–12` | 1,379,815 | 107,947 | 61 |

Joining the projected fifth catalogues reduces the 234,724
fourths for `n18-r0047` to 73,307, 287, and 6 using up to
8, 32, and 128 views, respectively. The full collection
retains the same six. Signed slices directly in their cut-four
images give a total of 40 possible fifth matchings. Three
nine-wire sixth-layer catalogues suffice to exclude all 40.
The mate test excludes 15 and the common-matching test
excludes the other 25. This closes the size-five third layer
for `n18-r0047` and raises the number of starts reduced to
third matchings of size at least six from 364 to 365.

```sh
python3 d18-search/signed_branch_replay.py --r0047-size-five
```

For the specified size-six third of `n18-r0116`, joining the
projected fifth catalogues with those of the cut-four sorted-pair
views excludes all 61 remaining fourths.

```sh
python3 d18-search/signed_branch_replay.py --case n18-r0116
```

### Two more complete size-five replays

The projected catalogues settle the remaining size-five third
representatives of `n18-r0009` and `n18-r0173`. The census
includes every representative surviving augmentation, symmetry
and the idle signed-slice check. The size-four exclusions above
also apply to `n18-r0173`.

| Two-layer case | Third representatives | Fourths passing count rules | Pass the omission check | Pass the projected catalogue join |
| --- | ---: | ---: | ---: | ---: |
| `n18-r0009` | 5 | 7,449,588 | 66,877 | 0 |
| `n18-r0173` | 4 | 7,655,950 | 88,796 | 0 |

The compiled replay shares the exact catalogue join with the
standalone checker. It retains the translated views computed by
the mate and omission tests, so each fourth matching is
projected once. The join can also use the mate exclusions
already derived from all its views. All 10,569 retained
nine-wire two-layer patterns meeting the comparison bound
have an exact image isomorphism into the existing atlas.
These two cases bring the
number of starts reduced to third matchings of size at least
six to **367 of 411**.

```sh
python3 d18-search/signed_branch_replay.py --size-five n18-r0009 --size-five n18-r0173
```

### A two-view obstruction shared by fourth and fifth matchings

In `n18-r0116`, take third `0–1 2–4 6–7 8–16 10–14 12–13`.
The seven fourth comparisons
`1–12 2–3 7–8 9–10 11–14 13–15 16–17`
can be extended independently by `0–6` and `4–5`.
All four fourth matchings produce identical images on the
twelve signed cut-three products used below. One can check
this by keeping every comparison that can change a word
in a product, including changes to the fixed bits.

Ten of the products give fifth-layer catalogues. The joint
scope has 64 comparisons. Joining the catalogues in the
recorded order leaves the following numbers of partial
matchings.

```text
588  430  196  165  122  73  59  44  4  1
```

The sole partial matching contains
`2–16 3–15 4–13 7–9 8–12 10–11`.
It has 76 extensions even when every ambient edge is
available. The other two products constrain layer six.
Among the 76 fifths, their real images depend only on
`3–15 4–13 7–9 8–12` and on whether `1–6`
is present. The other fifth comparisons preserve the
real values at their signed positions. The comparison
`1–6` moves one real value in the second view and leaves
both mate demands unchanged.

In the first view, its four possible sixth projections
all require wire 2 to compare with wire 4. In the second,
its two possible projections require wire 2 to compare
with 9 or 10. Thus the same contradiction excludes every
one of the 76 fifth extensions for all four fourth matchings.
The verifier replays three fifth-layer and two sixth-layer
catalogues and checks the signed inclusions directly.

```sh
python3 d18-search/n0116_signed_family.py
```

Across this third matching, 5,506,702 fourths pass the count
rules. Four pass the shared projected join. Two fail the
additional cut-four fiber checks. The other two are members
of the four-matching family above, closing this entire
normalized size-six third branch.

```sh
python3 d18-search/signed_branch_replay.py --r0116-family-third
```

### A standalone fixed-third proof for n18-r0116

Fix third `0–1 2–10 4–14 6–7 8–16 12–13`. Its image has
2,618 words. A completion can be chosen to maximize the
number of nonredundant fourth comparisons. Split its fourth
by whether some comparison uses two third-idle wires.
The first class adds a one-hit scope on the twelve legal
edges between those wires. The second class omits those
edges from the legal graph. Both classes use the same
cut-three symmetry convention and apply the D(17) scope
rules and signed nine-wire catalogues to their legal graphs.

The first class has 328 partitions and 1,537,736 reported
fourth candidates. The second has 313 partitions and
866,935 candidates. The projected join excludes them all.
The replay keeps the three original layers fixed throughout
and can issue a reusable seven-layer exclusion for this image.

```sh
python3 d18-search/r0116_fixed_third.py \
  --fourth-checkpoints /tmp/d18-r0116-fourths \
  --narrow-replay-cache /tmp/d18-narrow-replays
```

### Pairwise row pruning and optional fifth comparisons

Two projected rows can coexist only when they agree on every
comparison in both scopes and their union is a matching.
Delete a row if every row of any other view fails this test.
The actual projections of a common matching survive each
deletion. When each view has a single row left, their union is
a forced partial matching. Applied to the ten `n18-r0116`
fifth views above, two sweeps reduce 7,005 rows to ten and
force the same six comparisons.

In `n18-r0002`, take third `0–4 1–5 8–16 9–13 12–17`.
Of 3,266,111 fourth matchings passing the count and four-wire
path rules, 68 pass the projected catalogue join. Checking
additional cut-four fibers leaves six. For each of these six,
ten or eleven fifth-layer views reach singleton rows in two
to four sweeps of pairwise checks. Their union forces seven
comparisons, leaving four free wires and ten possible
extensions for each fourth.

Two sixth-layer views exclude all ten extensions. After the
seven forced comparisons, at most one value is real on the
four free wires of either view. Any optional comparisons
among those four can only route that value. The resulting real
image is a relabeling that fixes all occupied wires. In three
of the fourths, one view forces `2–14` at layer six and the
other forbids it. In the other three, the same catalogues force
and forbid `2–10`. These distinguished wires are all occupied
by the forced fifth comparisons, so the contradiction survives
every optional comparison. Only three signed cut-three products
are needed for these sixth-layer views across the six fourths.

```sh
python3 d18-search/n0002_signed_mates.py
python3 d18-search/signed_branch_replay.py --r0002-mate-third
```

### Signed views that exclude every row of another view

A signed view rules out each ambient comparison that its catalogue
scope covers but none of its rows uses. Every sixth matching must
avoid the union of these exclusions over all the views. If each
row of a target view contains an excluded comparison, there is
no sixth matching. This can happen while every required wire
still has a possible mate.

For the third `0–1 2–4 6–12 7–13 8–10 14–16` of
`n18-r0116`, take fourth `1–2 3–13 4–5 7–12 8–9 10–11
14–15 16–17`, optionally adding `0–6`. Eighteen signed
cut-three products give the same fifth catalogues for both
fourths. Their joint scope covers 85 comparisons. Three partial
matchings survive the join and have 76 unrestricted extensions.
For the nine-comparison fourth, 28 extensions contain only
nonredundant fifth comparisons.

Eight sets of signed views cover the 76 fifths by their effects
on the real values. In the first set, the target has 43 sixth
rows. The two supporting views leave 13 and 16 rows when applied
individually. Each of the 43 rows uses a comparison excluded by
at least one supporting view. The other sets use the same rule
with two, three or four supporting views. This excludes both
fourth matchings. Pairwise row pruning also empties a sixth
view for each of the eight sets in a single sweep.

```sh
python3 d18-search/signed_row_cover.py
```

### Six-layer mergers of sorted pairs on nine wires

The exact nine-wire replay strengthens the peak test. Prepend
the sorted-pair matching and test each first merger matching
for a five-layer tail. For three pairs the peak condition already
requires four merger comparisons. Permutations of pairs,
permutations of singletons, and simultaneous reversal with
duality leave just 18 orbits of these four-comparison matchings.

| Sorted pairs | First matchings tested | Orbits tested | Admit a five-layer tail | Admitting orbits |
| --- | ---: | ---: | ---: | ---: |
| 3 | 672 | 18 | 90 | 3 |
| 4 | 1,833 | 67 | 937 | 29 |

With three sorted pairs, each of the three admitting
representatives compares two of the singleton wires. It follows
that a three-pair signed view at cut four forces layer five to
compare two of its singletons. With four sorted pairs, 348
admitting matchings have three comparisons and 589 have four.

```sh
python3 d18-search/nine_wire_merge_atlas.py
```

### Ten-real fibers with four sorted pairs

Suppose a cut-four signed fiber contains four independent sorted
pairs and two singletons. Fix the low endpoint of any pair to a
negative sentinel, or its high endpoint to a positive sentinel.
The other nine wires are three sorted pairs and three singletons.
Every such view needs four effective fifth comparisons. If the
original ten-wire view had only four effective comparisons, any
deletion of a compared wire would leave at most three. Some such
wire belongs to a pair, so the ten-wire view needs five effective
comparisons and is matched internally.

The three-pair catalogue also requires a comparison between two
singletons. The third singleton varies over all eight paired
wires as the deleted endpoint varies. The two original singletons
must therefore compare with each other. Otherwise they could
supply a singleton comparison for at most two of the eight deletions.

Call a comparison between a low and a high of different sorted
pairs a cross comparison. The three-pair catalogue has at most one
cross comparison between intact pairs. When there is one, the
mate in the sorted pair of the idle paired wire participates in a
same-role comparison. Both properties can be read off the three
representatives of the catalogue.

Of the four low endpoints, those that do not cross must pair
among themselves. Thus the ten-wire matching has an even
number of cross comparisons. Deleting one endpoint affects at most two crosses,
so four crosses are impossible. With two crosses they must touch
four distinct sorted pairs, or deletion in an untouched pair
would leave both crosses. Name the crosses $a_L$–$b_H$ and
$c_L$–$d_H$. The unmatched lows necessarily pair via
$b_L$–$d_L$, and the unmatched highs pair via $a_H$–$c_H$.
Delete $a_H$. The surviving cross $c_L$–$d_H$ uses the sorted
mate of the now idle $c_H$, contrary to the catalogue property.

Thus the fifth layer pairs lows with lows and highs with highs.
If the two pairings of the original four pairs differ, their
union with the original pair edges gives an alternating
eight-cycle. Up to relabeling and untangling, the ten-wire prefix
is `01 23 45 67 / 02 15 37 46 89`. Fixing input 0 to either
sign gives two relabelings of one nine-wire image. Its narrow
sixth catalogue has two rows. In the negative restriction
wire 1 must compare with 6. In the positive restriction
wire 1 must compare with 8 or 9. This excludes the eight-cycle.
Each remaining fifth matching pairs the four sorted pairs
into two groups, using the same pairing on the low and high
endpoints.

In any collection of such fibers, the low group, high group
and singleton group of each fiber is closed under fifth-layer
mates. Every cell of their joint partition that meets a real
set must have even size. For example, in `n18-r0010` take
third `1–5 3–11 7–13 9–15 14–17` and fourth
`0–1 2–3 4–11 5–6 7–12 8–13 9–16 10–15`.
Two fibers have low groups $\{4,8,9,12\}$ and
$\{4,7,8,9\}$. Their three-wire intersection cannot be
matched internally. The verifier checks both inclusions
in the exact binary image, the three-pair catalogue, and
the two-row exclusion of the eight-cycle.

```sh
python3 d18-search/ten_real_merger.py
```

Among the 13,894 remaining orbits, 38 compare exclusively across the lower and upper
roles. Their cut-three images retain the height-two form, with nine
wires in each role after tracking the comparator outputs. The two
role sets are disjoint nine-wire antichains. The
[first-matching bound](height-two-image-closure.md#3-the-next-matching-must-destroy-large-independent-sets)
requires at least three fourth comparisons within each set.

## The third layers with only internal comparisons

Let $C_m$ be the binary image of a sorted run of length $m$.
Every third matching confined to the original blocks leaves the
same $C_4^4\times C_2$ family in its output image. Indeed, every
member is already sorted inside every block, so it is fixed by
the first two layers and by any such third matching. The third
matching that compares both sides in every square produces exactly
this family. It orders the two lower wires and the two upper
wires, and the other four within-block pair orders already hold.
Thus a depth-ten completion with some purely internal third layer
exists precisely when four sorted quadruples and a sorted pair
can be merged in seven layers.

The sorted runs give more nine-wire slices. Keep a contiguous
sorted pair in four runs and a singleton in the fifth. In each
run fix the lower omitted entries to negative infinity and the
upper omitted entries to positive infinity. These are valid
restrictions of the full product. They are all four independent
sorted pairs and a singleton before the first merger matching.
That first matching, followed by the physical routing of the
sentinel comparisons, gives the same two-layer nine-wire
catalogue problem as in the earlier signed-slice check.

There are $3^4\cdot 2=162$ patterns with the singleton in
the original two-wire block and
$4\cdot4\cdot3^3=432$ with the singleton in a quadruple.
The 594 patterns include all 32 original half-blind slices.

**A seven-layer merger of these runs requires at least six
nonredundant comparisons in its first layer.** The single-sentinel
rules and the shared next-matching test give these counts.

| First-layer comparisons | Orbits | Pass the single-sentinel rules | Have a common next matching on 32 slices | On 96 slices | On 594 slices |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 through 3 | 4,062 | 4,043 | 17 | 0 | 0 |
| 4 | 48,909 | 48,909 | 1,930 | 0 | 0 |
| 5 | 361,054 | 361,054 | 79,611 | 7 | 0 |
| **Total** | **414,025** | **414,006** | **81,558** | **7** | **0** |

The 96 slices consist of the original 32 and 64 more contiguous
slices from the sorted-block construction.

The next-matching search keeps a domain of catalogue entries
for each slice. Selected comparisons must be in its domain
entries and excluded comparisons must be absent. If the
selected matching is rejected by a slice, any continuation
must add a comparison from its scope. The search branches on
the first such new comparison and discards domain entries
inconsistent with that choice or with its matching conflicts.
An empty domain excludes the branch.

```sh
python3 d18-search/r0381_block_merger.py --cap 5
```

The [merger replay](r0381_block_merger.py) verifies each signed
inclusion and uses no SAT calls. The six-comparison lower
bound is for the first merger layer, which is network layer
four after the fully internal third matching. Equivalently,
every completion with a purely internal third layer needs
at least six cross-block comparisons in layer four.

In a separate reproducible sample of 256 labelled perfect
fourth matchings, 30 supported a fifth matching on all 594
slices. The replay enumerates all 369 compatible fifth matchings
at those 30 starts, including comparisons outside the signed
scopes. Nine of the known sixth-layer catalogues suffice to
force a wire to be compared and rule out every mate for each
of the 369 choices.

```sh
python3 d18-search/r0381_block_merger.py --perfect-sample
```

### Augmenting the first merger matching

In the chain product, a comparison between different runs
preserves the input image when it places the minimum at the
first position of one run and the maximum at the last position
of the other. These are exactly the 20 augmentable nonredundant
pairs. At any other position, lowering a value can violate
its order with a predecessor, or raising it can violate
its order with a successor.

This reduces the merger census from 6,121,273 to 3,140,663
first-matching orbits. For each symmetry, the replay counts
fixed matchings on the complement of each permitted idle set.
The count uses disjoint whole edge orbits. An idle set is
permitted when it contains no augmentable pair.

| Comparisons in a maximal augmented first matching | Orbits |
| ---: | ---: |
| 3 | 10 |
| 4 | 827 |
| 5 | 24,987 |
| 6 | 299,160 |
| 7 | 1,264,579 |
| 8 | 1,399,268 |
| 9 | 151,832 |
| **Total** | **3,140,663** |

```sh
python3 d18-search/r0381_block_merger.py --cap 9 --maximal --count-only
```

The shared next-matching test excludes all 299,160 maximal
first matchings with six comparisons. All pass the single-sentinel
rules. The three successive collections of contiguous signed
slices give the following counts.

| Signed slices | Orbits with a common next matching |
| ---: | ---: |
| 32 | 215,278 |
| 96 | 171 |
| 594 | 0 |

Consequently, a seven-layer merger must have a maximal
augmentation with at least seven comparisons in its first
matching.

```sh
python3 d18-search/r0381_block_merger.py --cap 6 --minimum 6 --maximal
```

### Rank activity in the last five merger layers

The perfect first merger matching census has 151,832 orbits.
Of these, 15,841 admit a common fifth matching on the 594
signed slices. The shared sixth replay considers 222,406
fifth matchings across them. Mandatory-wire contradictions
remove 216,761, and the catalogue join removes another 355.
It leaves 5,290 fourth–fifth pairs.

A single additional nine-wire catalogue excludes 5,258 of
those pairs. The three-layer narrow prefix
`01 23 45 78 / 03 56 / 12 47` has just one first matching
with five layers left. That matching is `01 23 57 68`.
Different signed placements of the same image can force
different mates for one ambient wire.

For example, take fourth `0–4 1–5 2–6 3–7 8–12 9–14 10–16 11–15 13–17`
and fifth `2–4 3–5 9–13 10–12 11–17 14–16`. The two
signed views below transport the singleton catalogue to
incompatible sixth matchings.

| Destination wires in narrow order | Required sixth comparisons |
| --- | --- |
| 1, 2, 4, 3, 9, 12, 11, 13, 14 | `1–2 3–4 12–13 11–14` |
| 1, 2, 4, 3, 10, 11, 17, 12, 14 | `1–2 3–4 11–12 14–17` |

```sh
python3 d18-search/r0381_block_merger.py --singleton-sample
```

The [partial-layer rank test](d18_rank_partner_round7_partial.md)
can prune all possible sixth activities together. A sixth activity
at a wire is either idle or a choice of its mate. The activity
fixes the wire's column of binary values regardless of other
sixth gate choices. On an image word with $k$ zeros, a zero
on that column witnesses that the minimum attainable rank is
at most $k-1$, and a one witnesses that the maximum is at least
$k$, using zero-based ranks. Extremizing these thresholds gives
the exact endpoints. The ordinary input domain reaches the
chain product through the first three layers, so the rank
interval argument for full sorting networks applies.

If a candidate sixth activity cannot stay idle in the seventh,
test its possible seventh partners against all their compatible
sixth activities. The seventh comparison's two rank columns
are the AND and OR of its input columns. A sixth activity with
no possible seventh partner is excluded. When the activity is
a comparison, exclude it at both ends and repeat the test.
If a wire loses every sixth activity, the fixed prefix is
impossible. For a maximum-size sixth, a seventh comparison
between two wires idle at the sixth would move into it and
increase its size.

The interval test can also use the same final matching for
every rank column. With $d$ layers left, there are at most
$2^{d-1}$ possible positions in the forward cone immediately
before the final layer. Each lies in one block of the final
matching, so a required rank interval $I$ can intersect at
most $2^{d-1}$ such blocks. The last nonredundant comparisons
are adjacent. The interval intersects $|I|-e(I)$ blocks, where
$e(I)$ counts final edges contained in $I$. Thus the last matching
must contain at least $|I|-2^{d-1}$ edges inside $I$.

For $d=3$, the three intervals $[0,7]$, $[3,9]$, and $[9,16]$
are pairwise feasible. The first forces `0–1 2–3 4–5 6–7`
and the third forces `9–10 11–12 13–14 15–16`. The middle
interval then contains only `4–5 6–7`, and it needs three
edges. This gives a shared final-layer contradiction with
one interval shorter than a full cone.

The activity test can carry sets of final matchings instead of
just keeping or rejecting an activity. Start with the final
matchings allowed by the rank columns after the sixth layer.
For a sixth activity at a wire, keep a final matching only if
the wire can stay idle in the seventh or has a compatible
seventh partner. In the latter case the same final matching
must support the partner's sixth activity and both output
rank columns of the seventh comparison. The two ends of a
sixth comparison must also agree on the final matching.
Intersect, across all wires, the union of their remaining
activity sets. Repeat the deletions until stable. Any sorting
completion keeps its actual final matching in every one of
its chosen activities throughout the test.

In one merger prefix the activity test eliminates every sixth
choice at wire 12. In two others it leaves a graph of 64
sixth edges with ten mandatory wires. Each graph admits 844
sixth matchings. Requiring a common final matching forces the
final layer to be `0–1 2–3 … 16–17` in both prefixes and leaves
216 sixth matchings in each. The exact seventh check rejects
all 216. These three replays use the chain product and rank
tests alone.

```sh
python3 d18-search/r0381_block_merger.py --rank-sample
```

Of the 32 pairs left by the singleton catalogue, cut-four
signed views reject the fifth in 21. The sixth matching
projections and rank checks exclude the other 11. Each
replay finishes within its 2,000-candidate sixth-layer limit. This
excludes every perfect nonredundant first matching of the
seven-layer merger. Together with the size-six exclusion
above, this reduces the merger to maximal first matchings
with seven or eight comparisons. The same result applies
to each of the five starts whose internal third layers
reduce to this merger.

```sh
python3 d18-search/r0381_block_merger.py --cap 9 --minimum 9 --maximal --singleton-sixth --rank-tail
```

### Local replacements in the remaining merger matchings

The [four-wire replacement rule](#replacing-one-third-comparison-with-two)
also applies to the first merger matching. For example, if
`1–7` is present and 0 and 6 are idle, complete it with
`0–6`. The two comparisons send the componentwise minima
to the first two wires of the first run and the maxima to
the last two wires of the second run. Both runs remain
sorted. The resulting words are fixed by `1–7`, and the
other comparisons in the matching commute with the two
selected comparisons. Thus the original matching has a
larger replacement. The verifier also checks local images
after arbitrary output permutations on the four wires.

A larger replacement can use the full union of two runs
when the first matching has no comparison from either run
to the outside. The input is a product of that two-run
image and the other runs. An inclusion on the two-run image
therefore gives a full inclusion. Among maximum-size first
matchings, choose one with the fewest cut-four outputs.
The same argument then excludes a same-size replacement
whose local image has strictly fewer outputs.

For example, on isolated runs 4 through 7 and 8 through
11, replace `4–9 5–11 6–8 7–10` by `4–8 5–9 6–11 7–10`.
Send outputs in order 4 through 11 to
$(4,6,7,9,5,8,10,11)$. Checking the $5\mathbin{\times}5$
possible pairs of run cut positions gives 18 revised
outputs, all among the 20 original outputs.

The same inclusion rule applies to an isolated triple of runs.
On two quadruples and a pair, take the three comparisons
`2–4 3–5 7–8` in local wire order. Replace them by
`0–5 1–6 2–7 3–8 4–9` and send outputs 0 through 9 to
`2, 3, 6, 7, 0, 1, 4, 5, 8, 9`, respectively. The revised
image maps into the old one on the $5\times5\times3$ choices
of run cut positions. The replay checks larger replacements of
this kind up to permutations of the equal runs and duality.
It adds 210 size-seven exclusions across 17 idle-set orbits
after the two-run replacements. It also excludes 156 size-eight
orbits that the six-wire rule below excludes independently.

For each orbit of idle sets, remove the comparisons that
admit four-wire replacements and count perfect matchings
on the remaining wires under the idle-set stabilizer. To
count isolated-run exclusions, force all comparisons in a
witnessed two-run pattern. In a fixed matching this also
forces the rest of their symmetry orbits. Force a three-run
pattern in the same way. The two- and three-run patterns are
connected on their runs, so distinct witnessed components
can coexist only when disjoint. The count subtracts those
intersections.

The two idle wires of a size-eight matching can also support
a two-to-three replacement. For example, with 1 and 5 idle,
replace `0–6 2–7` by `0–5 1–6 2–7`. This aligns the first
three positions of the first run with the last three of the
second. Componentwise minima and maxima preserve the sorted
runs, and the output satisfies $x_0\le x_5\le x_6$ and
$x_2\le x_7$. Both old comparisons therefore fix it. The
six-wire verifier finds seven forbidden comparison pairs
across the idle-set representatives. They exclude 5,736
orbits beyond the four-wire and isolated-run rules.

| First comparisons | Maximal orbits | After four-wire replacements | After isolated-run replacements | After the size-eight six-wire test |
| ---: | ---: | ---: | ---: | ---: |
| 7 | 1,264,579 | 1,045,451 | 1,039,047 | 1,039,047 |
| 8 | 1,399,268 | 1,356,534 | 1,354,453 | 1,348,717 |

```sh
python3 d18-search/r0381_block_merger.py --minimum 7 --cap 8 --first-replacements --count-only
```

### Excluding the size-seven merger matchings

The four-wire rule alone reduces the 1,264,579 maximal
size-seven orbits to 1,045,451 across 68 idle-set orbits.
For each retained matching, route the 594 signed placements
of four sorted pairs and a singleton through that matching.
The projected fifth test leaves 11 first matchings. Their
fifth matchings have 62 possibilities in total. Sixth-layer
catalogues 0, 8, 14 and 78 suffice to exclude all 62. In each
case, two views give disjoint mate sets for a wire that one
of the views requires to participate. This reduces the merger
to the maximal size-eight matchings covered below.

```sh
python3 d18-search/r0381_block_merger.py --size-seven
```

### Uncrossing a cycle across the first two merger matchings

Let $a<b<c<d$ with $a,b$ in one sorted run and $c,d$ in
another. Suppose the fourth matching uses `a–d b–c` and
the fifth uses `a–b c–d`. With $x_a\le x_b$ and
$x_c\le x_d$, each of the two minima after the fourth is
at most each of the two maxima. The fifth then sorts the
four values in wire order.

The fourth can instead use `a–c b–d`. Its two minima
are already ordered, as are its two maxima. The fifth can
use only `b–c` on these wires to obtain the same sorted
output. Comparisons on all other wires are disjoint from
these changes, so the cut-five images agree pointwise.

Choose a sorting continuation with a largest fourth
matching, then a smallest cut-four image. Break ties
lexicographically among matchings with its idle set.
The replacement has the same size and idle set and comes
earlier in lexicographic order. Whenever its cut-four
image is at most as large, the two original fifth comparisons
are forbidden together. For example, with fourth comparisons
`9–15 11–12` and fifth comparisons `9–11 12–15`, use
`9–12 11–15` in the fourth and `11–12` in the fifth.
On a sample of 24 size-eight first matchings that passed the
nine-wire screen, the rule removes 98 of 246 fifth matchings
before the sixth-layer replay.

### Ten real wires through a blind first merger matching

Keep a contiguous sorted pair in each of the five runs.
There are $3^4=81$ choices, each with a fixed signed
placement. If the first merger matching has no comparison
between two real wires in that placement, it only moves
real values past signed extremes. At cut four the image
still contains a product of five sorted pairs on the routed
positions. The [ten-wire pairing catalogue](#joining-nine-wire-views-with-five-sorted-pairs-on-ten-wires)
then constrains the fifth matching. Its six-layer tail
bound applies even when the same fourth matching has real
comparisons in other signed views.

One sample surviving all 594 nine-wire views has fourth
`0–17 1–16 3–15 5–8 6–13 7–10 9–12 11–14`.
The following routed positions give a contradiction.

| Catalogue | Destination wires in narrow order |
| --- | --- |
| Ten wires, five sorted pairs | 2, 3, 4, 8, 12, 7, 6, 11, 16, 17 |
| Ten wires, five sorted pairs | 2, 3, 4, 8, 7, 11, 12, 6, 16, 17 |
| Nine-wire catalogue 13 | 16, 4, 2, 12, 6, 8, 17, 11, 7 |
| Nine-wire catalogue 13 | 2, 8, 3, 12, 16, 13, 11, 17, 7 |

The successive joins have 126, 18, 6 and zero compatible
rows. The verifier checks the routed ten-wire images
directly on the eighteen-wire cut-four image.

```sh
python3 d18-search/r0381_block_merger.py --mixed-sample
```

### Eight-comparison first matchings with the final pair idle

The idle set $\{16,17\}$ is fixed by the run symmetry group.
It gives 8,248 maximal first-matching orbits. An isolated replacement
here acts on two fully matched quadruples, so it keeps both the
size and the idle set while strictly shrinking the image. These
replacements leave 8,223 orbits.

The projected fifth test across all 594 nine-wire views leaves 16
first matchings. Pairwise row pruning on up to 32 narrowest views,
including blind ten-wire placements, excludes 15 of these. For the
last first matching, take
`0–5 1–4 2–11 3–10 6–15 7–14 8–13 9–12`.
The cut-four nine-wire fibers and shifted fifth edges give 140
fifth matchings. Three blind ten-wire views leave eight. The rank
test removes every sixth activity on one of wires 2, 3, 4, or 5
for each fifth matching, excluding the entire idle-set class.

```sh
python3 d18-search/r0381_block_merger.py --idle-final-pair
```

### Eight-comparison first matchings with two idle wires in a quadruple

Two more idle-set orbits have representatives $\{1,2\}$ and
$\{0,3\}$. Each has 40,688 first-matching orbits after four-wire
replacements. The 594 signed nine-wire views leave 79 and 705
first matchings, respectively. Mixed nine- and ten-wire views
exclude 38, and the cut-four signed screen excludes another 133.
The remaining first matchings have the following fifth-layer census.

| Idle wires | Fifth matchings | Cycle rewrite | Ten-wire views | Mate tests | Rank tests |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1, 2 | 928 | 136 | 226 | 566 | 0 |
| 0, 3 | 4,849 | 1,208 | 0 | 3,600 | 41 |

The four tests account for all 5,777 fifth matchings. Together
with the final-pair exclusion, this closes three of the 13
size-eight idle-set orbits.

```sh
python3 d18-search/r0381_block_merger.py --idle-pair 1 2 --no-d17-cut-bank
python3 d18-search/r0381_block_merger.py --idle-pair 0 3 --no-d17-cut-bank
```

### Eight-comparison first matchings with wire 16 and a quadruple wire idle

For each of the idle-set orbits represented by $\{0,16\}$,
$\{1,16\}$ and $\{2,16\}$, the four-wire rules leave 70,680
first-matching orbits. The 594 signed nine-wire views leave
five, three and three respectively. The mixed nine- and
ten-wire join excludes ten of these eleven matchings. The
remaining matching, from $\{2,16\}$, admits 41 fifths.
The ten-wire views exclude 39, and the sixth-layer mate tests
exclude two. This closes six of the 13 size-eight idle-set
orbits.

```sh
python3 d18-search/r0381_block_merger.py --idle-pair 0 16 --no-d17-cut-bank
python3 d18-search/r0381_block_merger.py --idle-pair 1 16 --no-d17-cut-bank
python3 d18-search/r0381_block_merger.py --idle-pair 2 16 --no-d17-cut-bank
```

### The idle pair 0 and 1

For this size-eight orbit, the four-wire rules leave 80,480
first matchings. In the replay before applying the D(17) cut-three
scopes, the 594 signed nine-wire views left 266.
The D(17) cut-four archive excludes 123 of those by direct
signed inclusion. The mixed nine- and ten-wire test excludes
38 and the cut-four views exclude six. The remaining 99
first matchings admit 2,310 fifths. Cycle replacements exclude
437, ten-wire constraints exclude 818, and sixth-layer mate
contradictions exclude 1,055.

```sh
python3 d18-search/r0381_block_merger.py --idle-pair 0 1 --d17-cut-bank
```

### The idle pair 0 and 2

The four-wire rules also leave 80,480 first matchings for this
orbit. The 1,068 cut-three scopes from D(17) reduce them to
77,024. The nine-wire projections leave 381. The D(17) cut-four
archive excludes 93 by image inclusion. The cut-four views
exclude another 46. The remaining 242 first matchings admit
992 fifths. Cycle replacements exclude 93 fifths and
sixth-layer mate contradictions exclude the other 899.
This closes eight of the 13 size-eight idle-set orbits.

```sh
python3 d18-search/r0381_block_merger.py --idle-pair 0 2 --d17-cut-bank
```

### Transferring size-eight matchings to the closed perfect case

Let a subset of a fourth matching leave two wires idle and make a
comparison on them preserve its output image in one orientation.
Every other comparison in the fourth is disjoint from those wires.
It commutes with the added comparison and with a swap of its outputs.
Applying the other comparisons therefore preserves the image inclusion.
If the added comparison is nonredundant in the original chain product,
the resulting nine-comparison matching belongs to the closed perfect
case. Its exclusion transfers to the size-eight matching.

For idle wires 2 and 5, the comparisons `1–4 3–6` allow a
comparison that sends the maximum to wire 2. To see this on a
binary input, the only case that changes has $x_2=0$ and $x_5=1$.
Then $x_0=x_1=0$ and $x_6=x_7=1$. Replace input values on
wires $1,2,3,4,5,6$ by $x_4,1,1,0,0,x_3$, respectively.
Both runs stay sorted. The outputs of `1–4` are still
$(0,x_4)$ and the outputs of `3–6` are still $(x_3,1)$.
The new input thus supplies the swapped idle values in the
same cut image. An ascending comparison followed by the swap
of its two outputs has the required orientation.

The verifier checks these inclusions on the complete chain product.
The counts are taken after the D(17) cut-three scopes.

| Idle pair | Fourth matchings | Comparisons that enable the addition | Transferred to the perfect case |
| --- | ---: | --- | ---: |
| `1–4` | 245,724 | `2–5 3–6` | 1,378 |
| `2–4` | 229,116 | `1–5 3–6` | 1,378 |
| `2–5` | 113,630 | `1–4 3–6` | 746 |

The one- and two-comparison tests add no transfer for the
idle pairs `0–4` and `1–5`.

#### Replacing three comparisons on eight wires

The same inclusion works when the perfect matching replaces three
comparisons along with adding a fourth. Let the support consist of
the six endpoints of three first comparisons and the two idle wires.
Use a four-comparison matching on that support. If its cut image is
contained in the earlier cut image after a permutation on the eight
wires, apply the five comparisons outside the support to both images.
They commute with the permutation. The result is an inclusion from
a perfect first matching and inherits its exclusion.

For idle wires `0–4`, the three comparisons are
`1–5 2–6 3–7`. The replacement retains them and adds `0–4`.
The chain-product inclusion uses the identity permutation.
The [witness archive](results/r0381-merger-eight-wire-transfers.json)
gives three further replacements for each of the other open idle
orbits. The checker verifies each on the complete chain product.

| Idle pair | After D(17) cut-three scopes | Two-comparison transfers | Further eight-wire transfers | Remaining |
| --- | ---: | ---: | ---: | ---: |
| `0–4` | 123,628 | 0 | 96 | 123,532 |
| `1–4` | 245,724 | 1,378 | 288 | 244,058 |
| `2–4` | 229,116 | 1,378 | 288 | 227,450 |

The completed `0–4` replay screened the original 123,628 fourths.
The transfer removes 96 that already fail the projected test.

```sh
python3 d18-search/r0381_block_merger.py --eight-wire-transfers
```

### The idle pair 2 and 5

The four-wire replacements reduce 132,632 first-matching orbits to
122,866. The 1,144 D(17) cut-three scopes leave 113,630. The
projected fifth replay on this set leaves 185 fourth matchings,
of which 24 have the augmentation trigger `1–4 3–6`. Applying
the trigger before the projected fifth replay removes 746 fourths
and leaves the same 161 projected survivors that still need a tail
proof.

The D(17) cut-four bank excludes 36 of these fourths by signed
image inclusion. The mixed nine- and ten-wire screen excludes 72,
and one more fails the cut-four signed views. The remaining 52
fourths admit 483 fifths. Cycle replacements exclude 177,
ten-wire row constraints exclude 141, and sixth-layer mate
contradictions exclude 165. This closes nine of the 13 size-eight
merger idle-set orbits.

```sh
python3 d18-search/r0381_block_merger.py --idle-pair 2 5 --d17-cut-bank
```

### The idle pair 1 and 5

The four-wire replacements leave 131,826 first-matching orbits.
The 1,144 D(17) cut-three scopes reduce this set to 119,660.
The projected fifth test leaves 166 fourths. The D(17) cut-four
bank excludes 54 by signed image inclusion, and the mixed
nine- and ten-wire join excludes 84.

The other 28 fourths admit 589 fifths. Cycle replacements
exclude 187, ten-wire row constraints exclude 77, and sixth-layer
mate contradictions exclude 325. This closes ten of the 13
size-eight merger idle-set orbits.

```sh
python3 d18-search/r0381_block_merger.py --idle-pair 1 5 --d17-cut-bank
```

### The idle pair 0 and 4

The four-wire census contains 131,826 first matchings in this
idle-set orbit. The 1,168 D(17) cut-three scopes leave 123,628.
The 594 signed nine-wire views leave 771 fourths. The eight-wire
transfer reduces the input to 123,532 fourths and leaves the
same 771 projected survivors.

Signed inclusion in the D(17) archive excludes 148 of these
fourths. Mixed nine- and ten-wire views exclude 49, and the
cut-four views exclude 37. The remaining 537 fourths give
4,267 fifths. Cycle replacements exclude 744, ten-wire row
constraints exclude 939, and sixth-layer mate contradictions
exclude the other 2,584. This closes the `0–4` orbit and
brings the number of excluded size-eight idle orbits to eleven.

```sh
python3 d18-search/r0381_block_merger.py --idle-pair 0 4 \
  --fourth-checkpoints /tmp/d18-fourth-checkpoints --jobs 4
```

### The idle pair 2 and 4

The four-wire census leaves 244,124 first matchings. The
1,140 D(17) cut-three scopes leave 229,116. Conditional
augmentation transfers 1,378 to the closed perfect case,
and eight-wire transfers exclude 288 more. The 594 signed
nine-wire views leave 541 of the remaining 227,450 fourths.

The D(17) archive excludes 119 fourths by signed inclusion.
Mixed nine- and ten-wire views exclude 143, and cut-four views
exclude 25. The other 254 fourths give 2,844 fifth matchings.
Cycle replacements exclude 475, isolated three-wire path
transfers exclude 532, ten-wire constraints exclude 784,
and sixth-layer mate contradictions exclude 1,053.
This closes the `2–4` orbit. The replay below covers
the remaining `1–4` idle-set case.

```sh
python3 d18-search/r0381_block_merger.py --idle-pair 2 4 \
  --fourth-checkpoints /tmp/d18-fourth-checkpoints --jobs 2
```

### A three-wire path that changes the idle orbit

Take three wires $a<b<c$ with $a$ and $b$ in the same sorted
run and $c$ in a different run. Suppose the fourth compares
`a–c` and leaves $b$ idle, and the fifth compares `b–c` and
leaves $a$ idle. Since $x_a\le x_b$, these two comparisons
sort the three inputs. The fourth `b–c` followed by the fifth
`a–b` sorts them as well. Each of the two layer pairs acts
on these wires independently of the other comparisons. The
entire cut-five output is therefore the same on every input,
and the fourth idles $a$ in place of $b$. The dual rule applies
when $b$ and $c$ share the sorted run and the fifth uses
`a–b` with $c$ idle.

If the revised idle set belongs to an excluded orbit, the
original fifth is impossible. The verifier uses this rule on
the open orbits, with the earlier excluded orbits as its
destinations. The rule also applies when the revised idle
set can be augmented to the closed perfect case.

For example, with fourth-idle wires `2–4`, the fourth
`0–5 1–8 3–10 6–16 7–14 9–13 11–15 12–17`
and the fifth `2–5 3–8 4–6 7–17 11–13 12–16`
transfer to the closed orbit `0–4`. Replace `0–5` in
the fourth by `2–5`, and `2–5` in the fifth by `0–2`.
The same path changes `1–4` to `0–4` when the fourth
uses `0–5` and the fifth uses `1–5` with wire 0 idle.

In a snapshot of 69 projected `2–4` suffixes, the exact tests
generate 192 fifth matchings. The earlier cycle rule excludes
26, then the three-wire path transfers another 39 to `0–4`.
The verifier checked equality of the complete cut-five images
for each transfer. In the earlier proof, 37 of the 39 needed
ten-wire tests and two needed sixth-layer mate tests.

The equality also gives the reverse transfer. If $a<b<c$
and $x_a\le x_b$, the fourth `b–c` followed by the fifth
`a–b` can be replaced by `a–c` followed by `b–c`. The
first fourth idles $a$ and the replacement idles $b$.
Wire $c$ must be idle in the original fifth, so the three
wires are isolated through the two layers. With $x_b\le x_c$,
the reflected rule exchanges `a–b / b–c` with `a–c / a–b`.
The last open orbit `1–4` uses both directions, with the
earlier excluded idle orbits and the closed `2–4` orbit as
destinations.

For example, fourth comparator `3–16` and fifth comparator
`1–3`, with `16` idle in the fifth, can be replaced by
`1–16 / 3–16`. The new fourth idles `3–4`. This pair
admits the earlier augmentation into the closed perfect
merger case. A second family replaces `6–17 / 4–6` by
`4–17 / 6–17`, moving the fourth-idle pair to `1–6` in
the closed `2–5` orbit.

In a control of 103 projected fourths from `1–4`, the suffix
tests generate 961 fifths. The reverse transfer excludes 365
after the earlier cycle and path checks. Every replacement
reproduces the complete cut-five image. The search for larger
isolated supports gives the same exclusions on this control.

### One-comparison D(17) transfers for the last orbit

Each of these transfers starts with an eleven-wire signed
support in the cut-three chain product. Comparing one pair on
the support gives a child containing an already refuted D(17)
image with six layers remaining. Every fourth matching with
that same effective projection inherits the refutation. Other
comparisons on the support are ordered or move fixed values,
so the resulting child can be relabelled into the same signed
restriction. [Stored preimage proofs](results/r0381-d17-fourth-preimages.json)

The first pass recovers supports from fourths already excluded
by the D(17) archive. Moving these supports to other signed
fibers gives 128 rules covering 56,318 of the 244,058 fourth
candidates. The largest single rule uses `0–9` on a 288-state
support mapping to D(17) reference 89, and covers 1,484 fourths.
The 128 rules are independently checked on full-width fourth
matchings satisfying their projections.

The 1,224 signed eleven-wire fibers at the archive threshold
have only 22 distinct narrow images. Checking every effective
single comparison on those images and trimming to preimages
gives another 304 rules. Together the 432 rules exclude
133,700 fourth candidates before the native join. In the same
22 images, all 16,056 projections with two disjoint effective
comparisons give fewer than 288 output words. Further disjoint
comparisons cannot enlarge those images, so those projections
cannot contain a reference from this eleven-wire archive.

### Closing the last merger orbit

For idle pair `1–4`, the four-wire census gives
263,268 first-matching orbits. The 1,152 D(17) cut-three scopes
leave 245,724. Conditional augmentation and eight-wire transfers
reduce the count to 244,058. The 432 preimage projections exclude
133,700 of these candidates using the smaller D(17) proof.
Combining the preimages with the 594 signed nine-wire views leaves
479 fourths. Checked suffix receipts cover 441 of them and the final
replay checks the other 38.

The remaining direct D(17) signed inclusions exclude 26 fourths,
the mixed views exclude 164, and the cut-four views exclude 15.
The other 274 fourths give 2,954 fifth matchings.

| Suffix proof | Fifth matchings excluded |
| --- | ---: |
| Four-wire cycle replacement | 573 |
| Three-wire transfer to a proved idle orbit | 232 |
| Ten-wire constraints | 1,127 |
| Sixth-layer mate contradiction | 1,022 |
| **Total** | **2,954** |

```sh
python3 d18-search/r0381_block_merger.py --idle-pair 1 4 \
  --fourth-checkpoints /tmp/d18-fourth-checkpoints --jobs 2
```

This completes the seven-layer merger exclusion for
$C_4^4\times C_2$. Maximal size-eight matchings have 133 possible
labelled idle pairs in the 13 proved symmetry orbits. The other
20 idle pairs admit augmentation. The earlier first-matching
proofs cover sizes at most six, size seven and size nine.

## Transfer to four other two-layer starts

The perfect first layer makes every interaction component even.
Only five cases in the two-layer cover have all components of
size at most four. In each case the components are the same four
consecutive quadruples and the final pair. For every third matching
confined to those blocks, the independently sorted runs are fixed
by all three layers. The six-crossing lower bound in the first
merger layer therefore applies to any such third matching.

| Two-layer case | Internal third matchings | Pass the single-sentinel test | Comparisons in a block-sorting third layer |
| --- | ---: | ---: | ---: |
| `n18-r0002` | 16 | 15 | 4 |
| `n18-r0009` | 32 | 29 | 5 |
| `n18-r0042` | 64 | 59 | 6 |
| `n18-r0171` | 128 | 121 | 7 |
| `n18-r0381` | 256 | 247 | 8 |
| **Total** | **496** | **471** | |

Counts are for labelled matchings, including the empty matching
before the single-sentinel test. Each case also has a specific
internal third matching whose image is exactly the chain product.
Its seven-layer refutation excludes all 496 internal thirds of
these five starts, including the 471 that pass the single-sentinel
test. The raw fixed-third checker uses the proved merger whenever
the cut-three image is equivalent, or the three layers all act
inside the same sorted runs. It checks the image map or inclusion
on the whole binary image.

```sh
python3 d18-search/block_merger_transfer.py
```

### Internal singleton third layers

Ten internal singleton third matchings pass the single-sentinel
test in the four other cases. Within each case the eligible
singletons are equivalent under exchanges of identical quadruples.
Their fourth layer needs at least six comparisons between blocks.

This smaller replay uses the earlier lower bound of five crossings,
which requires all five comparisons of a size-five matching to
cross the original blocks. Choose nine reals
as before, using two in four blocks and one in the other. In each
block one can use an arbitrary pair when the signed values permit
all four binary words, or a sorted pair when they permit its three
words. The block images are independent. Thus if a slice has
$k$ sorted pairs before the fourth layer, that layer must retain
at least $3-k$ nonredundant comparisons there. After applying
these counts, the 32 signed views with the smallest catalogues
suffice to rule out a common fifth matching.

| Two-layer case | Equivalent internal singleton thirds | Size-five fourth orbits | Pass the count rules | Have a common fifth |
| --- | ---: | ---: | ---: | ---: |
| `n18-r0002` | 4 | 358,643 | 2,677 | 0 |
| `n18-r0009` | 3 | 668,826 | 380 | 0 |
| `n18-r0042` | 2 | 420,664 | 0 | 0 |
| `n18-r0171` | 1 | 89,662 | 0 | 0 |

```sh
python3 d18-search/block_merger_singletons.py
```

The five-crossing check also allows comparisons inside the
blocks. Each nonredundant internal pair preserves the cut-three
image, and these pairs have disjoint endpoints. Thus, for each
cross matching, add every internal pair whose endpoints remain
idle. This one augmented matching suffices for all internal
choices on the same crossing pattern.

| Two-layer case | Augmented five-crossing fourth orbits that pass counts | Have a common fifth |
| --- | ---: | ---: |
| `n18-r0002` | 52,916 | 0 |
| `n18-r0009` | 48,451 | 0 |
| `n18-r0042` | 12,356 | 0 |
| `n18-r0171` | 1,120 | 0 |
| **Total** | **114,843** | **0** |

```sh
python3 d18-search/block_merger_singletons.py --five-crossings
```
