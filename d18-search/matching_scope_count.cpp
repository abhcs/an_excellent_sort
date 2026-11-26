// Count ambient matchings consistent with allowed projections on several edge sets.
#include <array>
#include <cstdint>
#include <iostream>
#include <unordered_set>
#include <vector>

namespace {
constexpr int width = 18;
constexpr int max_views = 12;
using Mask = std::uint64_t;
using Patterns = std::array<Mask, max_views>;

struct View {
    std::array<std::unordered_set<Mask>, width + 1> partial;
};

std::vector<View> views;
std::array<std::array<Patterns, width>, width> edge_bits{};
std::array<unsigned, width> neighbours{};

std::uint64_t count(int first, unsigned occupied, const Patterns& patterns) {
    for (int j = 0; j < static_cast<int>(views.size()); ++j) {
        if (!views[j].partial[first].count(patterns[j])) return 0;
    }
    if (first == width) return 1;

    // Only edges to larger endpoints are stored. Skipping first leaves it
    // idle, or it already has a mate selected at an earlier endpoint.
    auto total = count(first + 1, occupied, patterns);
    const auto bit = 1u << first;
    if (occupied & bit) return total;
    for (auto mates = neighbours[first] & ~occupied; mates; mates &= mates - 1) {
        const int mate = __builtin_ctz(mates);
        auto next = patterns;
        for (int j = 0; j < static_cast<int>(views.size()); ++j) {
            next[j] |= edge_bits[first][mate][j];
        }
        total += count(first + 1, occupied | (1u << mate), next);
    }
    return total;
}
}

int main() {
    int edge_count, view_count;
    if (!(std::cin >> edge_count >> view_count) || view_count < 0 || view_count > max_views)
        return 1;
    for (int k = 0, a, b; k < edge_count; ++k) {
        if (!(std::cin >> a >> b) || a < 0 || a >= b || b >= width) return 1;
        neighbours[a] |= 1u << b;
    }
    views.resize(view_count);
    for (int j = 0; j < view_count; ++j) {
        int size, choices;
        if (!(std::cin >> size >> choices) || size < 0 || size > 63 || choices < 0) return 1;
        std::array<Mask, width + 1> scope{};
        for (int k = 0, a, b; k < size; ++k) {
            if (!(std::cin >> a >> b) || a < 0 || a >= b || b >= width) return 1;
            const auto bit = Mask(1) << k;
            edge_bits[a][b][j] = bit;
            scope[a + 1] |= bit;
        }
        // At recursion level i, the presence of every edge whose smaller
        // endpoint is less than i has been decided.
        for (int i = 1; i <= width; ++i) scope[i] |= scope[i - 1];
        for (int k = 0; k < choices; ++k) {
            Mask edges;
            if (!(std::cin >> edges) || (edges & ~scope[width])) return 1;
            for (int i = 0; i <= width; ++i) views[j].partial[i].insert(edges & scope[i]);
        }
    }
    std::cout << count(0, 0, Patterns{}) << '\n';
}
