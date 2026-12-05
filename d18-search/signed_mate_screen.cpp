#include <algorithm>
#include <array>
#include <bitset>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <limits>
#include <optional>
#include <string_view>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

#include "matching_catalogue_join.hpp"

namespace {
using namespace matching_catalogue;
constexpr unsigned edge_count = width * (width - 1) / 2;
constexpr unsigned narrow_edges = narrow * (narrow - 1) / 2;
constexpr unsigned full = (1u << width) - 1;
using Edges = std::bitset<edge_count>;
using Edge = std::pair<unsigned, unsigned>;
constexpr unsigned partition_width = edge_count + 1;
using Partitions = std::bitset<partition_width * partition_width>;

const auto edges = ordered_pairs<width>();
const auto& small_edges = narrow_pairs;

struct Catalogue {
    std::array<unsigned, narrow> mates{};
    std::vector<Edge> absent;
    unsigned required = (1u << narrow) - 1;
    unsigned minimum = narrow / 2;
    unsigned size = 0;
};

struct Projection {
    unsigned reference;
    std::array<unsigned, narrow> order;
};

struct Effect {
    Mask bit = 0;
    int first = -1;
    int second = -1;
};

struct Slice {
    unsigned pairs;
    std::array<unsigned, narrow> real;
    std::array<Effect, edge_count> effects{};
    Edges sensitive;
};

struct ElevenSlice {
    Wires real;
    Wires positive;
    Edges sorted_pairs;
    std::array<unsigned, width> first_mate{};
    Wires first_used = 0;
    Wires first_lower = 0;
    bool five_pairs = false;

    bool can_balance(Wires second_used, const std::array<unsigned, width>& second_mate) const {
        for (Wires starts = first_used & ~second_used; starts; starts &= starts - 1) {
            unsigned a = __builtin_ctz(starts);
            const bool forward = first_lower >> a & 1;
            while (true) {
                const unsigned b = first_mate[a];
                if (!(second_used >> b & 1)) return true;
                a = second_mate[b];
                if (!(first_used >> a & 1) || bool(first_lower >> a & 1) != forward) break;
            }
        }
        return false;
    }

    Wires fifth_support(const std::vector<unsigned>& fourth, std::array<Wires, width>& available) const {
        // S11 applies if both preparation layers can be made to use at most four comparisons.
        Wires routed = real;
        unsigned comparisons = 0;
        Wires second_used = 0;
        std::array<unsigned, width> second_mate, route;
        if (five_pairs)
            for (unsigned v = 0; v < width; ++v) route[v] = v;
        for (unsigned edge : fourth) {
            const auto [a, b] = edges[edge];
            const Wires left = 1u << a, right = 1u << b;
            if ((real & left) && (real & right)) {
                if (sorted_pairs[edge]) continue;
                if (++comparisons > (five_pairs ? 3u : 4u)) return 0;
                if (five_pairs) {
                    second_used |= left | right;
                    second_mate[a] = b;
                    second_mate[b] = a;
                }
            } else if (((real & left) && !(positive & right)) || ((positive & left) && (real & right))) {
                routed ^= left | right;
                if (five_pairs) std::swap(route[a], route[b]);
            }
        }
        if (five_pairs) {
            if (!can_balance(second_used, second_mate)) return 0;
            const auto forbid = [&](unsigned a, unsigned b) {
                available[a] &= ~(1u << b);
                available[b] &= ~(1u << a);
            };
            for (Wires rest = second_used; rest; rest &= rest - 1) {
                const unsigned a = __builtin_ctz(rest), b = second_mate[a];
                if (a < b) forbid(a, b);
            }
            for (Wires pairs = first_lower; pairs; pairs &= pairs - 1) {
                const unsigned a = __builtin_ctz(pairs), b = first_mate[a];
                const unsigned low = (second_used >> a & 1) ? std::min(a, second_mate[a]) : route[a];
                const unsigned high = (second_used >> b & 1) ? std::max(b, second_mate[b]) : route[b];
                forbid(low, high);
            }
        }
        return routed;
    }
};

using Projections = std::array<std::unordered_map<Mask, Projection>, narrow / 2 + 1>;

// Keep a subset of views if the remaining budget would exceed the memo key.
constexpr unsigned budget_views = std::numeric_limits<Mask>::digits - width;

struct OmissionSearch {
    const std::array<Wires, width>& available;
    const unsigned required;
    std::array<Mask, width> real{};
    std::array<std::array<Mask, width>, width> unsupported{};
    std::unordered_set<Mask> dead;

    bool search(unsigned free, Mask odd, Mask extra) {
        if (!free) return true;
        // The odd budget bits are determined by the free real endpoints.
        const Mask key = (Mask{free} << budget_views) | extra;
        if (dead.count(key)) return false;

        unsigned wire = 0, options = 0, fewest = width + 1;
        bool idle = false;
        for (unsigned rest = free; rest; rest &= rest - 1) {
            const unsigned v = __builtin_ctz(rest);
            unsigned mates = 0;
            for (unsigned candidates = available[v] & free; candidates; candidates &= candidates - 1) {
                const unsigned u = __builtin_ctz(candidates);
                const Mask once = real[v] ^ real[u];
                const Mask spend = unsupported[v][u] | (once & ~odd);
                if (!(spend & ~extra)) mates |= 1u << u;
            }
            const bool skip = !(required >> v & 1) && !(real[v] & ~odd & ~extra);
            const unsigned choices = __builtin_popcount(mates) + skip;
            if (choices < fewest) {
                wire = v;
                options = mates;
                idle = skip;
                fewest = choices;
            }
            if (fewest <= 1) break;
        }
        free ^= 1u << wire;
        if (idle && search(free, odd ^ real[wire], extra & ~(real[wire] & ~odd))) return true;
        for (unsigned rest = options; rest; rest &= rest - 1) {
            const unsigned u = __builtin_ctz(rest);
            const Mask once = real[wire] ^ real[u];
            const Mask spend = unsupported[wire][u] | (once & ~odd);
            if (search(free ^ (1u << u), odd ^ once, extra & ~spend)) return true;
        }
        dead.insert(key);
        return false;
    }
};

bool omission_match(const std::vector<Catalogue>& atlas, std::vector<ProjectedView>& views,
                    const std::array<Wires, width>& available, unsigned required,
                    const std::vector<Wires>& eleven = {}) {
    if (views.empty() && eleven.empty()) return true;
    std::sort(views.begin(), views.end(), [&](const auto& a, const auto& b) {
        const auto& left = atlas[a.reference];
        const auto& right = atlas[b.reference];
        if (left.minimum != right.minimum) return left.minimum > right.minimum;
        if (left.size != right.size) return left.size < right.size;
        if (a.reference != b.reference) return a.reference < b.reference;
        return a.destination < b.destination;
    });
    OmissionSearch search{available, required, {}, {}, {}};
    Mask odd = 0, extra = 0;
    const ProjectedView* previous = nullptr;
    unsigned n = 0;
    for (Wires support : eleven) {
        if (n == budget_views) break;
        const Mask bit = Mask{1} << n++;
        odd |= bit;
        for (Wires rest = support; rest; rest &= rest - 1)
            search.real[__builtin_ctz(rest)] |= bit;
    }
    for (const auto& view : views) {
        const auto& catalogue = atlas[view.reference];
        if (n == budget_views || catalogue.minimum < 3) break;
        if (previous && previous->reference == view.reference && previous->destination == view.destination) continue;
        previous = &view;
        const Mask bit = Mask{1} << n++;
        odd |= bit;
        if (catalogue.minimum == 3) extra |= bit;
        for (unsigned v : view.destination) search.real[v] |= bit;
        for (const auto& [a, b] : small_edges) {
            if (catalogue.mates[a] >> b & 1) continue;
            const unsigned u = view.destination[a], v = view.destination[b];
            search.unsupported[u][v] |= bit;
            search.unsupported[v][u] |= bit;
        }
    }
    return search.search(full, odd, extra);
}

bool projected_join(const std::vector<Catalogue>& atlas, const std::vector<MatchRows>& rows,
                    std::vector<ProjectedView>& views, const std::array<Wires, width>& available,
                    bool rank_rows) {
    const auto priority = [&](const auto& view) {
        return std::tie(atlas[view.reference].size, view.reference, view.destination);
    };
    std::sort(views.begin(), views.end(), [&](const auto& a, const auto& b) {
        return priority(a) < priority(b);
    });
    views.erase(std::unique(views.begin(), views.end(), [](const auto& a, const auto& b) {
        return a.reference == b.reference && a.destination == b.destination;
    }), views.end());
    std::vector<std::pair<unsigned, unsigned>> scores;
    if (rank_rows && views.size() > 32) {
        // A view with many stored rows can become tight after the other
        // projections rule out some of its mates. Rank the views for the
        // smaller joins by the rows still possible in the wide mate graph.
        if (views.size() > max_choice_views) views.resize(max_choice_views);
        scores.reserve(views.size());
        Words viable;
        for (unsigned index = 0; index < views.size(); ++index) {
            const auto& [reference, dest] = views[index];
            const auto& catalogue = rows[reference];
            viable.assign(catalogue.all.begin(), catalogue.all.end());
            for (auto possible = catalogue.possible; possible; possible &= possible - 1) {
                const unsigned edge = __builtin_ctzll(possible);
                const auto [a, b] = small_edges[edge];
                if (available[dest[a]] >> dest[b] & 1) continue;
                const auto& support = catalogue.support[edge];
                for (std::size_t i = 0; i < viable.size(); ++i) viable[i] &= ~support[i];
            }
            unsigned count = 0;
            for (const Mask word : viable) count += __builtin_popcountll(word);
            if (!count) return false;
            scores.emplace_back(count, index);
        }
        std::sort(scores.begin(), scores.end());
    }

    std::vector<ProjectedView> stage;
    for (unsigned limit : {8u, 32u, 128u, static_cast<unsigned>(max_choice_views)}) {
        const auto count = std::min<std::size_t>(limit, views.size());
        if (stage.size() == count) break;
        if (scores.empty()) {
            stage.insert(stage.end(), views.begin() + stage.size(), views.begin() + count);
        } else {
            while (stage.size() < count) stage.push_back(views[scores[stage.size()].second]);
        }
        if (!catalogue_driven(stage, rows, 0, &available, false)) return false;
    }
    return true;
}

bool project_view(const Projections& projections, const Slice& slice,
                  const std::vector<unsigned>& fourth, ProjectedView& view) {
    auto route = slice.real;
    Mask second = 0;
    for (unsigned edge : fourth) {
        const auto& [bit, a, b] = slice.effects[edge];
        second |= bit;
        if (b >= static_cast<int>(width)) route[a] = b - width;
        else if (a >= 0) std::swap(route[a], route[b]);
    }
    const auto& options = projections[slice.pairs];
    const auto found = options.find(second);
    if (found == options.end()) return false;
    const auto& projection = found->second;
    view.reference = projection.reference;
    for (unsigned i = 0; i < narrow; ++i) view.destination[i] = route[projection.order[i]];
    return true;
}

bool impose_mates(const Catalogue& catalogue, const ProjectedView& view,
                  std::array<Wires, width>& available, Wires& required) {
    const auto& destination = view.destination;
    for (auto [a, b] : catalogue.absent) {
        const unsigned u = destination[a], v = destination[b];
        available[u] &= ~(1u << v);
        available[v] &= ~(1u << u);
    }
    for (unsigned rest = catalogue.required; rest; rest &= rest - 1) {
        const unsigned a = __builtin_ctz(rest), u = destination[a];
        unsigned possible = 0;
        for (unsigned mates = catalogue.mates[a]; mates; mates &= mates - 1)
            possible |= 1u << destination[__builtin_ctz(mates)];
        for (unsigned removed = available[u] & ~possible; removed; removed &= removed - 1)
            available[__builtin_ctz(removed)] &= ~(1u << u);
        available[u] &= possible;
        required |= 1u << u;
    }
    for (unsigned rest = required; rest; rest &= rest - 1)
        if (!available[__builtin_ctz(rest)]) return false;
    return true;
}

bool admits_fifth(const std::vector<Catalogue>& atlas, const Projections& projections,
                  const std::vector<Slice>& slices, const std::vector<unsigned>& fourth,
                  bool use_omissions, const std::vector<MatchRows>& join_atlas,
                  const std::vector<ElevenSlice>& eleven_slices = {}) {
    unsigned used = 0;
    for (unsigned edge : fourth) {
        auto [a, b] = edges[edge];
        used |= (1u << a) | (1u << b);
    }
    std::array<Wires, width> available{};
    for (unsigned wire = 0; wire < width; ++wire) {
        const unsigned neighbours = used >> wire & 1 ? full : used;
        available[wire] = neighbours & ~(1u << wire);
    }
    unsigned required = 0;
    std::vector<ProjectedView> views;
    for (const Slice& slice : slices) {
        ProjectedView view;
        if (!project_view(projections, slice, fourth, view)) continue;
        const auto& catalogue = atlas[view.reference];
        if (!join_atlas.empty() || (use_omissions && catalogue.minimum >= 3)) views.push_back(view);
        if (!impose_mates(catalogue, view, available, required)) return false;
    }
    if (use_omissions) {
        if (!omission_match(atlas, views, available, required)) return false;
        if (!eleven_slices.empty()) {
            std::vector<Wires> supports;
            for (const auto& slice : eleven_slices)
                if (const Wires real = slice.fifth_support(fourth, available)) supports.push_back(real);
            std::sort(supports.begin(), supports.end());
            supports.erase(std::unique(supports.begin(), supports.end()), supports.end());
            if (!supports.empty() && !omission_match(atlas, views, available, required, supports)) return false;
        }
    }
    return join_atlas.empty() || projected_join(atlas, join_atlas, views, available, !use_omissions);
}

struct Scope {
    Edges edges;
    unsigned minimum;
};

struct ScopeWord {
    std::array<Mask, edge_count> hit{};
    Mask required = 0;
};

#ifdef CHECK_FOURTH_FAMILIES
struct FourthFamilies {
    using Rule = std::pair<Edges, Edges>;
    std::array<std::vector<Rule>, edge_count + 1> rules;

    bool read() {
        unsigned count;
        if (!(std::cin >> count)) return false;
        for (unsigned i = 0; i < count; ++i) {
            unsigned anchor, size, required, edge;
            Edges scope, pattern;
            if (!(std::cin >> anchor >> size >> required)
                || anchor > edge_count || size > edge_count || required > width / 2) return false;
            for (unsigned j = 0; j < size; ++j) {
                if (!(std::cin >> edge) || edge >= edge_count || scope[edge]) return false;
                scope.set(edge);
            }
            for (unsigned j = 0; j < required; ++j) {
                if (!(std::cin >> edge) || edge >= edge_count || !scope[edge] || pattern[edge]) return false;
                pattern.set(edge);
            }
            if (anchor == edge_count ? pattern.any() : !pattern[anchor]) return false;
            rules[anchor].emplace_back(scope, pattern);
        }
        return true;
    }

    bool rejects(const Edges& selected, const std::vector<unsigned>& chosen,
                 const Edges* remaining = nullptr) const {
        const auto possible = remaining ? selected | *remaining : selected;
        const auto matches = [&](const Rule& rule) {
            // Once the pattern is selected, only an extra scope edge can
            // escape it. If none is possible, the whole subtree is refuted.
            return (possible & rule.first) == rule.second
                && (!remaining || (selected & rule.second) == rule.second);
        };
        for (unsigned edge : chosen)
            if (std::any_of(rules[edge].begin(), rules[edge].end(), matches)) return true;
        return std::any_of(rules.back().begin(), rules.back().end(), matches);
    }
};
#endif

struct Fourths {
    const std::vector<Catalogue>& atlas;
    const Projections& projections;
    const std::vector<Slice>& slices;
    const std::vector<Scope>& scopes;
    const bool use_omissions;
    const std::vector<MatchRows>& join_atlas;
    const bool count_only;
    const bool fixed_views;
    std::array<Edges, edge_count> conflicts{};
    std::array<std::vector<Edge>, edge_count> triple_conflicts{};
    std::array<std::array<std::vector<Edges>, width>, width> augmentations{};
    bool use_augmentations = false;
    std::vector<ElevenSlice> eleven_slices;
    std::vector<std::array<unsigned, edge_count>> symmetry_edges;
    std::vector<ScopeWord> one_hit_scopes;
    std::array<Edges, edge_count> edges_through{};
    std::vector<unsigned> chosen;
    std::uint64_t count = 0;
#ifdef CHECK_FOURTH_FAMILIES
    FourthFamilies families;
    bool prune_families = false;
#endif

    Fourths(const std::vector<Catalogue>& catalogues, const Projections& labels,
            const std::vector<Slice>& views, const std::vector<Scope>& bounds, bool omissions,
            const std::vector<MatchRows>& rows, bool count_only, bool fixed_views)
        : atlas(catalogues), projections(labels), slices(views), scopes(bounds), use_omissions(omissions),
          join_atlas(rows), count_only(count_only), fixed_views(fixed_views) {
        std::array<Edges, width> incident{};
        Edges seen;
        for (unsigned edge = 0; edge < edges.size(); ++edge) {
            const auto [a, b] = edges[edge];
            incident[a].set(edge);
            incident[b].set(edge);
            seen.set(edge);
            edges_through[edge] = seen;
        }
        for (unsigned edge = 0; edge < edges.size(); ++edge) {
            const auto [a, b] = edges[edge];
            conflicts[edge] = incident[a] | incident[b];
        }
    }

    bool can_augment(const Edges& selected) const {
        if (!use_augmentations || chosen.size() == width / 2) return false;
        Wires idle = full;
        for (unsigned edge : chosen) {
            const auto [a, b] = edges[edge];
            idle &= ~((1u << a) | (1u << b));
        }
        for (Wires first = idle; first; first &= first - 1) {
            const unsigned a = __builtin_ctz(first);
            for (Wires second = first & (first - 1); second; second &= second - 1) {
                const unsigned b = __builtin_ctz(second);
                for (const auto& trigger : augmentations[a][b])
                    if ((trigger & selected) == trigger) return true;
            }
        }
        return false;
    }

    bool hits_all_scopes() const {
        for (const auto& scope : one_hit_scopes) {
            Mask covered = 0;
            for (unsigned edge : chosen) covered |= scope.hit[edge];
            if (covered != scope.required) return false;
        }
        return true;
    }

    void report(const Edges& selected) {
        if (can_augment(selected) || !hits_all_scopes()) return;
        ++count;
        if (count_only) return;
#ifdef CHECK_FOURTH_FAMILIES
        if (families.rejects(selected, chosen)) return;
#endif
        if (!admits_fifth(atlas, projections, slices, chosen, use_omissions, join_atlas, eleven_slices)) return;
        std::cout << 'm';
        for (unsigned edge : chosen) std::cout << ' ' << edge;
        std::cout << '\n';
    }

    Edges after_choice(Edges remaining, const Edges& selected, unsigned edge) const {
        remaining &= ~conflicts[edge];
        for (auto [a, b] : triple_conflicts[edge]) {
            if (selected[a]) remaining.reset(b);
            if (selected[b]) remaining.reset(a);
        }
        return remaining;
    }

    // Return whether the current matching can be reported and whether it can be extended.
    std::pair<bool, bool> canonical(const Edges& remaining, const Edges& selected) const {
        bool current = true;
        for (const auto& order : symmetry_edges) {
            Edges image;
            unsigned first_new = edge_count;
            for (unsigned edge : chosen) {
                const unsigned mapped = order[edge];
                image.set(mapped);
                if (!selected[mapped]) first_new = std::min(first_new, mapped);
            }
            if (first_new == edge_count || ((selected & ~image) & edges_through[first_new]).any()) continue;
            current = false;
            // A remaining edge at or before the first difference is necessary
            // to prevent this symmetry from lowering every extension.
            if ((remaining & edges_through[first_new]).none()) return {false, false};
        }
        return {current, true};
    }

    bool fixed_view_obstruction(const Edges& remaining) const {
        if (!fixed_views || remaining.none() || chosen.size() < 4) return false;
        std::array<Wires, width> available;
        for (unsigned v = 0; v < width; ++v) available[v] = full ^ (1u << v);
        Wires required = 0;
        unsigned seen = 0;
        for (const Slice& slice : slices) {
            // Every extension has the same comparison mask and wire map in this slice.
            if ((remaining & slice.sensitive).any()) continue;
            ProjectedView view;
            if (!project_view(projections, slice, chosen, view)) continue;
            if (!impose_mates(atlas[view.reference], view, available, required)) return true;
            if (++seen == 32) break;
        }
        return false;
    }

    template<class Child>
    void choose(Edges remaining, Edges selected, const Edges& choices, Child child) {
        constexpr unsigned word_bits = std::numeric_limits<Mask>::digits;
        const Edges low_word(std::numeric_limits<Mask>::max());
        for (unsigned base = 0; base < edge_count; base += word_bits) {
            for (Mask word = ((choices >> base) & low_word).to_ullong(); word; word &= word - 1) {
                const unsigned edge = base + __builtin_ctzll(word);
                remaining.reset(edge);
                chosen.push_back(edge);
                auto next = selected;
                next.set(edge);
                child(after_choice(remaining, selected, edge), next);
                chosen.pop_back();
            }
        }
    }

    void extend(Edges remaining, Edges selected) {
#ifdef CHECK_FOURTH_FAMILIES
        if (prune_families && families.rejects(selected, chosen, &remaining)) return;
#endif
        const auto [current, extendable] = canonical(remaining, selected);
        if (!extendable || fixed_view_obstruction(remaining)) return;
        if (current && !chosen.empty()) report(selected);
        choose(remaining, selected, remaining, [this](Edges rest, Edges next) { extend(rest, next); });
    }

    std::optional<Edges> unmet_scope(const Edges& remaining, const Edges& selected) const {
        Edges branch;
        unsigned best_count = std::numeric_limits<unsigned>::max(), best_needed = 1;
        for (const auto& scope : scopes) {
            const auto taken = (selected & scope.edges).count();
            if (taken >= scope.minimum) continue;
            const unsigned needed = scope.minimum - taken;
            if (needed > width / 2 - chosen.size()) return std::nullopt;
            const Edges choices = remaining & scope.edges;
            const unsigned options = choices.count();
            if (options < needed) return std::nullopt;
            if (std::uint64_t(options) * best_needed < std::uint64_t(best_count) * needed) {
                branch = choices;
                best_count = options;
                best_needed = needed;
            }
        }
        return branch;
    }

    void visit(Edges remaining, Edges selected) {
        const auto branch = unmet_scope(remaining, selected);
        if (!branch) return;
        if (branch->none()) {
            extend(remaining, selected);
            return;
        }
#ifdef CHECK_FOURTH_FAMILIES
        if (prune_families && families.rejects(selected, chosen, &remaining)) return;
#endif
        // Any completion must add an edge from the unmet scope.
        // Partition those completions by their first such edge.
        choose(remaining, selected, *branch, [this](Edges rest, Edges next) { visit(rest, next); });
    }

    template<class Search>
    void partition(unsigned id, Partitions& saved, Search search) {
        if (saved[id]) {
            saved.reset(id);
            std::cout << "p " << id << std::endl;
            return;
        }
        const auto before = count;
        search();
        std::cout << "p " << id << ' ' << count - before << std::endl;
    }

    // Keep the same search paths and output order as visit and extend.
    // Checkpoint the singleton reports and the subtrees at depth two.
    void checkpoint(Edges remaining, Edges selected, bool scoped, Partitions& saved) {
        if (chosen.size() == 2) {
            const unsigned id = (chosen[0] + 1) * partition_width + chosen[1] + 1;
            partition(id, saved, [&] {
                if (scoped) visit(remaining, selected);
                else extend(remaining, selected);
            });
            return;
        }
        if (scoped) {
            const auto branch = unmet_scope(remaining, selected);
            if (!branch) return;
            if (branch->any()) {
                choose(remaining, selected, *branch, [&](Edges rest, Edges next) {
                    checkpoint(rest, next, true, saved);
                });
                return;
            }
        }
        const auto [current, extendable] = canonical(remaining, selected);
        if (!extendable || fixed_view_obstruction(remaining)) return;
        if (current && !chosen.empty())
            partition((chosen[0] + 1) * partition_width, saved, [&] { report(selected); });
        choose(remaining, selected, remaining, [&](Edges rest, Edges next) {
            checkpoint(rest, next, false, saved);
        });
    }
};

bool read_catalogue(Catalogue& catalogue, std::vector<MatchRows>* join_atlas) {
    Mask scope;
    if (!(std::cin >> scope >> catalogue.size) || !catalogue.size || scope >> narrow_edges) return false;
    Mask possible = 0;
    std::vector<Mask> rows;
    for (unsigned i = 0; i < catalogue.size; ++i) {
        Mask row;
        if (!(std::cin >> row) || (row & ~scope)) return false;
        possible |= row;
        if (join_atlas) rows.push_back(row);
        unsigned occupied = 0;
        for (Mask rest = row; rest; rest &= rest - 1) {
            auto [a, b] = small_edges[__builtin_ctzll(rest)];
            const unsigned wires = (1u << a) | (1u << b);
            if (occupied & wires) return false;
            occupied |= wires;
        }
        catalogue.minimum = std::min(catalogue.minimum, static_cast<unsigned>(__builtin_popcount(occupied) / 2));
        catalogue.required &= occupied;
    }
    if (join_atlas) join_atlas->emplace_back(scope, rows);
    for (Mask rest = scope; rest; rest &= rest - 1) {
        const unsigned index = __builtin_ctzll(rest);
        const auto [a, b] = small_edges[index];
        if (possible >> index & 1) {
            catalogue.mates[a] |= 1u << b;
            catalogue.mates[b] |= 1u << a;
        } else {
            catalogue.absent.push_back({a, b});
        }
    }
    return true;
}

template <std::size_t size>
bool read_permutation(std::array<unsigned, size>& order, unsigned limit) {
    unsigned wires = 0;
    for (unsigned& wire : order) {
        if (!(std::cin >> wire) || wire >= limit || (wires >> wire & 1)) return false;
        wires |= 1u << wire;
    }
    return true;
}

bool read_slice(Slice& slice) {
    if (!(std::cin >> slice.pairs) || slice.pairs > narrow / 2 || !read_permutation(slice.real, width))
        return false;
    unsigned count;
    if (!(std::cin >> count) || count > edge_count) return false;
    for (unsigned i = 0; i < count; ++i) {
        unsigned edge;
        Effect effect;
        if (!(std::cin >> edge >> effect.bit >> effect.first >> effect.second)
            || edge >= edge_count || effect.bit >> narrow_edges)
            return false;
        if (effect.first == -1) {
            if (effect.second != -1) return false;
        } else if (effect.first < 0 || effect.first >= static_cast<int>(narrow)
                   || effect.second < 0 || (effect.second >= static_cast<int>(narrow)
                   && (effect.second < static_cast<int>(width) || effect.second >= static_cast<int>(2 * width)))) {
            return false;
        }
        slice.effects[edge] = effect;
        slice.sensitive.set(edge, effect.bit || effect.first >= 0);
    }
    return true;
}

bool read_eleven_slice(ElevenSlice& slice) {
    unsigned count;
    if (!(std::cin >> slice.real >> slice.positive >> count)
        || (slice.real | slice.positive) > full || (slice.real & slice.positive)
        || __builtin_popcount(slice.real) != 11 || count > 5)
        return false;
    slice.five_pairs = count == 5;
    unsigned reversed = 0;
    if (slice.five_pairs && (!(std::cin >> reversed) || reversed >> count)) return false;
    Wires used = 0;
    for (unsigned i = 0; i < count; ++i) {
        unsigned edge;
        if (!(std::cin >> edge) || edge >= edge_count) return false;
        const auto [a, b] = edges[edge];
        const Wires endpoints = (1u << a) | (1u << b);
        if ((endpoints & ~slice.real) || (used & endpoints)) return false;
        used |= endpoints;
        slice.sorted_pairs.set(edge);
        if (slice.five_pairs) {
            slice.first_mate[a] = b;
            slice.first_mate[b] = a;
            slice.first_lower |= 1u << ((reversed >> i & 1) ? b : a);
        }
    }
    slice.first_used = used;
    return true;
}

int check_fourth_list(const std::vector<Catalogue>& atlas, const Projections& projections,
                      const std::vector<Slice>& slices, const std::vector<MatchRows>& join_atlas,
                      bool use_omissions, const std::vector<ElevenSlice>& eleven_slices) {
    unsigned count;
    if (!(std::cin >> count)) return 1;
    for (unsigned index = 0; index < count; ++index) {
        unsigned size;
        if (!(std::cin >> size) || size > width / 2) return 1;
        std::vector<unsigned> fourth(size);
        Wires used = 0;
        for (unsigned& edge : fourth) {
            if (!(std::cin >> edge) || edge >= edges.size()) return 1;
            const auto [a, b] = edges[edge];
            const Wires endpoints = (1u << a) | (1u << b);
            if (used & endpoints) return 1;
            used |= endpoints;
        }
        std::cout << index << ' '
                  << admits_fifth(atlas, projections, slices, fourth, use_omissions, join_atlas, eleven_slices) << '\n';
    }
    return 0;
}
}

int main(int argc, char** argv) {
    std::ios::sync_with_stdio(false);
    const std::string_view last = argc > 1 ? argv[argc - 1] : "";
    const bool plan = last == "--checkpoint-plan";
    const bool checkpoint = last == "--checkpoint";
    const int end = argc - (plan || checkpoint);
    const bool fixed_views = end > 1 && std::string_view(argv[end - 1]) == "--fixed-views";
    const int flags_end = end - fixed_views;
#ifdef CHECK_FOURTH_FAMILIES
    const bool prune_families = flags_end > 1 && std::string_view(argv[flags_end - 1]) == "--prune-families";
    const int arguments = flags_end - prune_families;
#else
    const int arguments = flags_end;
#endif
    const std::string_view option = arguments == 2 ? argv[1] : "";
    const bool test_eleven = option == "--check-list-eleven";
    const bool test_list = option == "--check-list" || option == "--check-list-join" || test_eleven;
    const bool count_only = option == "--count";
    const bool use_join = option == "--join" || test_list;
    const bool use_omissions = (use_join && option != "--check-list-join") || option == "--omissions";
    if (arguments != 1 && !use_join && !use_omissions && !count_only) return 1;
    unsigned count;
    Partitions saved;
    if (plan) {
        if (test_list) return 1;
        saved.set();
    } else if (checkpoint) {
        if (test_list || !(std::cin >> count) || count > saved.size()) return 1;
        for (unsigned i = 0; i < count; ++i) {
            unsigned id;
            if (!(std::cin >> id) || id >= saved.size() || saved[id]) return 1;
            saved.set(id);
        }
    }
#ifdef CHECK_FOURTH_FAMILIES
    FourthFamilies families;
    if (!test_list && !families.read()) return 1;
#endif
    if (!(std::cin >> count) || !count) return 1;
    std::vector<Catalogue> atlas(count);
    std::vector<MatchRows> join_atlas;
    for (auto& catalogue : atlas)
        if (!read_catalogue(catalogue, use_join ? &join_atlas : nullptr)) return 1;
    Projections projections;
    if (!(std::cin >> count)) return 1;
    for (unsigned i = 0; i < count; ++i) {
        unsigned pairs;
        Mask second;
        Projection projection;
        if (!(std::cin >> pairs >> second >> projection.reference)
            || pairs >= projections.size() || second >> narrow_edges || projection.reference >= atlas.size()
            || !read_permutation(projection.order, narrow)
            || !projections[pairs].emplace(second, projection).second)
            return 1;
    }
    if (!(std::cin >> count)) return 1;
    std::vector<Slice> slices(count);
    for (auto& slice : slices)
        if (!read_slice(slice)) return 1;
    if (test_list) {
        std::vector<ElevenSlice> eleven_slices;
        if (test_eleven) {
            if (!(std::cin >> count)) return 1;
            eleven_slices.resize(count);
            for (auto& slice : eleven_slices)
                if (!read_eleven_slice(slice)) return 1;
        }
        return check_fourth_list(atlas, projections, slices, join_atlas, use_omissions, eleven_slices);
    }
    Edges available;
    unsigned edge;
    if (!(std::cin >> count) || count > edge_count) return 1;
    for (unsigned i = 0; i < count; ++i) {
        if (!(std::cin >> edge) || edge >= edge_count) return 1;
        available.set(edge);
    }
    if (!(std::cin >> count)) return 1;
    std::vector<Scope> scopes(count);
    for (auto& scope : scopes) {
        unsigned size;
        if (!(std::cin >> size >> scope.minimum) || size > edge_count || !scope.minimum) return 1;
        for (unsigned i = 0; i < size; ++i) {
            if (!(std::cin >> edge) || edge >= edge_count || !available[edge]) return 1;
            scope.edges.set(edge);
        }
    }
    Fourths fourths(atlas, projections, slices, scopes, use_omissions, join_atlas, count_only, fixed_views);
#ifdef CHECK_FOURTH_FAMILIES
    fourths.families = std::move(families);
    fourths.prune_families = prune_families && !count_only;
#endif
    if (std::cin >> count) {
        for (unsigned i = 0; i < count; ++i) {
            unsigned first, second;
            if (!(std::cin >> first >> second) || first >= edge_count || second >= edge_count
                || !available[first] || !available[second] || fourths.conflicts[first][second])
                return 1;
            fourths.conflicts[first].set(second);
            fourths.conflicts[second].set(first);
        }
    } else if (!std::cin.eof()) {
        return 1;
    }
    if (std::cin >> count) {
        for (unsigned i = 0; i < count; ++i) {
            std::array<unsigned, 3> triple;
            Edges selected;
            for (unsigned& edge : triple) {
                if (!(std::cin >> edge) || edge >= edge_count || !available[edge]
                    || (selected & fourths.conflicts[edge]).any())
                    return 1;
                selected.set(edge);
            }
            const auto [a, b, c] = triple;
            fourths.triple_conflicts[a].emplace_back(b, c);
            fourths.triple_conflicts[b].emplace_back(a, c);
            fourths.triple_conflicts[c].emplace_back(a, b);
        }
    } else if (!std::cin.eof()) {
        return 1;
    }
    if (std::cin >> count) {
        fourths.use_augmentations = count != 0;
        for (unsigned i = 0; i < count; ++i) {
            unsigned target, size;
            if (!(std::cin >> target >> size) || target >= edge_count || size < 1 || size > 2) return 1;
            const auto [a, b] = edges[target];
            Wires used = (1u << a) | (1u << b);
            Edges trigger;
            for (unsigned j = 0; j < size; ++j) {
                if (!(std::cin >> edge) || edge >= edge_count || !available[edge]) return 1;
                const auto [c, d] = edges[edge];
                const Wires endpoints = (1u << c) | (1u << d);
                if (used & endpoints) return 1;
                used |= endpoints;
                trigger.set(edge);
            }
            fourths.augmentations[a][b].push_back(trigger);
        }
    } else if (!std::cin.eof()) {
        return 1;
    }
    if (std::cin >> count) {
        if (!use_omissions && count) return 1;
        fourths.eleven_slices.resize(count);
        for (auto& slice : fourths.eleven_slices)
            if (!read_eleven_slice(slice)) return 1;
    } else if (!std::cin.eof()) {
        return 1;
    }
    if (std::cin >> count) {
        std::array<std::array<unsigned, width>, width> edge_id{};
        for (unsigned i = 0; i < edges.size(); ++i) {
            const auto [a, b] = edges[i];
            edge_id[a][b] = edge_id[b][a] = i;
        }
        for (unsigned i = 0; i < count; ++i) {
            std::array<unsigned, width> permutation;
            if (!read_permutation(permutation, width)) return 1;
            auto& order = fourths.symmetry_edges.emplace_back();
            for (unsigned j = 0; j < edges.size(); ++j) {
                const auto [a, b] = edges[j];
                order[j] = edge_id[permutation[a]][permutation[b]];
            }
        }
    } else if (!std::cin.eof()) {
        return 1;
    }
    if (std::cin >> count) {
        constexpr unsigned word_size = std::numeric_limits<Mask>::digits;
        for (unsigned i = 0; i < count; ++i) {
            const unsigned position = i % word_size;
            if (!position) fourths.one_hit_scopes.emplace_back();
            auto& word = fourths.one_hit_scopes.back();
            const Mask bit = Mask{1} << position;
            word.required |= bit;
            unsigned size;
            if (!(std::cin >> size) || size > edge_count) return 1;
            for (unsigned j = 0; j < size; ++j) {
                if (!(std::cin >> edge) || edge >= edge_count || !available[edge]) return 1;
                word.hit[edge] |= bit;
            }
        }
    } else if (!std::cin.eof()) {
        return 1;
    }
    if (plan || checkpoint) {
        fourths.checkpoint(available, {}, true, saved);
        if ((!plan && saved.any()) || !std::cout) return 1;
    } else {
        fourths.visit(available, {});
    }
    std::cout << "c " << fourths.count << '\n';
}
