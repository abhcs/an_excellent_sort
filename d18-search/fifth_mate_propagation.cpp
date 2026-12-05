// Propagate catalogue rows into the ambient mate graph before the exact join.
#define D18_CATALOGUE_NARROW 11
#include "matching_catalogue_join.hpp"

#include <string_view>
#include <unordered_map>

namespace {
using namespace matching_catalogue;
const auto wide_pairs = ordered_pairs<width>();

const auto numbering = [] {
    std::array<std::array<unsigned, width>, width> result{};
    for (unsigned i = 0; i < wide_pairs.size(); ++i) {
        const auto [a, b] = wide_pairs[i];
        result[a][b] = result[b][a] = i;
    }
    return result;
}();

const auto incident = [] {
    std::array<EdgeSet, width> result{};
    for (unsigned i = 0; i < wide_pairs.size(); ++i) {
        const auto [a, b] = wide_pairs[i];
        result[a].set(i);
        result[b].set(i);
    }
    return result;
}();

struct Summary {
    bool inhabited = false;
    Mask possible = 0;
    Wires required = (Wires{1} << narrow) - 1;
};

struct Table {
    Mask scope;
    std::vector<Mask> rows;
    std::vector<Wires> endpoints;
    std::unordered_map<Mask, Summary> summaries;

    bool read() {
        unsigned count;
        if (!(std::cin >> scope >> count) || scope >> narrow_pairs.size() || !count) return false;
        for (unsigned i = 0; i < count; ++i) {
            Mask row;
            if (!(std::cin >> row) || (row & ~scope)) return false;
            Wires used = 0;
            for (auto bits = row; bits; bits &= bits - 1) {
                const auto [a, b] = narrow_pairs[__builtin_ctzll(bits)];
                const auto pair = (Wires{1} << a) | (Wires{1} << b);
                if (used & pair) return false;
                used |= pair;
            }
            rows.push_back(row);
            endpoints.push_back(used);
        }
        return true;
    }

    const Summary& allowed(Mask graph) {
        const auto found = summaries.find(graph);
        if (found != summaries.end()) return found->second;
        Summary result;
        for (std::size_t i = 0; i < rows.size(); ++i) {
            if (rows[i] & ~graph) continue;
            result.inhabited = true;
            result.possible |= rows[i];
            result.required &= endpoints[i];
        }
        return summaries.emplace(graph, result).first->second;
    }
};

struct PlacedView {
    ProjectedView view;
    std::array<unsigned, narrow_pairs.size()> edges;
};

bool read_view(PlacedView& placement, unsigned size) {
    auto& [reference, dest] = placement.view;
    if (!(std::cin >> reference) || reference >= size) return false;
    Wires used = 0;
    for (auto& wire : dest) {
        if (!(std::cin >> wire) || wire >= width || (used >> wire & 1)) return false;
        used |= Wires{1} << wire;
    }
    for (unsigned i = 0; i < narrow_pairs.size(); ++i) {
        const auto [a, b] = narrow_pairs[i];
        placement.edges[i] = numbering[dest[a]][dest[b]];
    }
    return true;
}

struct Cover {
    const std::array<Wires, width>& graph;
    Wires required;
    std::unordered_map<Wires, bool> memo;

    bool accepts(Wires free) {
        if (!(free & required)) return true;
        if (const auto found = memo.find(free); found != memo.end()) return found->second;
        unsigned first = 0, minimum = width;
        for (auto pending = free & required; pending; pending &= pending - 1) {
            const unsigned wire = __builtin_ctz(pending);
            const unsigned count = __builtin_popcount(graph[wire] & free);
            if (!count) return false;
            if (count < minimum) {
                first = wire;
                minimum = count;
            }
        }
        const auto rest = free ^ (Wires{1} << first);
        bool covered = false;
        for (auto options = graph[first] & rest; options && !covered; options &= options - 1) {
            const auto second = __builtin_ctz(options);
            covered = accepts(rest ^ (Wires{1} << second));
        }
        return memo.emplace(free, covered).first->second;
    }
};

std::array<Wires, width> adjacency(const EdgeSet& graph) {
    std::array<Wires, width> result{};
    for (unsigned i = 0; i < wide_pairs.size(); ++i) {
        if (!graph[i]) continue;
        const auto [a, b] = wide_pairs[i];
        result[a] |= Wires{1} << b;
        result[b] |= Wires{1} << a;
    }
    return result;
}

struct Propagation {
    // Reasons 1 and 2 denote an empty catalogue and an uncovered mandatory set.
    unsigned reason = 0;
    unsigned rounds = 0;
    Wires required = 0;
};

Propagation propagate(EdgeSet& graph, const std::vector<PlacedView>& views, std::vector<Table>& atlas) {
    Propagation result;
    while (true) {
        EdgeSet restricted = graph;
        result.required = 0;
        for (const auto& [view, edges] : views) {
            auto& table = atlas[view.reference];
            Mask local = 0;
            for (auto bits = table.scope; bits; bits &= bits - 1) {
                const auto i = __builtin_ctzll(bits);
                if (graph[edges[i]]) local |= Mask{1} << i;
            }
            const auto& rows = table.allowed(local);
            if (!rows.inhabited) {
                result.reason = 1;
                return result;
            }
            EdgeSet mates;
            for (auto bits = rows.possible; bits; bits &= bits - 1)
                mates.set(edges[__builtin_ctzll(bits)]);
            for (auto bits = local & ~rows.possible; bits; bits &= bits - 1)
                restricted.reset(edges[__builtin_ctzll(bits)]);
            for (auto needed = rows.required; needed; needed &= needed - 1) {
                const unsigned wire = view.destination[__builtin_ctz(needed)];
                result.required |= Wires{1} << wire;
                restricted &= ~(incident[wire] & ~mates);
            }
        }
        if (restricted == graph) {
            const auto neighbors = adjacency(graph);
            Cover cover{neighbors, result.required, {}};
            if (!cover.accepts((Wires{1} << width) - 1)) result.reason = 2;
            return result;
        }
        graph = restricted;
        ++result.rounds;
    }
}
}  // namespace

int main(int argc, char** argv) {
    std::ios::sync_with_stdio(false);
    if (argc != 2) return 1;
    const std::string_view option = argv[1];
    if (option != "--bounded-choice" && option != "--compare" && option != "--propagate-only") return 1;

    unsigned count;
    if (!(std::cin >> count) || !count) return 1;
    std::vector<Table> atlas(count);
    std::vector<MatchRows> exact;
    exact.reserve(count);
    for (auto& table : atlas) {
        if (!table.read()) return 1;
        if (option != "--propagate-only") exact.emplace_back(table.scope, table.rows);
    }

    unsigned id, size;
    while (std::cin >> id >> size) {
        if (!size || size > max_choice_views) return 1;
        std::vector<PlacedView> placements(size);
        for (auto& placement : placements)
            if (!read_view(placement, atlas.size())) return 1;

        EdgeSet graph;
        if (!(std::cin >> count) || count > wide_pairs.size()) return 1;
        for (unsigned i = 0; i < count; ++i) {
            unsigned a, b;
            if (!(std::cin >> a >> b) || a >= b || b >= width || graph[numbering[a][b]]) return 1;
            graph.set(numbering[a][b]);
        }
        const auto result = propagate(graph, placements, atlas);
        bool feasible = !result.reason;
        if (feasible && option != "--propagate-only") {
            std::vector<ProjectedView> views;
            for (const auto& placement : placements) views.push_back(placement.view);
            const auto active = adjacency(graph);
            feasible = catalogue_driven(views, exact, id, &active, false);
        }
        std::cout << id << ' ' << feasible;
        if (option != "--bounded-choice") std::cout << ' ' << result.reason << ' ' << result.rounds;
        std::cout << '\n';
    }
    return std::cin.eof() ? 0 : 1;
}
