// Verify sharp single-weight and adjacent-weight bounds for three-layer endings.
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <iostream>
#include <string>
#include <unordered_set>
#include <utility>
#include <vector>

using Word = std::uint32_t;
using Edge = std::pair<int, int>;
using Layer = std::vector<Edge>;
using Counts = std::array<int, 10>;
constexpr int max_width = 21;
constexpr int center = 10;

bool read_layer(Layer& layer, int width) {
    Word used = 0;
    for (auto& [a, b] : layer) {
        if (!(std::cin >> a >> b) || a < 0 || a >= b || b >= width) return false;
        const Word pair = (Word{1} << a) | (Word{1} << b);
        if (used & pair) return false;
        used |= pair;
    }
    return true;
}

std::vector<Word> predecessors(Word row, const Layer& layer) {
    std::vector<Word> result{row};
    for (const auto& [a, b] : layer) {
        const bool low = row & (Word{1} << a);
        const bool high = row & (Word{1} << b);
        if (low && !high) return {};
        if (low == high) continue;
        const Word swap = (Word{1} << a) | (Word{1} << b);
        const std::size_t previous = result.size();
        for (std::size_t i = 0; i < previous; ++i) result.push_back(result[i] ^ swap);
    }
    return result;
}

void append_predecessors(std::vector<Word>& rows, Word sorted,
                         const Layer& penultimate, const Layer& final) {
    const std::size_t before = rows.size();
    for (Word row : predecessors(sorted, final)) {
        const auto extra = predecessors(row, penultimate);
        rows.insert(rows.end(), extra.begin(), extra.end());
    }
    std::sort(rows.begin() + before, rows.end());
}

struct Activity {
    int mate;
    unsigned doubles;
    unsigned blocks;
};

struct Choice {
    std::array<std::vector<Activity>, max_width> edges;
    Word usable = 0;
    int rows;
    int split;
    int paired;
};

struct Maxima {
    std::array<int, 2> single{};
    // At most five two-layer rows per weight, with ten pairs per matching.
    std::array<std::array<int, 5 * (1 << 10) + 1>, 3> adjacent{};
    Layer first, penultimate, final;
};

void search(const Choice& choice, Word free, Counts counts, Layer& path,
            const Layer& penultimate, const Layer& final, Maxima& result) {
    if (!free) {
        int left = 0, right = 0;
        for (int i = 0; i < choice.split; ++i) left += counts[i];
        for (int i = choice.split; i < choice.rows; ++i) right += counts[i];
        if (choice.split != choice.rows) {
            int& maximum = result.adjacent[choice.paired][left];
            maximum = std::max(maximum, right);
        } else if (left > result.single[choice.paired]) {
            result.single[choice.paired] = left;
            if (left >= std::max(result.single[0], result.single[1])) {
                result.first = path;
                result.penultimate = penultimate;
                result.final = final;
            }
        }
        return;
    }

    const int wire = std::countr_zero(free);
    free ^= Word{1} << wire;
    search(choice, free, counts, path, penultimate, final, result);
    for (const auto& [mate, doubles, blocks] : choice.edges[wire]) {
        const Word used = Word{1} << mate;
        if (!(free & used)) continue;
        Counts next = counts;
        for (int i = 0; i < choice.rows; ++i) {
            if (blocks >> i & 1) next[i] = 0;
            else if (doubles >> i & 1) next[i] *= 2;
        }
        path.emplace_back(wire, mate);
        search(choice, free ^ used, next, path, penultimate, final, result);
        path.pop_back();
    }
}

void print_layer(const Layer& layer) {
    for (const auto& [a, b] : layer) std::cout << ' ' << a << '-' << b;
    std::cout << '\n';
}

int main(int argc, char** argv) {
    const bool adjacent = argc == 2 && std::string(argv[1]) == "--adjacent";
    if (argc != 1 && !adjacent) return 2;
    const int width = adjacent ? 21 : 20;
    const Word sorted = (Word{1} << width) - (Word{1} << center);
    std::ios::sync_with_stdio(false);
    std::unordered_set<std::string> seen;
    Maxima result;
    int endings = 0;
    int p, f;
    while (std::cin >> p >> f) {
        if (p < 0 || f < 0 || p > width / 2 || f > width / 2) return 2;
        Layer penultimate(p), final(f);
        if (!read_layer(penultimate, width) || !read_layer(final, width)) return 2;
        ++endings;

        std::vector<Word> rows;
        append_predecessors(rows, sorted, penultimate, final);
        const int split = static_cast<int>(rows.size());
        if (adjacent) append_predecessors(rows, sorted ^ (Word{1} << center), penultimate, final);
        const int count = static_cast<int>(rows.size());
        if (split > 5 || count - split > 5) return 2;
        const int paired = (std::find(final.begin(), final.end(), Edge{center - 1, center}) != final.end())
                           + 2 * (std::find(final.begin(), final.end(), Edge{center, center + 1}) != final.end());
        if (paired == 3) return 2;
        Choice choice{{}, 0, count, split, adjacent ? paired : paired & 1};
        std::string key{char(count), char(split), char(choice.paired)};

        std::array<int, max_width> lower{}, upper{};
        for (int i = 0; i < width; ++i) lower[i] = upper[i] = i;
        for (const auto* layer : {&final, &penultimate}) {
            for (const auto& [a, b] : *layer) {
                lower[a] = lower[b] = std::min(lower[a], lower[b]);
                upper[a] = upper[b] = std::max(upper[a], upper[b]);
            }
        }
        for (int a = 0; a < width; ++a) {
            for (int b = a + 1; b < width; ++b) {
                if (upper[a] + 1 < lower[b]) continue;
                unsigned doubles = 0, blocks = 0;
                for (int i = 0; i < count; ++i) {
                    const bool low = rows[i] & (Word{1} << a);
                    const bool high = rows[i] & (Word{1} << b);
                    if (low < high) doubles |= 1u << i;
                    if (low > high) blocks |= 1u << i;
                }
                // This edge never adds a preimage and can be left out.
                if (!doubles) continue;
                choice.edges[a].push_back({b, doubles, blocks});
                choice.usable |= (Word{1} << a) | (Word{1} << b);
                key.append({char(a), char(b), char(doubles & 255), char(doubles >> 8),
                            char(blocks & 255), char(blocks >> 8)});
            }
        }
        if (!seen.insert(key).second) continue;
        Counts counts{};
        std::fill_n(counts.begin(), count, 1);
        Layer path;
        search(choice, choice.usable, counts, path, penultimate, final, result);
    }

    if (!std::cin.eof() || endings != (adjacent ? 1183088 : 580240)) return 2;
    std::cout << endings << " endings, " << seen.size() << " matching domains\n";
    if (!adjacent) {
        std::cout << "maximum without final pair " << result.single[0]
                  << ", with final pair " << result.single[1] << '\n';
        print_layer(result.first);
        print_layer(result.penultimate);
        print_layer(result.final);
        return result.single == std::array<int, 2>{25, 32} ? 0 : 1;
    }
    std::array<std::vector<Edge>, 3> profiles;
    for (int flags = 0; flags < 3; ++flags) {
        int best = 0;
        for (int l = int(result.adjacent[flags].size()) - 1; l >= 0; --l) {
            const int r = result.adjacent[flags][l];
            if (r > best) {
                profiles[flags].emplace_back(l, r);
                best = r;
            }
        }
        std::cout << "final pair flags " << flags << ':';
        print_layer(profiles[flags]);
    }
    const std::array<std::vector<Edge>, 3> expected{{
        {{5, 2}, {4, 4}, {2, 5}},
        {{32, 16}, {28, 20}, {20, 25}},
        {{25, 20}, {20, 28}, {16, 32}},
    }};
    return profiles == expected ? 0 : 1;
}
