# d18-search: looking for a depth-10 sorting network on 18 channels

**Question.** Is D(18) = 10? It is known that 10 ≤ D(18) ≤ 11. The lower bound comes from
D(17) = 10 (Ehlers & Müller 2015; Codish et al. 2019) and monotonicity. The upper bound is
Al-Haj Baddar & Batcher's 11-layer network (2009). A depth-10 network on 18 channels would prove
D(18) = 10. C. Wang ([arXiv 2511.04107](https://arxiv.org/abs/2511.04107), Nov 2025) reports
trying the same and failing.

**Recovery update, 2026-11-16.** Work resumed from the pushed checkpoint
`6ebff9d` in a durable managed worktree on `codex/d18-structural-resume`.
The former temporary worktree is missing; see [the recovery record](../RECOVERY.md)
for available and unavailable artifacts. The new
[poset image closure theorem](height-two-image-closure.md) gives hand
obstructions at arbitrary width. Four compatible layers on eighteen
wires require at least eleven total layers; after three such layers,
the next matching must destroy all independent sets of size nine.
Independent mathematical review and finite controls pass, including
512 preimage checks on an explicit eighteen-wire family. This adds no
complete-cover exclusion. The
[cover census](results/height-two-cover-recovery-census.json) recognizes
15/411 D18 and 22/609 D17 first-two-layer images. H9 hand coverage has
been restored to 32/50; the
[D17 first-layer recovery review](results/recovery-d17-first3-review.json)
restores five supported complete-cover exclusions. The subsequent
[second-layer recovery](d17-both-three-recovery.md) closes cases 482 and
603 with fresh checked certificates, bringing the supported total to
**seven of 609**. Full computed H9 remains an explicit premise.

**Status.** $10\le D(18)\le11$. Zero of the 411 two-layer starts
have a complete depth-ten exclusion. All 411 exclude a third layer
of size five or less after normalization, and all 411 still have
larger third layers to account for. The matching counts from
selected branches measure the reach of their lemmas on those
branches. The denominator for complete exclusions is the
[411-start cover](results/complete18-d10/audit.json).

The [exact two-layer restriction bound](../depth-hand-proofs/README.md#the-exact-limit-of-a-two-layer-restriction)
shows that nine is the maximum number of arbitrary output coordinates
in every start. Even allowing the other coordinates to vary with each
assignment cannot yield a larger cube. A stronger whole-start
reduction needs to retain information about the prepared coordinates.

[Joint signed cut requirements](merger-rank-capacity.md#one-matching-must-satisfy-every-signed-cut)
exclude all four remaining layers on 115 sampled six-layer
prefixes. For each prefix, five to twenty ten- and fourteen-wire
restrictions have no common seventh matching. The sample
checks one continuation from each of 115 different starts.

A [single-sentinel descent](proof-reuse-review.md#descending-a-nonperfect-second-layer-to-an-isolated-pair)
reduces 298 of the starts to one open seventeen-wire property. Each
obtains an isolated first-layer pair through layer two. Proving that
such a pair is impossible in a depth-ten seventeen-wire sorter would
exclude all 298 starts.
[One partial seventeen-wire prefix](common-isolated-prefix.md) gives
a single more constrained depth-ten obligation for 206 starts.
Its first layer is fixed. Four comparisons in its second layer are
fixed, and ten are forbidden. A two-row disjunction also holds for
every completing suffix. The eight later layers are unrestricted.
The [joint exchange-capacity bound](exchange-contact-capacity.md)
adds layer-wide requirements for equal-weight input exchanges.
It can exclude a cut by the joint partner demand even when
every individual demand fits.
A [single 1,449-row merger problem](merger-rank-capacity.md#one-strengthened-row-family-for-206-starts)
is shared by 206 of those starts after signed projection and
relabelling. An eight-layer merger sorts the common rows.
Another also passes the shared rank-route and rank-interval
checks. The complete projections impose a further
[two-row disjunction](merger-rank-capacity.md#a-disjunction-from-the-complete-images)
that both mergers violate. A single consistent projected
image choice now couples 173 row bundles in the same
eight-layer search. The complete-image model also uses
[guarded first-cut rank routes](merger-rank-capacity.md#ordered-ranks-forced-by-part-of-the-first-matching)
that exclude known mergers passing the earlier common
conditions. The full obligation remains open.
A [complete projected host cover](merger-rank-capacity.md#replaying-the-complete-projected-images)
reduces 208 starts to 100 aligned seventeen-wire images.
The 945-row and 1,122-row common subimages both have
verified eight-layer mergers. The complete host obligations
remain open. [Transporting suffix rank intervals](merger-rank-capacity.md#transporting-reachable-rank-intervals-into-the-shared-search)
applies the same last-three-layer constraints to every projected
host in the cover.
A [cut-four fan-in reduction](proof-reuse-review.md#a-cut-four-fan-in-reduction-for-388-starts)
reaches 388 starts if every depth-ten seventeen-wire sorter must have
a sixteen-input cone by layer four. The other 23 starts have a single
alternating cycle and meet that requirement on all singleton deletions
with common third and fourth matchings.
A [weaker seventeen-wire premise](proof-reuse-review.md#a-weaker-fan-in-premise-for-the-same-388-starts)
would reach the same 388 starts. When no wire has structural fan-in
sixteen at cut four, it would suffice to require ten wires with
fan-in at least fifteen. This premise remains open.
[Diversity of large cut-four supports](proof-reuse-review.md#diversity-of-large-cut-four-supports-reaches-302-starts)
gives a separate majority target. If the cut-four supports of size
at least fifteen in every depth-ten seventeen-wire sorter together
cover at least sixteen inputs, all 302 starts are excluded. Their
two-layer matchings alone certify the transfer. The seventeen-wire
premise remains open.
A [six-wire path reduction](proof-reuse-review.md#a-six-wire-path-restriction-for-210-starts)
gives a second majority target. One fixed sixteen-row image on six
wires combines with the eleven-wire remainders from 210 starts.
If every resulting product requires more than eight layers, all 210
starts are excluded. The product bound is open. A
[shared poset with three signed views](proof-reuse-review.md#one-shared-poset-and-three-signed-views)
reduces 207 of those starts to one disjunction of three product images.
A verified merger sorts the earlier 1,408-row common product. The
strengthened three-image obligation remains open.

[Checked fork-extension proofs](proof-reuse-review.md#four-effective-comparisons-in-the-shared-ten-input-restriction)
raise the common ten-input first-two-layer comparison bound
from three to four effective comparisons across all 207 starts.
[Twelve-input signed faces](proof-reuse-review.md#twelve-input-restrictions-of-all-three-shared-products)
give additional comparison bounds on the same whole-start cover.
[Simultaneous rank assignments](proof-reuse-review.md#distinct-rank-assignments-at-a-merger-cut)
give an independent constraint that rejects the baseline merger
for each strengthened product.
[Rank transport through several cuts](proof-reuse-review.md#rank-transport-through-several-cuts)
rejects the baseline on one demand shared by all three products,
even when a legal rank order meets the Hall test at every cut.
[Mandatory-prefix rank flow](proof-reuse-review.md#rank-flow-after-mandatory-comparisons)
also gives a reusable cut certificate for each failing row.
A [joint fan-in bound](proof-reuse-review.md#joint-cut-four-fan-in-for-234-starts)
reaches 234 starts under a weaker open condition. It suffices for each
depth-ten eighteen-wire sorter with a perfect first layer to have
sixteen-input cones omitting at least four distinct first-layer pairs.
On 199 of those 234 starts, [signed extremal destinations](proof-reuse-review.md#extremal-destinations-can-prevent-signed-prefix-shortening)
give common continuations on which every singleton projection resists
shortening by prefix image inclusion at cuts two through five, even
while meeting both nine-real comparison counts.

The D(17) sparse cut-three placements constrain the fourth matching.
They leave seven layers at cut three, which exceeds the sparse
premise's six-layer allowance. The earlier size-six through size-nine
third-layer exclusion counts based on those placements are withdrawn.
[Depth accounting and affected results](proof-reuse-review.md#correction-to-the-sparse-cut-three-results)

The saved [rank-profile results](two-layer-capacity-proofs.md)
give the sharp normalized-ending capacity bound floor(7n/2)-3 for n>=17
and an exact O(n |U|) test for two-layer completion once the prefix image U
is known. Six-run and ten-run hand certificates exclude example prefixes.
The [three-layer capacity profile](three-layer-endings.md#three-layer-capacity-profiles)
bounds a weight bucket by 32 rows and couples neighboring
weights to a common final matching. Projecting this profile
back to cut six can exclude a prefix before choosing the
seventh matching.
The [uniform three-run merger bound](merger-rank-capacity.md) requires
every 15- and 16-real restriction of a depth-ten sorter to have at most
two components at cut six.
The [median bound for two components](merger-rank-capacity.md#two-components-at-power-of-two-width)
rules out a singleton component in every 16-real restriction at
that cut. On any such restriction, a real track isolated at cut
five must compare with another real track in layer six.
The [two-component rank ranges](merger-rank-capacity.md#rank-ranges-and-a-matching-shared-by-the-restrictions)
join seventh-layer partner requirements across 15- and 16-real
restrictions. When no single layer of internal comparisons can
produce the required rank ranges, the same cut needs a crossing
comparison one layer earlier.
The [two-layer crossing bound](merger-rank-capacity.md#crossing-quotas-from-two-layers)
requires two sixth-layer comparisons between two cut-five
components of size at least two. It excludes connected
cut-six prefixes that joined those components only once.
The [singleton reduction](merger-rank-capacity.md#reducing-a-small-component-to-a-singleton)
requires all three crossings on a $15+3$ split and
[projects the deadline across layers five and six](merger-rank-capacity.md#projecting-the-singleton-deadline-across-two-matchings).
The [mixed-triple bound](merger-rank-capacity.md#sorting-a-mixed-triple-can-still-leave-too-much-work)
extends the connected-support test on $10+8$ placements.
The [unchanged-rank partner bound](merger-rank-capacity.md#partner-requirements-for-entries-that-survived-preparation)
projects a shared matching requirement through two Boolean
rows per unchanged entry. It also gives effective comparison
requirements for consecutive rank intervals.
The [nested rank intervals for many runs](merger-rank-capacity.md#nested-rank-intervals-for-many-runs)
extend this first-layer obstruction to a wider range of widths and
reduce the rank graph to intervals indexed by partner run lengths.
The [seventeen-real merger descent](merger-interval-descent.md) moves
the component rule back to cut five for the full prefix and every
one-sentinel restriction. It uses the five- and nine-real hand bounds
in a shared matching test, and checks backward rank quotas before
choosing another layer.
The [four-run extension](merger-interval-descent.md#four-runs-on-thirteen-inputs)
limits every restriction to at least thirteen real inputs to three
components at cut five. It adds fifth-layer requirements on 18 of
65 sampled fourth matchings. The projected join already enforces
those requirements on the sampled fifth candidates.
The [sparse preparation rule](merger-interval-descent.md#sparse-preparation-before-the-fourth-matching)
uses the sparse-start bounds from the D(17) descent to require
fourth comparisons on signed restrictions to 11 through 14 reals.
Its component partitions can be prepared at cut two and reused
through different third matchings.
The [single-rank formula bound](rank-formula-bound.md) rules out
four-layer completions of eight saved cut-six prefixes without choosing
the next matching. A [paired-rank bound](rank-formula-bound.md#coupling-two-ranks-through-the-final-comparator)
adds the requirement that adjacent thresholds share the two inputs
to a final comparator. A [rank-block recursion](rank-formula-bound.md#covering-the-rank-blocks-of-the-last-two-layers)
couples the last two layers and independently excludes the two
cut-five images previously handled by narrower signed proofs.
The [partial-matching version](rank-formula-bound.md#excluding-a-partial-first-matching)
rules out a family of fifths before choosing the full matching.
The [whole-bucket formula test](rank-formula-bound.md#complementary-patterns-on-the-whole-middle-weight)
requires the two inputs of a late comparison to realize complementary
labels on the same weight bucket. It independently excludes five-layer
completions of all 48 saved cut-five controls.
[Joining its formula shapes to mate domains and final candidates](rank-formula-bound.md#joining-mate-domains-to-one-final-matching)
closes four projected fourths of `n18-r0169/8033` before listing fifths.
[Projecting the formula leaves through two matchings](rank-formula-bound.md#projecting-formulas-through-two-earlier-matchings)
and reusing the joint matching check closes all eight fourths in that
sample whose earlier rank activity tests leave a final matching.
[Sharing matching support across mate splits](three-layer-endings.md#sharing-support-across-the-first-matching-and-its-splits)
excludes 829 projected fourths in partition `11035` before listing fifths.
[Composing signed restrictions across a matching](proof-reuse-review.md#compose-signed-restrictions-across-a-matching)
reuses the nine-wire D(17) bank on ten- through twelve-wire fibres
to exclude that partition's 32 busiest fourth branches before
listing their fifths.
[Choosing preimages jointly](proof-reuse-review.md#choose-preimages-with-fewer-effective-comparisons)
also closes the largest sampled branch of `4047` with an empty
matching join. Its earlier replay listed 12,800 fifths.
The [three-layer covering-matching rule](three-layer-endings.md)
also excludes a saved-prefix perturbation that passes the rank-only
and single-rank tests.
[Repeating the shared rank test at the next cut](three-layer-endings.md#repeating-the-rank-test-at-the-next-cut)
gives an independent five-layer exclusion for both saved fifths of
`n18-r0169/4667` and their two narrower reference images.
The [missing-row rule](r0381-third-cover.md#repairing-missing-rows-with-one-fifth-comparison)
reuses those two reference proofs across 242 fourths by identifying
partial fifth matchings that restore the hard image.
[Learning new placements](r0381-third-cover.md#learning-and-reusing-short-repairs-across-fourths)
transfers the same proofs to `n18-r0169/4047`. The transferred
families and rank tests close 18 normalized fourths without SAT.
The [rank test on mate domains](three-layer-endings.md#rank-constraints-before-choosing-the-first-matching)
closes another 49 sampled fourths of that third before choosing the fifth.
Sharing each [catalogue join across mate queries](three-layer-endings.md#reusing-each-catalogue-join-across-mate-queries)
scales the rule to 1,357 further fourth exclusions on the archived frontier.
Requiring [consistent earlier matchings](three-layer-endings.md#requiring-the-rank-activities-to-agree-on-earlier-matchings)
closes 78 further fourths, including all 17 branches that reached
the prior rank test and remained open in those batches.
Joining [checked D(17) requirements before querying mates](three-layer-endings.md#joining-d17-requirements-before-querying-mates)
closes another 17 wider fourth branches.
Replaying [nine-wire projections and rank bounds](three-layer-endings.md#reusing-nine-wire-proofs-on-projected-fifth-comparisons)
closes thirteen more fourths of `n18-r0169/4047` without SAT, including the
246-option branch, and completes the thirty-branch pilot.
[Transporting whole catalogues from cut three](three-layer-endings.md#transporting-an-entire-catalogue-from-cut-three)
reuses those fibres to close 3,942 further fourths before choosing a fifth matching.
[Learning and relabelling supports](three-layer-endings.md#learning-supports-and-transporting-them-under-signed-relabelling)
closes 2,995 more and transfers the same tables across fixed thirds.
[Fixing seed comparison directions across the preimages](three-layer-endings.md#fixing-seed-comparison-directions-across-all-preimages)
reuses the same tables to close 1,129 more fourths on `4047`.
Checked eleven-wire slices directly exclude another 826.
[Joining effective shared-track scopes with the nine-wire catalogues](three-layer-endings.md#joining-effective-eleven-wire-scopes-with-the-transported-catalogues)
closes 3,929 further fourths on `4047` before choosing a fifth matching.
[Replaying the complete fifth lists by rank](three-layer-endings.md#replaying-bounded-fifth-lists-by-rank)
closes another 6,210 fourths on `4047` without SAT across two passes.
The combined archives cover 20,567 of its 24,807 saved fourths.
[Rank isolation on fifth-matching families](three-layer-endings.md#rank-isolation-on-families-of-fifth-matchings)
closes 3,487 further fourths, 25 of them before listing fifth matchings.
[Sharing rank replays by cut-five image](three-layer-endings.md#sharing-the-remaining-rank-replays-by-cut-five-image)
closes the remaining 753. The archive union matches the
[full residual of the fixed-third screen](three-layer-endings.md#scope-of-the-fixed-third-fourth-frontier).
The [proof reuse review](proof-reuse-review.md) tracks how the fixed-third
search applies D(13) and D(17) lemmas and where it still repeats work.
The [sixth-matching compatibility proof](sixth-matching-compatibility.md)
rules out depth-ten completions for all 48 saved five-layer beam prefixes
without SAT. It checks signed inclusions into nine-wire images whose
first suffix matchings cannot be realized by a common width-18 matching.
The same certificates exclude 68,587 fifth matchings across the six
four-layer ancestors of the beam. A direct six-layer catalogue screen
at those ancestors excludes 117,743,247 of their 357,709,018 fifth
matchings.
The [nine-wire two-layer criterion](nine-wire-two-layer.md) shows that
an eight-layer nine-wire sorter needs three nonredundant comparisons
in its first two layers. Every D(18) cover case has a third and fourth
matching that satisfies this criterion on all its first-two-blind
restrictions.
The [shared fifth-matching check](half-blind-fifth.md) excludes 165
of those sampled four-layer prefixes. In
[`n18-r0381`](r0381-third-cover.md), the half-blind restrictions
cover the full two-layer image. Its complete third-layer census has
98,740 symmetry classes. Adding comparisons on idle wires reduces
the cover needed for an exclusion to 13,894 classes. This
[augmentation rule](r0381-third-cover.md#augmentation-across-the-full-d18-cover)
and the [layer-shift rule](r0381-third-cover.md#moving-a-fourth-comparison-into-the-third-layer)
reduce the search across the full two-layer cover to third layers
with at least five comparisons. With the
[signed slices at cut three](r0381-third-cover.md#signed-slices-after-the-third-layer)
and the [shared fifth-mate test](r0381-third-cover.md#shared-fifth-layer-mates),
the search can start at six comparisons in 364 of the 411 cases.
[Rewriting layers two and three with equivalent diamond prefixes](r0381-third-cover.md#using-different-realizations-of-the-same-cut-two-image)
transfers 8,051 of the 13,894 third orbits of `n18-r0381` to
earlier cases in the ordered cover.
[Eight- and ten-wire replacements](r0381-third-cover.md#eight--and-ten-wire-earlier-start-transfers)
transfer another 1,970, leaving 3,873 in that case.
[Applying shared second comparisons before a rewrite](r0381-third-cover.md#applying-the-shared-second-comparisons-before-a-rewrite)
transfers 3,388 of those to `n18-r0169`, leaving 485 before
testing other earlier destinations. The first three
realizations for those destinations leave 220. Three further
realizations send 18 to `n18-r0161`. Every
size-seven branch of `n18-r0381` is covered in the ordered
search. A [transfer conditioned on a fourth comparison](r0381-third-cover.md#transferring-after-one-fourth-comparison)
reduces one size-eight replay from 15,164 to 5,560 fourths and
excludes two retained size-eight thirds and one size-nine third.
[Transfers conditioned on two fourth comparisons](r0381-third-cover.md#transferring-after-two-fourth-comparisons)
and sixth-layer replays exclude two of the remaining
size-nine thirds. Three more size-eight branches and two size-nine branches are excluded
by [individual fourth transfers and signed replays](r0381-third-cover.md#transferring-after-one-fourth-comparison).
[Fourth transfers and the sixth rank test](r0381-third-cover.md#combining-fourth-transfers-with-the-sixth-rank-test)
exclude seventeen more size-eight branches and three more size-nine
branches. The ordered frontier has 49 size-eight and 123 size-nine branches.
[The standalone proof inventory](r0381-third-cover.md#tracking-the-obligations-for-a-standalone-exclusion)
records the destination prefix for each transferred third. Its image
cover groups the 13,894 source thirds into 12,318 proof targets
and checks inclusion witnesses for strict reductions.
Eighteen fixed lemmas exclude twenty source thirds with their layers fixed.
The [completed suffix proof for target `11858`](r0381-third-cover.md#the-completed-suffix-proof-for-target-11858)
gives four more standalone exclusions by strict image inclusion.
The [proof for target `7574`](r0381-third-cover.md#the-completed-suffix-proof-for-target-7574)
covers three further source thirds by the same rule.
[Eleven-wire exclusions from the D(17) proof](r0381-third-cover.md#reusing-eleven-wire-exclusions-from-d17-at-cut-four)
remove 782 of 1,564 fourths before the fifth replay in the first five
cases. [Requiring an effective fourth on each hard slice](r0381-third-cover.md#requiring-an-effective-fourth-comparison-on-a-hard-eleven-wire-slice)
also helps close seven fixed-prefix cases before fifth-layer replay
and five more cases whose remaining fifth matchings all fail.
[Nine-wire exclusions at cut five](r0381-third-cover.md#reusing-nine-wire-exclusions-from-d17-at-cut-five)
close all 36,606 remaining fifth matchings in the first five cases
without constructing a sixth-layer catalogue or applying the rank test.
[Signed fifth families](r0381-third-cover.md#fifths-that-preserve-the-same-signed-projection)
reduce 711 fifths to 106 across 26 checked fourths before the
catalogue join generates the remaining matchings.
[Replacing third comparisons while retaining the fourth](r0381-third-cover.md#replacing-third-comparisons-while-retaining-the-fourth)
removed fourth matchings in 58 of 66 size-eight branches and
27 of 126 size-nine branches in the earlier census.
The [size-six replay for `n18-r0169`](r0381-third-cover.md#the-six-comparison-frontier-of-n18-r0169-in-the-ordered-cover)
excludes all 32 thirds using signed nine-wire catalogues.
The replay is independent of earlier starts.
An [isolated six-wire exchange](r0381-third-cover.md#enlarging-a-third-on-an-isolated-component)
reduces 29 size-eight thirds of `n18-r0169` to existing
size-nine proof obligations.
[Twelve- and thirteen-wire signed exclusions](r0381-third-cover.md#five-layer-exclusions-on-twelve-and-thirteen-wires)
rule out families of fifth matchings under 191 fourths of one
of those size-nine targets. [Signed orbit transfers](r0381-third-cover.md#transferring-exclusions-within-a-signed-orbit)
and the older D(17) checks exclude one full fourth and two
more fourths through its cut-four image.
Reusing that image [after shared fifth comparisons](r0381-third-cover.md#applying-the-closed-fourth-after-a-shared-fifth-comparison)
closes five more of the same target's fourth branches.
The [two-edge neighbor replay](r0381-third-cover.md#replaying-the-two-edge-neighbors-of-the-perfect-fourths)
closes another 27 perfect fourths and one further fourth by
direct image inclusion.
A [four-wire switch transfer](r0381-third-cover.md#reusing-a-perfect-fourth-after-switching-two-comparisons)
helps close 1,810 fourths in three rounds by using newly
proved neighbors as sources for further transfers.
The [eleven-wire preimage families](r0381-third-cover.md#excluding-whole-fourths-from-eleven-wire-preimages)
exclude another 3,912 fourths before entering layer five.
[Local edits on idle wires](r0381-third-cover.md#local-edits-and-fourths-with-idle-wires)
close 1,533 more fourths with eight comparisons. Moving an
omitted fifth comparison into an already excluded larger
fourth makes 1,056 of these exclusions unconditional.
An [early catalogue join](r0381-third-cover.md#joining-local-exclusions-before-enumerating-fifths)
closes another 48 fourths before enumerating fifths.
The [complete batched replay](r0381-third-cover.md#complete-fixed-third-exclusion-for-n18-r01694667)
excludes all suffixes for the fixed third `n18-r0169/4667`.
Its [cut-two placements](r0381-third-cover.md#placing-hard-images-before-choosing-the-third-matching)
require the third matching to act on a checked hard image.
Together with direct image transfers, this fixed-third proof
now excludes 51 other fixed thirds across eleven starts.
The [size-six replay for `n18-r0040`](r0381-third-cover.md#reducing-the-six-comparison-frontier-of-n18-r0040)
transfers 292 of 694 thirds to earlier cases and excludes
two retained thirds through signed views.
The [joint omission and signed matching replays](r0381-third-cover.md#screening-fourth-matchings-with-joint-omission-budgets)
raise that count to 367 by closing the size-five thirds of
`n18-r0047`, `n18-r0009`, and `n18-r0173`. They also close
size-six thirds of `n18-r0116`, including one with
[a shared sixth-layer obstruction across four fourth matchings](r0381-third-cover.md#a-two-view-obstruction-shared-by-fourth-and-fifth-matchings).
[Pairwise row pruning and a shared mate obstruction](r0381-third-cover.md#pairwise-row-pruning-and-optional-fifth-comparisons)
also close a size-five third of `n18-r0002`.
[Replacing one third comparison with two](r0381-third-cover.md#replacing-one-third-comparison-with-two)
raises the count to 371 starts with third layers of size six or larger.
Eighteen starts can begin at seven comparisons in the ordered search,
including `n18-r0116`, `n18-r0342`, `n18-r0379`, and `n18-r0169`.
[Three- and four-pair signed views at cut three](r0381-third-cover.md#three--and-four-pair-signed-slices-at-cut-three)
close three seven-comparison third branches of `n18-r0116`.
[The six-wire path rule and richer signed views](r0381-third-cover.md#three--and-four-pair-signed-slices-at-cut-three)
close the last size-five third branch of `n18-r0002`,
bringing the count to 372 starts at six comparisons or larger.
The rich signed replays for `n18-r0329`, `n18-r0007`, `n18-r0039`,
`n18-r0012`, and `n18-r0013` exclude the remaining size-five thirds
in all five cases, raising that count to 377 and leaving 34 starts
whose search still includes size five.
[The alternating-path replacement and the rich signed replay](r0381-third-cover.md#one-replacement-on-an-alternating-path)
give shorter size-five proofs for `n18-r0254` and
`n18-r0011`, two cases already covered by the signed proofs.
[Three further size-five proofs](r0381-third-cover.md#three-further-size-five-frontiers)
for `n18-r0006`, `n18-r0010` and `n18-r0038` bring the total
to 380 starts at size six or higher.
[Reusing the six-wire replacement on `n18-r0156` and `n18-r0110`](r0381-third-cover.md#the-size-five-frontiers-of-n18-r0156-and-n18-r0110)
raises the total to 382 starts at size six or higher.
The [signed replays of `n18-r0198`, `n18-r0153` and `n18-r0148`](r0381-third-cover.md#the-size-five-frontiers-of-n18-r0198-n18-r0153-and-n18-r0148)
raise it to 385 starts.
The [replays of `n18-r0031` and `n18-r0073`](r0381-third-cover.md#the-size-five-frontiers-of-n18-r0031-and-n18-r0073)
raise it to 387 starts. The [replays of `n18-r0311` and `n18-r0025`](r0381-third-cover.md#the-size-five-frontiers-of-n18-r0311-and-n18-r0025)
raise it to 389 starts. The [size-five proofs for `n18-r0000` and `n18-r0155`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0000)
raise it to **391 starts**, leaving 20 at size five.
The same replay shortens the existing `n18-r0048` proof.
The [replay for `n18-r0037`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0037)
raises the count to 392 starts. The [replay for `n18-r0029`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0029)
raises it to 393 starts. The [replay for `n18-r0065`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0065)
raises it to 394 starts. The [replay for `n18-r0136`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0136)
raises it to 395 starts. The [replay for `n18-r0024`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0024)
raises it to 396 starts. The [replay for `n18-r0036`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0036)
raises it to 397 starts. The [replay for `n18-r0027`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0027)
raises it to 398 starts. The [replay for `n18-r0022`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0022)
raises it to 399 starts. The [replay for `n18-r0003`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0003)
raises it to 400 starts. The [replay for `n18-r0004`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0004)
raises it to 401 starts. The [replay for `n18-r0105`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0105)
raises it to 402 starts. The [replay for `n18-r0005`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0005)
raises it to 403 starts. The [replay for `n18-r0140`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0140)
raises it to 404 starts. The [replay for `n18-r0099`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0099)
raises it to 405 starts. The [replay for `n18-r0101`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0101)
raises it to 406 starts. The [replay for `n18-r0142`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0142)
raises it to 407 starts. The [replay for `n18-r0139`](r0381-third-cover.md#the-size-five-frontier-of-n18-r0139)
raises it to 408 starts. The [replay for n18-r0015](r0381-third-cover.md#the-size-five-frontier-of-n18-r0015)
raises it to 409 starts. The [replay for n18-r0016](r0381-third-cover.md#the-size-five-frontier-of-n18-r0016)
raises it to 410 starts. The [replay for n18-r0018](r0381-third-cover.md#the-size-five-frontier-of-n18-r0018)
completes the size-five exclusions across **all 411 starts**.
[Six-wire enlargements](r0381-third-cover.md#reusing-six-wire-enlargements-at-size-six)
transfer size-six thirds of `n18-r0004` and `n18-r0105` to
size-seven proof obligations. Eight [shared suffix proofs](r0381-third-cover.md#a-size-seven-proof-shared-by-size-six-thirds-of-n18-r0105)
close sixteen size-six thirds of `n18-r0105`.
[Signed preimages of thirteen-wire two-layer images](r0381-third-cover.md#reusing-the-full-d13-bound-at-cut-four)
provide a second proof of fourth-matching exclusions in `n18-r0047`.
[Conditional fourth augmentation](r0381-third-cover.md#fourth-comparisons-that-make-an-idle-pair-augmentable)
and [mixed nine- and ten-wire views](r0381-third-cover.md#joining-nine-wire-views-with-five-sorted-pairs-on-ten-wires)
help close two six-comparison branches of `n18-r0002`.
The [six-comparison replay for `n18-r0379`](r0381-third-cover.md#the-six-comparison-frontier-of-n18-r0379)
excludes all 360 normalized thirds of that size.
[Reordering the third and fourth on four wires](r0381-third-cover.md#reordering-the-third-and-fourth-on-four-wires)
excludes 654,471 more fourth matchings across eight
seven-comparison thirds of `n18-r0381`.
[Cut-three symmetries](r0381-third-cover.md#quotienting-fourth-matchings-by-cut-three-symmetries)
reduce 3,122,986 fourths to 608,789 across three of those thirds.
Four eight-comparison thirds of `n18-r0381` are also excluded.
For the one that reaches layer six, two-view mate obstructions
eliminate all 101 fifth matchings.
[Replays with 33 and 34 views](r0381-third-cover.md#third-branches-using-33-and-34-signed-views)
close two seven-comparison thirds, using the same views for each
branch's fourth comparison bounds and projected fifth test.
All 411 starts still have larger third layers to account for.
The $D(17)$ restriction and
[matching replays](r0381-sparse-thirds.md) exclude all 417 classes
with at most three nonredundant comparisons, six four-comparison
classes supported on two of the original blocks, and all five other
four-comparison classes that stay within the blocks.
The [sorted-block reduction](r0381-third-cover.md#the-third-layers-with-only-internal-comparisons)
reduces all purely internal third layers in this case to one
seven-layer merger of four sorted quadruples and a sorted pair.
Its first matching needs at least six nonredundant comparisons.
The shared fifth-matching replay excludes all 299,160 maximal
first matchings of size six, so a maximal first matching needs
at least seven comparisons.
The [singleton sixth catalogue and rank replay](r0381-third-cover.md#rank-activity-in-the-last-five-merger-layers)
exclude all 151,832 perfect first-matching orbits. The
[size-seven replay](r0381-third-cover.md#excluding-the-size-seven-merger-matchings)
covers all 1,045,451 orbits after the four-wire
replacements. The projected fifth test leaves 11 first matchings,
and four signed sixth-layer catalogues exclude all 62 of their
fifth matchings. The size-eight replay covers the remaining
maximal first matchings.
[Local run replacements](r0381-third-cover.md#local-replacements-in-the-remaining-merger-matchings)
leave 1,348,717 size-eight orbits before signed replay.
[Uncrossing a four-wire cycle](r0381-third-cover.md#uncrossing-a-cycle-across-the-first-two-merger-matchings)
removes 98 of 246 fifth matchings in a sample of 24 size-eight
first matchings that passed the nine-wire screen.
The [size-eight idle-final-pair replay](r0381-third-cover.md#eight-comparison-first-matchings-with-the-final-pair-idle)
excludes all 8,223 retained orbits with wires 16 and 17 idle.
The 594 nine-wire views leave 16, mixed nine- and ten-wire
views leave one, and the rank test excludes its eight remaining
fifth matchings.
[Two more idle-set orbits](r0381-third-cover.md#eight-comparison-first-matchings-with-two-idle-wires-in-a-quadruple)
are excluded by the signed views, cycle rewrite, and rank tests.
The replays cover 81,376 first-matching orbits after four-wire
replacements and exclude all 5,777 fifth matchings in the suffix census.
The [three idle orbits with wire 16 and a quadruple wire idle](r0381-third-cover.md#eight-comparison-first-matchings-with-wire-16-and-a-quadruple-wire-idle)
each have 70,680 first-matching orbits after the four-wire rules.
Mixed nine- and ten-wire views and the sixth-layer mate test
exclude all eleven survivors.
The idle pairs [0 and 1](r0381-third-cover.md#the-idle-pair-0-and-1)
and [0 and 2](r0381-third-cover.md#the-idle-pair-0-and-2) close after
the D(17) signed cuts and merger tests. The
[idle pair 2 and 5](r0381-third-cover.md#the-idle-pair-2-and-5)
also uses conditional augmentation into the closed perfect case.
For [idle pair 1 and 5](r0381-third-cover.md#the-idle-pair-1-and-5),
the D(17) scopes and signed cuts, mixed matching join and
merger suffix tests cover the entire orbit.
The [idle pair 0 and 4](r0381-third-cover.md#the-idle-pair-0-and-4)
closes after replaying all 771 projected fourths and their suffixes.
The [eight-wire replacements](r0381-third-cover.md#replacing-three-comparisons-on-eight-wires)
transfer 672 first matchings in the `0–4`, `1–4`, and `2–4` orbits to the
closed perfect case. The [last idle-pair replay](r0381-third-cover.md#closing-the-last-merger-orbit)
completes all 13 size-eight orbits. The seven-layer merger
exclusion applies to all 496 internal third matchings in the
five two-layer cases that share this sorted-block image, including
the 471 that pass the sentinel tests.
The [four-view omission argument](r0381-third-cover.md#four-signed-views-with-different-comparison-minima)
excludes a branch of `n18-r0047` by combining signed views
that require different numbers of fifth-layer comparisons.
The [two-run merger bound](two-run-connectivity.md) also forces
the interaction graph at cut six to be connected after any
single-sentinel restriction.
The [singleton third-layer rule](singleton-third.md) also gives a
closed description of the single-sentinel test across all 411
two-layer cases.
A verified eight-layer prefix with 50 outputs passes degree and parity,
disproving the proposed universal obstruction from those two tests alone.
The [two-value hand proofs](two-real-hand-proofs.md) give
an exact collision criterion, a parity obstruction, and a path structure for
two-layer completions. The latter forces planarity and bounds every radius-two
neighborhood of required interactions by ten wires, at every width. Explicit
18-channel prefix certificates require only 20 binary runs each. The topology
implementation was checked on all 2,559 normal-form suffixes of widths two
through eight, with an 18-channel sorting network as a positive control.
The [context-sensitive continuation](two-layer-context-proofs.md) gives an
exact two-layer completion test without SAT, an inversion-graph characterization,
and further hand obstructions. It agrees with unrestricted enumeration on
1,872 small prefixes and reconstructs two known 18-wire completions. A new
18-wire prefix disproves the conjecture that every eight-layer prefix has
three freely varying output wires; it is still excluded by the degree test.
The preceding [structural results](structural-frontier.md)
give an exact family formula for signed-infinity restrictions, constraints coupling their
later layers, and a limit on extending pure layer-blinding arguments for every even n >= 18.
The complete two-layer cover has **411** cases. One exact depth-10 completion test reached
its 600-second limit (301,635 variables; 6,121,145 clauses) and has terminated; zero cases
in this cover are resolved. See the [audit](results/complete18-d10/audit.json).
The new `capacity_sat.py` adds the proved rank-profile restrictions to the exact
encoding. Its [calibration](results/capacity-sat-checks.json) passed 904 fixed
normal-ending positive controls, all 22 complete n=9 depth-6 negative cases,
and a depth-7 positive network checked on all 512 inputs. A
[45-second retry of n18-r0000](results/capacity18-r0000-attempt1.json) with these
constraints also timed out (303,172 variables; 6,203,577 clauses). This attempt
has terminated and closes no case; no full-cover verification is running.
The subsequent [fourteen-state lemma](two-layer-capacity-proofs.md) gives a
one-run hand obstruction and allows the final two layers to be encoded once
per possible intermediate state. This exact shared encoding passed the small
controls and two full 18-wire positive controls. Its
[45-second retry](results/shared18-r0000-attempt1.json) also timed out, with
261,370 variables and 5,664,501 clauses. No complete-cover case is closed.
A verified seven-wire construction shows that the five-state level capacity
is attainable; a universal reduction of that bound to four is false.

The narrower prefix results below are historical results from earlier searches. Their
recorded pause times are not evidence that those processes still exist; resuming requires
checking the current process state.

## The solver (`netsat.py`)

The search fixes a prefix P and asks a SAT solver for the remaining layers. It encodes only the
images of the 2^18 binary inputs under P. Every restriction below is without loss of generality
unless marked as a heuristic.

| technique | source | what it does |
|---|---|---|
| standard comparators | untangling, Knuth 5.3.4 ex. 16 | only (i,j) with min to i |
| no redundant comparators in the free layers | deleting a never-swapping comparator changes nothing | justifies the rows below |
| last layer = adjacent comparators, absorbed | Codish, Cruz-Filipe, Schneider-Kamp, [arXiv 1411.6408](https://arxiv.org/abs/1411.6408), Lemma 3 | the last layer gets no value variables; an input with z zeros must reach 0^(z-1) ab 1^(n-z-1) |
| penultimate layer φ2–φ4 | same paper, Cor. 2 | length ≤ 3; (i,i+3) forces (i,i+1),(i+2,i+3) in the last layer; (i,i+2) forces (i,i+1) or (i+1,i+2) |
| unit clauses before the penultimate layer | derived from φ2, φ3 | channels ≤ z-4 hold 0, channels ≥ z+3 hold 1 |
| co-saturation ψ (`--cosat`) | same paper, Thm 4.2 | last-layer normal form; the paper combines it with φ |
| windows + one-up/one-down encoding | Ehlers & Müller, [arXiv 1501.06946](https://arxiv.org/abs/1501.06946) | value variables only between the first 1 and the last 0 of each input |
| prefix relabeling (`relabel.py`) | same paper, §3.1 | permute and untangle the prefix to shrink windows (about 2x fewer clauses) |
| iterative inputs (CEGAR) | same paper, §3.2 | add the smallest-window counterexamples first |
| non-redundant first free layer | prefix outputs are known | drops comparators that never swap |
| redundancy tracking | new here | if x_i ≤ x_j is guaranteed after a layer, (i,j) is forbidden in the next one |
| duality lex-leader (`--lex`) | network and its reflection are both solutions | first free layer ≤ its mirror |
| self-dual networks (`--sym`, **heuristic**) | Bundala-Závodný; Wang 2025 | halves variables and inputs; can lose solutions |
| solvers | Kissat 4.0.4, CaDiCaL 1.9.5 (via python-sat) | Kissat on the full instance was fastest for finding |

Every network found is re-checked on all 2^n inputs (bit-parallel 0-1 principle, `verify_all`).

## Validation

* n = 4..12, Parberry first layer: finds the optimal depth and proves one layer less impossible,
  for every combination of the options above (45 checks).
* n = 16, depth 9: found from the 4-layer Green filter (0.5 s) and the 3-layer one (224 s).
* n = 17, depth 10: found from Ehlers & Müller's prefix (Green filter on 16 channels, 3 layers,
  one idle channel) in 175 s (Kissat).
* New along the way: the **4-layer** Green filter on 16 channels plus one idle channel also extends
  to depth 10 on 17 channels (15 s, 74 comparators after pruning).
* Case-split calibration: the 17-channel analogue of `cases_e18_3.py` (5 cases by the layer-4
  partner of the idle channel) found a depth-10 network in the case (0,1) after 26 min on a
  heavily loaded machine (75 comparators after pruning, verified). So forcing layer-4 choices
  doesn't block solutions. The idle case hit its 30-min limit; that is not an UNSAT.

## Results for n = 18, depth 10

| prefix | free layers | result |
|---|---|---|
| `e18_4`: 4-layer Green filter on 16 channels + comparator on the other two | 6 | **UNSAT**: with only the provably valid constraints, CaDiCaL 423 s and Kissat 764 s; with ψ and lex, CaDiCaL 426 s and Kissat 680 s; bare encoding (no φ, no redundancy rules, only the adjacent last layer), Kissat 2137 s; independent encoder `depth-hand-proofs/verify/satnet.py` (exact full-equivalence encoding, last layer adjacent), Kissat 1843 s (`crosscheck_e18_4.py`) |
| 79 random self-dual labelings of `e18_4` | 6 | UNSAT (also implied by the row above) |
| 3-layer Green filter + pair, 10 self-dual 4th layers from simulated annealing | 6 | UNSAT, 10 to 15 s each |
| same, 11 non-symmetric 4th layers with 506 outputs | 6 | 3 tested, 3 UNSAT (426–927 s each); the rest were stopped to free cores |
| Wang-style self-dual beam prefixes, Parberry first layer, 4 layers, 503–520 outputs | 6 | 32 / 32 UNSAT |
| same, BZ first layer (512+ outputs) | 6 | 34 tested, 34 UNSAT; stopped |
| same, 5 layers, 254–272 outputs | 5 | 48 / 48 UNSAT |
| two mirrored 9-channel 4-layer halves (729–841 outputs) | 6 | 13 tested, 13 UNSAT (self-dual); stopped |
| `e18_3`: 3-layer Green filter + pair, whole problem | 7 | paused, no answer after 2.9 h and 2.7 h of solver time (Kissat, 2 labelings) |
| `e18_3`, self-dual: pair (0,17) at the ends, Green filter on 1..16 | 7 | paused, no answer after 2.4 h (CaDiCaL) |
| `m18_3`, self-dual: pair (8,9) in the middle, Green filter on 0..7 and 10..17 | 7 | **UNSAT** after 1.5 h of solver time (CaDiCaL, 600 inputs; the log says 3.4 h because the Mac slept for 1.9 h of it). Self-dual only, so evidence, not a proof |
| `e18_3` split into 26 symmetry-reduced cases on how layer 4 treats the extra pair | 7 | paused, 0/26 finished. Cases 0–2 had used 2.6 h and cases 24–25 1.9 h of their 4-hour limit. Pool A works up from case 0 (3 workers), pool B down from case 25 (2 workers, `--reverse --claim-dir`); each case runs once, the other pool logs it as SKIPPED/ERROR3 |

The historical `status.sh` and `pause.sh` scripts apply to the earlier search processes.
Log files alone do not establish that a process is live or paused. Logged times are
wall-clock, so they may include time the Mac slept. The new `cover_solve.py` runner
records explicit terminal outcomes and does not infer UNSAT from a timeout.

**Consequence of the first row.** No 18-channel sorting network of depth 10 has a 4-dimensional
Green filter on 16 of its channels as its first four layers. In those four layers the other two
channels may be compared with each other or left idle (the comparator can always be added to the
first layer). This is the 18-channel analogue of the prefix that gave the depth-11 network on 20
channels (Codish, Cruz-Filipe, Ehlers, Müller, Schneider-Kamp, JCSS 2019, §5): the Green filter on
the outer 16 channels with the middle channels sorted. That paper does not mention 18 channels.
*Positive control:* the same prefix extends to **depth 11** in 58 s (86 comparators, verified on
all 2^18 inputs), so the encoding is not over-constrained here.

**Calibration caveats.**

* The greedy beam is a weak prefix generator. At n = 16 it finds 4-layer prefixes with 190
  outputs, and all of them fail at depth 9, while the Green filter has 168 and works.
* Self-dual searches depend on the channel labeling. The Green filter in the labeling (i, i+8)
  has no self-dual depth-9 completion at n = 16, and 40 random self-dual labelings also failed.
  Yet a self-dual 61-comparator completion exists with the cube-matching (0,8),(1,12),(2,10),…
  (found from the 3-layer prefix in 5 s).
* So the self-dual and beam rows are evidence, not proofs. The `e18_4` row is unrestricted and
  covers every labeling.

## Is there a computational proof of D(18) = 11?

No, neither here nor in the literature. Dobbelaere's table still lists 10 as the lower bound. The
UNSAT results above rule out particular prefixes, which is what an upper-bound search does. A
lower-bound proof has to rule out **every** prefix. The standard route (Bundala & Závodný 2014;
Ehlers & Müller 2015) is:

1. Take the first layer maximal (Parberry).
2. Enumerate all 2-layer prefixes up to channel permutation, reflection and output-set
   subsumption.
3. Prove by SAT that none of them has an 8-layer completion.

The last data point shows the scale. D(17) ≥ 10 needed 609 two-layer classes with **7** free
layers each, about 27.6 million CPU-seconds (≈ 320 CPU-days) in 2015, the hardest single class
taking 27 hours. The saturated D(18) cover actually has **fewer** classes, 411, but larger
output sets (at least 3,888) and **8** free layers. The single new complete-cover test
timed out after ten minutes. That is insufficient to estimate the time for a complete
proof; stronger structural reductions remain the main research target.

## Files

* `two-real-hand-proofs.md`, `two_real_graph.py`, `two_layer_topology.py`: exact
  collision criterion, pair graphs, degree/parity and path-structure obstructions,
  plus small independently replayable prefix certificates.
* `two-layer-context-proofs.md`, `two_layer_context.py`: inversion graph,
  rectangle exclusions, and exact two-layer completion by matching propagation.
* `two-layer-capacity-proofs.md`, `two_layer_profiles.py`: exact rank blocks,
  sharp ending capacities, short count certificates, and an exact path algorithm
  for two-layer completion.
* `structural-frontier.md`: hand proofs for restriction families, their coupling, and the
  obstruction to universal third-layer blinding at even widths >= 18.
* `two_layer_cover.py`, `verify_two_layer_cover.py`: complete cover generation and independent
  enumeration checks. `prefixes/complete18.jsonl` contains the 411 representatives.
* `verify_restriction_structure.py`: validates transport lemmas and replays explicit third-layer
  obstruction witnesses; it uses no SAT solver.
* `cover_solve.py`: bounded exact completion tests and an auditable per-case ledger. A full
  UNSAT ledger would still need independent proof checking.
* `netsat.py`: encoder and CEGAR driver (`--prefix`, `--depth`, `--sym`, `--cosat`, `--lex`,
  `--full`, `--solver kissat404|cadical195`); prefix JSON files may carry case constraints (`fix`).
* `relabel.py`: window-minimizing relabeling. `symlabel.py`: random self-dual labelings.
* `layer4.py`: annealing for good next layers. `symbeam.py`: Wang-style self-dual beam.
* `cases_e18_3.py`: the 26-case split. `conquer.py`: runs many prefixes in parallel with timeouts.
* `status.sh`: one-screen summary of the runs. `pause.sh`: freezes them; `./pause.sh resume` continues.
* `logs/`, `results/`, `prefixes/`: run logs, outcomes (JSON lines), generated prefixes.

Run with the python-sat venv of `depth-hand-proofs/verify`:

```bash
../depth-hand-proofs/verify/.venv/bin/python netsat.py --prefix e18_4 --depth 10 --full --solver kissat404
```
