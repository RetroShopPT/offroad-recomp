import unittest
from compare_ghosts import compare

LOG = """Race start: Test Track
Time Trial: ghost saved, 17 frames, 2 looks
Time Trial: Test Track in 0:12.34 (99), a new best
"""


class GhostTest(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(compare(LOG, b"abc", LOG, b"abc")["identical_bytes"], 3)

    def test_wrong_ghost(self):
        for a, b in [(b"", b""), (b"abc", b"abd"), (b"a", b"ab")]:
            with self.assertRaises(ValueError):
                compare(LOG, a, LOG, b)

    def test_unrelated_or_incomplete_run(self):
        for bad in [LOG + LOG, LOG.splitlines()[0], LOG.replace("Track", "Other"),
                    LOG.replace("Track", "Other", 1), LOG.replace("17", "18"),
                    LOG.replace("99", "98"), LOG.replace("34", "35"),
                    "\n".join(reversed(LOG.splitlines()))]:
            with self.subTest(log=bad), self.assertRaises(ValueError):
                compare(LOG, b"a", bad, b"a")
