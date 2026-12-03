"""Plain BST against AVL when the keys arrive already sorted.

The postal file is sorted by code. Inserting it into a plain BST builds a
linked list: height n, and the build itself is quadratic. The AVL rotations
keep the height logarithmic. This module is the measurement behind that claim.
"""

import time

from meridasearch.avl import AVL
from meridasearch.bst import BST


def compare_sorted_insert(n):
    bst = BST()
    started = time.perf_counter()
    for key in range(n):
        bst.insert(key, key)
    bst_seconds = time.perf_counter() - started

    avl = AVL()
    started = time.perf_counter()
    for key in range(n):
        avl.insert(key, key)
    avl_seconds = time.perf_counter() - started
    return {
        "n": n,
        "order": "sorted",
        "bst_seconds": bst_seconds,
        "avl_seconds": avl_seconds,
        "bst_height": bst.height(),
        "avl_height": avl.height(),
        "avl_max_balance": avl.max_abs_balance(),
    }


def compare_random_insert(n, seed=7):
    import random

    keys = list(range(n))
    random.Random(seed).shuffle(keys)
    bst = BST()
    started = time.perf_counter()
    for key in keys:
        bst.insert(key, key)
    bst_seconds = time.perf_counter() - started
    avl = AVL()
    started = time.perf_counter()
    for key in keys:
        avl.insert(key, key)
    avl_seconds = time.perf_counter() - started
    return {
        "n": n,
        "order": "random",
        "bst_seconds": bst_seconds,
        "avl_seconds": avl_seconds,
        "bst_height": bst.height(),
        "avl_height": avl.height(),
        "avl_max_balance": avl.max_abs_balance(),
    }
