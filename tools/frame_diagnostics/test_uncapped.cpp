#include "../../shared/offroad_pacing.hpp"
#include <cstdio>
#include <limits>

using offroad_pacing::uncapped_depth;

static_assert(uncapped_depth(89.99f, true, false) == 2);
static_assert(uncapped_depth(90.0f, true, false) == 3);
static_assert(uncapped_depth(120.0f, true, true) == 2);

int main() {
    using Limits = std::numeric_limits<float>;
    const float invalid[] = {0.0f, -1.0f, Limits::quiet_NaN(), Limits::infinity(), -Limits::infinity()};
    unsigned cases = 0, fallbacks = 0;
    for (unsigned flags = 0; flags < 4; ++flags) {
        const bool sync = flags & 1, low_latency = flags & 2;
        // Only synchronized, normal latency output changes depth at 90 Hz.
        const int high_rate_depth[] = {2, 3, 2, 2};
        for (unsigned tick = 0; tick <= 100000; ++tick) {
            const float hz = tick / 100.0f;
            const int expected = tick < 9000 ? 2 : high_rate_depth[flags];
            if (uncapped_depth(hz, sync, low_latency) != expected) {
                std::fprintf(stderr, "Unexpected depth at %.2f Hz, flags %u\n", hz, flags);
                return 1;
            }
            ++cases;
        }
        for (float hz : invalid) {
            if (uncapped_depth(hz, sync, low_latency) != 2) {
                std::fprintf(stderr, "Fallback failed at %g Hz, flags %u\n", hz, flags);
                return 1;
            }
            ++fallbacks;
        }
    }
    std::printf("PASS %u uncapped decisions and %u fallback checks\n", cases, fallbacks);
}
