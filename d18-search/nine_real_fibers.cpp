#include <array>
#include <cstdint>
#include <iostream>
#include <string_view>
#include <vector>

namespace {
constexpr unsigned width = 18;
constexpr unsigned full = (1u << width) - 1;
constexpr unsigned narrow = 9;

using Word = std::uint64_t;
using Packed = std::vector<Word>;
using Signatures = std::array<std::array<Packed, 2>, width>;
using Work = std::array<Packed, narrow + 1>;

void emit(const std::vector<unsigned>& image, const Packed& fiber, unsigned real, unsigned high, unsigned count) {
    std::array<unsigned, narrow> wire_bits{};
    unsigned wires = real;
    for (auto& bit : wire_bits) {
        bit = wires & -wires;
        wires ^= bit;
    }
    std::array<Word, (1u << narrow) / 64> projection{};
    for (std::size_t i = 0; i < fiber.size(); ++i) {
        for (Word words = fiber[i]; words; words &= words - 1) {
            const unsigned word = image[64 * i + __builtin_ctzll(words)];
            unsigned index = 0;
            for (unsigned v = 0; v < narrow; ++v)
                if (word & wire_bits[v]) index |= 1u << v;
            projection[index / 64] |= Word{1} << (index % 64);
        }
    }
    std::cout << real << ' ' << high << ' ' << count;
    for (Word word : projection) std::cout << ' ' << word;
    std::cout << '\n';
}

void find_fibers(const std::vector<unsigned>& image, const Signatures& signatures, Work& work,
                 unsigned minimum, unsigned depth, unsigned first, unsigned outside, unsigned high,
                 unsigned count) {
    if (depth == width - narrow) {
        emit(image, work[depth], full ^ outside, high, count);
        return;
    }
    const Packed& current = work[depth];
    Packed& fiber = work[depth + 1];
    for (unsigned wire = first; wire <= narrow + depth; ++wire) {
        for (unsigned sign = 0; sign < 2; ++sign) {
            const Packed& signature = signatures[wire][sign];
            unsigned size = 0;
            for (std::size_t i = 0; i < current.size(); ++i) {
                fiber[i] = current[i] & signature[i];
                size += __builtin_popcountll(fiber[i]);
            }
            // Fixing more signs only shrinks the fiber.
            if (size >= minimum)
                find_fibers(image, signatures, work, minimum, depth + 1, wire + 1, outside | (1u << wire),
                            high | (sign << wire), size);
        }
    }
}
}

int main(int argc, char** argv) {
    std::ios::sync_with_stdio(false);
    if (argc > 2 || (argc == 2 && std::string_view(argv[1]) != "--three-pairs")) return 1;
    // The two- and three-pair images have 288 and 216 states respectively.
    const unsigned minimum = argc == 1 ? 288 : 216;
    unsigned count;
    if (!(std::cin >> count) || !count || count > full + 1) return 1;
    std::vector<unsigned> image(count);
    const auto length = (count + 63) / 64;
    Signatures signatures;
    for (auto& pair : signatures)
        for (auto& signature : pair) signature.resize(length);
    Work work;
    for (auto& layer : work) layer.resize(length);
    for (unsigned i = 0; i < count; ++i) {
        unsigned& word = image[i];
        if (!(std::cin >> word) || word > full) return 1;
        const auto bit = Word{1} << (i % 64);
        work[0][i / 64] |= bit;
        for (unsigned wire = 0; wire < width; ++wire)
            signatures[wire][word >> wire & 1][i / 64] |= bit;
    }
    find_fibers(image, signatures, work, minimum, 0, 0, 0, 0, count);
}
