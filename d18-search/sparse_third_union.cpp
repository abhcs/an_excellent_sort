// Count a union of perfect-matching families before and after earlier transfers.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <string_view>
#include <utility>
#include <vector>

namespace {
constexpr int width = 18;
constexpr unsigned full = (1u << width) - 1;
constexpr std::array<int, 10> counts{1, 1, 3, 15, 105, 945, 10395, 135135, 2027025, 34459425};
using Ports = std::array<int, width>;
using Graph = std::array<unsigned, width>;
using Edge = std::pair<int, int>;
using Pattern = std::vector<Edge>;

int matching_index(const Ports& mates) {
    unsigned free = full;
    int index = 0;
    for (int rest = 8; rest >= 0; --rest) {
        const unsigned first = free & -free;
        free ^= first;
        const unsigned partner = 1u << mates[__builtin_ctz(first)];
        index += __builtin_popcount(free & (partner - 1)) * counts[rest];
        free ^= partner;
    }
    return index;
}

Ports matching_at(int index) {
    unsigned free = full;
    Ports mates{};
    for (int rest = 8; rest >= 0; --rest) {
        const int first = __builtin_ctz(free);
        free ^= 1u << first;
        unsigned choices = free;
        for (int skip = index / counts[rest]; skip > 0; --skip) choices &= choices - 1;
        const int partner = __builtin_ctz(choices);
        index %= counts[rest];
        free ^= 1u << partner;
        mates[first] = partner;
        mates[partner] = first;
    }
    return mates;
}

Ports transported(const Ports& mates, const Ports& order) {
    Ports moved;
    for (int a = 0; a < width; ++a) moved[order[a]] = order[mates[a]];
    return moved;
}

template<bool Budgeted, class Visitor>
void collect(const Graph& graph, const Graph& charged, unsigned budget,
             unsigned free, int index, int length, const Visitor& visit) {
    if (!free) {
        visit(index);
        return;
    }
    const unsigned first = free & -free;
    const int vertex = __builtin_ctz(first);
    const unsigned rest = free ^ first;
    unsigned choices = graph[vertex] & rest;
    while (choices) {
        const unsigned partner = choices & -choices;
        choices ^= partner;
        unsigned remaining = budget;
        if constexpr (Budgeted) {
            if (charged[vertex] & partner) {
                if (!remaining) continue;
                --remaining;
            }
        }
        const int prefix = __builtin_popcount(rest & (partner - 1)) * counts[length - 1];
        collect<Budgeted>(graph, charged, remaining, rest ^ partner, index + prefix, length - 1, visit);
    }
}

class Census {
    std::vector<bool> selected = std::vector<bool>(counts.back());
    std::vector<int> seeds;
    std::array<std::array<std::vector<Pattern>, width>, width> earlier;

    void add_rank(int rank) {
        if (!selected[rank]) {
            selected[rank] = true;
            seeds.push_back(rank);
        }
    }

    bool uses_earlier_rule(const Ports& mates) const {
        for (int a = 0; a < width; ++a) if (const int b = mates[a]; b > a)
            for (const auto& tail : earlier[a][b])
                if (std::all_of(tail.begin(), tail.end(),
                                [&](const Edge& edge) { return mates[edge.first] == edge.second; }))
                    return true;
        return false;
    }

public:
    void add_graph(const Graph& graph) {
        const Graph uncharged{};
        collect<false>(graph, uncharged, 0, full, 0, width / 2, [this](int rank) { add_rank(rank); });
    }

    void add_graph(const Graph& graph, const Graph& charged, unsigned budget) {
        collect<true>(graph, charged, budget, full, 0, width / 2, [this](int rank) { add_rank(rank); });
    }

    void add_earlier_rule(Pattern pattern) {
        const auto [a, b] = pattern.front();
        pattern.erase(pattern.begin());
        earlier[a][b].push_back(std::move(pattern));
    }

    void report(int index, const std::vector<Ports>& group) const {
        std::vector<bool> visited(counts.back());
        std::uint64_t labelled = 0, orbits = 0, further = 0, further_labelled = 0;
        for (const int seed : seeds) {
            if (visited[seed]) continue;
            const auto mates = matching_at(seed);
            bool covered = false;
            unsigned orbit_size = 0;
            for (const auto& order : group) {
                const auto moved = transported(mates, order);
                const int rank = matching_index(moved);
                if (!visited[rank]) {
                    visited[rank] = true;
                    ++orbit_size;
                    covered = covered || uses_earlier_rule(moved);
                }
            }
            ++orbits;
            labelled += orbit_size;
            if (!covered) {
                ++further;
                further_labelled += orbit_size;
            }
        }
        std::cout << index << ' ' << seeds.size() << ' ' << labelled << ' ' << orbits << ' '
                  << further_labelled << ' ' << further << '\n';
    }

    bool report_remaining(int index, const Graph& graph, const Graph& charged, unsigned budget,
                          const std::vector<Ports>& group) const {
        for (const auto& order : group)
            for (int a = 0; a < width; ++a)
                for (int b = a + 1; b < width; ++b)
                    if ((graph[a] >> b & 1) != (graph[order[a]] >> order[b] & 1)
                        || (charged[a] >> b & 1) != (charged[order[a]] >> order[b] & 1)) return false;

        std::uint64_t labelled = 0, orbits = 0;
        std::vector<int> orbit;
        orbit.reserve(group.size());
        const auto remaining = [&](int rank) {
            if (selected[rank]) return;
            const auto mates = matching_at(rank);
            orbit.clear();
            for (const auto& order : group) {
                const auto moved = transported(mates, order);
                const int relative = matching_index(moved);
                if (relative < rank || selected[relative] || uses_earlier_rule(moved)) return;
                orbit.push_back(relative);
            }
            std::sort(orbit.begin(), orbit.end());
            labelled += std::unique(orbit.begin(), orbit.end()) - orbit.begin();
            ++orbits;
            std::array<std::uint64_t, 3> words{};
            for (int a = 0; a < width; ++a) {
                const int b = mates[a];
                if (b <= a) continue;
                const int edge = a * (2 * width - a - 1) / 2 + b - a - 1;
                words[edge / 64] |= std::uint64_t{1} << (edge % 64);
            }
            std::cout << 'm' << ' ' << words[0] << ' ' << words[1] << ' ' << words[2] << '\n';
        };
        collect<true>(graph, charged, budget, full, 0, width / 2, remaining);
        std::cout << 'c' << ' ' << index << ' ' << orbits << ' ' << labelled << '\n';
        return true;
    }
};
}

int main(int argc, char** argv) {
    const std::string_view mode = argc == 2 ? argv[1] : "";
    const bool remaining = mode == "--remaining";
    const bool budgeted = mode == "--capacities" || remaining;
    if (argc != 1 && !budgeted) return 1;
    std::ios::sync_with_stdio(false);
    int id, ngraphs, nperms, nrules;
    while (std::cin >> id >> ngraphs >> nperms >> nrules) {
        if (ngraphs < (remaining ? 1 : 0) || nperms < 1 || nrules < 0) return 1;
        Census census;
        Graph baseline{}, baseline_charged{};
        unsigned baseline_capacity = 0;
        for (int i = 0; i < ngraphs; ++i) {
            Graph graph;
            for (unsigned& mask : graph)
                if (!(std::cin >> mask) || mask > full) return 1;
            for (int a = 0; a < width; ++a) {
                if (graph[a] >> a & 1) return 1;
                for (int b = a + 1; b < width; ++b)
                    if ((graph[a] >> b & 1) != (graph[b] >> a & 1)) return 1;
            }
            if (!budgeted) {
                census.add_graph(graph);
                continue;
            }
            unsigned capacity;
            Graph charged;
            if (!(std::cin >> capacity) || capacity > width / 2) return 1;
            for (int a = 0; a < width; ++a)
                if (!(std::cin >> charged[a]) || (charged[a] & ~graph[a])) return 1;
            for (int a = 0; a < width; ++a)
                for (int b = a + 1; b < width; ++b)
                    if ((charged[a] >> b & 1) != (charged[b] >> a & 1)) return 1;
            if (remaining && !i) {
                baseline = graph;
                baseline_charged = charged;
                baseline_capacity = capacity;
            } else {
                census.add_graph(graph, charged, capacity);
            }
        }
        std::vector<Ports> group(nperms);
        bool identity = false;
        for (auto& order : group) {
            unsigned used = 0;
            bool same = true;
            for (int a = 0; a < width; ++a) {
                int& b = order[a];
                if (!(std::cin >> b) || b < 0 || b >= width || used >> b & 1) return 1;
                used |= 1u << b;
                same = same && a == b;
            }
            identity = identity || same;
        }
        if (!identity) return 1;
        for (int i = 0; i < nrules; ++i) {
            int length;
            if (!(std::cin >> length) || length < 2 || length > 4) return 1;
            Pattern rule(length);
            unsigned used = 0;
            for (auto& [a, b] : rule) {
                if (!(std::cin >> a >> b) || a < 0 || a >= b || b >= width) return 1;
                const unsigned pair = (1u << a) | (1u << b);
                if (pair & used) return 1;
                used |= pair;
            }
            census.add_earlier_rule(std::move(rule));
        }
        if (remaining) {
            if (!census.report_remaining(id, baseline, baseline_charged, baseline_capacity, group)) return 1;
        } else {
            census.report(id, group);
        }
    }
    return std::cin.eof() ? 0 : 1;
}
