"""Hash table, dynamic array, stack, and queue."""

import unittest

from meridasearch.dynamic_array import DynamicArray
from meridasearch.hash_table import HashTable
from meridasearch.history import Queue, Stack


class DynamicArrayTest(unittest.TestCase):
    def test_growth_keeps_every_value(self):
        array = DynamicArray(capacity=8)
        for value in range(40):
            array.append(value)
        self.assertEqual(len(array), 40)
        self.assertEqual([array[i] for i in range(40)], list(range(40)))
        self.assertEqual(array.pop(), 39)
        self.assertEqual(len(array), 39)

    def test_negative_index(self):
        array = DynamicArray()
        array.append("a")
        array.append("b")
        self.assertEqual(array[-1], "b")
        with self.assertRaises(IndexError):
            _ = array[5]


class HashTableTest(unittest.TestCase):
    def test_put_get_overwrite_and_remove(self):
        table = HashTable(capacity=16)
        table.put("97000", ["centro"])
        table.put("01000", ["san angel"])
        table.put("97000", ["centro", "santa ana"])
        self.assertEqual(table.get("97000"), ["centro", "santa ana"])
        self.assertTrue(table.contains("01000"))
        self.assertIsNone(table.get("99999"))
        self.assertEqual(table.remove("01000"), ["san angel"])
        self.assertFalse(table.contains("01000"))
        with self.assertRaises(KeyError):
            table.remove("01000")

    def test_resize_keeps_every_key(self):
        table = HashTable(capacity=16)
        for number in range(200):
            table.put(f"{number:05d}", number)
        self.assertEqual(len(table), 200)
        for number in range(200):
            self.assertEqual(table.get(f"{number:05d}"), number)
        stats = table.stats()
        self.assertEqual(stats["size"], 200)
        self.assertGreaterEqual(stats["capacity"], 200)
        self.assertGreaterEqual(stats["longest_chain"], 1)

    def test_integer_keys_do_not_collide_with_their_text(self):
        table = HashTable()
        table.put(97000, "int")
        table.put("97000", "str")
        self.assertEqual(table.get(97000), "int")
        self.assertEqual(table.get("97000"), "str")


class StackQueueTest(unittest.TestCase):
    def test_stack_is_lifo(self):
        stack = Stack()
        stack.push("lookup")
        stack.push("range")
        self.assertEqual(stack.pop(), "range")
        self.assertEqual(stack.peek(), "lookup")
        self.assertEqual(len(stack), 1)

    def test_queue_is_fifo(self):
        queue = Queue()
        queue.enqueue("first")
        queue.enqueue("second")
        self.assertEqual(queue.dequeue(), "first")
        self.assertEqual(queue.dequeue(), "second")
        self.assertTrue(queue.is_empty())
        with self.assertRaises(IndexError):
            queue.dequeue()


if __name__ == "__main__":
    unittest.main()
