// Rank activity isolation for one or more families of earlier matchings.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <utility>
#include <vector>

namespace {
using Mask = std::uint64_t;
using Words = std::vector<Mask>;

struct Span {
    int low, high;
};

std::vector<unsigned> adjacent_matchings(int width) {
    std::vector<unsigned> even{0}, odd{0};
    for (int size = 2; size <= width; ++size) {
        std::vector<unsigned> next = odd;
        for (unsigned matching : even) next.push_back(matching | (1u << (size - 2)));
        even = std::move(odd);
        odd = std::move(next);
    }
    return odd;
}

class RankSupport {
    int width, spans;
    std::vector<unsigned char> allowed;
    int index(Span range) const { return range.low * width + range.high; }

public:
    RankSupport(int width, int depth, const std::vector<unsigned>& endings)
        : width(width), spans(width * width), allowed(spans * spans) {
        const int capacity = 1 << (depth - 1);
        std::vector<Words> masks(spans, Words((endings.size() + 63) / 64));
        std::vector<int> indices;
        for (int low = 0; low < width; ++low) {
            for (int high = low; high < width; ++high) {
                const int id = index({low, high});
                const int needed = high - low + 1 - capacity;
                const unsigned interior = ((1u << (high - low)) - 1) << low;
                if (needed > (high - low + 1) / 2) continue;
                for (std::size_t i = 0; i < endings.size(); ++i)
                    if (__builtin_popcount(endings[i] & interior) >= needed)
                        masks[id][i / 64] |= Mask(1) << (i % 64);
                indices.push_back(id);
            }
        }
        for (int a : indices) {
            for (int b : indices) {
                if (a > b) continue;
                for (std::size_t word = 0; word < masks[a].size(); ++word) {
                    if (!(masks[a][word] & masks[b][word])) continue;
                    allowed[a * spans + b] = allowed[b * spans + a] = 1;
                    break;
                }
            }
        }
    }

    bool admits(Span a, Span b) const { return allowed[index(a) * spans + index(b)]; }
    bool admits(Span a) const { return admits(a, a); }
};

struct Column {
    Words bits;
    Span ranks;
};

struct Choice {
    int mate, column;
    Mask families;
};

using Assignment = std::pair<int, int>;

bool compatible(Assignment a, Assignment b) {
    if (a.first < 0 || b.first < 0) return true;
    if (a.first == b.first) return a.second == b.second;
    if (a.first == b.second || a.second == b.first)
        return a.first == b.second && a.second == b.first;
    return a.second != b.second;
}

using Guard = std::array<Assignment, 2>;

struct Activity {
    int mate, column, event;
    bool may_idle;
};

class RankProblem {
    int width;
    const RankSupport& after_first;
    const RankSupport& after_second;
    std::vector<int> zeros;
    std::vector<Column> columns;
    std::vector<std::vector<Choice>> choices;
    std::vector<std::vector<Activity>> activities;
    std::vector<Guard> guards;
    Words masks;

    Span rank(const Words& bits) const {
        std::size_t first = 0, last = bits.size() - 1;
        while (~bits[first] == 0) ++first;
        while (!bits[last]) --last;
        return {zeros[64 * first + __builtin_ctzll(~bits[first])] - 1,
                zeros[64 * last + 63 - __builtin_clzll(bits[last])]};
    }

    bool nonredundant(int left, int right) const {
        for (std::size_t i = 0; i < columns[left].bits.size(); ++i)
            if (columns[left].bits[i] & ~columns[right].bits[i]) return true;
        return false;
    }

    bool admits_pair(int left, int right, const RankSupport& support) const {
        const auto& a = columns[left];
        const auto& b = columns[right];
        std::size_t first = 0, last = a.bits.size() - 1;
        while (~(a.bits[first] | b.bits[first]) == 0) ++first;
        while (!(a.bits[last] & b.bits[last])) --last;
        const int low_end = zeros[64 * last + 63 - __builtin_clzll(a.bits[last] & b.bits[last])];
        const int high_start = zeros[64 * first + __builtin_ctzll(~(a.bits[first] | b.bits[first]))] - 1;
        return support.admits({std::min(a.ranks.low, b.ranks.low), low_end},
                              {high_start, std::max(a.ranks.high, b.ranks.high)});
    }

    int combine(int left, int right, bool minimum) {
        const auto& a = columns[left].bits;
        const auto& b = columns[right].bits;
        Words value(a.size());
        for (std::size_t i = 0; i < a.size(); ++i)
            value[i] = minimum ? a[i] & b[i] : a[i] | b[i];
        auto span = rank(value);
        columns.push_back({std::move(value), span});
        return int(columns.size()) - 1;
    }

    void add_activity(int a, int b, int left, int right, Mask enabled, Guard guard) {
        const int event = int(masks.size());
        masks.push_back(enabled);
        guards.push_back(guard);
        activities[a].push_back({b, left, event, after_second.admits(columns[left].ranks)});
        if (b != width)
            activities[b].push_back({a, right, event, after_second.admits(columns[right].ranks)});
    }

    Mask partner_support(int wire, const Activity& first, Mask needed, const std::vector<int>& order) const {
        Mask found = 0;
        for (int other : order) {
            if (wire == other) continue;
            for (const auto& second : activities[other]) {
                const auto common = masks[second.event] & needed & ~found;
                if (!common) continue;
                if (other == first.mate) {
                    if (first.event != second.event) continue;
                } else if (second.mate == wire || (first.mate != width && second.mate == first.mate)) {
                    continue;
                }
                // In a maximal first matching an edge of the second
                // matching cannot join two first-layer idle wires.
                if (first.mate == width && second.mate == width) continue;
                const auto& a = guards[first.event];
                const auto& b = guards[second.event];
                if (!compatible(a[0], b[0]) || !compatible(a[0], b[1])
                    || !compatible(a[1], b[0]) || !compatible(a[1], b[1])) continue;
                if (admits_pair(first.column, second.column, after_second)) {
                    found |= common;
                    if (found == needed) return found;
                }
            }
        }
        return found;
    }

    void require_reciprocal_mates(Words& revised) const {
        Words supported(width * width);
        for (std::size_t i = 0; i < guards.size(); ++i) {
            for (auto [wire, mate] : guards[i])
                if (wire >= 0) supported[wire * width + mate] |= revised[i];
        }
        for (std::size_t i = 0; i < guards.size(); ++i) {
            for (auto [wire, mate] : guards[i])
                if (wire >= 0) revised[i] &= supported[mate * width + wire];
        }
    }

public:
    RankProblem(int width, std::vector<unsigned> rows, const RankSupport& first, const RankSupport& second)
        : width(width), after_first(first), after_second(second), choices(width), activities(width) {
        std::sort(rows.begin(), rows.end(), [](unsigned a, unsigned b) {
            return __builtin_popcount(a) > __builtin_popcount(b);
        });
        for (unsigned row : rows) zeros.push_back(width - __builtin_popcount(row));
        for (int wire = 0; wire < width; ++wire) {
            Words value((rows.size() + 63) / 64);
            for (std::size_t i = 0; i < rows.size(); ++i)
                if (rows[i] >> wire & 1) value[i / 64] |= Mask(1) << (i % 64);
            auto span = rank(value);
            columns.push_back({std::move(value), span});
        }
    }

    void add_input(int wire, int mate, Mask enabled) {
        const auto column = wire == mate ? wire : combine(wire, mate, wire < mate);
        choices[wire].push_back({mate, column, enabled});
    }

    Mask live_families(Mask live) {
        for (int a = 0; a < width; ++a) {
            for (auto [mate, column, enabled] : choices[a])
                if (after_first.admits(columns[column].ranks))
                    add_activity(a, width, column, -1, enabled, {{{a, mate}, {-1, -1}}});
            for (int b = a + 1; b < width; ++b) {
                for (auto [mate_a, left, lm] : choices[a]) {
                    for (auto [mate_b, right, rm] : choices[b]) {
                        const auto common = lm & rm;
                        if (!common || !compatible({a, mate_a}, {b, mate_b})
                            || !nonredundant(left, right) || !admits_pair(left, right, after_first))
                            continue;
                        const auto low = combine(left, right, true), high = combine(left, right, false);
                        add_activity(a, b, low, high, common, {{{a, mate_a}, {b, mate_b}}});
                    }
                }
            }
        }
        std::vector<int> order(width);
        std::iota(order.begin(), order.end(), 0);
        std::sort(order.begin(), order.end(), [&](int a, int b) { return activities[a].size() < activities[b].size(); });
        while (live) {
            Words revised = masks;
            for (int wire : order) {
                Mask supported = 0;
                for (const auto& activity : activities[wire]) {
                    const auto needed = revised[activity.event] & live;
                    revised[activity.event] = activity.may_idle || !needed
                        ? needed : partner_support(wire, activity, needed, order);
                    supported |= revised[activity.event];
                }
                live &= supported;
                if (!live) return 0;
            }
            require_reciprocal_mates(revised);
            if (revised == masks) break;
            masks = std::move(revised);
        }
        return live;
    }
};
}

int main() {
    std::ios::sync_with_stdio(false);
    int width, remaining;
    if (!(std::cin >> width >> remaining) || width < 2 || width > 20 || remaining < 1 || remaining > 20)
        return 1;
    const auto endings = adjacent_matchings(width);
    const RankSupport first(width, remaining + 1, endings), second(width, remaining, endings);
    int id;
    while (std::cin >> id) {
        int count, families;
        if (!(std::cin >> count >> families) || count < 2 || count > (1 << width) || families < 1 || families > 64)
            return 1;
        const Mask enabled = families == 64 ? ~Mask(0) : (Mask(1) << families) - 1;
        std::vector<unsigned> rows(count);
        unsigned weights = 0;
        for (auto& row : rows) {
            if (!(std::cin >> row) || row >= (1u << width)) return 1;
            weights |= 1u << __builtin_popcount(row);
        }
        if (weights != (1u << (width + 1)) - 1) return 1;
        RankProblem problem(width, std::move(rows), first, second);
        for (int wire = 0; wire < width; ++wire) {
            int choices;
            unsigned used = 0;
            if (!(std::cin >> choices) || choices < 0 || choices > width) return 1;
            for (int i = 0; i < choices; ++i) {
                int mate;
                Mask label;
                if (!(std::cin >> mate >> label) || mate < 0 || mate >= width || !label || (label & ~enabled)
                    || (used >> mate & 1)) return 1;
                used |= 1u << mate;
                problem.add_input(wire, mate, label);
            }
        }
        std::cout << id << ' ' << problem.live_families(enabled) << '\n';
    }
    return std::cin.eof() ? 0 : 1;
}
