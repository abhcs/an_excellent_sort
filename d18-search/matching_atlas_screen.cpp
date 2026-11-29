// Decide many common-matching problems using a shared atlas of narrow catalogues.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <string_view>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <vector>

#include "matching_catalogue_join.hpp"

namespace {
using namespace matching_catalogue;
constexpr int max_views = 32;
using Choices = std::array<Mask, max_views>;
using Domain = std::unordered_set<Mask>;

const auto& edges = narrow_pairs;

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

struct Screen {
    int size, id;
    bool enumerate;
    std::uint64_t solutions = 0;
    std::array<int, width> order;
    std::vector<std::pair<int, int>> selected;
    std::array<std::array<Choices, width>, width> lifts{};
    std::array<std::array<const Domain*, max_views>, width + 1> allowed{};
    std::array<std::vector<int>, width> mates;

    bool search(int first, Wires occupied, const Choices& prefix) {
        for (int j = 0; j < size; ++j) {
            if (!allowed[first][j]->count(prefix[j])) return false;
        }
        if (first == width) {
            if (!enumerate) return true;
            ++solutions;
            std::cout << "m " << id << ' ' << selected.size();
            for (auto [a, b] : selected) std::cout << ' ' << a << ' ' << b;
            std::cout << '\n';
            return false;
        }
        if (!(occupied >> first & 1)) {
            for (int mate : mates[first]) {
                if (occupied >> mate & 1) continue;
                auto next = prefix;
                for (int j = 0; j < size; ++j) next[j] |= lifts[first][mate][j];
                if (enumerate) selected.push_back(std::minmax(order[first], order[mate]));
                const bool stop = search(first + 1, occupied | (1u << mate), next);
                if (enumerate) selected.pop_back();
                if (stop) return true;
            }
        }
        return search(first + 1, occupied, prefix);
    }
};

// When the ambient edge graph is provided, list every matching on it.
// Otherwise unscoped edges may be omitted and the first witness suffices.
std::uint64_t common_matching(const std::vector<ProjectedView>& views, std::vector<Catalogue>& atlas, int id,
                              const std::array<Wires, width>* active) {
    std::array<Wires, width> can{}, blocked{};
    std::array<int, width> occurrences{};
    Wires required = 0;
    for (const auto& [ref, dest] : views) {
        const auto* catalogue = &atlas[ref];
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
            const Wires available = active ? (*active)[a] : can[a];
            if ((available >> b & 1) && !(blocked[a] >> b & 1) && !(blocked[b] >> a & 1)) {
                adjacency[a] |= 1u << b;
                adjacency[b] |= 1u << a;
            }
        }
    }
    for (int v = 0; v < width; ++v) {
        if ((required >> v & 1) && !adjacency[v]) return 0;
    }

    std::iota(order.begin(), order.end(), 0);
    const auto priority = [&](int v) {
        return std::tuple(!(required >> v & 1), __builtin_popcount(adjacency[v]), -occurrences[v], v);
    };
    std::sort(order.begin(), order.end(), [&](int a, int b) { return priority(a) < priority(b); });
    for (int i = 0; i < width; ++i) position[order[i]] = i;

    Screen screen{};
    screen.size = static_cast<int>(views.size());
    screen.id = id;
    screen.enumerate = active != nullptr;
    screen.order = order;
    for (int j = 0; j < screen.size; ++j) {
        const auto& [ref, dest] = views[j];
        auto* catalogue = &atlas[ref];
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
    const bool exists = screen.search(0, 0, Choices{});
    return active ? screen.solutions : exists;
}
}

int main(int argc, char** argv) {
    std::cin.sync_with_stdio(false);
    const std::string_view option = argc == 2 ? argv[1] : "";
    const bool choice_enum = option == "--choice-enumerate";
    const bool enumerate = choice_enum || option == "--enumerate";
    const bool bounded = option == "--bounded-choice";
    const bool catalogue_choice = choice_enum || bounded || option == "--choice";
    if (argc != 1 && !enumerate && !catalogue_choice) return 1;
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
    std::vector<MatchRows> rows;
    if (catalogue_choice) {
        for (const auto& item : atlas) rows.emplace_back(item.scope, item.matches);
    }
    int id, size;
    while (std::cin >> id >> size) {
        if (size <= 0 || size > (catalogue_choice ? max_choice_views : max_views)) return 1;
        std::vector<ProjectedView> views(size);
        for (auto& view : views) {
            int ref;
            if (!(std::cin >> ref) || ref < 0 || ref >= count) return 1;
            view.reference = static_cast<unsigned>(ref);
            Wires used = 0;
            for (unsigned& v : view.destination) {
                if (!(std::cin >> v) || v >= width || (used >> v & 1)) return 1;
                used |= 1u << v;
            }
        }
        std::array<Wires, width> active{};
        if (enumerate || bounded) {
            int available;
            if (!(std::cin >> available) || available < 0) return 1;
            for (int k = 0, a, b; k < available; ++k) {
                if (!(std::cin >> a >> b) || a < 0 || a >= b || b >= width) return 1;
                active[a] |= 1u << b;
            }
        }
        const auto matches = catalogue_choice ?
            catalogue_driven(views, rows, id, (enumerate || bounded) ? &active : nullptr, enumerate) :
            common_matching(views, atlas, id, enumerate ? &active : nullptr);
        if (enumerate) std::cout << "s ";
        std::cout << id << ' ' << matches << '\n';
    }
    return std::cin.eof() ? 0 : 1;
}
