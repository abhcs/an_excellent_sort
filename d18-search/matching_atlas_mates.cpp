// Query every wire activity while sharing one joined catalogue state per matching.
#include "matching_catalogue_join.hpp"

#include <optional>
#include <stdexcept>
#include <string>

namespace {
using namespace matching_catalogue;

const auto wide_pairs = ordered_pairs<width>();
const auto numbering = [] {
    std::array<std::array<int, width>, width> index{};
    for (int i = 0; i < ambient_edges; ++i) {
        const auto [a, b] = wide_pairs[i];
        index[a][b] = index[b][a] = i;
    }
    return index;
}();

const auto incident = [] {
    std::array<EdgeSet, width> edges{};
    for (int i = 0; i < ambient_edges; ++i) {
        const auto [a, b] = wide_pairs[i];
        edges[a].set(i);
        edges[b].set(i);
    }
    return edges;
}();

const auto conflicts = [] {
    std::array<MatchingConflicts, ambient_edges> result{};
    for (int i = 0; i < ambient_edges; ++i) {
        const auto [a, b] = wide_pairs[i];
        auto& conflict = result[i];
        conflict.mask = incident[a] | incident[b];
        auto next = conflict.adjacent.begin();
        for (int other = 0; other < ambient_edges; ++other)
            if (other != i && conflict.mask[other]) *next++ = other;
    }
    return result;
}();

bool exclude(CatalogueJoin& join, const EdgeSet& edges) {
    for (int edge = 0; edge < ambient_edges; ++edge)
        if (edges[edge] && !join.restrict_edge(edge, false)) return false;
    return true;
}

bool propagate(CatalogueJoin& join, EdgeSet& available, EdgeSet& selected) {
    while (true) {
        EdgeSet required, forbidden;
        for (const auto& view : join.views) {
            for (const auto& [edge, support] : view.choices) {
                if (!available[edge]) continue;
                Mask present = 0, absent = 0;
                for (std::size_t i = 0; i < support->size(); ++i) {
                    const Mask domain = join.domain[view.offset + i];
                    present |= domain & (*support)[i];
                    absent |= domain & ~(*support)[i];
                }
                if (!present) forbidden.set(edge);
                if (!absent) required.set(edge);
            }
        }
        if (required.none() && forbidden.none()) return true;
        if ((required & forbidden).any()) return false;
        auto removed = forbidden;
        for (int edge = 0; edge < ambient_edges; ++edge) {
            if (!required[edge]) continue;
            if ((required & conflicts[edge].mask).count() != 1) return false;
            removed |= available & conflicts[edge].mask & ~required;
            if (!join.restrict_edge(edge, true)) return false;
        }
        if (!exclude(join, removed)) return false;
        selected |= required;
        available &= ~(required | removed);
    }
}

std::optional<std::array<Wires, width>> mates(const std::vector<ProjectedView>& views,
                                              const std::vector<MatchRows>& atlas, EdgeSet available,
                                              unsigned limit) {
    CatalogueJoin join(conflicts, 0, false);
    EdgeSet forbidden;
    for (const auto& [reference, destination] : views) {
        const auto& rows = atlas[reference];
        ChoiceView view{join.domain.size(), &rows, {}, {}};
        for (auto remaining = rows.scope; remaining; remaining &= remaining - 1) {
            const int k = __builtin_ctzll(remaining);
            const auto [a, b] = narrow_pairs[k];
            const int edge = numbering[destination[a]][destination[b]];
            if (!(rows.possible >> k & 1)) {
                forbidden.set(edge);
                continue;
            }
            view.scope.set(edge);
            view.choices.emplace_back(edge, &rows.support[k]);
            join.updates[edge].push_back({view.offset, &rows.support[k]});
        }
        join.domain.insert(join.domain.end(), rows.all.begin(), rows.all.end());
        join.views.push_back(std::move(view));
    }
    std::array<Wires, width> result{};
    available &= ~forbidden;
    EdgeSet mandatory;
    if (!exclude(join, ~available) || !propagate(join, available, mandatory)) return result;
    join.undo.clear();
    for (auto& view : join.views)
        std::sort(view.choices.begin(), view.choices.end(), [&](const auto& a, const auto& b) {
            return join.updates[a.first].size() > join.updates[b.first].size();
        });
    if (!join.search(available, mandatory)) return result;

    // A successful unconstrained join already gives one activity per wire.
    // Each additional independently supported activity increases this lower bound.
    unsigned lower = width;
    auto add = [&](unsigned wire, unsigned mate) {
        if (result[wire]) ++lower;
        result[wire] |= Wires(1) << mate;
    };
    if (lower > limit) return std::nullopt;
    for (int edge = 0; edge < ambient_edges; ++edge) {
        if (!available[edge] && !mandatory[edge]) continue;
        const auto [a, b] = wide_pairs[edge];
        bool possible = mandatory[edge];
        if (!possible) {
            const auto removed = available & conflicts[edge].mask;
            EdgeSet selected = mandatory;
            selected.set(edge);
            auto adjacent = removed;
            adjacent.reset(edge);
            possible = join.restrict_edge(edge, true) && exclude(join, adjacent)
                && join.search(available & ~removed, selected);
            join.rewind(0);
        }
        if (possible) {
            add(a, b);
            add(b, a);
            if (lower > limit) return std::nullopt;
        } else {
            available.reset(edge);
            // The failed query proves this edge absent in every remaining matching.
            if (!join.restrict_edge(edge, false))
                throw std::logic_error("Removing an unsupported edge emptied the catalogue join");
            join.undo.clear();
        }
    }
    for (unsigned wire = 0; wire < width; ++wire) {
        if ((incident[wire] & mandatory).any()) continue;
        const auto removed = available & incident[wire];
        if (exclude(join, removed) && join.search(available & ~removed, mandatory))
            add(wire, width);
        join.rewind(0);
        if (lower > limit) return std::nullopt;
    }
    return result;
}
}

int main(int argc, char** argv) {
    std::ios::sync_with_stdio(false);
    if (argc > 2) return 1;
    const auto limit = argc == 2 ? std::stoul(argv[1]) : width * width;
    if (limit > width * width) return 1;
    int atlas_size;
    if (!(std::cin >> atlas_size) || atlas_size <= 0) return 1;
    std::vector<MatchRows> atlas;
    for (int i = 0; i < atlas_size; ++i) {
        Mask scope;
        int size;
        if (!(std::cin >> scope >> size) || scope >> narrow_pairs.size() || size <= 0) return 1;
        std::vector<Mask> rows(size);
        for (auto& row : rows) {
            if (!(std::cin >> row) || row & ~scope) return 1;
            Wires used = 0;
            for (auto edges = row; edges; edges &= edges - 1) {
                const auto [a, b] = narrow_pairs[__builtin_ctzll(edges)];
                const Wires pair = (Wires(1) << a) | (Wires(1) << b);
                if (used & pair) return 1;
                used |= pair;
            }
        }
        atlas.emplace_back(scope, rows);
    }
    int id, size;
    while (std::cin >> id >> size) {
        if (size < 0 || size > max_choice_views) return 1;
        std::vector<ProjectedView> views(size);
        for (auto& view : views) {
            if (!(std::cin >> view.reference) || view.reference >= atlas.size()) return 1;
            Wires used = 0;
            for (auto& wire : view.destination) {
                if (!(std::cin >> wire) || wire >= width || used >> wire & 1) return 1;
                used |= Wires(1) << wire;
            }
        }
        int count;
        if (!(std::cin >> count) || count < 0 || count > ambient_edges) return 1;
        EdgeSet available;
        for (int i = 0, a, b; i < count; ++i) {
            if (!(std::cin >> a >> b) || a < 0 || a >= b || b >= width) return 1;
            available.set(numbering[a][b]);
        }
        const auto domains = mates(views, atlas, available, static_cast<unsigned>(limit));
        std::cout << id;
        if (domains)
            for (Wires options : *domains) std::cout << ' ' << options;
        std::cout << '\n';
    }
    return std::cin.eof() ? 0 : 1;
}
