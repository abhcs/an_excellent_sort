// Extract four-wire fibres and count matchings subject to checked switch bans.
#include <algorithm>
#include <array>
#include <bitset>
#include <cstdint>
#include <iostream>
#include <limits>
#include <string_view>
#include <unordered_map>
#include <utility>
#include <vector>

namespace {
constexpr unsigned width = 18;
constexpr unsigned full = (1u << width) - 1;
constexpr int edge_count = width * (width - 1) / 2;
using Edges = std::bitset<edge_count>;
using Wires = std::uint32_t;
using Amount = std::uint64_t;
constexpr Amount unset = std::numeric_limits<Amount>::max();

int write_fibres() {
    int count;
    if (!(std::cin >> count) || count < 1 || count > static_cast<int>(full + 1)) return 1;
    std::vector<unsigned> image(count);
    for (auto& word : image)
        if (!(std::cin >> word) || word > full) return 1;

    std::vector<std::uint16_t> fibres(full + 1);
    std::vector<unsigned> touched;
    std::vector<std::uint16_t> patterns;
    for (unsigned a = 0; a < width; ++a) for (unsigned b = a + 1; b < width; ++b)
        for (unsigned c = b + 1; c < width; ++c) for (unsigned d = c + 1; d < width; ++d) {
            const unsigned keep = (1u << a) | (1u << b) | (1u << c) | (1u << d);
            for (const auto word : image) {
                const unsigned outside = word & ~keep;
                if (!fibres[outside]) touched.push_back(outside);
                const auto row = ((word >> a) & 1) | (((word >> b) & 1) << 1)
                    | (((word >> c) & 1) << 2) | (((word >> d) & 1) << 3);
                fibres[outside] |= 1u << row;
            }
            std::bitset<65536> seen;
            for (const auto outside : touched) {
                const auto rows = fibres[outside];
                if (!seen[rows]) {
                    seen.set(rows);
                    patterns.push_back(rows);
                }
                fibres[outside] = 0;
            }
            std::sort(patterns.begin(), patterns.end());
            std::cout << patterns.size();
            for (auto rows : patterns) std::cout << ' ' << rows;
            std::cout << '\n';
            touched.clear();
            patterns.clear();
        }
    return 0;
}

struct Option {
    int edge;
    Wires occupied;
};

struct Cycle {
    Wires occupied;
    Edges selected;
    Edges blocked;
};

struct State {
    Wires free;
    Edges blocked;

    bool operator==(const State& other) const {
        return free == other.free && blocked == other.blocked;
    }
};

struct StateHash {
    std::size_t operator()(const State& state) const {
        return std::hash<Edges>{}(state.blocked) ^ (std::size_t(state.free) * 0x9e3779b1U);
    }
};

struct Geometry {
    std::array<std::pair<int, int>, edge_count> edges;
    std::vector<Edges> inside;

    Geometry() : inside(full + 1) {
        std::array<Edges, width> incident;
        int edge = 0;
        for (int a = 0; a < int(width); ++a) for (int b = a + 1; b < int(width); ++b) {
            edges[edge] = {a, b};
            incident[a].set(edge);
            incident[b].set(edge++);
        }
        inside[full].set();
        for (int free = full - 1; free >= 0; --free) {
            const auto wire = __builtin_ctz(full ^ free);
            inside[free] = inside[free | (1 << wire)] & ~incident[wire];
        }
    }
};

class Census {
    const Geometry& geometry;
    const Edges active;
    std::array<std::vector<Option>, width> options;
    std::array<Edges, edge_count> conflicts{};
    std::vector<Wires> patterns;
    std::vector<Wires> relevant;
    std::vector<Amount> plain;
    std::unordered_map<State, Amount, StateHash> known;
    Wires endpoints = 0;
    std::array<int, width> priority;

    Amount ordinary(Wires free) {
        if (!free) return 1;
        auto& cached = plain[free];
        if (cached != unset) return cached;
        const auto a = __builtin_ctz(free);
        Amount count = 0;
        for (const auto& choice : options[a])
            if ((choice.occupied & free) == choice.occupied) count += ordinary(free ^ choice.occupied);
        return cached = count;
    }

    Wires live_patterns(Wires free) {
        auto& cached = relevant[free];
        if (cached != full + 1) return cached;
        Wires live = 0;
        for (const auto occupied : patterns)
            if ((free & occupied) == occupied) live |= occupied;
        return cached = live;
    }

    Amount solve(Wires free, const Edges& blocked) {
        if (!free) return 1;
        const auto live = live_patterns(free);
        if (!live && blocked.none()) return ordinary(free);
        const State state{free, blocked};
        if (auto found = known.find(state); found != known.end()) return found->second;
        // Each blocked edge is inside free and contributes both endpoints.
        const auto candidates = live ? live : (free & endpoints);
        const auto a = *std::find_if(priority.begin(), priority.end(),
                                     [&](int wire) { return candidates >> wire & 1; });
        Amount count = 0;
        for (const auto& choice : options[a]) {
            if (blocked[choice.edge] || (choice.occupied & free) != choice.occupied) continue;
            const auto rest = free ^ choice.occupied;
            count += solve(rest, (blocked | conflicts[choice.edge]) & geometry.inside[rest]);
        }
        known.emplace(state, count);
        return count;
    }

    Amount without_cycles(Wires free, const Edges& blocked, const std::vector<Cycle>& cycles,
                          std::size_t first) {
        Amount count = solve(free, blocked);
        // Overlapping alternating components of the same second matching are incompatible.
        for (std::size_t i = first; i < cycles.size(); ++i) {
            const auto& cycle = cycles[i];
            if ((cycle.occupied & free) != cycle.occupied || (cycle.selected & blocked).any()) continue;
            const auto rest = free ^ cycle.occupied;
            const auto next = (blocked | cycle.blocked) & geometry.inside[rest];
            count -= without_cycles(rest, next, cycles, i + 1);
        }
        return count;
    }

public:
    Census(const Geometry& geometry, const Edges& active, const std::vector<std::pair<int, int>>& bans)
        : geometry(geometry), active(active), relevant(full + 1, full + 1), plain(full + 1, unset) {
        std::array<int, width> degrees{};
        for (int e = 0; e < edge_count; ++e) if (active[e]) {
            const auto [a, b] = geometry.edges[e];
            const auto occupied = (1u << a) | (1u << b);
            options[a].push_back({e, occupied});
            options[b].push_back({e, occupied});
        }
        for (const auto& [u, v] : bans) if (active[u] && active[v]) {
            const auto [a, b] = geometry.edges[u];
            const auto [c, d] = geometry.edges[v];
            const auto scope = (1u << a) | (1u << b) | (1u << c) | (1u << d);
            if (__builtin_popcount(scope) != 4) continue;
            for (const auto wire : {a, b, c, d}) ++degrees[wire];
            conflicts[u].set(v);
            conflicts[v].set(u);
            endpoints |= scope;
            patterns.push_back(scope);
        }
        for (unsigned i = 0; i < width; ++i) priority[i] = i;
        std::stable_sort(priority.begin(), priority.end(),
                         [&](int a, int b) { return degrees[a] > degrees[b]; });
    }

    std::pair<Amount, Amount> totals(Wires free) {
        return {ordinary(free), solve(free, {})};
    }

    Cycle cycle(const std::vector<int>& edges) const {
        Cycle out{};
        for (const auto edge : edges) {
            const auto [a, b] = geometry.edges[edge];
            out.occupied |= (1u << a) | (1u << b);
            out.selected.set(edge);
            out.blocked |= conflicts[edge];
        }
        return out;
    }

    std::pair<Amount, Amount> cycle_totals(Wires free, const std::vector<Cycle>& cycles) {
        return {solve(free, {}), without_cycles(free, {}, cycles, 0)};
    }

    bool allows(const Cycle& cycle) const {
        return static_cast<std::size_t>(__builtin_popcount(cycle.occupied)) == 2 * cycle.selected.count()
            && (cycle.selected & ~active).none() && (cycle.selected & cycle.blocked).none();
    }
};

int count_matchings(bool use_cycles) {
    const Geometry geometry;
    int id, size, clauses, requests;
    while (std::cin >> id >> size >> clauses >> requests) {
        if (size < 0 || size > edge_count || clauses < 0 || requests < 0) return 1;
        Edges active;
        for (int k = 0, e; k < size; ++k) {
            if (!(std::cin >> e) || e < 0 || e >= edge_count) return 1;
            active.set(e);
        }
        std::vector<std::pair<int, int>> bans(clauses);
        for (auto& [a, b] : bans)
            if (!(std::cin >> a >> b) || a < 0 || b < 0 || a >= edge_count || b >= edge_count) return 1;
        Census census(geometry, active, bans);
        std::vector<Wires> free_sets(requests);
        for (auto& free : free_sets)
            if (!(std::cin >> free) || free > full) return 1;
        std::vector<Cycle> cycles;
        if (use_cycles) {
            int n;
            if (!(std::cin >> n) || n < 0) return 1;
            for (int i = 0; i < n; ++i) {
                int length;
                if (!(std::cin >> length) || (length != 3 && length != 4)) return 1;
                std::vector<int> edges(length);
                for (auto& edge : edges)
                    if (!(std::cin >> edge) || edge < 0 || edge >= edge_count) return 1;
                const auto cycle = census.cycle(edges);
                if (cycle.selected.count() != edges.size()) return 1;
                if (census.allows(cycle)) cycles.push_back(cycle);
            }
        }
        Amount before = 0, after = 0;
        for (const auto free : free_sets) {
            const auto result = use_cycles ? census.cycle_totals(free, cycles) : census.totals(free);
            before += result.first;
            after += result.second;
        }
        std::cout << id << ' ' << before << ' ' << after << '\n';
    }
    return std::cin.eof() ? 0 : 1;
}
}

int main(int argc, char** argv) {
    std::ios::sync_with_stdio(false);
    if (argc != 2) return 1;
    const std::string_view mode = argv[1];
    if (mode == "--fibres") return write_fibres();
    if (mode == "--count") return count_matchings(false);
    if (mode == "--cycle-count") return count_matchings(true);
    return 1;
}
