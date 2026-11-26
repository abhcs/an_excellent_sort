# Nine-real merger clauses for D(17)

After fixing nine real inputs and signed infinities on the other inputs,
the interaction graph at cut five of a hypothetical depth-nine sorter has
at most two components. The seven three-block merger shapes on nine
wires each need at least five layers. At cut five only four remain.
[Nine-real component theorem](../d18-search/three-component-obstruction.md)

## Crossing clauses for the fifth matching

Trace a signed restriction through the first four layers. The components
are sets of physical positions holding real tracks at cut four. Partition
these components into three nonempty groups $A,B,C$, keeping each
component intact. Then the fifth matching must have an edge in

$$E(A,B)\cup E(A,C)\cup E(B,C),$$

where $E(U,V)$ denotes the wire pairs between $U$ and $V$.
Comparisons with sentinels can move the reals and preserve the component
grouping on logical tracks. A fifth matching that misses the displayed
edge set leaves each group separate, contrary to the nine-real component
theorem. Conversely, if the fifth matching leaves three or more
components, group those post-layer components into three nonempty
blocks. Their pre-layer real wires give a missed clause. Thus hitting
all the clauses for a restriction is equivalent to reducing its
component count to at most two.

The replay keeps up to 64 clauses from all signed restrictions, with
shortest clauses first. Any subset is necessary. During the fifth-layer
search, an unhit clause can close a partial matching as soon as no edge
between its unused wires can hit it. This pruning comes before computing
the Boolean image of the fifth matching. The other rank-block tests
remain in force. [Clause generation](hand/component_clauses.py)

## Projected supports before the sixth image

The fifth-layer probes give a subset of valid probes at cut six by
transport through a proposed sixth matching. The replay already has
their support masks before it builds the sixth-layer image. Use these
masks to test candidate partitions of the final output ranks.

For a proposed final block $B$, let $S_B$ be its projected support and
$c_B$ be the block's backward cone capacity at cut seven. The seventh
matching needs at least $d_B=|S_B|-c_B$ merges inside $S_B$. Two blocks
$A,B$ can reuse at most $\lfloor |S_A\cap S_B|/2\rfloor$ edges. Thus a
partition requires

$$d_A+d_B\le \lfloor n/2\rfloor+\lfloor |S_A\cap S_B|/2\rfloor.$$

If $|S_B|=2c_B$, every one of its wires must pair inside $S_B$. Across
all such saturated blocks, each nonempty membership signature therefore
has even multiplicity. These tests use only transported probes. Any
additional probes in the sixth-layer image leave the necessary conditions
on this subset in force. If every partition fails, the replay can skip
building the sixth-layer image. The `--projected` option enables this
screen and writes a separate checkpoint. [Rank-block conditions](diamond-rank-blocks.md)

## A 7+1+1 restriction

In width-12 representative 3, use the following first four layers.

```text
(3,4) (5,6) (7,8)
(0,1) (2,3) (4,6)
(1,3) (4,9) (10,11)
(0,9) (1,5) (2,4) (7,11) (8,10)
```

Fix positive sentinels on inputs 7, 9 and 10. The real components at
cut four occupy wires $0,\ldots,6$, wire 7, and wire 8. The fifth layer
must pair 7 or 8 to one of the first seven wires, or pair 7 with 8.
For example, `(1,2) (3,4) (5,6) (8,9) (10,11)` leaves all three
components separate. The comparison on `(8,9)` meets a sentinel and
does not connect wire 8's real track to a second component.

## Width-12 exceptional cases

The existing fourth-layer rules leave 50 of the 787 saved exceptional-only
representatives. The full fourth frontier has 14,692 matchings. Exact
image equivalence groups them into 1,607 classes. The two largest
frontiers have 5,476 and 4,288 fourths before grouping.
[Earlier fourth-layer rules](late-layer-rules.md#4-replay-results)

The completed replay closes all 1,607 classes and all 50 remaining
representatives. It admits 20,289,266 fifth matchings and 233,020,483
sixth matchings, then stops before any seventh matching. The checked
image census and the existing $T_3(11,2)$ descent premise lift the
exceptional-only result to $T_3(12,3)\ge10$. The new replay uses no SAT.
[Width-12 checkpoint](results/d17-component-width12.jsonl)

Regenerate the candidate counts or replay and checkpoint the grouped
frontier from `thin-layers/`.

```sh
python3 hand/d17_component_replay.py --width 12 --census-only --jobs 4
python3 hand/d17_component_replay.py --width 12 --jobs 8
python3 hand/d17_component_replay.py --width 12 --jobs 8 --verify \
  --checkpoint results/d17-component-width12.jsonl
```

For a saved checkpoint, `--verify --checkpoint PATH` reproduces the
recorded suffix counts against a fresh census. Width 13 uses the same
clause generator and verifier.

## Paired replay measurements

The paired comparisons use fixed samples with one canonical fourth per
represented owner of an open image. Both variants use the same idle-edge
and rank-block conditions. The table counts fifth and sixth matchings
admitted by the corresponding replay stages. All the sampled cases
refuted without reaching a seventh matching.

| Width | Cases | Fifths before | Fifths with clauses | Sixths before | Sixths with clauses |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 12 | 40 | 659,833 | 458,407 | 9,386,665 | 7,953,094 |
| 14 | 27 | 4,068,969 | 854,278 | 12,426 | 8,836 |

The clauses reduce the sampled width-14 fifth frontier by 79.0% and the
sampled width-12 fifth frontier by 30.5%. Enabling the projected-support
screen on the same 40 width-12 cases, with the crossing clauses active,
further reduces the sixth count from 7,953,094 to 1,356,254 (82.9%). All
40 still refute before a seventh matching. A full-width runtime estimate
requires measurements across the remaining width-13 and width-14 cases.

For controls, an independent adjacency-graph trace agreed with 32,160
intermediate signed states. Enumerating fifth matchings independently
confirmed the clause characterization for small nine-wire partitions.
All generated clauses admit the fifth layers of four positive depth-nine
sorters on widths 12 and 14 obtained by restriction of the saved
sixteen-wire sorter. [Positive sorter](hand/g16_d9_network.json)
