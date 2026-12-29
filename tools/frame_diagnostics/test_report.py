import unittest
from io import StringIO
from test_stutters import fixture
from thread_report import COLUMNS, summarize

def trial(mutate=None):
    log, frames = fixture()
    cpu = [','.join(COLUMNS)]
    elapsed_cpu = 0
    for i, line in enumerate(frames.splitlines()[1:]):
        start, *rest = map(int, line.split(','))
        # 1 ms CPU drawing, then 0.1 ms CPU in flush regardless of blocking.
        row = [start] + [elapsed_cpu] * 4 + [elapsed_cpu + 1_000_000] + [elapsed_cpu + 1_100_000] * 2
        elapsed_cpu = row[-1]
        if mutate and mutate[0] == i:
            row[mutate[1]] = mutate[2]
        cpu.append(','.join(map(str, row)))
    return summarize(log, StringIO(frames), StringIO('\n'.join(cpu)))


class TestThread(unittest.TestCase):
    def test_wait(self):
        result = trial()
        self.assertEqual(result['valid_thread_intervals'], 240)
        biggest = result['longest'][0]
        self.assertEqual(biggest['dominant'], 'flush')
        self.assertEqual(biggest['elapsed_ms'], 111)
        self.assertEqual(biggest['cpu_by_phase_ms']['flush'], 0.1)
        self.assertEqual(biggest['thread_cpu_ms'], 1.1)
        self.assertEqual(biggest['elapsed_less_cpu_ms'], 109.9)

    def test_missing(self):
        result = trial((481, -1, -1))
        self.assertEqual(result['unavailable'], 2)
        self.assertIsNone(result['longest'][0]['thread_cpu_ms'])

    def test_reject_different_run(self):
        with self.assertRaisesRegex(ValueError, 'streams differ'):
            trial((481, 0, 0))

    def test_reject_backwards(self):
        with self.assertRaisesRegex(ValueError, 'backwards'):
            trial((481, 2, 0))

    def test_unavailable_clock(self):
        log, frames = fixture()
        cpu = [','.join(COLUMNS)]
        for row in frames.splitlines()[1:]:
            cpu.append(row.split(',')[0] + ',-1' * 7)
        stats = summarize(log, StringIO(frames), StringIO('\n'.join(cpu)))
        self.assertEqual(stats['unavailable'], 240)
        self.assertEqual(stats['valid_thread_intervals'], 0)
        self.assertNotIn('valid_thread_cpu_ms', stats)


if __name__ == '__main__':
    unittest.main()
