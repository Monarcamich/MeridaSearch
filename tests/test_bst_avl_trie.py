"""BST, AVL rotations, and the trie."""

import unittest

from meridasearch.avl import AVL
from meridasearch.bst import BST
from meridasearch.trie import Trie


class BSTTest(unittest.TestCase):
    def test_range_is_inclusive_and_sorted(self):
        tree = BST()
        for key in (5, 1, 9, 3, 7, 3):
            tree.insert(key, key)
        self.assertEqual(tree.range_ids(3, 7), [3, 3, 5, 7])
        ids, visited = tree.search(9)
        self.assertEqual(list(ids), [9])
        self.assertGreaterEqual(visited, 1)
        self.assertEqual(tree.search(4)[0], None)

    def test_sorted_insert_degenerates(self):
        tree = BST()
        for key in range(32):
            tree.insert(key, key)
        self.assertEqual(tree.height(), 32)
        self.assertEqual(tree.nodes, 32)


class AVLTest(unittest.TestCase):
    def test_single_rotations(self):
        left_left = AVL()
        for key in (3, 2, 1):
            left_left.insert(key, key)
        self.assertEqual(left_left.root.key, 2)

        right_right = AVL()
        for key in (1, 2, 3):
            right_right.insert(key, key)
        self.assertEqual(right_right.root.key, 2)

    def test_double_rotation(self):
        tree = AVL()
        for key in (1, 3, 2):
            tree.insert(key, key)
        self.assertEqual(tree.root.key, 2)
        self.assertEqual(tree.root.left.key, 1)
        self.assertEqual(tree.root.right.key, 3)

    def test_sorted_input_stays_balanced(self):
        tree = AVL()
        plain = BST()
        for key in range(32):
            tree.insert(key, key)
            plain.insert(key, key)
        self.assertLessEqual(tree.max_abs_balance(), 1)
        self.assertLessEqual(tree.height(), 8)
        self.assertEqual(plain.height(), 32)
        self.assertEqual(tree.range_ids(10, 12), [10, 11, 12])
        _ids, visited = tree.search(31)
        self.assertLessEqual(visited, tree.height())

    def test_duplicate_keys_share_a_node(self):
        tree = AVL()
        tree.insert(97000, 0)
        tree.insert(97000, 1)
        self.assertEqual(tree.nodes, 1)
        self.assertEqual(tree.entries, 2)
        self.assertEqual(list(tree.search(97000)[0]), [0, 1])


class TrieTest(unittest.TestCase):
    def test_prefix_and_limit(self):
        trie = Trie()
        for index, word in enumerate(("SAN ANGEL", "SAN ANGEL INN", "SANTA ANA", "CENTRO")):
            trie.insert(word, index)
        self.assertEqual(trie.collect("SAN AN"), [0, 1])
        self.assertEqual(trie.collect("SAN"), [0, 1, 2])
        self.assertEqual(trie.collect("SAN", limit=2), [0, 1])
        self.assertEqual(trie.collect("XYZ"), [])
        self.assertEqual(trie.collect("CENTRO"), [3])


if __name__ == "__main__":
    unittest.main()
