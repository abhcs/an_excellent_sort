# The first two layers of an eight-layer nine-wire sorter

An eight-layer nine-wire sorter has at least three nonredundant
comparisons across its first two layers. Every two-layer prefix on
nine wires that meets this bound admits some six-layer completion.

## The two-comparison case

Remove comparisons that already see their inputs in order. If the
remaining first two layers contain at most two comparisons and those
comparisons use distinct wires, combine them into one layer. The
result would be a seven-layer nine-wire sorter with at most two first
comparisons, excluded by the
[first-layer refinement of H9](d17_feedback_round10_order.md#2-a-seven-layer-nine-real-sorter-starts-with-at-least-three-gates).
That same bound covers the cases with zero or one comparison. If two
comparisons use the same pair, the second is redundant.

The remaining case uses two pairs with exactly one shared wire. If
the shared wire receives the smaller value in the first comparison,
the second comparison produces the minimum of the three values. The
other two outputs are unordered. For each assignment with the minimum
on the designated wire there is a preimage. Route the target values
back through the two comparisons in their unchanged order. If the
first comparison sends the larger value to the shared wire, the image
is the dual of this minimum case. Thus, up to relabeling and duality,
the cut image is

$$ x_0 \le x_1,\quad x_0 \le x_2 $$

with six independent singleton wires.

The minimum case can be represented by `01 / 02` on wires 0 through 8.
Exchange wires 1 and 2 or permute the six singletons to preserve its
image. Enumerating the orbits of nonredundant third layers under
these permutations, including the empty layer, gives 25
representatives. After each representative, the five-layer replay
uses the [nine-real component theorem](three-component-obstruction.md)
and rank-block bounds to exclude every continuation. This step is a
finite replay without SAT.

## Checking sharpness

For each first-layer size, normalize its pairs to consecutive positions
starting at wire 0. Swapping pairs, permuting idle wires and combining
simultaneous reversal of pair roles with binary complementation gives
the symmetries used to group the second matchings. Relabeling an
unordered comparison may exchange its minimum and maximum outputs.
Carry that fixed permutation into the completion.

The checker enumerates the second-matching orbits and verifies a full
eight-layer sorting witness on all 512 binary inputs for each of the
181 classes with at least three nonredundant comparisons. Thus the
comparison count decides whether one of these two-layer prefixes has
a six-layer completion.

## Application to the D(18) cover

Take any signed restriction that blinds the first two layers of a
putative depth-ten sorter and leaves nine real inputs. The next two
layers must give it at least three nonredundant real-real comparisons
in total. The interaction at the third layer is a matching on
arbitrary reals. At the fourth layer only a repeated pair can be
redundant among real-real comparisons, since a single layer orders
only its own pairs.

For each of the 411 two-layer cases, the
[certificate](results/nine-wire-two-layer.json.gz) includes a common
third and fourth matching that meets this test on every first-two-blind
restriction. The sharpness result gives each corresponding nine-wire
image its own six-layer completion. A D(18) completion would need to
realize all those completions with the same six physical layers.

```sh
python3 d18-search/nine_wire_two_layer.py
```
