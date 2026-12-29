import unittest
from io import StringIO
from stutters import HEAD, TAIL, WINDOW, NS_MS, breakdown, report


def fixture(split=True):
    # A full window before and after the region of interest. The results
    # screen intentionally leaves racing=1 to reproduce the game behaviour.
    lines = [','.join(HEAD + (['flush_ns'] if split else []) + TAIL)]
    log = []
    end = 0
    for i in range(4 * WINDOW + 1):
        stall = 110 if i in (WINDOW, 2 * WINDOW, 2 * WINDOW + 1, 2 * WINDOW + 2,
                             2 * WINDOW + 4, 3 * WINDOW + 1) else 7
        work = [0, 0, 0, NS_MS]
        wait = [stall * NS_MS, 0] if split else [stall * NS_MS]
        lines.append(','.join(map(str, [end, *work, *wait, int(i >= WINDOW)])))
        end += sum(work) + sum(wait)
        if i and i % WINDOW == 0:
            log += [f'Clock sample: Arcade ns {end}', 'Present intervals (240)']
            if i == WINDOW:
                log.append('Race start: Example')
            if i == 3 * WINDOW:
                log.append('Time Trial: ghost saved')
    return '\n'.join(log), '\n'.join(lines)


class Tests(unittest.TestCase):
    def test_formats_and_boundaries(self):
        for split in (False, True):
            log, data = fixture(split)
            result = report(log, StringIO(data))
            self.assertEqual(result['samples'], 240)
            self.assertEqual(result['flush_separate_in_source'], split)
            slow = result['at_least_ms']['100']
            self.assertEqual(slow['dominant'], {'submission': 3})
            self.assertEqual(slow['episodes'], 2)
            self.assertEqual(slow['longest']['ms'], 222)
            self.assertEqual(slow['longest']['interval_indices'], [481, 482])

    def test_threshold(self):
        pairs = [(i, (0, 0, 0, 0, n, 0)) for i, n in enumerate((33_333_333, 33_333_334))]
        self.assertEqual(breakdown(pairs, 33_333_334)['dominant'], {'draw': 1})

    def test_reject_incomplete(self):
        log, data = fixture()
        with self.assertRaisesRegex(ValueError, 'truncated'):
            report(log, StringIO('\n'.join(data.splitlines()[:720])))
        with self.assertRaisesRegex(ValueError, 'complete time trial'):
            report(log.split('ghost saved')[0], StringIO(data))

    def test_reject_drift_overlap_and_menu(self):
        log, data = fixture()
        for index, col, value, error in ((480, 1, '1', 'clock mismatch'),
                                        (481, 0, '0', 'overlap'),
                                        (485, -1, '0', 'interrupted')):
            lines = data.splitlines()
            row = lines[index + 1].split(',')
            row[col] = value
            lines[index + 1] = ','.join(row)
            with self.assertRaisesRegex(ValueError, error):
                report(log, StringIO('\n'.join(lines)))

    def test_percentiles(self):
        log, data = fixture()
        stats = report(log, StringIO(data))
        self.assertEqual(stats['host_ms'], {'50': 8, '95': 8, '99': 111, '100': 111})

    def test_missing_anchor(self):
        log, data = fixture()
        with self.assertRaisesRegex(ValueError, 'clock log'):
            report(log.replace('Clock sample:', 'Missing sample:', 1), StringIO(data))

    def test_reject_multiple_races(self):
        log, data = fixture()
        with self.assertRaisesRegex(ValueError, 'exactly one'):
            report(log + '\n' + log, StringIO(data))


if __name__ == '__main__':
    unittest.main()
