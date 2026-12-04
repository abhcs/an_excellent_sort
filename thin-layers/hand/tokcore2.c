/* tokcore2.c -- complete search for sorting networks below a fixed prefix, pruned only by probe
 * tokens and cone bounds (h9.md Lemma 13, efficient-prefixes.md §3).  It measures how much of a
 * case the token argument alone settles.
 *
 * A probe after layer t is a pair of reachable states s, s + e_j; its token (channel j) must end
 * on output k = n-1-|s|.  T_t(k) = channels holding some token for k, read directly from the
 * reachable set X_t.  In normal form the last layer is adjacent and the penultimate one has
 * comparators of length <= 3, so in a depth-D sorter
 *     |T_t(k)| <= 2^(D-t),   T_D(k) = {k},   T_{D-1}(k) within k +- 1,   T_{D-2}(k) within k +- 4.
 * The next layer is chosen channel by channel; the images of the current tokens (a token goes to
 * the high end of its comparator if the other channel holds 0, else to the low end) must already
 * meet these bounds.  Every comparator is non-redundant (swaps on some reachable state).
 *
 * input (stdin):  n D P, then P prefixes: p, then p layers "m i1 j1 ... im jm"
 * output: per prefix "idx nodes_1 ... nodes_D found", nodes_t = layer-t choices (t > p) that pass.
 * usage: tokcore2 [MAXNODES]   (stops a prefix after MAXNODES nodes; 0 = no limit)
 * TOK_BLOCK levels (diamond-rank-blocks.md): 1 individual final blocks,
 * 2 shared pairs and parity, 3 weighted and triple bounds, 4 joint net contraction,
 * 5 the joint test with forward cone constraints on the same matching.
 * TOK_IDLE=1 skips layers extendable by an image-stable active comparator.
 * TOK_SCREEN_LAYER=t counts states reaching the end of the screens at cut t.
 * TOK_COMPONENT=1 reads a list of crossing-edge clauses after each fixed
 * prefix at cut D-5. Each clause is a count followed by that many min-first
 * edges. A candidate layer at cut D-4 must hit every supplied clause.
 * TOK_FIRST=1 lists every first suffix matching with a completion as a
 * hexadecimal edge mask. For up to 11 wires and a five- or six-layer suffix.
 * TOK_PROJECTED=1 tests the shared final blocks at cut D-3 using only
 * the probes transported from the previous layer, before building the image.
 * With -DTOK_FIXED_ENDING, TOK_FINAL_MASK gives the adjacent comparisons
 * allowed in the last layer, using bit k for (k,k+1). Idle final comparisons
 * may be added back to realize the full prescribed matching.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAXN 16
#define MAXD 16
typedef uint64_t word;

static int n, D, NW;
static uint32_t FULL;
static long long nodes[MAXD + 1], maxnodes, total;
static int found, stopped;
static int first_mode, first_layer, first_count;
static int bound[MAXD + 1];
static uint32_t OUTMASK = 0xffffffffu;
static int POS = 1;
static int blockmode, screen_layer, idlemode;
static long long screen_survivors;
static long pruned_block[MAXD + 1];
static int component_mode, projected_mode;
static long long projected_rejected;
static uint64_t component_all, component_edges[MAXN][MAXN];
static uint64_t component_possible[1 << MAXN];
static long long component_rejected;

static uint32_t allowed[MAXD + 1][MAXN];

#ifdef TOK_FIXED_ENDING
static int fixed_ending;
static uint32_t final_edges;

static int final_block(int start, int size) {
    if (!fixed_ending) return 1;
    if (size == 2) return final_edges >> start & 1;
    return !(final_edges >> start & 1) && (!start || !(final_edges >> (start - 1) & 1));
}
#else
#define final_block(start, size) 1
#endif

typedef struct { int m; int a[MAXN / 2], b[MAXN / 2]; } Layer;
typedef struct {
    uint32_t T[MAXN];          /* token channels of output k */
    uint32_t s0[MAXN][MAXN];   /* s0[k][j]: channels o seen as 0 by some token of k on j */
    uint32_t s1[MAXN][MAXN];
    uint32_t nonred[MAXN];     /* nonred[i]: channels j such that some state has 1 on i, 0 on j */
} Tok;

static inline int has(const word *X, uint32_t s) { return (int)(X[s >> 6] >> (s & 63) & 1); }

static void apply_layer(const word *X, word *Y, const Layer *L) {
    memset(Y, 0, NW * sizeof(word));
    for (int w = 0; w < NW; w++) {
        word v = X[w];
        while (v) {
            int b = __builtin_ctzll(v);
            v &= v - 1;
            uint32_t s = (uint32_t)(w * 64 + b);
            for (int c = 0; c < L->m; c++) {
                int i = L->a[c], j = L->b[c];
                if ((s >> i & 1) && !(s >> j & 1)) s ^= (1u << i) | (1u << j);
            }
            Y[s >> 6] |= 1ull << (s & 63);
        }
    }
}

static void tokens(const word *X, Tok *t) {
    memset(t, 0, sizeof *t);
    for (int w = 0; w < NW; w++) {
        word v = X[w];
        while (v) {
            int b = __builtin_ctzll(v);
            v &= v - 1;
            uint32_t s = (uint32_t)(w * 64 + b);
            uint32_t zeros = ~s & FULL;
            int k = n - 1 - __builtin_popcount(s);
            for (uint32_t z = zeros; z; z &= z - 1) {
                int j = __builtin_ctz(z);
                if (has(X, s | 1u << j)) {
                    t->T[k] |= 1u << j;
                    t->s0[k][j] |= zeros & ~(1u << j);
                    t->s1[k][j] |= s;
                }
            }
        }
    }
}

static void set_nonredundant(const word *X, Tok *tk) {
    for (int w = 0; w < NW; w++) {
        for (word v = X[w]; v; v &= v - 1) {
            uint32_t state = (uint32_t)(w * 64 + __builtin_ctzll(v));
            uint32_t zeros = ~state & FULL;
            for (uint32_t bits = state; bits; bits &= bits - 1)
                tk->nonred[__builtin_ctz(bits)] |= zeros;
        }
    }
}

/* If adding an active comparator maps the cut image into itself, then
 * it can extend any matching that leaves its endpoints idle. */
static void stable_comparators(const word *X, const Tok *tk, uint32_t *stable) {
    for (int a = 0; a < n; a++) stable[a] = tk->nonred[a] & ~((1u << (a + 1)) - 1);
    for (int w = 0; w < NW; w++) {
        for (word v = X[w]; v; v &= v - 1) {
            uint32_t state = (uint32_t)(w * 64 + __builtin_ctzll(v));
            for (uint32_t ones = state; ones; ones &= ones - 1) {
                int a = __builtin_ctz(ones);
                for (uint32_t test = stable[a] & ~state; test; test &= test - 1) {
                    uint32_t other = test & -test;
                    if (!has(X, state ^ (1u << a) ^ other)) stable[a] ^= other;
                }
            }
        }
    }
    for (int a = 0; a < n; a++) {
        for (uint32_t edges = stable[a] & ~((1u << (a + 1)) - 1); edges; edges &= edges - 1) {
            int b = __builtin_ctz(edges);
            stable[b] |= 1u << a;
        }
    }
}

static int tokens_ok(const Tok *t, int lev) {
    for (int k = 0; k < n; k++) {
        if ((OUTMASK >> k & 1) && __builtin_popcount(t->T[k]) > bound[lev]) return 0;
        if (t->T[k] & ~allowed[lev][k]) return 0;
    }
    return 1;
}

static void search(int t, const word *X, Tok *tk);
static int blocks_possible(const uint32_t *support, int limit);

/* Test bounds on a subset of probes. With no sign information, any pair
 * inside a support can merge; sharing and saturated-set parity still hold. */
typedef struct {
    uint32_t support[2 * MAXN];
    int demand[2 * MAXN], saturated[2 * MAXN], chosen[MAXN];
    unsigned char allowed[2 * MAXN], suffix[MAXN + 1];
} Projected;

static int projected_partition(Projected *p, int rank, int count) {
    if (rank == n) {
        uint32_t seen[MAXN] = {0};
        for (int i = 0; i < count; i++) {
            int block = p->chosen[i];
            if (p->saturated[block])
                for (uint32_t w = p->support[block]; w; w &= w - 1) seen[__builtin_ctz(w)] |= 1u << i;
        }
        for (int i = 0; i < n; i++) {
            if (!seen[i]) continue;
            int j = i + 1;
            while (j < n && seen[j] != seen[i]) j++;
            if (j == n) return 0;
            seen[j] = 0;
        }
        return 1;
    }
    for (int size = 1; size <= 2 && rank + size <= n; size++) {
        int block = 2 * rank + size - 1;
        if (!p->allowed[block] || !p->suffix[rank + size]) continue;
        int j;
        for (j = 0; j < count; j++) {
            int other = p->chosen[j];
            int common = __builtin_popcount(p->support[block] & p->support[other]);
            if (p->saturated[block] && p->saturated[other] && (common & 1)) break;
            if (p->demand[block] + p->demand[other] > n / 2 + common / 2) break;
        }
        if (j == count) {
            p->chosen[count] = block;
            if (projected_partition(p, rank + size, count + 1)) return 1;
        }
    }
    return 0;
}

static int projected_blocks(int lev, const uint32_t *support) {
    Projected p;
    int limit = 1 << (D - lev - 2);
    p.suffix[n] = 1;
    for (int k = n - 1; k >= 0; k--) {
        p.suffix[k] = 0;
        for (int size = 1; size <= 2 && k + size <= n; size++) {
            int b = 2 * k + size - 1;
            uint32_t wires = support[k] | (size == 2 ? support[k + 1] : 0);
            int weight = __builtin_popcount(wires), cap = size * limit;
            p.support[b] = wires;
            p.demand[b] = weight - cap;
            p.saturated[b] = weight == 2 * cap;
            p.allowed[b] = final_block(k, size) && weight <= 2 * cap;
            if (p.allowed[b] && p.suffix[k + size]) p.suffix[k] = 1;
        }
    }
    return p.suffix[0] && projected_partition(&p, 0, 0);
}

/* choose layer t+1 channel by channel; U[k] = images of the tokens of k so far */
static void rec(int t, const word *X, const Tok *tk, Layer *L, uint32_t used, const uint32_t *U,
                const uint32_t *stable, uint32_t idle, uint64_t hit) {
    if (stopped) return;
    int c = 0;
    while (c < n && (used >> c & 1)) c++;
    uint32_t V[MAXN];
    int lev = t + 1;
    if (lev == D - 4 && (hit | component_possible[FULL & ~used]) != component_all) {
        component_rejected++;
        return;
    }
    if (c == n) {
        if (projected_mode && lev == D - 3 && !projected_blocks(lev, U)) {
            projected_rejected++;
            return;
        }
        word Y[1024];
        apply_layer(X, Y, L);
        Tok t2;
        tokens(Y, &t2);
        if (!tokens_ok(&t2, lev)) return;
        if (blockmode && lev < D && !blocks_possible(t2.T, 1 << (D - lev - 1))) {
            pruned_block[lev]++;
            return;
        }
        nodes[lev]++;
        if (maxnodes && ++total > maxnodes) { stopped = 1; return; }
        if (lev == D) {
            for (int k = 0; k < n; k++) if (t2.T[k] & ~(1u << k)) return;   /* sorted? */
            found = 1; stopped = 1; return;
        }
        search(lev, Y, &t2);
        if (first_mode && lev == first_layer && found) {
            uint64_t edges = 0;
            for (int j = 0; j < L->m; j++) {
                int a = L->a[j], b = L->b[j];
                int index = a * (2 * n - a - 1) / 2 + b - a - 1;
                edges |= UINT64_C(1) << index;
            }
            printf("first %llx\n", (unsigned long long)edges);
            first_count++;
            found = stopped = 0;
        }
        return;
    }
    /* c idle */
    int ok;
    if (!(stable[c] & idle)) {
        ok = 1;
        for (int k = 0; k < n && ok; k++) {
            V[k] = U[k] | (tk->T[k] & 1u << c);
            if (((OUTMASK >> k & 1) && __builtin_popcount(V[k]) > bound[lev]) || (V[k] & ~allowed[lev][k])) ok = 0;
        }
        if (ok && (!blockmode || lev < D - 3 || lev == D || blocks_possible(V, 1 << (D - lev - 1))))
            rec(t, X, tk, L, used | 1u << c, V, stable, idle | (1u << c), hit);
    }
    /* c paired with a later free channel j: comparator (c, j), max to j */
    for (int j = c + 1; j < n; j++) {
        if (used >> j & 1) continue;
#ifdef TOK_FIXED_ENDING
        if (fixed_ending && lev == D && (j != c + 1 || !final_block(c, 2))) continue;
#endif
        if (!(tk->nonred[c] >> j & 1)) continue;          /* redundant comparator */
        ok = 1;
        for (int k = 0; k < n && ok; k++) {
            uint32_t img = 0;
            if (((tk->s0[k][c] >> j) | (tk->s0[k][j] >> c)) & 1) img |= 1u << j;
            if (((tk->s1[k][c] >> j) | (tk->s1[k][j] >> c)) & 1) img |= 1u << c;
            V[k] = U[k] | img;
            if (((OUTMASK >> k & 1) && __builtin_popcount(V[k]) > bound[lev]) || (V[k] & ~allowed[lev][k])) ok = 0;
        }
        if (!ok || (blockmode && lev >= D - 3 && lev < D && !blocks_possible(V, 1 << (D - lev - 1))))
            continue;
        L->a[L->m] = c;
        L->b[L->m] = j;
        L->m++;
        rec(t, X, tk, L, used | 1u << c | 1u << j, V, stable, idle, hit | component_edges[c][j]);
        L->m--;
        if (stopped) return;
    }
}

/* merge-matching filter (TOK_MATCH=1): a comparator lowers |T(k)| by one only if both ends hold tokens of k
 * and do not both keep them (merge(u,v)); so one layer lowers |T(k)| by at most nu_k, the largest matching of
 * the merge graph on T(k), and each later layer by at most half.  Before the cone layer D-2 at most
 * 4 * 2^(D-3-t) tokens may remain after the next layer: prune the state if |T_t(k)| - nu_k exceeds that. */
static int matchmode;
static long pruned_match[MAXD + 1];
static int maxmatch(uint32_t m, const uint32_t *adj) {
    if (!m) return 0;
    int v = __builtin_ctz(m); uint32_t rest = m & ~(1u << v);
    int best = maxmatch(rest, adj);
    for (uint32_t nb = adj[v] & rest; nb; nb &= nb - 1) {
        int u = __builtin_ctz(nb);
        int val = 1 + maxmatch(rest & ~(1u << u), adj);
        if (val > best) { best = val; if (2 * best >= __builtin_popcount(m)) break; }
    }
    return best;
}

/* Most callers need a matching of a given size. Stop at the first witness. */
static int can_merge(uint32_t mask, const uint32_t *adjacent, int required) {
    if (required <= 0) return 1;
    uint32_t unseen = mask;
    int a = -1, degree = MAXN + 1;
    while (unseen) {
        int b = __builtin_ctz(unseen);
        unseen &= unseen - 1;
        int d = __builtin_popcount(adjacent[b] & mask);
        if (!d) mask &= ~(1u << b);
        else if (d < degree) {
            a = b;
            degree = d;
        }
    }
    if (__builtin_popcount(mask) < 2 * required) return 0;
    uint32_t available = mask & ~(1u << a);
    for (uint32_t choices = adjacent[a] & available; choices; choices &= choices - 1) {
        if (can_merge(available & ~(choices & -choices), adjacent, required - 1)) return 1;
    }
    return can_merge(available, adjacent, required);
}

/* The two outputs of a final comparator have the same backwards cone.
 * A block of size b can therefore hold a union of at most b * limit probes.
 * Decide whether the output path admits disjoint one- and two-rank blocks. */
static int blocks_possible(const uint32_t *support, int limit) {
    int current = 1, previous = 0;
    for (int k = 0; k < n; k++) {
        int next = final_block(k, 1) && current && __builtin_popcount(support[k]) <= limit;
        if (k && final_block(k - 1, 2) && previous && __builtin_popcount(support[k - 1] | support[k]) <= 2 * limit)
            next = 1;
        if (!next && !current) return 0;
        previous = current;
        current = next;
    }
    return current;
}

/* A comparison can decrease the union by one only when both pre-layer
 * endpoints have a probe and all their probes from both ranks go one way. */
typedef struct {
    uint32_t support, adjacent[MAXN], split[MAXN];
    int demand, saturated;
} Block;

typedef struct {
    uint32_t zero[MAXN][MAXN], one[MAXN][MAXN];
    unsigned ready;
} Symmetric;

/* Each row reports the other wires observed from one token wire. OR it
 * with its transpose to report observations from either end of each edge.
 * Four passes exchange the off-diagonal quadrants at each scale. */
static void two_directions(const uint32_t *from, uint32_t *to) {
    static const uint32_t lower[4] = {0x5555u, 0x3333u, 0x0f0fu, 0x00ffu};
    memcpy(to, from, MAXN * sizeof(*to));
    for (int round = 0; round < 4; round++) {
        int step = 1 << round;
        for (int group = 0; group < MAXN; group += 2 * step) {
            for (int i = group; i < group + step; i++) {
                uint32_t bits = ((to[i] >> step) ^ to[i + step]) & lower[round];
                to[i] ^= bits << step;
                to[i + step] ^= bits;
            }
        }
    }
    for (int i = 0; i < n; i++) to[i] |= from[i];
}

static void check_symmetric(const Tok *tk, Symmetric *sym, int rank) {
    if (sym->ready & (1u << rank)) return;
    two_directions(tk->s0[rank], sym->zero[rank]);
    two_directions(tk->s1[rank], sym->one[rank]);
    sym->ready |= 1u << rank;
}

static int block_merges(const Tok *tk, int k, int b, int lim, Block *block, Symmetric *sym) {
    uint32_t support = tk->T[k] | (b == 2 ? tk->T[k + 1] : 0);
    int size = __builtin_popcount(support);
    block->support = support;
    block->demand = size - lim;
    block->saturated = size == 2 * lim;
    if (size <= lim && blockmode < 4) return 1;
    if (size > 2 * lim) return 0;

    uint32_t *adj = block->adjacent;
    memset(adj, 0, MAXN * sizeof(*adj));
    if (blockmode >= 4) {
        memset(block->split, 0, sizeof(block->split));
        /* Even splitting every probe wire would fit at the next cut. */
        if (2 * size <= lim) return 1;
    }
    check_symmetric(tk, sym, k);
    if (b == 2) check_symmetric(tk, sym, k + 1);
    for (int i = 0; i < n; i++) {
        uint32_t z = sym->zero[k][i], o = sym->one[k][i];
        if (b == 2) {
            z |= sym->zero[k + 1][i];
            o |= sym->one[k + 1][i];
        }
        uint32_t both = z & o;
        if (support & (1u << i)) {
            adj[i] = support & ~both & ~(1u << i);
            if (blockmode >= 4) block->split[i] = (~support & FULL) & both;
        } else if (blockmode >= 4) {
            block->split[i] = support & both;
        }
    }
    return can_merge(support, adj, size - lim);
}

typedef struct {
    Block blocks[2 * MAXN];
    unsigned char allowed[2 * MAXN], suffix[MAXN + 1];
    signed char compatible[2 * MAXN][2 * MAXN];
    int chosen[MAXN];
    uint32_t allowed_edge[MAXN], required, ranks[MAXN], low[MAXN][MAXN], high[MAXN][MAXN];
    int forward_limit, enforce_forward, forward_ready;
} Ending;

static int blocks_compatible(Ending *ending, int a, int b) {
    signed char *known = &ending->compatible[a][b];
    if (*known) return *known > 0;
    Block *x = &ending->blocks[a], *y = &ending->blocks[b];
    uint32_t shared = x->support & y->support;
    int required = x->demand + y->demand - n / 2;
    int good = 1;
    if (x->saturated && y->saturated && (__builtin_popcount(shared) & 1)) {
        good = 0;
    } else if (required > 0) {
        uint32_t adjacent[MAXN];
        for (int i = 0; i < n; i++) adjacent[i] = x->adjacent[i] & y->adjacent[i];
        good = can_merge(shared, adjacent, required);
    }
    *known = good ? 1 : -1;
    ending->compatible[b][a] = *known;
    return good;
}

/* All saturated unions are unions of edges of the same next matching.
 * Hence the nonempty membership signatures have even multiplicities. */
static int even_signatures(const Ending *ending, int count) {
    uint32_t signature[MAXN] = {0};
    for (int j = 0; j < count; j++) {
        const Block *block = &ending->blocks[ending->chosen[j]];
        if (block->saturated) {
            for (uint32_t s = block->support; s; s &= s - 1)
                signature[__builtin_ctz(s)] |= 1u << j;
        }
    }
    for (int i = 0; i < n; i++) {
        if (!signature[i]) continue;
        int j = i + 1;
        while (j < n && signature[j] != signature[i]) j++;
        if (j == n) return 0;
        signature[j] = 0;
    }
    return 1;
}

/* Count each possible merge once for each block it serves. Thresholding the
 * best incident weights bounds the weight of any single matching. */
static int enough_total_merges(const Ending *ending, int count) {
    int demand = 0, maximum[MAXN] = {0}, positive = 0;
    for (int j = 0; j < count; j++) {
        const Block *block = &ending->blocks[ending->chosen[j]];
        if (block->demand > 0) demand += block->demand;
        positive += block->demand > 0;
    }
    if (positive < 3) return 1; /* the one- and two-block bounds already ran */
    for (int i = 0; i < n; i++) {
        for (int j = i + 1; j < n; j++) {
            int weight = 0;
            for (int k = 0; k < count; k++) {
                const Block *block = &ending->blocks[ending->chosen[k]];
                if (block->demand > 0 && (block->adjacent[i] & (1u << j))) weight++;
            }
            if (weight > maximum[i]) maximum[i] = weight;
            if (weight > maximum[j]) maximum[j] = weight;
        }
    }
    int upper = 0;
    for (int w = 1; w <= positive; w++) {
        int vertices = 0;
        for (int i = 0; i < n; i++) vertices += maximum[i] >= w;
        upper += vertices / 2;
    }
    if (demand > upper) return 0;
    /* A matching of at most n/2 edges has to reuse edges for three high
     * demands too. Test this cheaply only for triples with positive demand. */
    for (int i = 0; i < count; i++) {
        const Block *x = &ending->blocks[ending->chosen[i]];
        for (int j = i + 1; j < count; j++) {
            const Block *y = &ending->blocks[ending->chosen[j]];
            for (int k = j + 1; k < count; k++) {
                const Block *z = &ending->blocks[ending->chosen[k]];
                int required = x->demand + y->demand + z->demand - 2 * (n / 2);
                if (required <= 0) continue;
                uint32_t joint[MAXN];
                for (int v = 0; v < n; v++)
                    joint[v] = x->adjacent[v] & y->adjacent[v] & z->adjacent[v];
                if (!can_merge(x->support & y->support & z->support, joint, required)) return 0;
            }
        }
    }
    return 1;
}

static int meet_demands(const Ending *ending, int count, uint32_t available, const int *need);

static void spend(const Ending *ending, int count, const int *need, int a, int b, int *next) {
    for (int j = 0; j < count; j++) {
        const Block *other = &ending->blocks[ending->chosen[j]];
        int merges = (other->adjacent[a] & (1u << b)) != 0;
        int splits = (other->split[a] & (1u << b)) != 0;
        next[j] = need[j] - merges + splits;
    }
}

static int cover_remaining(const Ending *ending, int count, uint32_t available, const int *need) {
    uint32_t required = ending->required & available;
    if (!required) return 1;
    int a = __builtin_ctz(required);
    for (uint32_t s = ending->allowed_edge[a] & available; s; s &= s - 1) {
        int b = __builtin_ctz(s), next[MAXN];
        spend(ending, count, need, a, b, next);
        if (meet_demands(ending, count, available & ~((1u << a) | (1u << b)), next)) return 1;
    }
    return 0;
}

/* Select a group of disjoint witnesses for one block in increasing order
 * of their lower endpoints. Other blocks can gain or lose from each edge. */
static int choose_merges(const Ending *ending, int count, uint32_t available,
                         const int *need, int first, int target) {
    if (need[target] <= 0) return meet_demands(ending, count, available, need);
    const Block *block = &ending->blocks[ending->chosen[target]];
    uint32_t remaining = available & block->support & ~((1u << first) - 1u);
    if (!can_merge(remaining, block->adjacent, need[target])) return 0;
    for (uint32_t left = remaining; left; left &= left - 1) {
        int a = __builtin_ctz(left);
        uint32_t eligible = block->adjacent[a];
        if (ending->enforce_forward) eligible &= ending->allowed_edge[a];
        for (uint32_t right = (left & (left - 1)) & eligible; right; right &= right - 1) {
            int b = __builtin_ctz(right);
            int next[MAXN];
            spend(ending, count, need, a, b, next);
            if (choose_merges(ending, count, available & ~((1u << a) | (1u << b)), next, a + 1, target))
                return 1;
        }
    }
    return 0;
}

static int meet_demands(const Ending *ending, int count, uint32_t available, const int *need) {
    if (ending->enforce_forward) {
        for (uint32_t required = ending->required & available; required; required &= required - 1) {
            int a = __builtin_ctz(required);
            uint32_t mates = ending->allowed_edge[a] & available;
            if (!mates) return 0;
            if (!(mates & (mates - 1))) {
                int b = __builtin_ctz(mates), next[MAXN];
                spend(ending, count, need, a, b, next);
                return meet_demands(ending, count, available & ~((1u << a) | mates), next);
            }
        }
    }
    int tightest = -1, slack = MAXN;
    for (int j = 0; j < count; j++) {
        if (need[j] <= 0) continue;
        const Block *block = &ending->blocks[ending->chosen[j]];
        int left = maxmatch(available & block->support, block->adjacent) - need[j];
        if (left < 0) return 0;
        if (left < slack) {
            slack = left;
            tightest = j;
        }
    }
    if (tightest < 0)
        return !ending->enforce_forward || cover_remaining(ending, count, available, need);
    return choose_merges(ending, count, available, need, 0, tightest);
}

static uint32_t fold(uint32_t ranks, uint32_t high) {
    return (ranks & ~high) | ((ranks & high) >> 1);
}

/* Count distinct last-layer blocks served by a wire's transported probes. */
static int forward_fits(uint32_t ranks, uint32_t upper, int wire, int limit) {
    uint32_t labels = fold(ranks, upper);
    if (limit == 1) return (labels & ~fold(1u << wire, upper)) == 0;
    return __builtin_popcount(labels) <= limit;
}

static int forward_edges(Ending *ending, int count) {
    uint32_t upper = 0;
    for (int j = 0; j < count; j++) {
        int block = ending->chosen[j];
        if (block & 1) upper |= 1u << (block / 2 + 1);
    }
    ending->required = 0;
    memset(ending->allowed_edge, 0, sizeof(ending->allowed_edge));
    for (int a = 0; a < n; a++) {
        if (!forward_fits(ending->ranks[a], upper, a, ending->forward_limit))
            ending->required |= 1u << a;
        for (int b = a + 1; b < n; b++) {
            if (forward_fits(ending->low[a][b], upper, a, ending->forward_limit)
                && forward_fits(ending->high[a][b], upper, b, ending->forward_limit)) {
                ending->allowed_edge[a] |= 1u << b;
                ending->allowed_edge[b] |= 1u << a;
            }
        }
        if ((ending->required & (1u << a)) && !ending->allowed_edge[a]) return 0;
    }
    return 1;
}

static void forward_init(Ending *ending, const Tok *tk) {
    memset(ending->ranks, 0, sizeof(ending->ranks));
    for (int k = 0; k < n; k++) {
        for (int a = 0; a < n; a++) {
            if (tk->T[k] & (1u << a)) ending->ranks[a] |= 1u << k;
        }
    }
    for (int a = 0; a < n; a++) {
        for (int b = a + 1; b < n; b++) {
            uint32_t lo = 0, hi = 0;
            for (int k = 0; k < n; k++) {
                if (((tk->s1[k][a] >> b) | (tk->s1[k][b] >> a)) & 1) lo |= 1u << k;
                if (((tk->s0[k][a] >> b) | (tk->s0[k][b] >> a)) & 1) hi |= 1u << k;
            }
            ending->low[a][b] = lo;
            ending->high[a][b] = hi;
        }
    }
}

static int joint_ending(Ending *ending, const Tok *tk, int rank, int count) {
    if (rank == n) {
        if (!even_signatures(ending, count) || (blockmode >= 3 && !enough_total_merges(ending, count)))
            return 0;
        if (blockmode < 4) return 1;
        int need[MAXN];
        for (int j = 0; j < count; j++) need[j] = ending->blocks[ending->chosen[j]].demand;
        ending->enforce_forward = 0;
        if (!meet_demands(ending, count, FULL, need)) return 0;
        if (blockmode == 4) return 1;
        if (!ending->forward_ready) {
            forward_init(ending, tk);
            ending->forward_ready = 1;
        }
        if (!forward_edges(ending, count)) return 0;
        ending->enforce_forward = 1;
        return meet_demands(ending, count, FULL, need);
    }
    for (int size = 1; size <= 2 && rank + size <= n; size++) {
        int block = 2 * rank + size - 1;
        if (!ending->allowed[block] || !ending->suffix[rank + size]) continue;
        int j = 0;
        while (j < count && blocks_compatible(ending, ending->chosen[j], block)) j++;
        if (j == count) {
            ending->chosen[count] = block;
            if (joint_ending(ending, tk, rank + size, count + 1)) return 1;
        }
    }
    return 0;
}

static int block_lookahead(const Tok *tk, int t) {
    int limit = 1 << (D - t - 2);
    Symmetric sym;
    sym.ready = 0;
    if (blockmode >= 2) {
        Ending ending;
        memset(ending.compatible, 0, sizeof(ending.compatible));
        ending.suffix[n] = 1;
        for (int k = n - 1; k >= 0; k--) {
            ending.allowed[2 * k] = final_block(k, 1) && ending.suffix[k + 1]
                && block_merges(tk, k, 1, limit, &ending.blocks[2 * k], &sym);
            ending.allowed[2 * k + 1] = k + 1 < n && final_block(k, 2) && ending.suffix[k + 2]
                && block_merges(tk, k, 2, 2 * limit, &ending.blocks[2 * k + 1], &sym);
            ending.suffix[k] = ending.allowed[2 * k] || ending.allowed[2 * k + 1];
        }
        if (!ending.suffix[0]) return 0;
        ending.forward_ready = 0;
        ending.forward_limit = limit;
        return joint_ending(&ending, tk, 0, 0);
    }
    Block block;
    int current = 1, previous = 0;
    for (int k = 0; k < n; k++) {
        int next = final_block(k, 1) && current && block_merges(tk, k, 1, limit, &block, &sym);
        if (!next && k && final_block(k - 1, 2) && previous)
            next = block_merges(tk, k - 1, 2, 2 * limit, &block, &sym);
        if (!next && !current) return 0;
        previous = current;
        current = next;
    }
    return current;
}

static int match_prune(const Tok *tk, int t) {
    int steps = (D - 2) - t;                      /* layers until the cone layer */
    if (steps < 1) return 0;
    int lim = 4 << (steps - 1);                   /* allowed after the next layer */
    for (int k = 0; k < n; k++) {
        if (!(OUTMASK >> k & 1)) continue;
        uint32_t T = tk->T[k]; int sz = __builtin_popcount(T);
        if (sz <= lim) continue;                  /* within the limit even without merges */
        uint32_t adj[MAXN];
        for (uint32_t a = T; a; a &= a - 1) { int u = __builtin_ctz(a); adj[u] = 0;
            for (uint32_t b = T; b; b &= b - 1) { int v = __builtin_ctz(b); if (v == u) continue;
                int c = u < v ? u : v, j = u < v ? v : u;
                int s0x = ((tk->s0[k][c] >> j) | (tk->s0[k][j] >> c)) & 1;
                int s1x = ((tk->s1[k][c] >> j) | (tk->s1[k][j] >> c)) & 1;
                if (!(s0x && s1x)) adj[u] |= 1u << v; } }
        if (sz - maxmatch(T, adj) > lim) return 1;
    }
    return 0;
}

static void search(int t, const word *X, Tok *tk) {
    if (t >= D || stopped) return;
    if (blockmode && t >= D - 4 && t <= D - 2 && !block_lookahead(tk, t)) {
        pruned_block[t]++;
        return;
    }
    if (screen_layer && t >= screen_layer) {
        screen_survivors++;
        return;
    }
    if (matchmode && match_prune(tk, t)) { pruned_match[t]++; return; }
    set_nonredundant(X, tk);
    Layer L;
    L.m = 0;
    uint32_t U[MAXN] = {0}, stable[MAXN] = {0};
    if (idlemode && t + 1 <= D - 2 && !(first_mode && t + 1 == first_layer))
        stable_comparators(X, tk, stable);
    rec(t, X, tk, &L, 0, U, stable, 0, 0);
}

static int read_component_clauses(int prefix_depth) {
    int clauses;
    if (prefix_depth != D - 5 || scanf("%d", &clauses) != 1 || clauses < 0 || clauses > 64)
        return 0;
    component_all = 0;
    component_rejected = 0;
    memset(component_edges, 0, sizeof component_edges);
    for (int q = 0; q < clauses; q++) {
        int edges;
        if (scanf("%d", &edges) != 1 || edges < 1 || edges > n * (n - 1) / 2) return 0;
        uint64_t bit = UINT64_C(1) << q;
        component_all |= bit;
        for (int j = 0; j < edges; j++) {
            int a, b;
            if (scanf("%d%d", &a, &b) != 2 || a < 0 || a >= b || b >= n) return 0;
            component_edges[a][b] |= bit;
        }
    }
    for (uint32_t mask = 1; mask <= FULL; mask++) {
        uint32_t rest = mask & (mask - 1);
        int a = __builtin_ctz(mask);
        uint64_t possible = component_possible[rest];
        for (uint32_t wires = rest; wires; wires &= wires - 1)
            possible |= component_edges[a][__builtin_ctz(wires)];
        component_possible[mask] = possible;
    }
    return 1;
}

int main(int argc, char **argv) {
    maxnodes = argc > 1 ? atoll(argv[1]) : 0;
    { const char *value = getenv("TOK_FIRST"); first_mode = value && value[0] == '1'; }
    { const char *value = getenv("TOK_PROJECTED"); projected_mode = value && value[0] == '1'; }
    { const char *value = getenv("TOK_COMPONENT"); component_mode = value && value[0] == '1'; }
    { const char *mm = getenv("TOK_MATCH"); matchmode = mm && mm[0] == '1'; }
    { const char *mode = getenv("TOK_IDLE"); idlemode = mode && mode[0] == '1'; }
    { const char *mode = getenv("TOK_BLOCK"); blockmode = mode ? atoi(mode) : 0; }
    { const char *cut = getenv("TOK_SCREEN_LAYER"); screen_layer = cut ? atoi(cut) : 0; }
    if (argc > 2) OUTMASK = (uint32_t)strtoul(argv[2], 0, 16);
    if (argc > 3) POS = atoi(argv[3]);
    int P;
    if (scanf("%d %d %d", &n, &D, &P) != 3) return 1;
    if (first_mode && (n > 11 || maxnodes || screen_layer)) return 1;
    NW = (1 << n) / 64;
    if (NW < 1) NW = 1;
    FULL = (n == 32) ? 0xffffffffu : ((1u << n) - 1);
    for (int t = 0; t <= D; t++) {
        int r = D - t;
        bound[t] = r >= 5 ? n : (1 << r);
        if (bound[t] > n) bound[t] = n;
        for (int k = 0; k < n; k++) {
            int w = r == 0 ? 0 : r == 1 ? 1 : r == 2 ? 4 : n;
            uint32_t m = 0;
            for (int c = 0; c < n; c++)
                if (c >= k - w && c <= k + w) m |= 1u << c;
            allowed[t][k] = POS ? m : FULL;
        }
    }
    for (int t = 0; t <= D; t++)
        for (int k = 0; k < n; k++)
            if (!(OUTMASK >> k & 1)) allowed[t][k] = FULL;
#ifdef TOK_FIXED_ENDING
    const char *ending = getenv("TOK_FINAL_MASK");
    if (ending) {
        if (n < 1 || n > MAXN || D < 1 || D > MAXD) return 1;
        char *end;
        unsigned long mask = strtoul(ending, &end, 10);
        if (end == ending || *end || mask >> (n - 1) || (mask & (mask << 1))) return 1;
        fixed_ending = 1;
        final_edges = (uint32_t)mask;
        for (int k = 0; k < n; k++) {
            allowed[D - 1][k] = 1u << k;
            if (k && (final_edges >> (k - 1) & 1)) allowed[D - 1][k] |= 1u << (k - 1);
            if (k + 1 < n && (final_edges >> k & 1)) allowed[D - 1][k] |= 1u << (k + 1);
        }
    }
#endif
    for (int idx = 0; idx < P; idx++) {
        int p;
        if (scanf("%d", &p) != 1) return 1;
        if (first_mode && p != D - 5 && p != D - 6) return 1;
        word X[1024];
        memset(X, 0, sizeof X);
        for (uint32_t s = 0; s < (1u << n); s++) X[s >> 6] |= 1ull << (s & 63);
        const char *se = getenv("TOK_STATIC"); int stat = se && se[0] == '1';
        int ra[64], rb[64], nr = 0;
        for (int l = 0; l < p; l++) {
            Layer L;
            if (scanf("%d", &L.m) != 1) return 1;
            for (int c = 0; c < L.m; c++) {
                if (scanf("%d %d", &L.a[c], &L.b[c]) != 2) return 1;
                ra[nr] = L.a[c]; rb[nr] = L.b[c]; nr++;
            }
            if (!stat) {
                word Y[1024];
                apply_layer(X, Y, &L);
                memcpy(X, Y, NW * sizeof(word));
            }
        }
        if (component_mode && !read_component_clauses(p)) return 1;
        if (stat) {
            memset(X, 0, sizeof X);
            for (uint32_t s = 0; s < (1u << n); s++) {
                int ok = 1;
                for (int r = 0; r < nr && ok; r++) if ((s >> ra[r] & 1) && !(s >> rb[r] & 1)) ok = 0;
                if (ok) X[s >> 6] |= 1ull << (s & 63);
            }
        }
        memset(nodes, 0, sizeof nodes);
        found = stopped = 0;
        first_layer = p + 1;
        first_count = 0;
        screen_survivors = 0;
        projected_rejected = 0;
        total = 0;
        Tok tk;
        tokens(X, &tk);
        search(p, X, &tk);
        printf("%d", idx);
        for (int t = p + 1; t <= D; t++) printf(" %lld", nodes[t]);
        printf(" %s", (found || first_count) ? "FOUND" : stopped ? "LIMIT" : screen_survivors ? "SURVIVOR" : "none");
        if (screen_layer) printf(" cut %lld", screen_survivors);
        if (matchmode) { printf(" pruned"); for (int t = p; t < D; t++) printf(" %ld", pruned_match[t]); memset(pruned_match, 0, sizeof pruned_match); }
        if (blockmode) { printf(" blocks"); for (int t = p; t < D; t++) printf(" %ld", pruned_block[t]); memset(pruned_block, 0, sizeof pruned_block); }
        if (component_mode) printf(" components %lld", component_rejected);
        if (projected_mode) printf(" projected %lld", projected_rejected);
        printf("\n");
        fflush(stdout);
    }
    return 0;
}
