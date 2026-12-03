/* Search for cut-image inclusions. The Python replay checks each returned
 * map on the actual binary states before using it as a proof step. */
#include <stdint.h>
#include <string.h>

#define WIDTH 14
#define STATES (1 << WIDTH)

typedef struct {
    uint16_t rank[WIDTH + 1];
    uint16_t ones[WIDTH][WIDTH + 1];
} Profile;

void diamond_profile(const uint16_t *image, int size, Profile *profile) {
    memset(profile, 0, sizeof *profile);
    for (int i = 0; i < size; i++) {
        unsigned mask = image[i];
        int rank = __builtin_popcount(mask);
        profile->rank[rank]++;
        while (mask) {
            profile->ones[__builtin_ctz(mask)][rank]++;
            mask &= mask - 1;
        }
    }
}

typedef struct {
    int width, na, nb, budget;
    const uint16_t *a, *b;
    uint16_t domain[WIDTH], *arows, *brows;
    int order[WIDTH], *permutation;
    int *groups, *counts;
} Embedding;

/* Refine the weight classes by the bits on each assigned wire. For inclusion,
 * every class among source states must fit its corresponding target class. */
static int refine(Embedding *e, int depth, unsigned used) {
    int a = e->order[depth];
    unsigned choices = e->domain[a] & ~used;
    /* Negative budgets request a complete permutation search. */
    if (!choices || e->budget == 0) return 0;
    if (e->budget > 0) --e->budget;
    if (depth + 1 == e->width) {
        /* Weight and all the other bits already determine the last bit. */
        e->permutation[a] = __builtin_ctz(choices);
        return 1;
    }
    const uint16_t *previous_a = e->arows + depth * e->na;
    const uint16_t *previous_b = e->brows + depth * e->nb;
    uint16_t *next_a = e->arows + (depth + 1) * e->na;
    uint16_t *next_b = e->brows + (depth + 1) * e->nb;
    for (; choices; choices &= choices - 1) {
        int b = __builtin_ctz(choices);
        int count = 0;
        for (int i = 0; i < 2 * (e->nb + WIDTH + 1); i++) e->groups[i] = -1;
        for (int j = 0; j < e->nb; j++) {
            int key = 2 * previous_b[j] + ((e->b[j] >> b) & 1);
            int group = e->groups[key];
            if (group < 0) {
                group = e->groups[key] = count++;
                e->counts[group] = 0;
            }
            next_b[j] = (uint16_t)group;
            e->counts[group]++;
        }
        int i = 0;
        for (; i < e->na; i++) {
            int key = 2 * previous_a[i] + ((e->a[i] >> a) & 1);
            int group = e->groups[key];
            if (group < 0 || --e->counts[group] < 0) break;
            next_a[i] = (uint16_t)group;
        }
        if (i == e->na && refine(e, depth + 1, used | (1u << b))) {
            e->permutation[a] = b;
            return 1;
        }
        if (e->budget == 0) break;
    }
    return 0;
}

static int domains(int width, const Profile *a, const Profile *b, uint16_t *domain) {
    int extra[WIDTH + 1], ranks[WIDTH + 1];
    for (int i = 0; i <= width; i++) {
        int rank = width / 2 + (i & 1 ? (i + 1) / 2 : -i / 2);
        ranks[i] = rank;
        extra[rank] = b->rank[rank] - a->rank[rank];
        if (extra[rank] < 0) return 0;
    }
    unsigned all = 0;
    for (int i = 0; i < width; i++) {
        unsigned possible = 0;
        for (int j = 0; j < width; j++) {
            int k = 0;
            for (; k <= width; k++) {
                int rank = ranks[k];
                int diff = b->ones[j][rank] - a->ones[i][rank];
                if (diff < 0 || diff > extra[rank]) break;
            }
            if (k > width) possible |= 1u << j;
        }
        if (!possible) return 0;
        domain[i] = (uint16_t)possible;
        all |= possible;
    }
    return all == (1u << width) - 1;
}

static int try_embed(int width, int na, const uint16_t *a, const Profile *pa,
                     int nb, const uint16_t *b, const Profile *pb,
                     int budget, int *permutation) {
    Embedding e;
    if (na > nb || !domains(width, pa, pb, e.domain)) return 0;
    uint16_t arows[width * na], brows[width * nb];
    int groups[2 * (nb + WIDTH + 1)], counts[nb];
    e.width = width;
    e.na = na;
    e.nb = nb;
    e.a = a;
    e.b = b;
    e.budget = budget;
    e.permutation = permutation;
    e.arows = arows;
    e.brows = brows;
    e.groups = groups;
    e.counts = counts;
    for (int i = 0; i < width; i++) {
        int j = i;
        int size = __builtin_popcount(e.domain[i]);
        while (j && __builtin_popcount(e.domain[e.order[j - 1]]) > size) {
            e.order[j] = e.order[j - 1];
            j--;
        }
        e.order[j] = i;
    }
    for (int i = 0; i < na; i++) arows[i] = __builtin_popcount(a[i]);
    for (int i = 0; i < nb; i++) brows[i] = __builtin_popcount(b[i]);
    return refine(&e, 0, 0);
}

static int find_image(int width, int size, const uint16_t *target, const Profile *profile,
                      int count, const int *offsets, const Profile *profiles,
                      const uint16_t *words, int budget, int *permutation) {
    for (int i = 0; i < count; i++) {
        if (try_embed(width, offsets[i + 1] - offsets[i], words + offsets[i], profiles + i,
                      size, target, profile, budget, permutation))
            return i;
    }
    return -1;
}

int diamond_inclusion(int width, int ordered, int allow_equal, int size, const uint16_t *target, int count,
                      const int *offsets,
                      const Profile *profiles, const uint16_t *words, int budget, int *permutation) {
    Profile profile;
    diamond_profile(target, size, &profile);
    for (int i = 0; i < count; i++) {
        int length = offsets[i + 1] - offsets[i];
        if (length > size || (length == size && !allow_equal)) {
            if (ordered) break;
            continue;
        }
        if (try_embed(width, length, words + offsets[i], profiles + i,
                      size, target, &profile, budget, permutation))
            return i;
    }
    return -1;
}

static unsigned project(unsigned input, unsigned real) {
    unsigned result = 0;
    for (unsigned bit = 1; real; bit <<= 1) {
        unsigned next = real & -real;
        if (input & next) result |= bit;
        real ^= next;
    }
    return result;
}

int diamond_signed_slice(int ambient, int width, int size, const uint16_t *target, int count,
                         const int *offsets, const Profile *profiles, const uint16_t *words,
                         int minimum, int budget, int *witness) {
    unsigned limit = 1u << ambient;
    uint16_t bins[STATES] = {0}, slice[size];
    for (unsigned real = 1; real < limit; real++) {
        if (__builtin_popcount(real) != width) continue;
        unsigned fixed = (limit - 1) ^ real;
        for (int i = 0; i < size; i++) bins[target[i] & fixed]++;
        for (int i = 0; i < size; i++) {
            unsigned sign = target[i] & fixed;
            if (bins[sign] < minimum) continue;
            bins[sign] = 0;
            int length = 0;
            for (int j = 0; j < size; j++)
                if ((target[j] & fixed) == sign)
                    slice[length++] = (uint16_t)project(target[j], real);
            Profile profile;
            diamond_profile(slice, length, &profile);
            int match = find_image(width, length, slice, &profile, count, offsets, profiles,
                                   words, budget, witness + 2);
            if (match < 0) continue;
            witness[0] = (int)real;
            witness[1] = (int)sign;
            return match;
        }
        for (int i = 0; i < size; i++) bins[target[i] & fixed] = 0;
    }
    return -1;
}
