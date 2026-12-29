"""Check the finish record and the exact saved ghost of two solo trials."""
import argparse
import json
from pathlib import Path
import re


def result(log):
    def one(pattern):
        found = re.findall(pattern, log)
        if len(found) != 1:
            raise ValueError("expected one complete, unambiguous trial per log")
        return found[0]

    start = one(r"Race start: ([^\r\n]+)")
    frames, looks = one(r"Time Trial: ghost saved, ([1-9]\d*) frames, (\d+) looks")
    name, elapsed, ticks = one(r"Time Trial: ([^\r\n]+?) in (\d+:[0-5]\d\.\d\d) \((\d+)\)")
    if start.strip() != name.strip():
        raise ValueError("start and result refer to different tracks")
    if not log.index("Race start: ") < log.index("Time Trial: ghost saved") < log.index("Time Trial: " + name + " in "):
        raise ValueError("unexpected trial event order")
    return dict(track=name.strip(), elapsed=elapsed, ticks=int(ticks), frames=int(frames), looks=int(looks))


def compare(log_a, ghost_a, log_b, ghost_b):
    a, b = result(log_a), result(log_b)
    if a != b:
        raise ValueError("track, time or ghost metadata differs")
    if not ghost_a or ghost_a != ghost_b:
        raise ValueError("empty or different ghost files")
    return dict(a, identical_bytes=len(ghost_a))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("log_a", "ghost_a", "log_b", "ghost_b"):
        parser.add_argument(key, type=Path)
    p = parser.parse_args()
    try:
        print(json.dumps(compare(p.log_a.read_text(), p.ghost_a.read_bytes(),
                                 p.log_b.read_text(), p.ghost_b.read_bytes())))
    except (OSError, ValueError) as err:
        parser.error(str(err))
