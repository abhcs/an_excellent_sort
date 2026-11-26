# Signed slices constrain the sixth matching

All 48 prefixes in [the saved five-layer beam](prefixes/symbeam_pb_d5.jsonl)
require at least six more layers. This includes rows 0, 16, and 32,
previously called beam00, beam16, and beam32. Their sixth matchings
survived the combined [rescheduling and component tests](d18_hand_round5_combined.md).
The new check uses 243 signed inclusions and 237 narrow matching catalogues.
In 46 cases every selected narrow image admits its own five-layer completion.
The same certificates exclude 68,587 distinct fifth matchings across
the six four-layer ancestors of this beam.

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

## A certificate can exclude a family of fifth matchings

Take one signed input restriction used by a sixth-matching certificate
and trace it through layer four. Call a physical pair sensitive for
this restriction if it touches a real wire and its min-first
comparator swaps some binary word of the restricted cut-four image.
The real positions are the differing bits in the outputs on the
all-zero and all-one assignments to the real inputs. Monotonicity
makes these assignments the coordinatewise extremes of the image.

Two fifth matchings with the same sensitive edges act identically on
the real part of every restricted word. A comparator on two sentinels
can only change the fixed bits. Each other insensitive comparator
fixes the word on its endpoints. Since the fifth layer is a matching,
these effects are independent of the sensitive comparisons. The real
positions and the embedded nine-wire image at cut five therefore
agree. The fixed bits can be set to the new sentinel values.

Require equality on the union of the sensitive scopes for the selected
restrictions. Each new fifth matching satisfying this condition
inherits all of the sixth-matching catalogue constraints, whose join
was empty for the original certificate. The checker enumerates the
extensions of this partial matching and deduplicates them per
four-layer prefix.

| First beam row with this four-layer prefix | Nonredundant fifth matchings excluded |
| ---: | ---: |
| 0 | 66,337 |
| 3 | 1,374 |
| 19 | 743 |
| 23 | 7 |
| 25 | 93 |
| 26 | 33 |

## One layer earlier

The common matching lemma also applies to six remaining layers. At
cut four, project the fifth matching onto each selected nine-wire
slice. The catalogue records all projected fifth matchings that can
complete that narrow image in six layers. The check uses the last-four
rank conditions at their usual cuts. It omits the merger clauses that
apply to the first of five remaining layers.

Each of the 32 narrow catalogues rejects some of the matchings on its
own scope. The verifier counts the wide matchings that satisfy all the
catalogues for an ancestor. It processes the wires in order, choosing
either no later mate or one unused later mate at each wire. At a
partial assignment, it checks each catalogue on the edges whose
smaller endpoints have already been processed. An unmatched projection
cannot acquire support from a decision on a later wire.

| First beam row | Two-layer cover case | Nonredundant fifth matchings | Survive the slice tests |
| ---: | --- | ---: | ---: |
| 0 | `n18-r0001` | 60,336,750 | 42,681,025 |
| 3 | `n18-r0001` | 53,083,460 | 31,359,442 |
| 19 | `n18-r0000` | 61,495,996 | 31,153,632 |
| 23 | `n18-r0000` | 61,495,996 | 42,345,096 |
| 25 | `n18-r0000` | 60,648,408 | 37,275,390 |
| 26 | `n18-r0000` | 60,648,408 | 55,151,186 |

The six counts give 117,743,247 exclusions at cut four. Some may also
be excluded by the five-layer certificates above. This screen leaves
239,965,771 fifth matchings across the six ancestors.

Replay [these certificates](results/fifth-matching-screen.json.gz)
with a C compiler, a C++17 compiler, and Python 3.

```sh
python3 d18-search/fifth_matching_screen.py
```

## Replay and scope

Run from the repository root with a C compiler and Python 3.

```sh
python3 d18-search/sixth_matching_compatibility.py
```

The checker binds the [certificate](results/sixth-matching-compatibility.json.gz)
to the prefix file and computes the binary images afresh. It traces
each signed input placement through the wide prefix, checks
each inclusion, and regenerates every narrow catalogue with the
five-layer rank-block replay and the
[nine-real merger theorem](three-component-obstruction.md). First
matchings with idle wires are included. The checker verifies that the
join is empty for each saved prefix, so no residual 18-wire tail search
or SAT call is needed.

The family exclusions cover some fifth matchings at six four-layer
starts. Applying these rules to the
[411-case two-layer cover](prefixes/complete18.jsonl) still requires
covering all intermediate continuations. The bound is $10 \le D(18)
\le 11$.
