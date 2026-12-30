# Frame timing diagnostics

Use these offline tools to find runs of slow frames in a completed time trial and compare elapsed time with CPU time on the rendering thread. Both tools read local captures and print JSON to standard output. Python 3.9 or later is sufficient.

## Try it with synthetic data

From this directory, run the tests and print a sample report.

```sh
python3 -m unittest -v
python3 -c 'from test_report import trial; import json; print(json.dumps(trial(), indent=2))'
```

The example spends 111 ms in the slowest interval. The thread uses 1.1 ms of CPU time. Most elapsed time is in the flush phase, so the first place to investigate is waiting during command submission.

## Analyze a local capture

Use one uninterrupted time trial per log. These tools require a diagnostic build that records frame phases and presentation clocks. The CPU report additionally requires a thread clock trace. The scripts do not instrument a game or collect data in the background.

```sh
python3 stutters.py race.log data/frame-phases.csv
python3 thread_report.py race.log data --top 5
```

The log must contain one race start, one saved ghost marker and one monotonic clock sample for each group of 240 presentation intervals. The parser drops the group containing the start and the incomplete group at the finish. It checks each retained group boundary against the recorded clock within one millisecond.

The phase CSV uses nanoseconds. Each row begins with a monotonic frame timestamp. The following phase columns hold durations. The final flag is 1 while racing. Older captures may omit the flush column for the first command.

```text
start_ns,events_ns,simulation_ns,upkeep_ns,draw_ns,flush_ns,present_ns,racing
```

The optional data/frame-thread.csv matches rows by their exact frame timestamp. Its remaining columns are cumulative CPU timestamps for the same thread, taken at each phase boundary. A missing reading uses -1.

```text
start_ns,thread_start_ns,thread_events_ns,thread_simulation_ns,thread_upkeep_ns,thread_draw_ns,thread_flush_ns,thread_present_ns
```

## Read the results

- The first report gives nearest-rank percentiles across all retained intervals. Consecutive slow intervals form one episode at each threshold. The longest episode is the one with the greatest total elapsed time.
- Submission combines flush and present for comparisons across layouts. The CPU report shows those phases separately.
- The second report ranks individual intervals by elapsed time. The difference between elapsed time and thread CPU time includes waits, preemption and time spent on work delegated to other threads. These measurements cannot isolate GPU time or identify a stall's cause on their own.
- Samples with missing CPU data remain in the elapsed ranking. The report excludes them from both sets of comparable totals.

## Check the Metal queue policy offline

For an optional third report, use a C++17 compiler and the [shared policy](../../shared/metal_pacing/ump.h). It works without a Metal device. From this directory, compile the tool and pipe in a validated time trial.

```sh
c++ -std=c++17 -O2 pacing.cpp -o pacing
python3 stutters.py race.log data/frame-phases.csv --intervals-ns | ./pacing 120 120 1 0 3
```

The example checks a 120 Hz screen, a 120 Hz request, vertical sync on, low latency off and a logged queue depth of three. Pass the screen rate twice when uncapped. Omit the last argument if the capture has no depth reading. Use a single capture with constant settings.

The shared policy recommends three drawables when both rates are at least 90 Hz, sync is on and low latency is off. Other valid settings select two. When a logged depth is supplied, `matches_policy` compares that value to the recommendation. The tool never changes the renderer or the simulation clock.

The reference rate is the lower of the two supplied rates. For example, the two-period threshold is about 16.67 ms at 120 Hz and 33.33 ms at 60 Hz. The report counts intervals strictly longer than one or two periods and gives the longest consecutive run over two periods in frames. It also reports the median (midpoint for even counts), nearest-rank p95 and p99, and maximum in milliseconds. These are host intervals. A long interval alone cannot confirm a missed display refresh.

For other sources, supply one unsigned integer duration in nanoseconds per line, in capture order, up to 10 million samples. Run `python3 -m unittest -v` with `c++` on your path to include the pipeline tests.

## Integrate an uncapped C++17 renderer

Keep [offroad_pacing.hpp](../../shared/offroad_pacing.hpp) alongside the `metal_pacing` directory under `shared/`. Add the repository root to the include path. At startup and when the screen or sync settings change, compute the desired drawable count.

```cpp
#include "shared/offroad_pacing.hpp"

// Inside the renderer's configuration step
const int depth = offroad_pacing::uncapped_depth(display_hz, vsync, low_latency);
```

Apply the result when the host can safely reconfigure its layer. Unknown or invalid refresh rates fall back to two drawables. For a separate frame cap, pass both rates to `ump_drawable_depth` directly and handle a zero result in the host.

The C++17 test covers all four sync and latency combinations from 0 to 1,000 Hz in 0.01 Hz steps, plus invalid inputs. Run it through the Python suite above or on its own.

```sh
c++ -std=c++17 -O2 test_uncapped.cpp -o test_uncapped
./test_uncapped
```

### Compare completed trials and test the optional macOS wait

Run from this directory. Use a fresh profile for each trial so the log records a saved ghost.

```sh
python3 compare_ghosts.py baseline/log baseline/ghosts/track-4.ghost candidate/log candidate/ghosts/track-4.ghost
out=$(mktemp -d)
clang++ -std=c++17 -O1 -fsanitize=address,undefined test_mac_wait.cpp $(pkg-config --cflags --libs sdl3) -o "$out/check" && "$out/check"
```

This branch supplies an SDL3 adapter and diagnostics. In a local integration keep one
`offroad::FrameWait` on the main thread and call `wait(window, remaining_ns, enabled)`
in place of the existing software delay. It handles SDL fallback internally. The return
value tells you whether a native wait fired. Never delay twice. Leave it disabled
by default and bypass the software cap for screen-rate VSync. Test with Game Rate.

Three automated Fandango trials at 100% matched the build 189 reference byte for
byte (27,037 bytes, 6,147 frames, 145 looks, 3,028 ticks, 1:31.75). Two trials
used SDL, including one where focus prevented native waits. Their host interval
p99 values were 31.49 and 29.08 ms. A diagnostic build simulating focus only
for the timer exercised over 6,000 native waits and recorded 39.05 ms p99.
These samples cover different windows of the runs. Repeat under controlled real
focus before drawing performance conclusions. No game data is needed for unit tests.

### Build 190 · Arcade HD

Use a fresh profile for each trial, 100% speed, a 960 × 720 point window,
Metal, a 120 Hz screen and VSync. Enable both diagnostic variables above.
For the optional timer set `video.frame_limit = game` and
`OFFROAD_MAC_WAIT=1`. The shipped default keeps SDL. Screen Rate with
VSync skips the extra wait entirely. The script drives the game, but the
timer only accepts real input focus on a visible window. The focus counts
use SDL window flags independently from scripted input.

| Trial | Active frames with focus | Native waits in race | Host p99 |
| --- | ---: | ---: | ---: |
| Screen Rate, VSync | 2,053 / 10,824 | 0 | 17.97 ms |
| Game Rate, SDL | 5,607 / 6,102 | 0 | 25.34 ms |
| Game Rate, native enabled | 488 / 6,054 | 485 | 33.45 ms |

Each trial completed Fandango in 1:31.75. The entire 27,037-byte ghost
matched the archived build 189 file. All three runs had mixed focus.
These percentiles include both focused and unfocused intervals and use
different numbers of samples. They cannot establish a timer speedup.
The fresh 189 control stopped before the finish record and was excluded.
The trials used dummy audio. No display scanout latency was measured.

The adapter now subtracts time spent querying focus from the remaining
budget. The following macOS regression test uses controlled timestamps
and simulated flags. It covers late queries, expired deadlines, failed
native timers and hidden, occluded or minimized windows.

```sh
out=$(mktemp -d)
clang++ -std=c++17 -Wall -Wextra -Werror -O1 -fsanitize=address,undefined test_wait_deadline.cpp $(pkg-config --cflags --libs sdl3) -o "$out/deadline"
"$out/deadline"
```
