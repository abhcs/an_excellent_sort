// Enumerate fourths by fixing one checked projection before branching on wide edges.
#define D18_CATALOGUE_NARROW 11
#include "matching_catalogue_join.hpp"
#include <functional>
#include <iterator>
#include <numeric>
#include <optional>
#include <queue>
#include <string_view>
#include <unordered_map>
#include <unordered_set>

namespace {
using namespace matching_catalogue;
const auto edges = ordered_pairs<width>();
constexpr unsigned edge_count = edges.size();

template<class Action>
void each_edge(const EdgeSet& mask, Action action) {
    constexpr auto bits = std::numeric_limits<Mask>::digits;
    const EdgeSet low(std::numeric_limits<Mask>::max());
    for (unsigned base = 0; base < edge_count; base += bits) {
        for (Mask word = ((mask >> base) & low).to_ullong(); word; word &= word - 1)
            action(base + __builtin_ctzll(word));
    }
}

struct Scope {
    EdgeSet edges;
    unsigned minimum;
};

struct ResidualCapacity {
    std::array<Wires, width> neighbours{};
    std::unordered_map<Wires, unsigned> memo;

    explicit ResidualCapacity(const EdgeSet& residual) {
        each_edge(residual, [&](unsigned edge) {
            const auto [a, b] = edges[edge];
            neighbours[a] |= Wires{1} << b;
            neighbours[b] |= Wires{1} << a;
        });
    }

    unsigned rank(Wires unused) {
        if (!unused) return 0;
        if (const auto found = memo.find(unused); found != memo.end()) return found->second;
        const unsigned a = __builtin_ctz(unused);
        const auto rest = unused & (unused - 1);
        const unsigned maximum = __builtin_popcount(unused) / 2;
        unsigned best = 0;
        for (auto mates = neighbours[a] & rest; mates && best < maximum; mates &= mates - 1) {
            const Wires b = mates & (~mates + 1);
            best = std::max(best, 1 + rank(rest ^ b));
        }
        if (best < maximum) best = std::max(best, rank(rest));
        return memo.emplace(unused, best).first->second;
    }
};

Wires occupied(const EdgeSet& comparisons) {
    Wires used = 0;
    each_edge(comparisons, [&](unsigned edge) {
        const auto [a, b] = edges[edge];
        used |= (Wires{1} << a) | (Wires{1} << b);
    });
    return used;
}

struct Pattern {
    EdgeSet edges;
    Wires wires;
};

struct Factor {
    EdgeSet scope;
    std::vector<Pattern> patterns;
};

bool read_edges(EdgeSet& mask, unsigned size) {
    if (size > edge_count) return false;
    for (unsigned i = 0; i < size; ++i) {
        unsigned edge;
        if (!(std::cin >> edge) || edge >= edge_count || mask[edge]) return false;
        mask.set(edge);
    }
    return true;
}

bool read_factor(Factor& factor) {
    unsigned size, count;
    if (!(std::cin >> size >> count) || size > narrow_pairs.size()
        || !read_edges(factor.scope, size)) return false;
    std::unordered_set<EdgeSet> distinct;
    for (unsigned i = 0; i < count; ++i) {
        EdgeSet pattern;
        unsigned length;
        if (!(std::cin >> length) || length > narrow / 2 || !read_edges(pattern, length)
            || (pattern & ~factor.scope).any() || !distinct.insert(pattern).second) return false;
        const Wires used = occupied(pattern);
        if (unsigned(__builtin_popcount(used)) != 2 * length) return false;
        factor.patterns.push_back({pattern, used});
    }
    return true;
}

// Two catalogue rows can coexist exactly when their overlap agrees and
// their remaining comparisons occupy disjoint wires.
void restrict_factor(Factor& left, const Factor& right, Wires right_wires) {
    const auto shared = left.scope & right.scope;
    std::unordered_map<EdgeSet, std::vector<Wires>> support;
    for (const auto& row : right.patterns)
        support[row.edges & shared].push_back(row.wires);
    for (auto& [common, wires] : support) {
        std::sort(wires.begin(), wires.end());
        wires.erase(std::unique(wires.begin(), wires.end()), wires.end());
    }
    auto unsupported = [&](const Pattern& row) {
        const auto common = row.edges & shared;
        const auto found = support.find(common);
        if (found == support.end()) return true;
        const auto forbidden = (row.wires & right_wires) & ~occupied(common);
        return std::none_of(found->second.begin(), found->second.end(),
                            [&](Wires wires) { return !(wires & forbidden); });
    };
    left.patterns.erase(std::remove_if(left.patterns.begin(), left.patterns.end(), unsupported),
                        left.patterns.end());
}

std::vector<std::size_t> incompatible_factors(std::vector<Factor>& factors, const EdgeSet& legal) {
    using Pending = std::pair<std::size_t, std::size_t>;
    std::priority_queue<Pending, std::vector<Pending>, std::greater<Pending>> pending;
    std::vector<Wires> wires;
    std::vector<std::vector<std::size_t>> dependencies(factors.size());
    for (std::size_t i = 0; i < factors.size(); ++i) {
        auto& factor = factors[i];
        wires.push_back(occupied(factor.scope));
        auto illegal = [&](const Pattern& row) { return (row.edges & ~legal).any(); };
        factor.patterns.erase(std::remove_if(factor.patterns.begin(), factor.patterns.end(), illegal),
                              factor.patterns.end());
        if (factor.patterns.empty()) return {i};
        dependencies[i] = {i};
        pending.emplace(factor.patterns.size(), i);
    }
    while (!pending.empty()) {
        const auto [size, right] = pending.top();
        pending.pop();
        if (size != factors[right].patterns.size()) continue;
        for (std::size_t left = 0; left < factors.size(); ++left) {
            if (left == right || !(wires[left] & wires[right])) continue;
            const auto before = factors[left].patterns.size();
            restrict_factor(factors[left], factors[right], wires[right]);
            const auto after = factors[left].patterns.size();
            if (after == before) continue;
            const auto& source = dependencies[right];
            auto& destination = dependencies[left];
            std::vector<std::size_t> joined;
            std::set_union(source.begin(), source.end(), destination.begin(), destination.end(),
                           std::back_inserter(joined));
            destination = std::move(joined);
            if (!after) return destination;
            pending.emplace(after, left);
        }
    }
    return {};
}

std::optional<EdgeSet> join_factors(const std::vector<Factor>& factors, const EdgeSet& decided,
                                    const EdgeSet& selected, Wires used, std::uint64_t& nodes) {
    ++nodes;
    std::vector<const Pattern*> choices;
    EdgeSet next_scope;
    for (const auto& factor : factors) {
        const auto shared = factor.scope & decided;
        const auto common = selected & shared;
        const auto forbidden = used & ~occupied(common);
        const bool resolved = (factor.scope & ~decided).none();
        std::vector<const Pattern*> compatible;
        for (const auto& row : factor.patterns) {
            if ((row.edges & shared) == common && !(row.wires & forbidden))
                compatible.push_back(&row);
            if (!compatible.empty() && resolved) break;
            if (!choices.empty() && compatible.size() == choices.size()) break;
        }
        if (compatible.empty()) return std::nullopt;
        if (!resolved && (choices.empty() || compatible.size() < choices.size())) {
            next_scope = factor.scope;
            choices = std::move(compatible);
        }
    }
    if (choices.empty()) return selected;
    for (const auto* row : choices) {
        auto result = join_factors(factors, decided | next_scope, selected | row->edges, used | row->wires, nodes);
        if (result) return result;
    }
    return std::nullopt;
}

auto endpoint_conflicts() {
    std::array<MatchingConflicts, edge_count> conflicts;
    for (unsigned i = 0; i < edge_count; ++i) {
        const auto [a, b] = edges[i];
        auto next = conflicts[i].adjacent.begin();
        for (unsigned j = 0; j < edge_count; ++j) {
            const auto [c, d] = edges[j];
            if (a != c && a != d && b != c && b != d) continue;
            conflicts[i].mask.set(j);
            if (j != i) *next++ = j;
        }
    }
    return conflicts;
}

struct Search {
    const std::array<MatchingConflicts, edge_count> conflicts = endpoint_conflicts();
    CatalogueJoin join{conflicts, 0, false};
    std::vector<Scope> scopes;
    std::vector<MatchRows> rows;
    std::vector<std::array<unsigned, edge_count>> symmetries;
    std::array<std::vector<ConditionalHit>, edge_count> single_guards;
    std::array<EdgeSet, edge_count> guard_partners;
    std::unordered_map<unsigned, std::vector<ConditionalHit>> paired_guards;
    std::uint64_t candidates = 0, nodes = 0, anchors = 0, capacity_refutations = 0, guard_refutations = 0;
    bool use_guards = false;
    bool count_only;

    explicit Search(bool count_only) : count_only(count_only) {}

    void place(const Factor& factor) {
        std::array<Mask, edge_count> bits{};
        Mask next = 1;
        each_edge(factor.scope, [&](unsigned edge) {
            bits[edge] = next;
            next <<= 1;
        });
        std::vector<Mask> patterns;
        for (const auto& pattern : factor.patterns) {
            Mask compact = 0;
            each_edge(pattern.edges, [&](unsigned edge) { compact |= bits[edge]; });
            patterns.push_back(compact);
        }
        const auto& table = rows.emplace_back(next - 1, patterns);
        ChoiceView view{join.domain.size(), &table, factor.scope, {}};
        each_edge(factor.scope, [&](unsigned edge) {
            const auto& support = table.support[__builtin_ctzll(bits[edge])];
            view.choices.emplace_back(edge, &support);
            join.updates[edge].push_back({view.offset, &support});
        });
        join.domain.insert(join.domain.end(), table.all.begin(), table.all.end());
        join.views.push_back(std::move(view));
    }

    bool canonical(const EdgeSet& selected) const {
        for (const auto& order : symmetries) {
            EdgeSet image;
            each_edge(selected, [&](unsigned edge) { image.set(order[edge]); });
            const auto difference = selected ^ image;
            bool decided = false, smaller = false;
            each_edge(difference, [&](unsigned edge) {
                if (!decided) {
                    smaller = image[edge];
                    decided = true;
                }
            });
            if (smaller) return false;
        }
        return true;
    }

    // Return the available edges in a tight unmet rule. An empty rule means
    // that the current matching already satisfies all of the requirements.
    std::optional<EdgeSet> unmet(const EdgeSet& available, const EdgeSet& selected) {
        EdgeSet branch;
        unsigned best_options = std::numeric_limits<unsigned>::max(), best_need = 1;
        for (const auto& [scope, minimum] : scopes) {
            const unsigned taken = (scope & selected).count();
            if (taken >= minimum) continue;
            const unsigned need = minimum - taken;
            const auto options = available & scope;
            const unsigned count = options.count();
            if (count < need) return std::nullopt;
            if (std::uint64_t(count) * best_need < std::uint64_t(best_options) * need) {
                branch = options;
                best_options = count;
                best_need = need;
            }
        }
        if (use_guards) {
            bool survives = true;
            const auto check = [&](const std::vector<ConditionalHit>& rules) {
                for (const auto& [trigger, extensions] : rules) {
                    if ((trigger & selected) != trigger || (extensions & selected).any()) continue;
                    const auto options = extensions & available;
                    const auto count = options.count();
                    if (!count) {
                        survives = false;
                        return;
                    }
                    if (std::uint64_t(count) * best_need < best_options) {
                        branch = options;
                        best_options = count;
                        best_need = 1;
                    }
                }
            };
            each_edge(selected, [&](unsigned edge) {
                if (!survives) return;
                check(single_guards[edge]);
                const auto partners = selected & guard_partners[edge];
                if (partners.any())
                    each_edge(partners, [&](unsigned partner) {
                        if (survives) check(paired_guards.at(edge * edge_count + partner));
                    });
            });
            if (!survives) {
                ++guard_refutations;
                return std::nullopt;
            }
        }
        for (const auto& view : join.views) {
            const auto size = (view.scope & selected).count();
            if (join.intersects(view.offset, view.rows->by_size[size])) continue;
            EdgeSet options;
            for (const auto& [edge, support] : view.choices)
                if (available[edge] && join.intersects(view.offset, *support)) options.set(edge);
            const unsigned count = options.count();
            if (!count) return std::nullopt;
            if (std::uint64_t(count) * best_need < best_options) {
                branch = options;
                best_options = count;
                best_need = 1;
            }
        }
        return branch;
    }

    void search(EdgeSet available, const EdgeSet& selected) {
        ++nodes;
        const auto branch = unmet(available, selected);
        if (!branch) return;
        if (branch->none() && selected.any() && canonical(selected)) {
            ++candidates;
            if (!count_only) {
                std::cout << 'm';
                each_edge(selected, [](unsigned edge) { std::cout << ' ' << edge; });
                std::cout << '\n';
            }
        }
        const auto mark = join.undo.size();
        bool possible = true;
        each_edge(branch->any() ? *branch : available, [&](unsigned edge) {
            if (!possible) return;
            const auto saved = join.undo.size();
            const auto removed = available & conflicts[edge].mask;
            bool supported = join.restrict_edge(edge, true);
            for (int neighbor : conflicts[edge].adjacent)
                if (supported && removed[neighbor]) supported = join.restrict_edge(neighbor, false);
            if (supported) {
                auto next = selected;
                next.set(edge);
                search(available & ~removed, next);
            }
            join.rewind(saved);
            available.reset(edge);
            possible = join.restrict_edge(edge, false);
        });
        join.rewind(mark);
    }

    void anchor(const Factor& factor, const EdgeSet& legal) {
        const auto residual = legal & ~factor.scope;
        std::vector<ResidualCapacity> capacities;
        for (const auto& scope : scopes) capacities.emplace_back(scope.edges & residual);
        for (const auto& pattern : factor.patterns) {
            const auto& selected = pattern.edges;
            if ((selected & ~legal).any()) continue;
            ++anchors;
            auto available = residual;
            const Wires unused = ((Wires{1} << width) - 1) & ~pattern.wires;
            each_edge(selected, [&](unsigned edge) {
                available &= ~conflicts[edge].mask;
            });
            bool supported = true;
            for (std::size_t i = 0; supported && i < scopes.size(); ++i) {
                const unsigned taken = (selected & scopes[i].edges).count();
                if (taken < scopes[i].minimum)
                    supported = capacities[i].rank(unused) >= scopes[i].minimum - taken;
            }
            if (!supported) {
                ++capacity_refutations;
                continue;
            }
            each_edge(~available, [&](unsigned edge) {
                if (supported) supported = join.restrict_edge(edge, selected[edge]);
            });
            if (supported) search(available, selected);
            join.rewind(0);
        }
    }
};
}

int main(int argc, char** argv) {
    std::ios::sync_with_stdio(false);
    bool count_only = false, guarded = false, projection_join = false;
    for (int i = 1; i < argc; ++i) {
        const std::string_view option = argv[i];
        if (option == "--count" && !count_only) count_only = true;
        else if (option == "--fourth-guards" && !guarded) guarded = true;
        else if (option == "--projection-join" && !projection_join) projection_join = true;
        else return 1;
    }
    unsigned size;
    EdgeSet legal;
    Search search(count_only);
    if (!(std::cin >> size) || !read_edges(legal, size) || !(std::cin >> size)) return 1;
    search.scopes.resize(size);
    for (auto& scope : search.scopes) {
        if (!(std::cin >> size >> scope.minimum) || !scope.minimum
            || !read_edges(scope.edges, size) || (scope.edges & ~legal).any()) return 1;
    }
    if (!(std::cin >> size)) return 1;
    search.symmetries.resize(size);
    for (auto& order : search.symmetries) {
        EdgeSet seen;
        for (auto& edge : order) {
            if (!(std::cin >> edge) || edge >= edge_count || seen[edge]) return 1;
            seen.set(edge);
        }
    }
    if (!(std::cin >> size) || !size) return 1;
    std::vector<Factor> factors(size);
    for (auto& factor : factors)
        if (!read_factor(factor)) return 1;
    if (projection_join) {
        if (count_only || guarded || !search.scopes.empty() || !search.symmetries.empty()) return 1;
        std::uint64_t nodes = 0;
        std::optional<EdgeSet> witness;
        auto incompatible = incompatible_factors(factors, legal);
        if (incompatible.empty()) witness = join_factors(factors, {}, {}, 0, nodes);
        std::cout << "p " << witness.has_value() << ' ' << nodes;
        for (const auto& factor : factors) std::cout << ' ' << factor.patterns.size();
        std::cout << '\n';
        if (witness) {
            std::cout << 'm';
            each_edge(*witness, [](unsigned edge) { std::cout << ' ' << edge; });
            std::cout << '\n';
        } else {
            if (incompatible.empty()) {
                incompatible.resize(factors.size());
                std::iota(incompatible.begin(), incompatible.end(), 0);
            }
            std::cout << 'f';
            for (auto index : incompatible) std::cout << ' ' << index;
            std::cout << '\n';
        }
        return 0;
    }
    if (guarded) {
        if (!(std::cin >> size)) return 1;
        search.use_guards = size != 0;
        for (unsigned i = 0; i < size; ++i) {
            unsigned edge, partner, required, escapes;
            ConditionalHit guard;
            if (!(std::cin >> edge >> partner >> required >> escapes) || edge >= edge_count
                || !required || required > unsigned(width / 2)
                || !read_edges(guard.trigger, required) || !read_edges(guard.extensions, escapes)
                || !guard.trigger[edge] || (guard.trigger & guard.extensions).any()
                || ((guard.trigger | guard.extensions) & ~legal).any()) return 1;
            if (required == 1) {
                if (partner != edge_count) return 1;
                search.single_guards[edge].push_back(guard);
            } else {
                if (partner >= edge_count || edge >= partner || !guard.trigger[partner]) return 1;
                search.guard_partners[edge].set(partner);
                search.paired_guards[edge * edge_count + partner].push_back(guard);
            }
        }
    }
    const auto anchor = std::min_element(factors.begin(), factors.end(), [](const auto& a, const auto& b) {
        return a.patterns.size() < b.patterns.size();
    });
    for (const auto& factor : factors) {
        EdgeSet possible;
        for (const auto& pattern : factor.patterns) possible |= pattern.edges;
        legal &= ~(factor.scope & ~possible);
    }
    search.rows.reserve(factors.size() - 1);
    for (auto it = factors.begin(); it != factors.end(); ++it)
        if (it != anchor) search.place(*it);
    search.anchor(*anchor, legal);
    std::cout << "c " << search.candidates << ' ' << search.nodes << ' '
              << search.anchors << ' ' << search.capacity_refutations;
    if (guarded) std::cout << ' ' << search.guard_refutations;
    std::cout << '\n';
}
