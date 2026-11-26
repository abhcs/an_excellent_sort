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
four-comparison classes supported on two of the original blocks.
The other 98,317 third-layer classes remain open under this cover.

```sh
python3 d18-search/r0381_third_cover.py
```
