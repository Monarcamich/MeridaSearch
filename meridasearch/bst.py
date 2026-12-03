"""Plain binary search tree keyed by postal code.

Several neighborhoods share one code, so a node stores every matching row
id. Insert and search are iterative on purpose: the SEPOMEX file is already
sorted by postal code, and a recursive insert in that order would blow the
call stack once the tree degenerates into a linked list.

Range queries use an explicit stack with the usual prune: a node smaller
than the low bound sends us right, a node larger than the high bound sends
us left. Balanced input is O(log n + k). Sorted input is O(n).
"""

from meridasearch.dynamic_array import DynamicArray


class _Node:
    __slots__ = ("key", "ids", "left", "right")

    def __init__(self, key, record_id):
        self.key = key
        self.ids = DynamicArray()
        self.ids.append(record_id)
        self.left = None
        self.right = None


class BST:
    def __init__(self):
        self.root = None
        self.nodes = 0
        self.entries = 0

    def insert(self, key, record_id):
        self.entries += 1
        if self.root is None:
            self.root = _Node(key, record_id)
            self.nodes = 1
            return
        current = self.root
        while True:
            if key == current.key:
                current.ids.append(record_id)
                return
            if key < current.key:
                if current.left is None:
                    current.left = _Node(key, record_id)
                    self.nodes += 1
                    return
                current = current.left
            else:
                if current.right is None:
                    current.right = _Node(key, record_id)
                    self.nodes += 1
                    return
                current = current.right

    def search(self, key):
        current = self.root
        visited = 0
        while current is not None:
            visited += 1
            if key == current.key:
                return current.ids, visited
            current = current.left if key < current.key else current.right
        return None, visited

    def range_ids(self, low, high):
        """Inclusive range, postal-code order."""
        found = []
        stack = []
        node = self.root
        while stack or node is not None:
            if node is not None:
                if node.key < low:
                    node = node.right
                elif node.key > high:
                    node = node.left
                else:
                    stack.append(node)
                    node = node.left
            else:
                node = stack.pop()
                for record_id in node.ids:
                    found.append(record_id)
                node = node.right
        return found

    def height(self):
        """Longest path in nodes. An empty tree has height 0."""
        if self.root is None:
            return 0
        best = 0
        stack = [(self.root, 1)]
        while stack:
            node, depth = stack.pop()
            if depth > best:
                best = depth
            if node.left is not None:
                stack.append((node.left, depth + 1))
            if node.right is not None:
                stack.append((node.right, depth + 1))
        return best
