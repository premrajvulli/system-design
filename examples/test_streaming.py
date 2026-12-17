import sqlite3
import unittest

from examples.streaming import append, complete, setup


class Streaming(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        setup(self.db)

    def test_stale_generation(self):
        self.assertEqual(complete(self.db, "v", 1, "720p"), "STALE")
        self.assertEqual(complete(self.db, "v", 2, "360p"), "PROCESSING")

    def test_duplicate_quality(self):
        for _ in range(2):
            self.assertEqual(complete(self.db, "v", 2, "360p"), "PROCESSING")
        self.assertEqual(complete(self.db, "v", 2, "720p"), "READY")
        self.assertEqual(complete(self.db, "v", 2, "720p"), "READY")

    def test_replay_after_another_edit(self):
        self.assertEqual(append(self.db, "p", "a", 7, "t"), 8)
        self.assertEqual(append(self.db, "p", "b", 8, "t"), 9)
        self.assertEqual(append(self.db, "p", "a", 7, "t"), 8)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM items").fetchone()[0], 2)

    def test_stale_client(self):
        append(self.db, "p", "a", 7, "t")
        with self.assertRaisesRegex(ValueError, "Refresh"):
            append(self.db, "p", "b", 7, "u")

    def test_reused_key(self):
        append(self.db, "p", "a", 7, "t")
        with self.assertRaisesRegex(ValueError, "Key reused"):
            append(self.db, "p", "a", 7, "u")
