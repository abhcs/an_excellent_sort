// Query every wire activity while sharing one joined catalogue state per matching.
#include "matching_catalogue_join.hpp"

#include <optional>
#include <stdexcept>
#include <string>
#include <unordered_set>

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

constexpr unsigned track_width = 11;
constexpr unsigned track_columns = track_width * track_width;
const auto track_pairs = ordered_pairs<track_width>();
const auto track_minimum = [] {
    std::array<std::array<unsigned, track_width>, track_width> index{};
    for (unsigned k = 0; k < track_pairs.size(); ++k) {
        const auto [a, b] = track_pairs[k];
        index[a][b] = index[b][a] = track_width + 2 * k;
    }
    return index;
}();

struct TrackReference {
    std::array<std::bitset<track_columns>, track_columns> unordered{};

    bool read(std::istream& input) {
        constexpr unsigned max_words = (1 << track_width) / 64;
        unsigned words;
        if (!(input >> words) || words == 0 || words > max_words) return false;
        std::array<std::array<Mask, max_words>, track_columns> columns{};
        for (unsigned i = 0; i < track_width; ++i)
            for (unsigned word = 0; word < words; ++word)
                if (!(input >> columns[i][word])) return false;
        // Every output of the projected fourth is an input column, an AND or an OR.
        for (const auto [a, b] : track_pairs) {
            const auto lo = track_minimum[a][b];
            for (unsigned word = 0; word < words; ++word) {
                columns[lo][word] = columns[a][word] & columns[b][word];
                columns[lo + 1][word] = columns[a][word] | columns[b][word];
            }
        }
        for (unsigned a = 0; a < track_columns; ++a) {
            for (unsigned b = a + 1; b < track_columns; ++b) {
                Mask below = 0, above = 0;
                for (unsigned word = 0; word < words && !(below && above); ++word) {
                    below |= columns[b][word] & ~columns[a][word];
                    above |= columns[a][word] & ~columns[b][word];
                }
                if (below && above) {
                    unordered[a].set(b);
                    unordered[b].set(a);
                }
            }
        }
        return true;
    }
};

struct TrackPlacement {
    unsigned reference;
    Wires high;
    bool dual;
    std::array<unsigned, track_width> wires;
    std::array<int, width> label;
};

using Fourth = std::vector<std::pair<unsigned, unsigned>>;

class SharedTrackScopes {
    std::vector<TrackReference> references;
    std::vector<TrackPlacement> placements;

public:
    bool read(std::istream& input) {
        unsigned count;
        if (!(input >> count) || !count) return false;
        references.resize(count);
        for (auto& ref : references)
            if (!ref.read(input)) return false;
        if (!(input >> count)) return false;
        placements.resize(count);
        for (auto& place : placements) {
            unsigned dual;
            if (!(input >> place.reference >> place.high >> dual) || place.reference >= references.size()
                || place.high >> width || dual > 1) return false;
            place.dual = dual;
            place.label.fill(-1);
            for (unsigned i = 0; i < track_width; ++i) {
                unsigned wire;
                if (!(input >> wire) || wire >= width || place.label[wire] >= 0 || (place.high >> wire & 1))
                    return false;
                place.wires[i] = wire;
                place.label[wire] = i;
            }
        }
        return true;
    }

    std::vector<EdgeSet> scopes(const Fourth& fourth, const EdgeSet& available, const EdgeSet& selected) const {
        const auto legal = available | selected;
        std::vector<EdgeSet> result;
        std::unordered_set<EdgeSet> seen;
        for (const auto& place : placements) {
            const auto& unordered = references[place.reference].unordered;
            auto routed = place.wires;
            std::array<unsigned, track_width> columns;
            for (unsigned i = 0; i < track_width; ++i) columns[i] = i;
            Wires marked = 0;
            for (const auto [a, b] : fourth) {
                const auto i = place.label[a], j = place.label[b];
                if (i >= 0 && j >= 0) {
                    if (unordered[i][j]) marked |= (Wires(1) << i) | (Wires(1) << j);
                    const auto lo = track_minimum[i][j];
                    columns[i] = lo + place.dual;
                    columns[j] = lo + !place.dual;
                } else if (i >= 0 && !(place.high >> b & 1)) {
                    routed[i] = b;
                } else if (j >= 0 && (place.high >> a & 1)) {
                    routed[j] = a;
                }
            }
            EdgeSet scope;
            for (; marked; marked &= marked - 1) {
                const unsigned i = __builtin_ctz(marked);
                for (unsigned j = 0; j < track_width; ++j) {
                    if (!unordered[columns[i]][columns[j]]) continue;
                    const auto edge = numbering[routed[i]][routed[j]];
                    if (legal[edge]) scope.set(edge);
                }
            }
            if ((scope & selected).any()) continue;
            if (scope.none()) return {scope};
            if (seen.insert(scope).second) result.push_back(scope);
        }
        return result;
    }
};

// A one-hit requirement allows any number of its edges, provided at least one
// is selected. Once every requirement is hit, the ordinary join can finish.
class ScopedSearch {
    CatalogueJoin& join;
    const std::vector<EdgeSet>& scopes;
    const std::vector<ConditionalHit>* conditions;

public:
    ScopedSearch(CatalogueJoin& join, const std::vector<EdgeSet>& scopes,
                 const std::vector<ConditionalHit>* conditions) : join(join), scopes(scopes), conditions(conditions) {}

    bool search(EdgeSet available, const EdgeSet& selected) {
        EdgeSet required;
        unsigned smallest = ambient_edges + 1;
        for (const auto& scope : scopes) {
            if ((scope & selected).any()) continue;
            const auto next = scope & available;
            const unsigned count = next.count();
            if (!count) return false;
            if (count < smallest) {
                smallest = count;
                required = next;
            }
        }
        if (required.none()) return join.search(available, selected, conditions);

        // When a catalogue view has fewer remaining rows, branch on that view.
        for (const auto& view : join.views) {
            if (smallest <= 1) break;
            const auto size = (view.scope & selected).count();
            if (join.intersects(view.offset, view.rows->by_size[size])) continue;
            unsigned count = 0;
            for (std::size_t i = 0; i < view.rows->all.size(); ++i)
                count += __builtin_popcountll(join.domain[view.offset + i]);
            if (count >= smallest) continue;
            smallest = count;
            required.reset();
            for (const auto& [edge, support] : view.choices)
                if (available[edge] && join.intersects(view.offset, *support)) required.set(edge);
            if (required.none()) return false;
        }
        const auto mark = join.undo.size();
        for (int edge = 0; edge < ambient_edges; ++edge) {
            if (!required[edge]) continue;
            auto chosen = selected;
            chosen.set(edge);
            const auto removed = available & conflicts[edge].mask;
            auto adjacent = removed;
            adjacent.reset(edge);
            const auto branch = join.undo.size();
            if (join.restrict_edge(edge, true) && exclude(join, adjacent) && search(available & ~removed, chosen)) {
                join.rewind(mark);
                return true;
            }
            join.rewind(branch);
            // Choose the first edge of the tight scope present in a completion.
            available.reset(edge);
            if (!join.restrict_edge(edge, false)) break;
        }
        join.rewind(mark);
        return false;
    }
};

struct Enumeration {
    int id;
    std::uint64_t limit;
    std::uint64_t solutions = 0;
};

std::optional<std::array<Wires, width>> mates(const std::vector<ProjectedView>& views,
                                              const std::vector<MatchRows>& atlas, EdgeSet available,
                                              unsigned limit, std::vector<EdgeSet> scopes,
                                              const SharedTrackScopes* tracks = nullptr, const Fourth& fourth = {},
                                              Enumeration* enumeration = nullptr,
                                              const std::vector<ConditionalHit>* conditions = nullptr) {
    CatalogueJoin join(conflicts, enumeration ? enumeration->id : 0, enumeration != nullptr);
    if (enumeration) join.solution_limit = enumeration->limit;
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
    if (tracks) scopes = tracks->scopes(fourth, available, mandatory);
    ScopedSearch search(join, scopes, conditions);
    if (enumeration) {
        search.search(available, mandatory);
        enumeration->solutions = join.solutions;
        return result;
    }
    if (!search.search(available, mandatory)) return result;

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
                && search.search(available & ~removed, selected);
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
        if (exclude(join, removed) && search.search(available & ~removed, mandatory))
            add(wire, width);
        join.rewind(0);
        if (lower > limit) return std::nullopt;
    }
    return result;
}

bool read_edge_set(std::istream& input, EdgeSet& edges) {
    int size;
    if (!(input >> size) || size < 0 || size > ambient_edges) return false;
    for (int i = 0, number; i < size; ++i) {
        if (!(input >> number) || number < 0 || number >= ambient_edges) return false;
        edges.set(number);
    }
    return true;
}
}

int main(int argc, char** argv) {
    std::ios::sync_with_stdio(false);
    const std::string option = argc > 1 ? argv[1] : "";
    const bool conditional = option == "--projection-cuts" || option == "--enumerate-projection-cuts";
    const bool scoped = option == "--one-hit" || option == "--enumerate-one-hit" || conditional;
    const bool track_mode = option == "--shared-tracks" || option == "--enumerate-shared-tracks";
    const bool enumerate = option == "--enumerate-shared-tracks" || option == "--enumerate-one-hit"
        || option == "--enumerate-projection-cuts";
    const int limit_index = scoped || track_mode ? 2 : 1;
    if (argc > limit_index + 1) return 1;
    const auto limit = argc > limit_index ? std::stoull(argv[limit_index]) : width * width;
    if ((!enumerate && limit > width * width) || limit == std::numeric_limits<std::uint64_t>::max()) return 1;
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
    SharedTrackScopes tracks;
    if (track_mode && !tracks.read(std::cin)) return 1;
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
        std::vector<EdgeSet> scopes;
        if (scoped) {
            if (!(std::cin >> count) || count < 0) return 1;
            scopes.resize(count);
            for (auto& scope : scopes)
                if (!read_edge_set(std::cin, scope)) return 1;
        }
        std::vector<ConditionalHit> conditions;
        if (conditional) {
            if (!(std::cin >> count) || count < 0) return 1;
            conditions.resize(count);
            for (auto& [trigger, extensions] : conditions)
                if (!read_edge_set(std::cin, trigger) || !read_edge_set(std::cin, extensions)
                    || (trigger & extensions).any()) return 1;
        }
        Fourth fourth;
        if (track_mode) {
            if (!(std::cin >> count) || count < 0 || count > width / 2) return 1;
            Wires used = 0;
            for (int i = 0, a, b; i < count; ++i) {
                if (!(std::cin >> a >> b) || a < 0 || a >= b || b >= width) return 1;
                const Wires wires = (Wires(1) << a) | (Wires(1) << b);
                if (used & wires) return 1;
                used |= wires;
                fourth.emplace_back(a, b);
            }
        }
        const auto* cuts = conditions.empty() ? nullptr : &conditions;
        if (enumerate) {
            // One excess solution distinguishes exhaustion at the limit from truncation.
            Enumeration listing{id, limit + 1};
            mates(views, atlas, available, 0, std::move(scopes), track_mode ? &tracks : nullptr, fourth, &listing, cuts);
            std::cout << "s " << id << ' ' << listing.solutions << '\n';
            continue;
        }
        const auto domains = mates(views, atlas, available, static_cast<unsigned>(limit), std::move(scopes),
                                   track_mode ? &tracks : nullptr, fourth, nullptr, cuts);
        std::cout << id;
        if (domains)
            for (Wires options : *domains) std::cout << ' ' << options;
        std::cout << '\n';
    }
    return std::cin.eof() ? 0 : 1;
}
