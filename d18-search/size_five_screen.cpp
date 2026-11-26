#include <array>
#include <cstdint>
#include <iostream>
#include <string_view>
#include <utility>
#include <vector>

namespace {
constexpr unsigned width = 18;
constexpr unsigned limit = 1u << width;
constexpr unsigned full = limit - 1;
constexpr unsigned narrow_states = 1u << 9;
using Word = std::uint32_t;
using Edge = std::pair<unsigned, unsigned>;
using Matching = std::array<Edge, 5>;

std::array<unsigned, limit> stamps{};
unsigned generation = 0;

Word endpoints(Edge edge) {
    return (1u << edge.first) | (1u << edge.second);
}

bool can_extend(const std::vector<Word>& image, const std::vector<Edge>& active,
                const Matching& matching, Word used) {
    ++generation;
    std::vector<Word> output;
    output.reserve(image.size());
    for (Word word : image) {
        for (Edge edge : matching) {
            const Word pair = endpoints(edge);
            if ((word & pair) == (1u << edge.first)) word ^= pair;
        }
        if (stamps[word] != generation) {
            stamps[word] = generation;
            output.push_back(word);
        }
    }
    for (Edge edge : active) {
        const Word both = endpoints(edge);
        if (used & both) continue;
        bool ascending = true;
        bool descending = true;
        for (Word word : output) {
            const Word pair = word & both;
            if (!pair || pair == both || stamps[word ^ both] == generation) continue;
            if (pair == (1u << edge.first)) ascending = false;
            if (pair == (1u << edge.second)) descending = false;
            if (!ascending && !descending) break;
        }
        if (ascending || descending) return true;
    }
    return false;
}

std::array<unsigned, limit> frequencies{};

bool has_fiber(const std::vector<Word>& image, Word real, bool allow_pair) {
    const Word outside = full ^ real;
    std::array<Word, narrow_states> touched;
    unsigned count = 0;
    for (Word word : image) {
        const Word high = word & outside;
        if (++frequencies[high] == 1) touched[count++] = high;
    }
    bool found = false;
    for (unsigned i = 0; i < count; ++i) {
        const Word high = touched[i];
        const unsigned size = frequencies[high];
        frequencies[high] = 0;
        if (found) continue;
        if (size == narrow_states) {
            found = true;
            continue;
        }
        if (!allow_pair || size < 384) continue;
        std::vector<Word> fiber;
        fiber.reserve(size);
        for (Word word : image)
            if ((word & outside) == high) fiber.push_back(word & real);
        for (Word left = real; left && !found; left &= left - 1) {
            const Word a = left & -left;
            for (Word right = left ^ a; right; right &= right - 1) {
                const Word b = right & -right;
                unsigned ordered = 0;
                for (Word word : fiber) ordered += (word & (a | b)) != a;
                if (ordered == 384) {
                    found = true;
                    break;
                }
            }
        }
    }
    return found;
}

bool idle_slice(const std::vector<Word>& image, Word used) {
    const Word idle = full ^ used;
    for (Word spare = used; spare; spare &= spare - 1)
        if (has_fiber(image, idle | (spare & -spare), true)) return true;
    for (Word omitted = idle; omitted; omitted &= omitted - 1) {
        const Word retained = idle ^ (omitted & -omitted);
        for (Word left = used; left; left &= left - 1) {
            const Word a = left & -left;
            for (Word right = left ^ a; right; right &= right - 1)
                if (has_fiber(image, retained | a | (right & -right), false)) return true;
        }
    }
    return false;
}

bool read_edge(Edge& edge) {
    auto& [a, b] = edge;
    return bool(std::cin >> a >> b) && a < b && b < width;
}

bool read_image(std::vector<Word>& image, unsigned count) {
    if (!count || count > limit) return false;
    image.resize(count);
    for (auto& word : image)
        if (!(std::cin >> word) || word > full) return false;
    return true;
}

int maximal() {
    unsigned image_size, active_size, count;
    if (!(std::cin >> image_size >> active_size >> count) || active_size > width * (width - 1) / 2
        || count > limit) return 1;
    std::vector<Word> image;
    if (!read_image(image, image_size)) return 1;
    std::vector<Edge> active(active_size);
    for (auto& edge : active)
        if (!read_edge(edge)) return 1;
    for (unsigned i = 0; i < count; ++i) {
        Matching matching;
        Word used = 0;
        for (auto& edge : matching) {
            if (!read_edge(edge)) return 1;
            const Word pair = endpoints(edge);
            if (pair & used) return 1;
            used |= pair;
        }
        std::cout << !can_extend(image, active, matching, used);
    }
    std::cout << '\n';
    return 0;
}

int idle_slices() {
    unsigned count;
    if (!(std::cin >> count)) return 1;
    std::vector<Word> image;
    for (unsigned i = 0; i < count; ++i) {
        unsigned image_size;
        Word used;
        if (!(std::cin >> image_size >> used) || used > full || __builtin_popcount(used) != 10
            || !read_image(image, image_size)) return 1;
        std::cout << !idle_slice(image, used);
    }
    std::cout << '\n';
    return 0;
}
}

int main(int argc, char** argv) {
    std::ios::sync_with_stdio(false);
    if (argc != 2) return 1;
    const std::string_view mode(argv[1]);
    if (mode == "--maximal") return maximal();
    if (mode == "--idle") return idle_slices();
    return 1;
}
