#pragma once
#include "metal_pacing/ump.h"

namespace offroad_pacing {
// With no separate frame cap, both rates follow the current display.
// Keep two drawables while the host is resolving an unknown refresh rate.
constexpr int uncapped_depth(float display_hz, bool sync, bool low_latency) {
    const int depth = ump_drawable_depth(display_hz, display_hz, sync, low_latency);
    return depth ? depth : 2;
}
} // namespace offroad_pacing
