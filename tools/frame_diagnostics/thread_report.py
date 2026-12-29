"""Align CPU samples with the wall-clock phase log by exact frame start time."""
import argparse
import csv
import json
from itertools import zip_longest
from pathlib import Path
from stutters import HEAD, TAIL, read_trace, ms

STAGES = ['start', 'events', 'simulation', 'upkeep', 'draw', 'flush', 'present']
COLUMNS = ['start_ns'] + ['thread_' + phase + '_ns' for phase in STAGES]
RAW_PHASES = ['gap'] + STAGES[1:]


def align(wall, thread):
    walls, threads = csv.reader(wall), csv.reader(thread)
    if next(walls, []) != HEAD + ['flush_ns'] + TAIL or next(threads, []) != COLUMNS:
        raise ValueError('unsupported CPU or wall schema')
    prev_cpu = prev_end = None
    for i, (w, c) in enumerate(zip_longest(walls, threads)):
        if not w or not c or len(w) != 8 or len(c) != 8 or w[0] != c[0]:
            raise ValueError(f'frame streams differ at index {i}')
        start, *duration, racing = map(int, w)
        stamps = tuple(map(int, c[1:]))
        if min(stamps) < -1:
            raise ValueError(f'invalid CPU timestamp at index {i}')
        if prev_end is not None:
            wall_phases = (start - prev_end, *duration)
            times = (prev_cpu, *stamps)
            cpu_phases = None
            if min(times) >= 0:
                cpu_phases = tuple(b - a for a, b in zip(times, times[1:]))
                if min(cpu_phases) < 0:
                    raise ValueError(f'CPU clock moved backwards at index {i}')
            yield i, wall_phases, cpu_phases
        prev_cpu = stamps[-1]
        prev_end = start + sum(duration)


def phase_dict(values):
    return {name: ms(value) for name, value in zip(RAW_PHASES, values)}


def summarize(log, wall, thread, top=5):
    intervals, _ = read_trace(log, wall)
    wall.seek(0)
    first, last = intervals[0][0], intervals[-1][0]
    rows = [(i, w, c) for i, w, c in align(wall, thread) if first <= i <= last]
    if len(rows) != len(intervals):
        raise ValueError('missing race samples')
    available = [(i, w, c) for i, w, c in rows if c is not None]
    output = {'samples': len(rows), 'valid_thread_intervals': len(available),
              'unavailable': len(rows) - len(available)}
    if available:
        cpu = [sum(col) for col in zip(*(c for _, _, c in available))]
        host = [sum(col) for col in zip(*(w for _, w, _ in available))]
        output['valid_elapsed_ms'] = phase_dict(host)
        output['valid_thread_cpu_ms'] = phase_dict(cpu)
    outliers = []
    for i, w, c in sorted(rows, key=lambda row: -sum(row[1]))[:top]:
        peak = w.index(max(w))
        item = {'index': i, 'elapsed_ms': ms(sum(w)), 'dominant': RAW_PHASES[peak],
                'elapsed_by_phase_ms': phase_dict(w), 'thread_cpu_ms': None}
        if c is not None:
            item['thread_cpu_ms'] = ms(sum(c))
            item['cpu_by_phase_ms'] = phase_dict(c)
            item['elapsed_less_cpu_ms'] = ms(sum(w) - sum(c))
        outliers.append(item)
    output['longest'] = outliers
    return output


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    parser.add_argument('data', type=Path, help='isolated data folder with both frame CSVs')
    parser.add_argument('--top', type=int, default=5)
    args = parser.parse_args()
    if args.top < 1:
        parser.error('expected a positive outlier count')
    try:
        with (args.data / 'frame-phases.csv').open() as wall, (args.data / 'frame-thread.csv').open() as cpu:
            print(json.dumps(summarize(args.log.read_text(), wall, cpu, args.top), indent=2))
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
