# Where a singleton third comparison can occur

Take an 18-wire prefix with a perfect first layer. The first-layer
min outputs are lower wires and the max outputs are upper wires.
In the second layer, an edge between two lower wires hides its
higher endpoint from both global extremes. An edge between two
upper wires hides its lower endpoint. These are exactly the hidden
wires. An idle wire keeps its first-layer extreme, and an edge
joining a lower and upper wire can carry either extreme to its
corresponding endpoint.

**Necessary condition.** A singleton third comparison in a
depth-ten sorter must join two hidden wires. If one endpoint can
hold a global extreme, put that signed sentinel at an input that
routes to the endpoint. The third layer disappears in the restriction,
giving a depth-nine sorter on 17 wires.

This condition is exact for the
[single-sentinel scheduling test](r0381-third-cover.md). The following
argument computes which singleton comparisons that test can remove.

## Why the hidden pairs survive this test

Write $m_i,M_i$ for the outputs of first-layer pair $i$. A lower
hidden wire carries $\max(m_i,m_j)$ for two distinct pairs. An
upper hidden wire carries $\min(M_i,M_j)$. Under a single sentinel
the only fixed first-layer extrema are either one minimum at
$-\infty$ or one maximum at $+\infty$.

Two hidden wires of the same type draw from disjoint sets of
first-layer pairs. They can take either relative order on the real
inputs. For two opposite types, the lower value can be below the
upper value by taking the available minima small and the available
maxima large. It can also be above the upper one. Take one of its
two minima large and one of the upper wire's two maxima small on
distinct first-layer pairs. The single sentinel can prevent at most
one of those four choices and cannot prevent both a minimum and a
maximum.

At least one endpoint requires two effective layers before the
third comparison. For equal types, one endpoint draws from pairs
untouched by the sentinel. For opposite types, use the upper
endpoint for a negative sentinel or the lower endpoint for a
positive sentinel. Its second-layer comparison retains two real
inputs from distinct pairs. At least one of those inputs has already
been compared in the first layer. Since the two hidden values can
take either order, the third comparison is effective and touches a
track of height two.

Thus $h$ hidden wires leave exactly $\binom h2$ singleton third
matchings under this test. Across the 411 saturated $D(18)$ prefixes,
the rule leaves 3,001 of 55,694 possible nonredundant singleton
third matchings. In 37 prefixes it leaves none. A surviving edge
only satisfies the necessary test.

```sh
python3 d18-search/singleton_third.py
```
