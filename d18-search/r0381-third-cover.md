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
and all three with one internal comparison in each square.
The other 98,314 third-layer classes remain open under this cover.

```sh
python3 d18-search/r0381_third_cover.py
```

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

**A seven-layer merger of these runs requires at least five
nonredundant comparisons in its first layer.** The single-sentinel
rules and the shared next-matching test give these counts.

| First-layer comparisons | Orbits | Pass the single-sentinel rules | Have a common next matching on 32 slices | On 96 slices |
| --- | ---: | ---: | ---: | ---: |
| 0 through 3 | 4,062 | 4,043 | 17 | 0 |
| 4 | 48,909 | 48,909 | 1,930 | 0 |
| **Total** | **52,971** | **52,952** | **1,947** | **0** |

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
python3 d18-search/r0381_block_merger.py
```

The [merger replay](r0381_block_merger.py) verifies each signed
inclusion and uses no SAT calls. The five-comparison lower
bound is for the first merger layer, which is network layer
four after the fully internal third matching. The seven-layer
merger question remains open.
