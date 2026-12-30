#pragma once
// SDL3 host adapter. Keep the existing frame deadline and game clock.
#include <SDL3/SDL.h>
#if defined(__APPLE__)
#include <TargetConditionals.h>
#if TARGET_OS_OSX
#include "mac_wait/mac_wait.h"
#endif
#endif

namespace offroad {
class FrameWait final {
#if defined(__APPLE__) && TARGET_OS_OSX
    UMPFrameTimer timer_ = UMP_FRAME_TIMER_INIT;
#endif
public:
    FrameWait() = default;
    FrameWait(const FrameWait&) = delete;
    FrameWait& operator=(const FrameWait&) = delete;
    ~FrameWait() {
#if defined(__APPLE__) && TARGET_OS_OSX
        ump_timer_reset(&timer_, 1);
#endif
    }

    // True only when a native wait actually ran. A failed timer must not
    // charge the elapsed time again when falling back to SDL.
    bool wait(SDL_Window* window, Uint64 ns, bool enabled) {
#if defined(__APPLE__) && TARGET_OS_OSX
        if (enabled && window && ns > 1000000 && ns <= 1000000000 && !timer_.disabled) {
            const Uint64 start = SDL_GetTicksNS();
            const auto flags = SDL_GetWindowFlags(window);
            // Reading window state can straddle a scheduler stall. Charge
            // that time to this frame, including on an SDL fallback.
            const Uint64 spent = SDL_GetTicksNS() - start;
            if (spent >= ns) return false;
            const Uint64 left = ns - spent;
            constexpr auto invisible = SDL_WINDOW_HIDDEN | SDL_WINDOW_MINIMIZED | SDL_WINDOW_OCCLUDED;
            if ((flags & SDL_WINDOW_INPUT_FOCUS) && !(flags & invisible) && left > 1000000) {
                const bool fired = ump_timer_wait(&timer_, 1, static_cast<int64_t>(left - 1000000));
                const Uint64 elapsed = SDL_GetTicksNS() - start;
                if (elapsed < ns) {
                    if (fired) {
                        while (SDL_GetTicksNS() - start < ns) SDL_CPUPauseInstruction();
                    } else SDL_DelayPrecise(ns - elapsed);
                }
                return fired;
            }
            SDL_DelayPrecise(left);
            return false;
        }
#else
        (void)window;
        (void)enabled;
#endif
        SDL_DelayPrecise(ns);
        return false;
    }
};
}
