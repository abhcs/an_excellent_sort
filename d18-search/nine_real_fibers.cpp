#include <array>
#include <cstdint>
#include <iostream>
#include <string_view>
#include <vector>

namespace {
constexpr unsigned width = 18;
constexpr unsigned full = (1u << width) - 1;

using Word = std::uint64_t;
using Packed = std::vector<Word>;
using Signatures = std::array<std::array<Packed, 2>, width>;

#ifdef D18_FIBER_VISITOR
using FiberCallback = bool(*)(unsigned, unsigned, const Word*);
struct ScanInput {
    const unsigned* states;
    unsigned count;
    FiberCallback visit;
};
struct StopScan {};
thread_local const ScanInput* scan_input;
#endif

template<unsigned narrow>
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
#ifdef D18_FIBER_VISITOR
    if (!scan_input->visit(real, high, projection.data())) throw StopScan{};
#else
    std::cout << real << ' ' << high << ' ' << count;
    for (Word word : projection) std::cout << ' ' << word;
    std::cout << '\n';
#endif
}

template<unsigned narrow>
void find_fibers(const std::vector<unsigned>& image, const Signatures& signatures,
                 std::array<Packed, narrow + 1>& work,
                 unsigned minimum, unsigned depth, unsigned first, unsigned outside, unsigned high,
                 unsigned count) {
    if (depth == width - narrow) {
        emit<narrow>(image, work[depth], full ^ outside, high, count);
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
                find_fibers<narrow>(image, signatures, work, minimum, depth + 1, wire + 1,
                                    outside | (1u << wire), high | (sign << wire), size);
        }
    }
}
template<unsigned narrow>
int scan(unsigned minimum) {
#ifdef D18_FIBER_VISITOR
    const unsigned count = scan_input->count;
    if (!count || count > full + 1) return 1;
#else
    unsigned count;
    if (!(std::cin >> count) || !count || count > full + 1) return 1;
#endif
    std::vector<unsigned> image(count);
    const auto length = (count + 63) / 64;
    Signatures signatures;
    for (auto& pair : signatures)
        for (auto& signature : pair) signature.resize(length);
    std::array<Packed, narrow + 1> work;
    for (auto& layer : work) layer.resize(length);
    for (unsigned i = 0; i < count; ++i) {
        unsigned& word = image[i];
#ifdef D18_FIBER_VISITOR
        word = scan_input->states[i];
        if (word > full) return 1;
#else
        if (!(std::cin >> word) || word > full) return 1;
#endif
        const auto bit = Word{1} << (i % 64);
        work[0][i / 64] |= bit;
        for (unsigned wire = 0; wire < width; ++wire)
            signatures[wire][word >> wire & 1][i / 64] |= bit;
    }
    find_fibers<narrow>(image, signatures, work, minimum, 0, 0, 0, 0, count);
    return 0;
}
}

#ifdef D18_FIBER_VISITOR
extern "C" int d18_visit_signed_fibers(const unsigned* states, unsigned count, unsigned narrow,
                                       unsigned minimum, FiberCallback visit) {
    if (!states || !visit || !minimum) return 1;
    const ScanInput request{states, count, visit};
    const ScanInput* previous = scan_input;
    scan_input = &request;
    int status = 1;
    try {
        if (narrow == 9) status = scan<9>(minimum);
        else if (narrow == 10) status = scan<10>(minimum);
        else if (narrow == 11) status = scan<11>(minimum);
        else if (narrow == 12) status = scan<12>(minimum);
        else if (narrow == 13) status = scan<13>(minimum);
        else if (narrow == 14) status = scan<14>(minimum);
    } catch (const StopScan&) {
        status = 0;
    } catch (...) {
        status = 1;
    }
    scan_input = previous;
    return status;
}
#else
int main(int argc, char** argv) {
    std::ios::sync_with_stdio(false);
    const std::string_view option = argc == 2 ? argv[1] : "";
    // The image of k independent pairs on n wires has 3^k * 2^(n-2k) states.
    if (argc == 1) return scan<9>(288);
    if (option == "--three-pairs") return scan<9>(216);
    if (option == "--four-pairs") return scan<9>(162);
    if (option == "--ten-real-four-pairs") return scan<10>(324);
    if (option == "--ten-real-five-pairs") return scan<10>(243);
    if (option == "--eleven-real-four-pairs") return scan<11>(648);
    if (option == "--d17-eleven-wire-bank") return scan<11>(288);
    if (option == "--d17-cut5-9") return scan<9>(84);
    if (option == "--d17-cut5-10") return scan<10>(110);
    if (option == "--d17-cut5-11") return scan<11>(120);
    if (option == "--d17-cut5-supplement-10") return scan<10>(105);
    return 1;
}
#endif
