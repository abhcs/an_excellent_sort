#ifndef D18_MATCHING_CATALOGUE_OCCUPANCY_HPP
#define D18_MATCHING_CATALOGUE_OCCUPANCY_HPP

// Keep the original verifier available for its existing proof receipts.
#define matching_catalogue edge_catalogue
#include "matching_catalogue_join.hpp"
#undef matching_catalogue

namespace matching_catalogue {

using edge_catalogue::width;
using edge_catalogue::narrow;
using edge_catalogue::max_choice_views;
using edge_catalogue::Mask;
using edge_catalogue::Wires;
using edge_catalogue::Words;
using edge_catalogue::EdgeSet;
using edge_catalogue::ambient_edges;
using edge_catalogue::ordered_pairs;
using edge_catalogue::narrow_pairs;
using edge_catalogue::ChoiceView;
using edge_catalogue::EdgeUpdate;
using edge_catalogue::MatchingConflicts;
using edge_catalogue::ProjectedView;

struct MatchRows : edge_catalogue::MatchRows {
    std::array<Words, narrow> occupied;

    MatchRows(Mask scope, const std::vector<Mask>& matches)
        : edge_catalogue::MatchRows(scope, matches) {
        for (auto& wire : occupied) wire.resize(all.size());
        for (std::size_t k = 0; k < narrow_pairs.size(); ++k) {
            const auto [a, b] = narrow_pairs[k];
            for (std::size_t i = 0; i < all.size(); ++i) {
                occupied[a][i] |= support[k][i];
                occupied[b][i] |= support[k][i];
            }
        }
    }
};

inline const auto ambient_pairs = ordered_pairs<width>();
inline const auto numbering = [] {
    std::array<std::array<int, width>, width> index{};
    for (int edge = 0; edge < ambient_edges; ++edge) {
        const auto [a, b] = ambient_pairs[edge];
        index[a][b] = index[b][a] = edge;
    }
    return index;
}();

inline const auto conflicts = [] {
    std::array<EdgeSet, width> incident{};
    for (int edge = 0; edge < ambient_edges; ++edge) {
        const auto [a, b] = ambient_pairs[edge];
        incident[a].set(edge);
        incident[b].set(edge);
    }
    std::array<MatchingConflicts, ambient_edges> sets{};
    for (int edge = 0; edge < ambient_edges; ++edge) {
        const auto [a, b] = ambient_pairs[edge];
        sets[edge].mask = incident[a] | incident[b];
    }
    return sets;
}();

struct OccupancyJoin : edge_catalogue::CatalogueJoin {
    std::array<std::vector<EdgeUpdate>, width> occupied_updates;

    OccupancyJoin(int id, bool enumerate)
        : edge_catalogue::CatalogueJoin(matching_catalogue::conflicts, id, enumerate) {}

    bool select_edge(int edge) {
        const auto [a, b] = ambient_pairs[edge];
        const auto& first = occupied_updates[a];
        const auto& second = occupied_updates[b];
        const auto& positive = updates[edge];
        std::size_t left = 0, right = 0, match = 0;
        const auto end = std::numeric_limits<std::size_t>::max();
        while (left < first.size() || right < second.size()) {
            const auto left_offset = left < first.size() ? first[left].offset : end;
            const auto right_offset = right < second.size() ? second[right].offset : end;
            const auto offset = std::min(left_offset, right_offset);
            const Words* uses_left = left_offset == offset ? first[left++].support : nullptr;
            const Words* uses_right = right_offset == offset ? second[right++].support : nullptr;
            const Words* uses_edge = match < positive.size() && positive[match].offset == offset
                ? positive[match++].support : nullptr;
            const auto count = (uses_left ? uses_left : uses_right)->size();
            Mask any = 0;
            for (std::size_t i = 0; i < count; ++i) {
                // A row containing the selected edge already avoids its
                // other incident edges. In the other views both ends are unavailable.
                const auto allowed = uses_edge ? (*uses_edge)[i]
                    : ~((uses_left ? (*uses_left)[i] : 0) | (uses_right ? (*uses_right)[i] : 0));
                const auto previous = domain[offset + i];
                const auto next = previous & allowed;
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

    bool search(EdgeSet available, EdgeSet selected) {
        const ChoiceView* tight = nullptr;
        unsigned smallest = std::numeric_limits<unsigned>::max();
        for (const auto& view : views) {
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
            if (!enumerate) return true;
            emit(selected);
            for (int edge = 0; edge < ambient_edges; ++edge)
                if (available[edge]) extensions.emplace_back(edge, nullptr);
        }
        const auto& candidates = tight ? tight->choices : extensions;
        const auto mark = undo.size();
        for (const auto& [edge, support] : candidates) {
            if (!available[edge] || (tight && !intersects(tight->offset, *support))) continue;
            const auto branch = undo.size();
            auto chosen = selected;
            chosen.set(edge);
            if (select_edge(edge) && search(available & ~conflicts[edge].mask, chosen)) {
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
    OccupancyJoin join(id, enumerate);
    EdgeSet possible, forbidden;
    for (const auto& [ref, dest] : views) {
        const auto& match_rows = atlas[ref];
        if (match_rows.all.empty()) return 0;
        ChoiceView view{join.domain.size(), &match_rows, {}, {}};
        for (int i = 0; i < narrow; ++i)
            join.occupied_updates[dest[i]].push_back({view.offset, &match_rows.occupied[i]});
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
        for (int edge = 0; edge < ambient_edges; ++edge) {
            const auto [a, b] = ambient_pairs[edge];
            if ((*active)[a] >> b & 1) available.set(edge);
        }
    }
    for (int edge = 0; edge < ambient_edges; ++edge) {
        if ((forbidden[edge] || !available[edge]) && possible[edge] && !join.restrict_edge(edge, false))
            return 0;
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
