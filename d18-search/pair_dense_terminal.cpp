// Replay the adjacent-rank exchange relaxation for a dense two-layer ending.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>

using Layer = std::vector<std::pair<int, int>>;
using Row = std::array<unsigned char, 17>;

struct Step {
    unsigned index;
    uint32_t changed;
};

std::string key(const Row& row) {
    return std::string(reinterpret_cast<const char*>(row.data()), row.size());
}

struct Column {
    std::vector<Row> rows;
    std::unordered_map<std::string, unsigned> ids;
    std::vector<std::array<std::vector<Step>, 16>> next;

    Column(const Row& target, const Layer& final, const Layer& penultimate, bool fixed_rails) {
        std::vector<Row> current{target};
        for (const auto* layer : {&final, &penultimate}) {
            for (const auto [a, b] : *layer) {
                std::vector<Row> older;
                for (auto row : current) {
                    if (row[a] < row[b]) continue;
                    older.push_back(row);
                    if (row[a] != row[b]) {
                        std::swap(row[a], row[b]);
                        older.push_back(row);
                    }
                }
                current.swap(older);
            }
        }
        for (const auto& row : current) {
            if (fixed_rails && (row[15] || row[16])) continue;
            if (ids.emplace(key(row), rows.size()).second) rows.push_back(row);
        }
        if (rows.size() > 65536) throw std::logic_error("A column no longer fits in sixteen bits");
        next.resize(rows.size());
        for (unsigned i = 0; i < rows.size(); ++i) {
            for (int weight = 0; weight < 16; ++weight) {
                auto& options = next[i][weight];
                options.push_back({i, 0});
                for (int a = 0; a < 17; ++a) {
                    if (rows[i][a] != weight) continue;
                    for (int b = 0; b < 17; ++b) {
                        if (rows[i][b] != weight + 1) continue;
                        auto other = rows[i];
                        std::swap(other[a], other[b]);
                        if (auto found = ids.find(key(other)); found != ids.end()) {
                            options.push_back({found->second, (1u << a) | (1u << b)});
                        }
                    }
                }
            }
        }
    }
};

struct TrieNode {
    std::array<unsigned, 17> child{};
    unsigned index = 0;
};

// Each of the three column indices occupies sixteen bits. A small open-address
// table keeps the multi-million-state replay within a fixed memory footprint.
struct Visited {
    std::vector<uint64_t> slots = std::vector<uint64_t>(size_t(1) << 23);

    bool add(uint64_t value) {
        uint64_t hash = value + 1;
        hash ^= hash >> 30;
        hash *= UINT64_C(0xbf58476d1ce4e5b9);
        hash ^= hash >> 27;
        hash *= UINT64_C(0x94d049bb133111eb);
        hash ^= hash >> 31;
        const size_t mask = slots.size() - 1;
        size_t slot = hash & mask;
        while (slots[slot] && slots[slot] != value + 1) slot = (slot + 1) & mask;
        if (slots[slot]) return false;
        slots[slot] = value + 1;
        return true;
    }
};

void check(const Layer& final, const Layer& penultimate, size_t ranks_expected, size_t seeds_expected,
           size_t one_step_expected) {
    Row left, middle, right;
    for (int i = 0; i < 17; ++i) {
        left[i] = std::max(0, 15 - i);
        middle[i] = 16 - i;
        right[i] = std::min(16, 17 - i);
    }
    const Column ell(left, final, penultimate, true);
    const Column mid(middle, final, penultimate, false);
    const Column upper(right, final, penultimate, false);
    Visited seen;
    std::vector<uint64_t> queue;
    std::vector<bool> projected(ell.rows.size());
    std::vector<int> inversions(ell.rows.size());
    size_t reached = 0;
    for (size_t i = 0; i < ell.rows.size(); ++i)
        for (int a = 0; a < 15; ++a) for (int b = a + 1; b < 15; ++b)
            inversions[i] += ell.rows[i][a] < ell.rows[i][b];

    auto add = [&](unsigned i, unsigned j, unsigned k) {
        if (queue.size() >= seen.slots.size() * 3 / 4)
            throw std::logic_error("The reachable state count exceeded the replay capacity");
        const uint64_t state = (uint64_t(i) << 32) | (uint64_t(j) << 16) | k;
        if (seen.add(state)) queue.push_back(state);
        if (!projected[i]) { projected[i] = true; ++reached; }
    };

    // Start at every pure state with sorted ordinary ranks. The trie generates
    // right columns using only branches compatible with the left and middle.
    std::vector<TrieNode> trie(1);
    for (unsigned i = 0; i < upper.rows.size(); ++i) {
        unsigned node = 0;
        for (unsigned value : upper.rows[i]) {
            if (!trie[node].child[value]) {
                trie[node].child[value] = trie.size();
                trie.emplace_back();
            }
            node = trie[node].child[value];
        }
        trie[node].index = i;
    }
    const unsigned seed_left = ell.ids.at(key(left));
    for (unsigned j = 0; j < mid.rows.size(); ++j) {
        const auto& candidate = mid.rows[j];
        auto seed = [&](auto&& self, unsigned node, unsigned v) -> void {
            if (v == 17) { add(seed_left, j, trie[node].index); return; }
            if (left[v] > candidate[v]) return;
            const unsigned upper_bound = left[v] < candidate[v] ? candidate[v] : 16;
            for (unsigned u = candidate[v]; u <= upper_bound; ++u) {
                const unsigned child = trie[node].child[u];
                if (child) self(self, child, v + 1);
            }
        };
        seed(seed, 0, 0);
    }
    if (queue.size() != seeds_expected) throw std::logic_error("The sorted-chain lift count changed");

    auto visit_next = [&](uint64_t state, int weight, auto&& visit) {
        const unsigned ordinary = state >> 32;
        const auto& a = ell.next[ordinary];
        const auto& b = mid.next[(state >> 16) & 65535];
        const auto& c = upper.next[state & 65535];
        for (const auto x : a[weight]) {
            if (inversions[x.index] != inversions[ordinary] + 1) continue;
            for (const auto y : b[weight]) for (const auto z : c[weight]) {
                const auto& p = ell.rows[x.index];
                const auto& q = mid.rows[y.index];
                const auto& r = upper.rows[z.index];
                uint32_t changes = x.changed | y.changed | z.changed;
                bool pure = true;
                while (changes) {
                    const int v = __builtin_ctz(changes);
                    changes &= changes - 1;
                    if (p[v] > q[v] || q[v] > r[v] || (p[v] < q[v] && q[v] < r[v])) {
                        pure = false;
                        break;
                    }
                }
                if (pure && visit(x.index, y.index, z.index)) return true;
            }
        }
        return false;
    };

    auto has_move = [&](uint64_t state, const std::pair<int, int>& edge) {
        return edge.second >= 15 || visit_next(state, 14 - edge.first,
                                                [](unsigned, unsigned, unsigned) { return true; });
    };
    size_t one_step = 0;
    size_t two_step = 0;
    for (uint64_t state : queue) {
        const auto from_root = [&](const auto& edge) { return has_move(state, edge); };
        if (!std::all_of(final.begin(), final.end(), from_root)
                || !std::all_of(penultimate.begin(), penultimate.end(), from_root)) continue;
        ++one_step;
        const auto after_bridge = [&](const auto& edge) {
            if (edge.second >= 15) return true;
            return visit_next(state, 14 - edge.first, [&](unsigned i, unsigned j, unsigned k) {
                const auto next = (uint64_t(i) << 32) | (uint64_t(j) << 16) | k;
                return std::all_of(final.begin(), final.end(), [&](const auto& pair) {
                    return has_move(next, pair);
                });
            });
        };
        two_step += std::all_of(penultimate.begin(), penultimate.end(), after_bridge);
    }
    if (one_step != one_step_expected || two_step != 0)
        throw std::logic_error("The simultaneous two-step obstruction changed");

    for (size_t head = 0; head < queue.size() && reached < ell.rows.size(); ++head) {
        const uint64_t state = queue[head];
        for (int weight = 1; weight < 15; ++weight) {
            visit_next(state, weight, [&](unsigned i, unsigned j, unsigned k) {
                add(i, j, k);
                return false;
            });
        }
    }
    if (reached != ranks_expected || reached != ell.rows.size())
        throw std::logic_error("The ordinary rank projection is incomplete");
    std::cout << ranks_expected << " orders reached individually; " << one_step
              << " seeds cover all first steps, and none covers the required second steps.\n";
}

int main() {
    Layer even, odd;
    for (int i = 0; i < 16; ++i) (i % 2 ? odd : even).emplace_back(i, i + 1);
    Layer crossed = odd;
    crossed[6] = {13, 15};
    crossed[7] = {14, 16};
    check(even, odd, 16384, 4896, 4);
    check(even, crossed, 8192, 3104, 2);
    check(odd, even, 16384, 4240, 6);
}
