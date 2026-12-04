#ifndef D18_MATCHING_CATALOGUE_JOIN_HPP
#define D18_MATCHING_CATALOGUE_JOIN_HPP

#include <algorithm>
#include <array>
#include <bitset>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <limits>
#include <utility>
#include <vector>

namespace matching_catalogue {

inline constexpr int width = 18;
#ifdef D18_CATALOGUE_NARROW
inline constexpr int narrow = D18_CATALOGUE_NARROW;
#else
inline constexpr int narrow = 9;
#endif
static_assert(narrow == 9 || narrow == 11);
inline constexpr int max_choice_views = 594;
using Mask = std::uint64_t;
using Wires = std::uint32_t;

template <unsigned n> auto ordered_pairs() {
    std::array<std::pair<unsigned, unsigned>, n * (n - 1) / 2> pairs{};
    unsigned index = 0;
    for (unsigned a = 0; a < n; ++a)
        for (unsigned b = a + 1; b < n; ++b)
            pairs[index++] = {a, b};
    return pairs;
}

inline const auto narrow_pairs = ordered_pairs<narrow>();

struct ProjectedView {
    unsigned reference;
    std::array<unsigned, narrow> destination;
};

constexpr int ambient_edges = width * (width - 1) / 2;
using EdgeSet = std::bitset<ambient_edges>;
using Words = std::vector<Mask>;

struct MatchRows {
    Mask scope;
    Mask possible = 0;
    Words all;
    std::array<Words, narrow / 2 + 1> by_size;
    std::array<Words, narrow * (narrow - 1) / 2> support;

    MatchRows(Mask scope, const std::vector<Mask>& matches) : scope(scope) {
        const auto count = (matches.size() + 63) / 64;
        all.resize(count);
        for (auto& size : by_size) size.resize(count);
        for (auto& edge : support) edge.resize(count);
        for (std::size_t i = 0; i < matches.size(); ++i) {
            const auto word = i / 64;
            const auto bit = Mask(1) << (i % 64);
            all[word] |= bit;
            const auto matching = matches[i];
            possible |= matching;
            by_size[__builtin_popcountll(matching)][word] |= bit;
            for (auto rest = matching; rest; rest &= rest - 1) {
                support[__builtin_ctzll(rest)][word] |= bit;
            }
        }
    }
};

struct ChoiceView {
    std::size_t offset;
    const MatchRows* rows;
    EdgeSet scope;
    std::vector<std::pair<int, const Words*>> choices;
};

struct EdgeUpdate {
    std::size_t offset;
    const Words* support;
};

struct MatchingConflicts {
    EdgeSet mask;
    std::array<int, 2 * (width - 2)> adjacent{};
};

struct ConditionalHit {
    // A forbidden projection P on S requires an edge of S minus P
    // once every edge of P has been selected.
    EdgeSet trigger;
    EdgeSet extensions;
};

struct CatalogueJoin {
    std::vector<ChoiceView> views;
    std::array<std::vector<EdgeUpdate>, ambient_edges> updates;
    Words domain;
    std::vector<std::pair<std::size_t, Mask>> undo;
    const std::array<MatchingConflicts, ambient_edges>& conflicts;
    int id;
    bool enumerate;
    std::uint64_t solutions = 0;
    std::uint64_t solution_limit = std::numeric_limits<std::uint64_t>::max();

    CatalogueJoin(const std::array<MatchingConflicts, ambient_edges>& conflicts, int id, bool enumerate)
        : conflicts(conflicts), id(id), enumerate(enumerate) {}

    void emit(const EdgeSet& selected) {
        ++solutions;
        std::cout << "m " << id << ' ' << selected.count();
        int edge = 0;
        for (int a = 0; a < width; ++a)
            for (int b = a + 1; b < width; ++b)
                if (selected[edge++]) std::cout << ' ' << a << ' ' << b;
        std::cout << '\n';
    }

    bool restrict_edge(int edge, bool chosen) {
        for (const auto& [offset, support] : updates[edge]) {
            Mask any = 0;
            for (std::size_t i = 0; i < support->size(); ++i) {
                const auto previous = domain[offset + i];
                const auto mask = (*support)[i];
                const auto next = previous & (chosen ? mask : ~mask);
                any |= next;
                if (next != previous) {
                    undo.emplace_back(offset + i, previous);
                    domain[offset + i] = next;
                }
            }
            if (!any) return false;
        }
        return true;
    }

    void rewind(std::size_t stop) {
        while (undo.size() > stop) {
            const auto [position, value] = undo.back();
            domain[position] = value;
            undo.pop_back();
        }
    }

    bool intersects(std::size_t offset, const Words& mask) const {
        for (std::size_t i = 0; i < mask.size(); ++i) {
            if (domain[offset + i] & mask[i]) return true;
        }
        return false;
    }

    // Once a view rejects the selected matching, every extension must add
    // an edge in that view. Branch on the first such edge in this order.
    bool search(EdgeSet available, EdgeSet selected, const std::vector<ConditionalHit>* conditions = nullptr) {
        const ChoiceView* tight = nullptr;
        unsigned smallest = std::numeric_limits<unsigned>::max();
        EdgeSet required;
        if (conditions) {
            for (const auto& [trigger, extensions] : *conditions) {
                if ((selected & trigger) != trigger || (selected & extensions).any()) continue;
                const auto next = extensions & available;
                const auto count = next.count();
                if (!count) return false;
                if (count < smallest) {
                    smallest = count;
                    required = next;
                }
            }
        }
        for (const auto& view : views) {
            // The domain already contains only supersets of the selected
            // projection. A row of the same size equals that projection.
            const auto size = (view.scope & selected).count();
            if (intersects(view.offset, view.rows->by_size[size])) continue;
            unsigned count = 0;
            for (std::size_t i = 0; i < view.rows->all.size(); ++i)
                count += __builtin_popcountll(domain[view.offset + i]);
            if (count < smallest) {
                tight = &view;
                smallest = count;
                if (count <= 2) break;
            }
        }
        std::vector<std::pair<int, const Words*>> extensions;
        if (!tight) {
            if (required.none()) {
                if (!enumerate) return true;
                emit(selected);
                if (solutions == solution_limit) return true;
                // Unscoped edges can still matter to a later layer.
                required = available;
            }
            for (int edge = 0; edge < ambient_edges; ++edge)
                if (required[edge]) extensions.emplace_back(edge, nullptr);
        }
        const auto& candidates = tight ? tight->choices : extensions;
        const auto mark = undo.size();
        for (const auto& [edge, support] : candidates) {
            if (!available[edge] || (tight && !intersects(tight->offset, *support))) continue;
            const auto branch = undo.size();
            bool possible = restrict_edge(edge, true);
            const auto& neighbors = conflicts[edge];
            const auto conflicts_now = available & neighbors.mask;
            for (int k : neighbors.adjacent) {
                if (!possible) break;
                if (conflicts_now[k]) possible = restrict_edge(k, false);
            }
            auto chosen = selected;
            chosen.set(edge);
            if (possible && search(available & ~conflicts_now, chosen, conditions)) {
                rewind(mark);
                return true;
            }
            rewind(branch);
            available.reset(edge);
            if (!restrict_edge(edge, false)) break;
        }
        rewind(mark);
        return false;
    }
};

inline std::uint64_t catalogue_driven(const std::vector<ProjectedView>& views,
                                      const std::vector<MatchRows>& atlas, int id,
                                      const std::array<Wires, width>* active, bool enumerate) {
    static const auto numbering = [] {
        std::array<std::array<int, width>, width> index{};
        int k = 0;
        for (int a = 0; a < width; ++a) {
            for (int b = a + 1; b < width; ++b) index[a][b] = index[b][a] = k++;
        }
        return index;
    }();
    static const auto conflicts = [] {
        std::array<EdgeSet, width> incident{};
        for (int a = 0; a < width; ++a)
            for (int b = a + 1; b < width; ++b) {
                incident[a].set(numbering[a][b]);
                incident[b].set(numbering[a][b]);
            }
        std::array<MatchingConflicts, ambient_edges> sets{};
        for (int a = 0; a < width; ++a) {
            for (int b = a + 1; b < width; ++b) {
                const int edge = numbering[a][b];
                auto& neighbors = sets[edge];
                neighbors.mask = incident[a] | incident[b];
                auto next = neighbors.adjacent.begin();
                // Each endpoint has width - 2 other edges. Keep their original order.
                for (int k = 0; k < ambient_edges; ++k) {
                    if (k != edge && neighbors.mask[k]) *next++ = k;
                }
            }
        }
        return sets;
    }();
    CatalogueJoin join(conflicts, id, enumerate);
    EdgeSet possible, forbidden;
    for (const auto& [ref, dest] : views) {
        const auto& match_rows = atlas[ref];
        ChoiceView view{join.domain.size(), &match_rows, {}, {}};
        for (auto todo = match_rows.scope; todo; todo &= todo - 1) {
            const int k = __builtin_ctzll(todo);
            const auto [a, b] = narrow_pairs[k];
            const int edge = numbering[dest[a]][dest[b]];
            if (match_rows.possible >> k & 1) {
                possible.set(edge);
                view.scope.set(edge);
                view.choices.emplace_back(edge, &match_rows.support[k]);
                join.updates[edge].push_back({view.offset, &match_rows.support[k]});
            } else {
                forbidden.set(edge);
            }
        }
        join.domain.insert(join.domain.end(), match_rows.all.begin(), match_rows.all.end());
        join.views.push_back(std::move(view));
    }
    EdgeSet available = possible;
    if (active) {
        available.reset();
        for (int a = 0; a < width; ++a)
            for (int b = a + 1; b < width; ++b)
                if ((*active)[a] >> b & 1) available.set(numbering[a][b]);
    }
    for (int i = 0; i < ambient_edges; ++i) {
        if ((forbidden[i] || !available[i]) && possible[i] && !join.restrict_edge(i, false)) return 0;
    }
    join.undo.clear();
    for (auto& view : join.views)
        std::sort(view.choices.begin(), view.choices.end(), [&](const auto& a, const auto& b) {
            return join.updates[a.first].size() > join.updates[b.first].size();
        });
    const bool found = join.search(available & ~forbidden, {});
    return enumerate ? join.solutions : found;
}


}

#endif
