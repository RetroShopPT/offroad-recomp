// Offline analysis of validated presentation intervals, in nanoseconds.
#include "../../shared/metal_pacing/ump.h"
#include <algorithm>
#include <charconv>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <string>
#include <vector>

static bool parse_hz(const char* input, double& hz) {
    char* end = nullptr;
    hz = std::strtod(input, &end);
    return end != input && !*end && std::isfinite(hz) && hz > 0;
}

static bool bit(const std::string& value) {
    return value == "0" || value == "1";
}

int main(int argc, char** argv) {
    double display = 0, requested = 0;
    if ((argc != 5 && argc != 6) ||
        !parse_hz(argv[1], display) || !parse_hz(argv[2], requested) ||
        !bit(argv[3]) || !bit(argv[4]) ||
        (argc == 6 && std::string(argv[5]) != "2" && std::string(argv[5]) != "3")) {
        std::cerr << "usage: pacing DISPLAY_HZ REQUESTED_HZ VSYNC_0_OR_1 LOW_LATENCY_0_OR_1 [LOGGED_DEPTH]\n";
        return 2;
    }
    const bool sync = argv[3][0] == '1', low = argv[4][0] == '1';
    const int depth = ump_drawable_depth(display, requested, sync, low);
    // Compare host time to a reference period. A late submission is not
    // sufficient evidence of a dropped scanout or an input delay.
    const double hz = std::min(display, requested);
    std::vector<uint64_t> intervals;
    std::string line;
    unsigned over = 0, twice = 0, consecutive = 0, longest = 0;
    while (std::getline(std::cin, line)) {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        uint64_t ns = 0;
        const char* end = line.data() + line.size();
        const auto result = std::from_chars(line.data(), end, ns);
        if (result.ec != std::errc{} || result.ptr != end || intervals.size() >= 10000000) {
            std::cerr << "Invalid or excessive interval data on line " << intervals.size()+1 << '\n';
            return 2;
        }
        intervals.push_back(ns);
        if (ns * hz > 1e9) ++over;
        if (ns * hz > 2e9) {
            ++twice;
            longest = std::max(longest, ++consecutive);
        } else {
            consecutive = 0;
        }
    }
    if (!std::cin.eof() || std::cin.bad() || intervals.empty()) {
        std::cerr << "Expected intervals on standard input\n";
        return 2;
    }
    std::sort(intervals.begin(), intervals.end());
    const unsigned n = static_cast<unsigned>(intervals.size());
    const auto rank_ms = [&](unsigned p) {
        return intervals[ump_percentile_index(n, p)] / 1e6;
    };
    std::cout << std::setprecision(15) << std::boolalpha
              << "{\"samples\":" << n
              << ",\"display_hz\":" << display << ",\"requested_hz\":" << requested
              << ",\"vsync\":" << sync << ",\"low_latency\":" << low
              << ",\"recommended_depth\":" << depth;
    if (argc == 6) {
        const int logged = argv[5][0] - '0';
        std::cout << ",\"logged_depth\":" << logged << ",\"matches_policy\":" << (depth == logged);
    }
    std::cout << ",\"reference_hz\":" << hz
              << ",\"over_one_period\":" << over
              << ",\"over_two_periods\":" << twice
              << ",\"longest_run_over_two\":" << longest
              << ",\"median_ms\":" << ump_median_sorted(intervals.data(), n) / 1e6
              << ",\"p95_ms\":" << rank_ms(95) << ",\"p99_ms\":" << rank_ms(99)
              << ",\"max_ms\":" << rank_ms(100) << "}\n";
}
