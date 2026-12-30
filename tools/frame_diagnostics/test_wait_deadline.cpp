// Controlled timestamps exercise focus-query stalls without activating a window.
// Preinclude platform headers so only FrameWait sees the test replacements.
#include <SDL3/SDL.h>
#include <cassert>
#include <cstdio>
#ifdef __APPLE__
#include <TargetConditionals.h>
#endif
#if defined(__APPLE__) && TARGET_OS_OSX
#include "../../shared/mac_wait/mac_wait.h"

namespace {
Uint64 now, query, native_cost, native_request, fallback;
SDL_WindowFlags state;
int attempts, delays;
bool success;
Uint64 ticks() { return now; }
SDL_WindowFlags probe_flags(SDL_Window*) { now += query; return state; }
void delay(Uint64 ns) { ++delays; fallback = ns; now += ns; }
int arm(UMPFrameTimer*, int active, int64_t ns) {
    assert(active && ns > 0);
    ++attempts;
    native_request = static_cast<Uint64>(ns);
    now += native_cost;
    return success;
}
void pause_tick() { now += 1000; }
}
#define SDL_GetTicksNS ticks
#define SDL_GetWindowFlags probe_flags
#define SDL_DelayPrecise delay
#define ump_timer_wait arm
#ifdef SDL_CPUPauseInstruction
#undef SDL_CPUPauseInstruction
#endif
#define SDL_CPUPauseInstruction pause_tick
#include "../../shared/offroad_wait.hpp"
#undef SDL_CPUPauseInstruction
#undef ump_timer_wait
#undef SDL_DelayPrecise
#undef SDL_GetWindowFlags
#undef SDL_GetTicksNS

int main() {
    constexpr Uint64 ms = 1000000;
    constexpr auto active = SDL_WINDOW_INPUT_FOCUS;
    offroad::FrameWait timer;
    auto* window = reinterpret_cast<SDL_Window*>(&state);
    auto check = [&](SDL_WindowFlags f, Uint64 overhead, bool ok, Uint64 cost,
                     Uint64 expected_arm, Uint64 expected_delay, Uint64 end) {
        state = f; query = overhead; success = ok; native_cost = cost;
        now = fallback = native_request = 0;
        attempts = delays = 0;
        bool fired = timer.wait(window, 5*ms, true);
        assert(fired == (expected_arm && ok));
        assert(attempts == (expected_arm != 0) && native_request == expected_arm);
        assert(delays == (expected_delay != 0) && fallback == expected_delay);
        assert(now == end);
    };
    check(active, 2*ms, true, 2*ms, 2*ms, 0, 5*ms);
    check(active, 2*ms, false, ms, 2*ms, 2*ms, 5*ms);
    check(active, 2*ms, false, 4*ms, 2*ms, 0, 6*ms);
    check(active, 4*ms, false, 0, 0, ms, 5*ms);
    check(active, 5*ms, false, 0, 0, 0, 5*ms);
    check(active, 7*ms, false, 0, 0, 0, 7*ms);
    check(0, 3*ms, false, 0, 0, 2*ms, 5*ms);
    check(0, 6*ms, false, 0, 0, 0, 6*ms);
    check(active | SDL_WINDOW_HIDDEN, ms, false, 0, 0, 4*ms, 5*ms);
    check(active | SDL_WINDOW_OCCLUDED, ms, false, 0, 0, 4*ms, 5*ms);
    check(active | SDL_WINDOW_MINIMIZED, ms, false, 0, 0, 4*ms, 5*ms);
    puts("PASS 11 simulated deadline and window state checks");
}
#else
int main() { puts("SKIP macOS timer only"); }
#endif
