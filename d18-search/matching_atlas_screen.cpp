// Decide many common-matching problems using a shared atlas of narrow catalogues.
#include <algorithm>
#include <array>
#include <bitset>
#include <limits>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <string_view>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

namespace {
constexpr int width = 18;
constexpr int narrow = 9;
constexpr int max_views = 32;
constexpr int max_choice_views = 594;
using Mask = std::uint64_t;
using Wires = std::uint32_t;
using Choices = std::array<Mask, max_views>;
using Domain = std::unordered_set<Mask>;

std::vector<std::pair<int, int>> edges;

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

struct View {
    Catalogue* catalogue;
    std::array<int, narrow> destination;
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
std::uint64_t common_matching(const std::vector<View>& views, int id,
                              const std::array<Wires, width>* active) {
    std::array<Wires, width> can{}, blocked{};
    std::array<int, width> occurrences{};
    Wires required = 0;
    for (const auto& [catalogue, dest] : views) {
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
        const auto& [catalogue, dest] = views[j];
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


constexpr int ambient_edges = width * (width - 1) / 2;
using EdgeSet = std::bitset<ambient_edges>;
using Words = std::vector<Mask>;

struct MatchRows {
    Words all;
    std::array<Words, narrow / 2 + 1> by_size;
    std::array<Words, narrow * (narrow - 1) / 2> support;

    explicit MatchRows(const Catalogue& catalogue) {
        const auto count = (catalogue.matches.size() + 63) / 64;
        all.resize(count);
        for (auto& size : by_size) size.resize(count);
        for (auto& edge : support) edge.resize(count);
        for (std::size_t i = 0; i < catalogue.matches.size(); ++i) {
            const auto word = i / 64;
            const auto bit = Mask(1) << (i % 64);
            all[word] |= bit;
            const auto matching = catalogue.matches[i];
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

struct CatalogueJoin {
    std::vector<ChoiceView> views;
    std::array<std::vector<EdgeUpdate>, ambient_edges> updates;
    Words domain;
    std::vector<std::pair<std::size_t, Mask>> undo;
    const std::array<EdgeSet, ambient_edges>& conflicts;
    int id;
    bool enumerate;
    std::uint64_t solutions = 0;

    CatalogueJoin(const std::array<EdgeSet, ambient_edges>& conflicts, int id, bool enumerate)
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
    bool search(EdgeSet available, EdgeSet selected) {
        const ChoiceView* tight = nullptr;
        unsigned smallest = std::numeric_limits<unsigned>::max();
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
            if (!enumerate) return true;
            emit(selected);
            // Unscoped edges can still matter to a later layer.
            for (int edge = 0; edge < ambient_edges; ++edge)
                if (available[edge]) extensions.emplace_back(edge, nullptr);
        }
        const auto& candidates = tight ? tight->choices : extensions;
        const auto mark = undo.size();
        for (const auto& [edge, support] : candidates) {
            if (!available[edge] || (tight && !intersects(tight->offset, *support))) continue;
            const auto branch = undo.size();
            bool possible = restrict_edge(edge, true);
            const auto conflicts_now = available & conflicts[edge];
            for (int k = 0; possible && k < ambient_edges; ++k) {
                if (k != edge && conflicts_now[k]) possible = restrict_edge(k, false);
            }
            auto chosen = selected;
            chosen.set(edge);
            if (possible && search(available & ~conflicts_now, chosen)) {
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

std::uint64_t catalogue_driven(const std::vector<View>& views, const std::vector<Catalogue>& atlas,
                                const std::vector<MatchRows>& rows, int id,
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
        std::array<EdgeSet, ambient_edges> sets{};
        for (int a = 0; a < width; ++a)
            for (int b = a + 1; b < width; ++b)
                sets[numbering[a][b]] = incident[a] | incident[b];
        return sets;
    }();
    CatalogueJoin join(conflicts, id, enumerate);
    EdgeSet possible, forbidden;
    for (const auto& [catalogue, dest] : views) {
        const auto& match_rows = rows[catalogue - atlas.data()];
        ChoiceView view{join.domain.size(), &match_rows, {}, {}};
        for (auto todo = catalogue->scope; todo; todo &= todo - 1) {
            const int k = __builtin_ctzll(todo);
            const auto [a, b] = edges[k];
            const int edge = numbering[dest[a]][dest[b]];
            if (catalogue->possible >> k & 1) {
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

int main(int argc, char** argv) {
    std::cin.sync_with_stdio(false);
    const std::string_view option = argc == 2 ? argv[1] : "";
    const bool choice_enum = option == "--choice-enumerate";
    const bool enumerate = choice_enum || option == "--enumerate";
    const bool bounded = option == "--bounded-choice";
    const bool catalogue_choice = choice_enum || bounded || option == "--choice";
    if (argc != 1 && !enumerate && !catalogue_choice) return 1;
    for (int a = 0; a < narrow; ++a) {
        for (int b = a + 1; b < narrow; ++b) edges.emplace_back(a, b);
    }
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
        for (const auto& item : atlas) rows.emplace_back(item);
    }
    int id, size;
    while (std::cin >> id >> size) {
        if (size <= 0 || size > (catalogue_choice ? max_choice_views : max_views)) return 1;
        std::vector<View> views(size);
        for (auto& view : views) {
            int ref;
            if (!(std::cin >> ref) || ref < 0 || ref >= count) return 1;
            view.catalogue = &atlas[ref];
            Wires used = 0;
            for (int& v : view.destination) {
                if (!(std::cin >> v) || v < 0 || v >= width || (used >> v & 1)) return 1;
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
            catalogue_driven(views, atlas, rows, id, (enumerate || bounded) ? &active : nullptr, enumerate) :
            common_matching(views, id, enumerate ? &active : nullptr);
        if (enumerate) std::cout << "s ";
        std::cout << id << ' ' << matches << '\n';
    }
    return std::cin.eof() ? 0 : 1;
}
