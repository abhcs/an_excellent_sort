# Signed slices constrain the sixth matching

All 48 prefixes in [the saved five-layer beam](prefixes/symbeam_pb_d5.jsonl)
require at least six more layers. This includes rows 0, 16, and 32,
previously called beam00, beam16, and beam32. Their sixth matchings
survived the combined [rescheduling and component tests](d18_hand_round5_combined.md).
The new check uses 243 signed inclusions and 237 narrow matching catalogues.
In 46 cases every selected narrow image admits its own five-layer completion.

## Common matching lemma

Let a fixed prefix have binary image $Y$ at a cut with five layers
remaining. Choose nine free wires, fix binary values on the other
wires, and suppose this slice of $Y$ contains an embedded nine-wire
prefix image $X$. Write $A_X$ for the physical pairs of free wires that
take both relative bit orders on the embedded image. Any first suffix
matching $M$ of a completion of $Y$ must satisfy

$$ M \cap A_X \in \mathcal C_X, $$

where $\mathcal C_X$ is the family of first matchings of five-layer
completions of $X$, mapped to the physical wires and with only
nonredundant edges retained.

Interpret the fixed zeros and ones as signed infinities and trace them
through the proposed suffix. On the first layer, comparisons with a
sentinel or on a pair ordered throughout $X$ only change the wire map.
Each other comparison retains its edge in $M \cap A_X$. Orient these
comparisons min-first and carry any resulting track swaps into the
remaining four layers. Untangling yields a five-layer completion of
$X$ with the stated first matching. This extends the
[D(17) matching argument](../thin-layers/d17-residual-cover.md#compatibility-of-the-fifth-matching)
to the width-18 cut.

For two inclusions, the projected matchings must agree on the
presence of every edge in the intersection of their scopes. The union
must also be a matching. Repeat with the accumulated scope and every
new inclusion. An empty join rules out the ambient first matching
regardless of the pairs outside the scopes.

## A two-slice example

Row 40 uses two slices with 20 and 52 allowed sixth matchings. The two
catalogues agree on their 16 shared pairs in just four ways. The table
shows a conflicting pair of comparisons for each agreement, using
zero-based physical wire numbers.

| Edges selected in the shared scope | Agreements | Edge from first slice | Edge from second slice |
| --- | ---: | --- | --- |
| `(4,8)` | 2 | `(3,14)` | `(3,11)` |
| `(3,8), (4,13)` | 1 | `(7,14)` | `(11,14)` |
| `(3,9), (4,13)` | 1 | `(7,14)` | `(11,14)` |

## Replay and scope

Run from the repository root with a C compiler and Python 3.

```sh
python3 d18-search/sixth_matching_compatibility.py
```

The checker binds the [certificate](results/sixth-matching-compatibility.json.gz)
to the prefix file and computes the binary images afresh. It checks
every inclusion and regenerates every narrow catalogue with the
five-layer rank-block replay and the
[nine-real merger theorem](three-component-obstruction.md). First
matchings with idle wires are included. The checker verifies that the
join is empty for each saved prefix, so no residual 18-wire tail search
or SAT call is needed.

The 48 prefixes are fixed five-layer starts. Applying the rule to the
[411-case two-layer cover](prefixes/complete18.jsonl) still requires
covering all intermediate continuations. The bound $10 \le D(18)
\le 11$ remains unchanged.
