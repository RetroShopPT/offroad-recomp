"""Offline Time Trial diagnostics for OFFROAD_FRAME_STATS + OFFROAD_PHASE_STATS.

No game changes. Reads one completed solo race per capture. All times are host
intervals. SDL flush can block on drawable acquisition, so 'submission' combines
flush and present for comparisons with older captures without a separate flush.
"""
import argparse
import csv
import json
import re
from collections import Counter
from math import ceil
from pathlib import Path

WINDOW = 240
NS_MS = 1_000_000
FIELDS = ["gap", "events", "simulation", "upkeep", "draw", "submission"]
HEAD = ["start_ns", "events_ns", "simulation_ns", "upkeep_ns", "draw_ns"]
TAIL = ["present_ns", "racing"]


def read_trace(log, stream):
    """Align the enclosed 240-interval windows with independently logged stamps."""
    marker = "Present intervals (240)"
    if log.count("Race start: ") != 1 or log.count("Time Trial: ghost saved") != 1:
        raise ValueError("expected exactly one complete time trial with a saved ghost")
    prefix, _, rest = log.partition("Race start: ")
    race, finish, _ = rest.partition("Time Trial: ghost saved")
    first = prefix.count(marker) + 1  # discard entry window straddling the start
    last = first + race.count(marker) - 1
    if not finish or last <= first:
        raise ValueError("no complete in-race windows")
    clocks = [int(x) for x in re.findall(r"Clock sample: [^\n]*? ns (\d+)", log)]
    if len(clocks) != log.count(marker):
        raise ValueError("incomplete clock log")
    reader = csv.reader(stream)
    header = next(reader, [])
    split = header == HEAD + ["flush_ns"] + TAIL
    if not split and header != HEAD + TAIL:
        raise ValueError("unknown phase layout")
    intervals = []
    end = None
    for i, record in enumerate(reader):
        if len(record) != len(header):
            raise ValueError(f"missing phase at index {i}")
        row = tuple(map(int, record))
        if min(row) < 0 or row[-1] not in (0, 1):
            raise ValueError(f"invalid phase at index {i}")
        if i < first * WINDOW:
            continue
        if not row[-1]:
            raise ValueError(f"race interrupted at index {i}")
        current = sum(row[:-1])
        if i % WINDOW == 0:
            drift = clocks[i // WINDOW - 1] - current
            if not 0 <= drift < NS_MS:
                raise ValueError(f"clock mismatch at index {i}")
        if end is not None:
            if row[0] < end:
                raise ValueError(f"overlap at index {i}")
            phases = (row[0] - end, *row[1:5], sum(row[5:-1]))
            intervals.append((i, phases))
        end = current
        if i == last * WINDOW:
            return intervals, split
    raise ValueError("truncated capture")


def ms(ns):
    return round(ns / NS_MS, 4)


def breakdown(intervals, limit_ns):
    """One event per contiguous series above the limit, no interpolation."""
    dominant = Counter()
    episodes = []
    for i, phases in intervals:
        duration = sum(phases)
        if duration < limit_ns:
            continue
        dominant[FIELDS[phases.index(max(phases))]] += 1
        if not episodes or episodes[-1][1] + 1 != i:
            episodes.append([i, i, [0] * len(FIELDS)])
        episode = episodes[-1]
        episode[1] = i
        for j, value in enumerate(phases):
            episode[2][j] += value
    result = {"intervals": sum(dominant.values()), "episodes": len(episodes),
              "dominant": dict(dominant)}
    if episodes:
        start, end, phases = max(episodes, key=lambda group: sum(group[2]))
        result["longest"] = {"interval_indices": [start, end], "ms": ms(sum(phases)),
                             "phase_ms": dict(zip(FIELDS, map(ms, phases)))}
    return result


def report(log, stream):
    intervals, split = read_trace(log, stream)
    totals = sorted(sum(phases) for _, phases in intervals)
    return {
        "flush_separate_in_source": split,
        "samples": len(totals),
        "seconds": round(sum(totals) / 1e9, 3),
        "host_ms": {str(p): ms(totals[ceil(len(totals) * p / 100) - 1])
                    for p in (50, 95, 99, 100)},
        "phase_peak_ms": {name: ms(max(phases[j] for _, phases in intervals))
                          for j, name in enumerate(FIELDS)},
        "at_least_ms": {key: breakdown(intervals, limit) for key, limit in
                        [("1000/30", 33_333_334), ("50", 50 * NS_MS), ("100", 100 * NS_MS)]},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("phases", type=Path)
    parser.add_argument("--intervals-ns", action="store_true",
                        help="emit one validated host interval per line for the pacing tool")
    args = parser.parse_args()
    try:
        with args.phases.open(newline="") as stream:
            log = args.log.read_text()
            if args.intervals_ns:
                # Validate the entire race before emitting any part of it.
                intervals, _ = read_trace(log, stream)
                for _, phases in intervals:
                    print(sum(phases))
            else:
                print(json.dumps(report(log, stream), indent=2))
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
