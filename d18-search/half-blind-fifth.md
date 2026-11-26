# Shared fifth matchings after the first two blind layers

The [nine-wire two-layer criterion](nine-wire-two-layer.md) has one
sampled third and fourth matching for each of the 411 saturated
two-layer cases. Every nine-wire restriction that blinds the first
two layers can finish its sample in six layers by itself. Requiring
the fifth matching to be shared excludes **165 of the 411 samples**.
The proof uses 19 nonempty nine-wire catalogues and two to eight
signed restrictions for each excluded prefix.

The two samples for cover cases `n18-r0381` and `n18-r0410` are
among the exclusions. Each represents one third-and-fourth-layer
choice at its two-layer case.

## Two patterns explain 78 of the exclusions

Three disjoint comparisons give the product image of three sorted
pairs and three independent wires. Its first suffix matching must
have four comparisons by H9. There are 90 allowed matchings, all of
which mate the three independent wires. Exactly one such wire mates
to a wire of a sorted pair.

The second pattern has a fork, a sorted pair and four independent
wires. Its catalogue has 36 matchings. Write $c$ for the extremum
of the fork, and $a,b$ for the two other fork wires.

* If $c$ is idle, $a,b$ mate to the two endpoints of the sorted
  pair. The four independent wires form two pairs. This gives six
  matchings.
* If $c$ is matched, its mate is one endpoint of the sorted pair
  and the other endpoint is idle. Either $a,b$ mate to each other
  and the independent wires form two pairs, or $a,b$ each mate to
  an independent wire and the other two independent wires mate.
  This gives 30 matchings.

More generally, if every member of a slice catalogue matches a
physical wire $v$, its ambient mate must belong to the union of the
catalogue's mates of $v$. Intersect those sets over the slices that
require $v$ to be matched. An empty intersection excludes the
ambient matching. An edge that is in any slice's scope and absent
from its entire catalogue can also be removed. Consequently, a set
of required wires with no internal allowed edges needs at least as
many allowed neighbors as wires.

For sample `n18-r0114`, two fork-and-pair slices both require wire 7
to be matched. Its allowed mates are $\{4,8,10,13,16\}$ in the first
slice and $\{0,2,5,9,12\}$ in the second. The sets are disjoint.

## Replay

The checker traces each signed input placement and checks the image
inclusion at cut four. To regenerate a narrow catalogue, group its
first suffix matchings by symmetries of the narrow image. Each
representative uses the five-layer replay with the nine-real merger
theorem. The exact joint matching test then verifies each claimed
exclusion. The [certificate](results/half-blind-fifth.json.gz) binds
the cover and the earlier sampled third and fourth layers.

```sh
python3 d18-search/half_blind_fifth.py
```
