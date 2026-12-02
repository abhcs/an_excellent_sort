// Replay the finite rank-envelope check on twenty wires with ten ones.
#include <algorithm>
#include <array>
#include <bit>
#include <cstdint>
#include <iostream>
#include <unordered_set>
#include <utility>
#include <vector>

using Word = std::uint32_t;
using Edge = std::pair<int, int>;
using Layer = std::vector<Edge>;

constexpr int width = 20;
constexpr Word limit = Word{1} << width;
constexpr Word sorted_row = (limit - 1) ^ ((Word{1} << (width / 2)) - 1);

bool read_layer(Layer& layer) {
    Word used = 0;
    for (auto& [a, b] : layer) {
        if (!(std::cin >> a >> b) || a < 0 || a >= b || b >= width) return false;
        const Word pair = (Word{1} << a) | (Word{1} << b);
        if (used & pair) return false;
        used |= pair;
    }
    return true;
}

std::vector<Word> reverse_layer(Word row, const Layer& layer) {
    std::vector<Word> predecessors{row};
    for (const auto& [a, b] : layer) {
        const bool low = row & (Word{1} << a);
        const bool high = row & (Word{1} << b);
        if (low && !high) return {};
        if (low == high) continue;
        const Word swap = (Word{1} << a) | (Word{1} << b);
        const auto size = predecessors.size();
        for (std::size_t i = 0; i < size; ++i) predecessors.push_back(predecessors[i] ^ swap);
    }
    return predecessors;
}

struct ReverseChoices {
    Word row;
    std::array<Word, width> mates;

    bool operator==(const ReverseChoices&) const = default;
};

struct ChoiceHash {
    std::size_t operator()(const ReverseChoices& choices) const {
        std::size_t hash = choices.row;
        for (Word group : choices.mates) hash = (hash ^ group) * 1099511628211ULL;
        return hash;
    }
};

void add_predecessors(const ReverseChoices& choices, Word zeros, Word used_ones,
                      Word row, std::vector<bool>& accepted) {
    if (zeros == 0) {
        accepted[row] = true;
        return;
    }
    const int a = std::countr_zero(zeros);
    const Word a_bit = Word{1} << a;
    zeros ^= a_bit;
    add_predecessors(choices, zeros, used_ones, row, accepted);
    Word available = choices.mates[a] & ~used_ones;
    while (available) {
        const Word b_bit = Word{1} << std::countr_zero(available);
        available ^= b_bit;
        add_predecessors(choices, zeros, used_ones | b_bit, row ^ a_bit ^ b_bit, accepted);
    }
}

bool in_envelope(Word row) {
    if (std::popcount(row) != 10 || (row & 7) || (row >> 17) != 7) return false;
    for (int cut = 4; cut < 17; ++cut) {
        const int left = std::popcount(row & ((Word{1} << cut) - 1));
        if (2 * left > cut - 2) return false;
    }
    return true;
}

int main() {
    std::ios::sync_with_stdio(false);
    std::vector<bool> accepted(limit);
    std::unordered_set<ReverseChoices, ChoiceHash> seen;
    int pen_size, final_size;
    int endings = 0;
    while (std::cin >> pen_size >> final_size) {
        if (pen_size < 0 || final_size < 0 || pen_size > width / 2 || final_size > width / 2) return 2;
        Layer penultimate(pen_size), final(final_size);
        if (!read_layer(penultimate) || !read_layer(final)) return 2;
        std::array<int, width> lower, upper;
        for (int i = 0; i < width; ++i) lower[i] = upper[i] = i;
        for (const auto* layer : {&final, &penultimate}) {
            for (const auto& [a, b] : *layer) {
                lower[a] = lower[b] = std::min(lower[a], lower[b]);
                upper[a] = upper[b] = std::max(upper[a], upper[b]);
            }
        }
        std::array<Word, width> graph{};
        for (int a = 0; a < width; ++a) {
            for (int b = a + 1; b < width; ++b) {
                if (upper[a] + 1 >= lower[b]) graph[a] |= Word{1} << b;
            }
        }
        for (Word before_last : reverse_layer(sorted_row, final)) {
            for (Word row : reverse_layer(before_last, penultimate)) {
                ReverseChoices choices{row, {}};
                Word zeros = 0;
                for (int a = 0; a < width; ++a) {
                    const Word bit = Word{1} << a;
                    if (row & bit) continue;
                    choices.mates[a] = row & graph[a];
                    if (choices.mates[a]) zeros |= bit;
                }
                if (seen.insert(choices).second) add_predecessors(choices, zeros, 0, row, accepted);
            }
        }
        ++endings;
    }
    if (!std::cin.eof() || endings != 580240) return 2;
    int rows = 0;
    for (Word row = 0; row < limit; ++row) {
        if (accepted[row] != in_envelope(row)) {
            std::cerr << "Envelope disagreement on row " << row << '\n';
            return 1;
        }
        rows += accepted[row];
    }
    std::cout << endings << " endings, " << seen.size() << " reverse-swap domains, "
              << rows << " accepted rows\n";
}
