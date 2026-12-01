# Reducing a three-layer ending to a covering matching

Fix a full Boolean comparator-prefix image $X$ and ask whether
three more layers $F,P,N$ can sort it. The
[last-two-layer normal form](d13_feedback_round9_data_ending.md)
allows the final layer $N$ to be adjacent and requires each
penultimate edge to join adjacent blocks of $N$. The blocks are
the final pairs and idle wires. Redundant comparators can be
deleted without changing the prefix image.

For a chosen $N$, precompute the required zero and one rows on
each wire immediately before $N$. These are the sorted bits
except that a final pair $(a,a+1)$ has no requirement on its two
wires for cut states with $a+1$ zeros. All other wires are correct
on such a state. Weight conservation leaves one zero and one one
on the exempt pair, so $N$ sorts it.

An activity of $F$ is a comparator partner or idleness. Its
Boolean output column on $X$ is known. Store the following
conditions using those columns.

* A wire may be idle in $P$ when its column meets both required
  row masks.
* An allowed $P$ edge $(a,b)$ is present when the columns of
  its endpoints, combined by AND at $a$ and OR at $b$, meet
  both endpoints' requirements. It depends on just two activities
  of $F$. Incompatible first-layer activities can be discarded
  before making this test.

For fixed $F$, the uncovered requirements are precisely the
wires that cannot be idle. One matching in the allowed $P$ graph
must cover them. This condition is necessary and sufficient and
requires no enumeration of the possible matchings $P$.

During the search for $F$, allow any $P$ edge supported by at
least one pair of currently allowed $F$ activities. Require a
wire to be covered whenever none of its allowed activities permits
idleness in $P$. This relaxed graph contains every possible
middle matching. If it has no covering matching, the branch is
impossible. Apply the same check after pinning individual
activities and remove any activity for which it fails. Remaining
choices are resolved as necessary, reusing the existing
[whole-matching propagation](rank_activity.py). The
[implementation](three_layer_endings.py) also uses the rank cones
of the first-layer columns to remove impossible activities before
forming the middle graph.

## Checks

Take the first eight layers of [profile-probe18](results/profile-probe18.json)
and replace $(2,4)$ by $(2,3)$ in layer eight, with zero-based
wire indices. Its image has 52 rows. The rank-only test allows a
three-layer continuation. The exact test excludes all 287 final
matchings left by the initial rank cones. Only 15 require a
whole-matching check. The [single-threshold formula
test](rank-formula-bound.md) at depth three gives no exclusion on
this image, so agreement between the activities matters here.

On the unmodified profile-probe18 and the known eleven-layer
sorter at the same cut, the checker finds three-layer witnesses
and verifies them by applying all three layers to the image.
An independent exhaustive enumeration of unconstrained suffix
matchings agrees on all 216 small-prefix images checked at widths
two through five.
