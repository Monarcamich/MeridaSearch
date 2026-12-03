"""Sorting families, the binary heap, and top-k."""

import unittest

from meridasearch.heap import BinaryHeap, top_k
from meridasearch.sorting import (
    heap_sort,
    insertion_sort,
    less_by_location,
    merge_sort,
)


class _Row:
    def __init__(self, muni_key, name_key, codigo_int):
        self.muni_key = muni_key
        self.name_key = name_key
        self.codigo_int = codigo_int


class SortTest(unittest.TestCase):
    def test_all_three_sort_the_same_total_order(self):
        rows = [
            _Row("YUCATAN|MERIDA", "CENTRO", 97000),
            _Row("YUCATAN|MERIDA", "CAUCEL", 97200),
            _Row("TABASCO|CENTRO", "PIGUA", 86010),
        ]
        less = less_by_location(rows)
        indexes = [0, 1, 2]
        self.assertEqual(insertion_sort(indexes, less), [2, 1, 0])
        self.assertEqual(merge_sort(indexes, less), [2, 1, 0])
        self.assertEqual(heap_sort(indexes, less), [2, 1, 0])

    def test_merge_and_insertion_are_stable_heap_sorts_the_key(self):
        items = [("b", 1), ("a", 1), ("c", 0)]
        less = lambda left, right: left[1] < right[1]
        expected = [("c", 0), ("b", 1), ("a", 1)]
        self.assertEqual(insertion_sort(items, less), expected)
        self.assertEqual(merge_sort(items, less), expected)
        heaped = heap_sort(items, less)
        self.assertEqual([item[1] for item in heaped], [0, 1, 1])

    def test_empty_and_single(self):
        less = lambda left, right: left < right
        for algorithm in (insertion_sort, merge_sort, heap_sort):
            self.assertEqual(algorithm([], less), [])
            self.assertEqual(algorithm([7], less), [7])


class HeapTest(unittest.TestCase):
    def test_min_heap_pops_smallest_first(self):
        heap = BinaryHeap()
        for value in (5, 1, 4, 2):
            heap.push(value)
        self.assertEqual([heap.pop() for _ in range(4)], [1, 2, 4, 5])

    def test_top_k_breaks_score_ties_by_label(self):
        pairs = [(1, "a"), (5, "c"), (5, "b"), (3, "d")]

        def worse(left, right):
            if left[0] != right[0]:
                return left[0] < right[0]
            return left[1] > right[1]

        self.assertEqual(top_k(pairs, 2, worse), [(5, "b"), (5, "c")])
        self.assertEqual(len(top_k(pairs, 10, worse)), 4)
        self.assertEqual(top_k(pairs, 0, worse), [])


if __name__ == "__main__":
    unittest.main()
