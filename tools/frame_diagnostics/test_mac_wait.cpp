// Exercise the real kqueue timer without foreground access or game data.
// The window flags alone are simulated. SDL still supplies time and fallback.
#include <SDL3/SDL.h>
#include <cassert>
#include <cstdio>

static SDL_WindowFlags flags;
static SDL_WindowFlags test_flags(SDL_Window*) { return flags; }
#define SDL_GetWindowFlags test_flags
#include "../../shared/offroad_wait.hpp"
#undef SDL_GetWindowFlags

int main() {
    offroad::FrameWait timer;
    // The stand-in is never dereferenced or sent to SDL.
    SDL_Window* window = reinterpret_cast<SDL_Window*>(&flags);
    constexpr Uint64 interval = 3000000;
    flags = SDL_WINDOW_INPUT_FOCUS;
    assert(!timer.wait(nullptr, interval, true));
    assert(!timer.wait(window, interval, false));
    assert(!timer.wait(window, 0, true));
    assert(!timer.wait(window, 1000000, true));
    for (int i = 0; i < 32; ++i) {
        flags = i % 4 == 0 ? 0 : SDL_WINDOW_INPUT_FOCUS;
        if (i % 4 == 1) flags |= SDL_WINDOW_MINIMIZED;
        const Uint64 start = SDL_GetTicksNS();
        const bool ran = timer.wait(window, interval, true);
#if defined(__APPLE__) && TARGET_OS_OSX
        assert(ran == (i % 4 >= 2));
#else
        assert(!ran);
#endif
        assert(SDL_GetTicksNS() - start >= interval);
    }
    puts("PASS 32 simulated focus transitions, opt-out, null and short waits");
}
