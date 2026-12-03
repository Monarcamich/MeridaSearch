"""Undo stack, batch queue, and the LRU cache."""

import unittest

from meridasearch.history import Batch, History, QueryRecord
from meridasearch.lru import LRUCache


class HistoryTest(unittest.TestCase):
    def test_undo_redo_and_a_new_query_clears_redo(self):
        history = History()
        history.record(QueryRecord("lookup", ("97000",), "first"))
        history.record(QueryRecord("lookup", ("01000",), "second"))
        self.assertEqual(history.undo().summary, "first")
        self.assertIsNone(history.undo())
        self.assertEqual(history.redo().summary, "first")
        history.record(QueryRecord("range", ("1", "2"), "third"))
        self.assertIsNone(history.redo())
        self.assertEqual(history.current().summary, "third")


class BatchTest(unittest.TestCase):
    def test_drain_preserves_order(self):
        batch = Batch()
        batch.add("lookup", ("97000",))
        batch.add("auto", ("centro", 10))
        self.assertEqual(batch.pending(), 2)
        self.assertEqual(
            batch.drain(),
            [("lookup", ("97000",)), ("auto", ("centro", 10))],
        )
        self.assertEqual(batch.pending(), 0)


class LRUTest(unittest.TestCase):
    def test_evicts_the_least_recently_used(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.put("b", 2)
        self.assertEqual(cache.get("a"), 1)
        cache.put("c", 3)
        self.assertIsNone(cache.get("b"))
        self.assertEqual(cache.get("a"), 1)
        self.assertEqual(cache.get("c"), 3)
        self.assertEqual(cache.hits, 3)
        self.assertEqual(cache.misses, 1)
        self.assertAlmostEqual(cache.hit_rate(), 0.75)

    def test_update_refreshes_recency(self):
        cache = LRUCache(2)
        cache.put("a", 1)
        cache.put("b", 2)
        cache.put("a", 9)
        cache.put("c", 3)
        self.assertIsNone(cache.get("b"))
        self.assertEqual(cache.get("a"), 9)


if __name__ == "__main__":
    unittest.main()
