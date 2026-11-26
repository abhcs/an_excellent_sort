// Decide many common-matching problems using a shared atlas of narrow catalogues.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

namespace {
constexpr int width = 18;
constexpr int narrow = 9;
constexpr int max_views = 32;
using Mask = std::uint64_t;
using Wires = std::uint32_t;
using Choices = std::array<Mask, max_views>;
using Domain = std::unordered_set<Mask>;

std::vector<std::pair<int, int>> edges;

struct Catalogue {
    Mask scope = 0;
    Mask possible = 0;
    Wires mandatory = (1u << narrow) - 1;
    std::vector<Mask> matches;
    std::unordered_map<Mask, Domain> projections;

    const Domain* project(Mask decided) {
        auto [it, inserted] = projections.try_emplace(decided);
        if (inserted) {
            for (Mask matching : matches) it->second.insert(matching & decided);
        }
        return &it->second;
    }
};

struct View {
    Catalogue* catalogue;
    std::array<int, narrow> destination;
};

struct Screen {
    int size;
    std::array<std::array<Choices, width>, width> lifts{};
    std::array<std::array<const Domain*, max_views>, width + 1> allowed{};
    std::array<std::vector<int>, width> mates;

    bool compatible(int first, Wires occupied, const Choices& prefix) const {
        for (int j = 0; j < size; ++j) {
            if (!allowed[first][j]->count(prefix[j])) return false;
        }
        if (first == width) return true;
        if (!(occupied >> first & 1)) {
            for (int mate : mates[first]) {
                if (occupied >> mate & 1) continue;
                auto next = prefix;
                for (int j = 0; j < size; ++j) next[j] |= lifts[first][mate][j];
                if (compatible(first + 1, occupied | (1u << mate), next)) return true;
            }
        }
        return compatible(first + 1, occupied, prefix);
    }
};

bool common_matching(const std::vector<View>& views) {
    std::array<Wires, width> can{}, blocked{};
    std::array<int, width> occurrences{};
    Wires required = 0;
    for (const auto& [catalogue, dest] : views) {
        std::array<Wires, narrow> possible_mates{};
        for (int k = 0; k < static_cast<int>(edges.size()); ++k) {
            if (!(catalogue->scope >> k & 1)) continue;
            const auto [a, b] = edges[k];
            if (catalogue->possible >> k & 1) {
                possible_mates[a] |= 1u << dest[b];
                possible_mates[b] |= 1u << dest[a];
            } else {
                blocked[dest[a]] |= 1u << dest[b];
                blocked[dest[b]] |= 1u << dest[a];
            }
        }
        for (int i = 0; i < narrow; ++i) {
            ++occurrences[dest[i]];
            can[dest[i]] |= possible_mates[i];
            if (catalogue->mandatory >> i & 1) {
                required |= 1u << dest[i];
                blocked[dest[i]] |= ~possible_mates[i];
            }
        }
    }

    std::array<Wires, width> adjacency{};
    std::array<int, width> order{}, position{};
    for (int a = 0; a < width; ++a) {
        for (int b = a + 1; b < width; ++b) {
            if ((can[a] >> b & 1) && !(blocked[a] >> b & 1) && !(blocked[b] >> a & 1)) {
                adjacency[a] |= 1u << b;
                adjacency[b] |= 1u << a;
            }
        }
    }
    for (int v = 0; v < width; ++v) {
        if ((required >> v & 1) && !adjacency[v]) return false;
    }

    std::iota(order.begin(), order.end(), 0);
    const auto priority = [&](int v) {
        return std::tuple(!(required >> v & 1), __builtin_popcount(adjacency[v]), -occurrences[v], v);
    };
    std::sort(order.begin(), order.end(), [&](int a, int b) { return priority(a) < priority(b); });
    for (int i = 0; i < width; ++i) position[order[i]] = i;

    Screen screen{};
    screen.size = static_cast<int>(views.size());
    for (int j = 0; j < screen.size; ++j) {
        const auto& [catalogue, dest] = views[j];
        std::array<Mask, width + 1> decides{};
        for (int k = 0; k < static_cast<int>(edges.size()); ++k) {
            if (!(catalogue->scope >> k & 1)) continue;
            const auto [a, b] = edges[k];
            auto [x, y] = std::minmax(position[dest[a]], position[dest[b]]);
            const auto bit = Mask(1) << k;
            screen.lifts[x][y][j] = bit;
            decides[x + 1] |= bit;
        }
        for (int i = 0; i <= width; ++i) {
            if (i) decides[i] |= decides[i - 1];
            screen.allowed[i][j] = catalogue->project(decides[i]);
        }
    }
    for (int a = 0; a < width; ++a) {
        for (int b = a + 1; b < width; ++b) {
            if (adjacency[order[a]] >> order[b] & 1) screen.mates[a].push_back(b);
        }
    }
    return screen.compatible(0, 0, Choices{});
}
}

int main() {
    for (int a = 0; a < narrow; ++a) {
        for (int b = a + 1; b < narrow; ++b) edges.emplace_back(a, b);
    }
    int count;
    if (!(std::cin >> count) || count <= 0) return 1;
    std::vector<Catalogue> atlas(count);
    for (auto& catalogue : atlas) {
        int size;
        if (!(std::cin >> catalogue.scope >> size) || size <= 0 || catalogue.scope >> edges.size()) return 1;
        catalogue.matches.resize(size);
        for (auto& matching : catalogue.matches) {
            if (!(std::cin >> matching) || (matching & ~catalogue.scope)) return 1;
            catalogue.possible |= matching;
            Wires used = 0;
            for (int k = 0; k < static_cast<int>(edges.size()); ++k) {
                if (!(matching >> k & 1)) continue;
                const auto [a, b] = edges[k];
                const Wires pair = (1u << a) | (1u << b);
                if (used & pair) return 1;
                used |= pair;
            }
            catalogue.mandatory &= used;
        }
    }
    int id, size;
    while (std::cin >> id >> size) {
        if (size <= 0 || size > max_views) return 1;
        std::vector<View> views(size);
        for (auto& view : views) {
            int ref;
            if (!(std::cin >> ref) || ref < 0 || ref >= count) return 1;
            view.catalogue = &atlas[ref];
            Wires used = 0;
            for (int& v : view.destination) {
                if (!(std::cin >> v) || v < 0 || v >= width || (used >> v & 1)) return 1;
                used |= 1u << v;
            }
        }
        std::cout << id << ' ' << common_matching(views) << '\n';
    }
    return std::cin.eof() ? 0 : 1;
}
