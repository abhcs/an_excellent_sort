// Exact matching-product search for perfect third layers on eighteen wires.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <utility>
#include <vector>

namespace {
constexpr unsigned width = 18, pairs = width / 2;
constexpr unsigned all_wires = (1u << width) - 1;
constexpr std::array<int, pairs> power{1, 3, 9, 27, 81, 243, 729, 2187, 6561};
constexpr int state_count = 19683, center = (state_count - 1) / 2;
using Presence = std::array<bool, state_count>;
using Order = std::array<unsigned, width>;

bool extend_box(const Presence& seen, const std::vector<unsigned>& axes, unsigned index,
                std::vector<int>& entries, unsigned& upper) {
    if (index == axes.size()) return true;
    const unsigned axis = axes[index];
    const auto size = entries.size();
    for (int sign : {-1, 1}) {
        const auto step = sign * power[axis];
        if (std::any_of(entries.begin(), entries.end(), [&](int key) { return !seen[key + step]; }))
            continue;
        for (std::size_t i = 0; i < size; ++i) entries.push_back(entries[i] + step);
        if (extend_box(seen, axes, index + 1, entries, upper)) {
            if (sign > 0) upper |= 1u << axis;
            return true;
        }
        entries.resize(size);
    }
    return false;
}

bool contains_box(const Presence& seen, unsigned available, unsigned dimensions,
                  unsigned& complete, unsigned& upper) {
    for (unsigned mask = available; mask; mask = (mask - 1) & available) {
        if (unsigned(__builtin_popcount(mask)) != dimensions) continue;
        std::vector<int> entries{center};
        std::vector<unsigned> axes;
        for (unsigned i = 0; i < pairs; ++i) {
            if (!(mask >> i & 1)) {
                axes.push_back(i);
                continue;
            }
            const auto size = entries.size();
            for (std::size_t j = 0; j < size; ++j) {
                entries.push_back(entries[j] - power[i]);
                entries.push_back(entries[j] + power[i]);
            }
        }
        if (std::any_of(entries.begin(), entries.end(), [&](int key) { return !seen[key]; }))
            continue;
        upper = 0;
        if (extend_box(seen, axes, 0, entries, upper)) {
            complete = mask;
            return true;
        }
    }
    return false;
}

struct Census {
    std::vector<unsigned> image;
    std::array<unsigned, width> neighbours{};
    std::vector<Order> symmetries;
    std::array<std::pair<unsigned, unsigned>, pairs> matching;
    Order mate;
    std::uint64_t labelled = 0, representatives = 0;

    bool canonical() const {
        for (const auto& order : symmetries) {
            Order moved;
            for (unsigned wire = 0; wire < width; ++wire) moved[order[wire]] = order[mate[wire]];
            if (moved < mate) return false;
        }
        return true;
    }

    void check() const {
        Presence seen{};
        for (const auto word : image) {
            int key = 0;
            for (unsigned i = 0; i < pairs; ++i) {
                const auto [a, b] = matching[i];
                key += ((word >> a & 1u) + (word >> b & 1u)) * power[i];
            }
            seen[key] = true;
        }
        if (!seen[center]) return;
        unsigned available = 0;
        for (unsigned i = 0; i < pairs; ++i)
            if (seen[center + power[i]] && seen[center - power[i]]) available |= 1u << i;
        unsigned complete, upper;
        if (!contains_box(seen, available, 2, complete, upper)) return;
        std::cout << "p " << complete << ' ' << upper;
        for (const auto& [a, b] : matching) std::cout << ' ' << a << ' ' << b;
        std::cout << '\n';
    }

    void visit(unsigned free, unsigned size) {
        if (!free) {
            ++labelled;
            if (canonical()) {
                ++representatives;
                check();
            }
            return;
        }
        const unsigned a = __builtin_ctz(free);
        const unsigned rest = free & (free - 1);
        for (auto choices = neighbours[a] & rest; choices; choices &= choices - 1) {
            const unsigned b = __builtin_ctz(choices);
            matching[size] = {a, b};
            mate[a] = b;
            mate[b] = a;
            visit(rest ^ (1u << b), size + 1);
        }
    }
};
}

int main() {
    std::ios::sync_with_stdio(false);
    Census census;
    unsigned size;
    if (!(std::cin >> size) || !size || size > 1u << width) return 1;
    census.image.resize(size);
    for (auto& word : census.image)
        if (!(std::cin >> word) || word > all_wires) return 1;
    if (!(std::cin >> size)) return 1;
    for (unsigned i = 0; i < size; ++i) {
        unsigned a, b;
        if (!(std::cin >> a >> b) || a >= b || b >= width || census.neighbours[a] >> b & 1)
            return 1;
        census.neighbours[a] |= 1u << b;
        census.neighbours[b] |= 1u << a;
    }
    if (!(std::cin >> size)) return 1;
    census.symmetries.resize(size);
    for (auto& order : census.symmetries) {
        unsigned seen = 0;
        for (auto& wire : order) {
            if (!(std::cin >> wire) || wire >= width || seen >> wire & 1) return 1;
            seen |= 1u << wire;
        }
    }
    std::cin >> std::ws;
    if (!std::cin.eof()) return 1;
    census.visit(all_wires, 0);
    std::cout << "c " << census.labelled << ' ' << census.representatives << '\n';
}
