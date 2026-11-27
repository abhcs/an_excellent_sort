#include <array>
#include <bitset>
#include <cstdint>
#include <iostream>
#include <limits>
#include <unordered_map>
#include <utility>
#include <vector>

namespace {
constexpr unsigned width = 18;
constexpr unsigned narrow = 9;
constexpr unsigned edge_count = width * (width - 1) / 2;
constexpr unsigned narrow_edges = narrow * (narrow - 1) / 2;
constexpr unsigned full = (1u << width) - 1;
using Mask = std::uint64_t;
using Edges = std::bitset<edge_count>;
using Edge = std::pair<unsigned, unsigned>;

template <unsigned n> auto ordered_pairs() {
    std::array<Edge, n * (n - 1) / 2> result{};
    unsigned index = 0;
    for (unsigned a = 0; a < n; ++a)
        for (unsigned b = a + 1; b < n; ++b) result[index++] = {a, b};
    return result;
}

const auto edges = ordered_pairs<width>();
const auto small_edges = ordered_pairs<narrow>();

struct Catalogue {
    std::array<unsigned, narrow> mates{};
    std::vector<Edge> absent;
    unsigned required = (1u << narrow) - 1;
};

struct Projection {
    unsigned reference;
    std::array<unsigned, narrow> order;
};

struct Effect {
    Mask bit = 0;
    int first = -1;
    int second = -1;
};

struct Slice {
    unsigned pairs;
    std::array<unsigned, narrow> real;
    std::array<Effect, edge_count> effects{};
};

using Projections = std::array<std::unordered_map<Mask, Projection>, narrow / 2 + 1>;

bool has_compulsory_mates(const std::vector<Catalogue>& atlas, const Projections& projections,
                          const std::vector<Slice>& slices, const std::vector<unsigned>& fourth) {
    unsigned used = 0;
    for (unsigned edge : fourth) {
        auto [a, b] = edges[edge];
        used |= (1u << a) | (1u << b);
    }
    std::array<unsigned, width> available{};
    for (unsigned wire = 0; wire < width; ++wire) {
        const unsigned neighbours = used >> wire & 1 ? full : used;
        available[wire] = neighbours & ~(1u << wire);
    }
    unsigned required = 0;
    for (const Slice& slice : slices) {
        auto route = slice.real;
        Mask second = 0;
        for (unsigned edge : fourth) {
            const auto& [bit, a, b] = slice.effects[edge];
            second |= bit;
            if (b >= static_cast<int>(width)) route[a] = b - width;
            else if (a >= 0) std::swap(route[a], route[b]);
        }
        const auto& options = projections[slice.pairs];
        const auto found = options.find(second);
        if (found == options.end()) continue;
        const auto& projection = found->second;
        const auto& catalogue = atlas[projection.reference];
        std::array<unsigned, narrow> destination{};
        for (unsigned i = 0; i < narrow; ++i) destination[i] = route[projection.order[i]];
        for (auto [a, b] : catalogue.absent) {
            const unsigned u = destination[a], v = destination[b];
            available[u] &= ~(1u << v);
            available[v] &= ~(1u << u);
        }
        for (unsigned rest = catalogue.required; rest; rest &= rest - 1) {
            const unsigned a = __builtin_ctz(rest), u = destination[a];
            unsigned possible = 0;
            for (unsigned mates = catalogue.mates[a]; mates; mates &= mates - 1)
                possible |= 1u << destination[__builtin_ctz(mates)];
            for (unsigned removed = available[u] & ~possible; removed; removed &= removed - 1)
                available[__builtin_ctz(removed)] &= ~(1u << u);
            available[u] &= possible;
            required |= 1u << u;
        }
        for (unsigned rest = required; rest; rest &= rest - 1)
            if (!available[__builtin_ctz(rest)]) return false;
    }
    return true;
}

struct Scope {
    Edges edges;
    unsigned minimum;
};

struct Fourths {
    const std::vector<Catalogue>& atlas;
    const Projections& projections;
    const std::vector<Slice>& slices;
    const std::vector<Scope>& scopes;
    std::array<Edges, edge_count> conflicts{};
    std::vector<unsigned> chosen;
    std::uint64_t count = 0;

    Fourths(const std::vector<Catalogue>& catalogues, const Projections& labels,
            const std::vector<Slice>& views, const std::vector<Scope>& bounds)
        : atlas(catalogues), projections(labels), slices(views), scopes(bounds) {
        std::array<Edges, width> incident{};
        for (unsigned edge = 0; edge < edges.size(); ++edge) {
            const auto [a, b] = edges[edge];
            incident[a].set(edge);
            incident[b].set(edge);
        }
        for (unsigned edge = 0; edge < edges.size(); ++edge) {
            const auto [a, b] = edges[edge];
            conflicts[edge] = incident[a] | incident[b];
        }
    }

    void report() {
        ++count;
        if (!has_compulsory_mates(atlas, projections, slices, chosen)) return;
        std::cout << 'm';
        for (unsigned edge : chosen) std::cout << ' ' << edge;
        std::cout << '\n';
    }

    void extend(Edges remaining) {
        if (!chosen.empty()) report();
        for (unsigned edge = 0; edge < edges.size(); ++edge) {
            if (!remaining[edge]) continue;
            remaining.reset(edge);
            chosen.push_back(edge);
            extend(remaining & ~conflicts[edge]);
            chosen.pop_back();
        }
    }

    void visit(Edges remaining, Edges selected) {
        Edges branch;
        unsigned best_count = std::numeric_limits<unsigned>::max(), best_needed = 1;
        for (const auto& scope : scopes) {
            const auto taken = (selected & scope.edges).count();
            if (taken >= scope.minimum) continue;
            const unsigned needed = scope.minimum - taken;
            if (needed > width / 2 - chosen.size()) return;
            const Edges choices = remaining & scope.edges;
            const unsigned options = choices.count();
            if (options < needed) return;
            if (std::uint64_t(options) * best_needed < std::uint64_t(best_count) * needed) {
                branch = choices;
                best_count = options;
                best_needed = needed;
            }
        }
        if (branch.none()) {
            extend(remaining);
            return;
        }
        // Any completion must add an edge from the unmet scope.
        // Partition those completions by their first such edge.
        for (unsigned edge = 0; edge < edges.size(); ++edge) {
            if (!branch[edge]) continue;
            remaining.reset(edge);
            auto next = selected;
            next.set(edge);
            chosen.push_back(edge);
            visit(remaining & ~conflicts[edge], next);
            chosen.pop_back();
        }
    }
};

bool read_catalogue(Catalogue& catalogue) {
    Mask scope;
    unsigned count;
    if (!(std::cin >> scope >> count) || !count || scope >> narrow_edges) return false;
    Mask possible = 0;
    for (unsigned i = 0; i < count; ++i) {
        Mask row;
        if (!(std::cin >> row) || (row & ~scope)) return false;
        possible |= row;
        unsigned occupied = 0;
        for (Mask rest = row; rest; rest &= rest - 1) {
            auto [a, b] = small_edges[__builtin_ctzll(rest)];
            const unsigned wires = (1u << a) | (1u << b);
            if (occupied & wires) return false;
            occupied |= wires;
        }
        catalogue.required &= occupied;
    }
    for (Mask rest = scope; rest; rest &= rest - 1) {
        const unsigned index = __builtin_ctzll(rest);
        const auto [a, b] = small_edges[index];
        if (possible >> index & 1) {
            catalogue.mates[a] |= 1u << b;
            catalogue.mates[b] |= 1u << a;
        } else {
            catalogue.absent.push_back({a, b});
        }
    }
    return true;
}

bool read_permutation(std::array<unsigned, narrow>& order, unsigned limit) {
    unsigned wires = 0;
    for (unsigned& wire : order) {
        if (!(std::cin >> wire) || wire >= limit || (wires >> wire & 1)) return false;
        wires |= 1u << wire;
    }
    return true;
}

bool read_slice(Slice& slice) {
    if (!(std::cin >> slice.pairs) || slice.pairs > narrow / 2 || !read_permutation(slice.real, width))
        return false;
    unsigned count;
    if (!(std::cin >> count) || count > edge_count) return false;
    for (unsigned i = 0; i < count; ++i) {
        unsigned edge;
        Effect effect;
        if (!(std::cin >> edge >> effect.bit >> effect.first >> effect.second)
            || edge >= edge_count || effect.bit >> narrow_edges)
            return false;
        if (effect.first == -1) {
            if (effect.second != -1) return false;
        } else if (effect.first < 0 || effect.first >= static_cast<int>(narrow)
                   || effect.second < 0 || (effect.second >= static_cast<int>(narrow)
                   && (effect.second < static_cast<int>(width) || effect.second >= static_cast<int>(2 * width)))) {
            return false;
        }
        slice.effects[edge] = effect;
    }
    return true;
}
}

int main() {
    std::ios::sync_with_stdio(false);
    unsigned count;
    if (!(std::cin >> count) || !count) return 1;
    std::vector<Catalogue> atlas(count);
    for (auto& catalogue : atlas)
        if (!read_catalogue(catalogue)) return 1;
    Projections projections;
    if (!(std::cin >> count)) return 1;
    for (unsigned i = 0; i < count; ++i) {
        unsigned pairs;
        Mask second;
        Projection projection;
        if (!(std::cin >> pairs >> second >> projection.reference)
            || pairs >= projections.size() || second >> narrow_edges || projection.reference >= atlas.size()
            || !read_permutation(projection.order, narrow)
            || !projections[pairs].emplace(second, projection).second)
            return 1;
    }
    if (!(std::cin >> count)) return 1;
    std::vector<Slice> slices(count);
    for (auto& slice : slices)
        if (!read_slice(slice)) return 1;
    Edges available;
    unsigned edge;
    if (!(std::cin >> count) || count > edge_count) return 1;
    for (unsigned i = 0; i < count; ++i) {
        if (!(std::cin >> edge) || edge >= edge_count) return 1;
        available.set(edge);
    }
    if (!(std::cin >> count)) return 1;
    std::vector<Scope> scopes(count);
    for (auto& scope : scopes) {
        unsigned size;
        if (!(std::cin >> size >> scope.minimum) || size > edge_count || !scope.minimum) return 1;
        for (unsigned i = 0; i < size; ++i) {
            if (!(std::cin >> edge) || edge >= edge_count || !available[edge]) return 1;
            scope.edges.set(edge);
        }
    }
    Fourths fourths(atlas, projections, slices, scopes);
    fourths.visit(available, {});
    std::cout << "c " << fourths.count << '\n';
}
