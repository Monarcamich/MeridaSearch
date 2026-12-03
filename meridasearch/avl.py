"""AVL tree: a BST that restores balance with rotations after every insert.

Balance factor is height(left) - height(right). After an insert it is
-1, 0, or 1. Four cases:

- LL (left-left):   balance > 1 and left child leans left  -> rotate right
- LR (left-right):  balance > 1 and left child leans right -> rotate left, then right
- RR (right-right): balance < -1 and right child leans right -> rotate left
- RL (right-left):  balance < -1 and right child leans left  -> rotate right, then left

Height stays about 1.44 log2(n). That is why range queries on the sorted
SEPOMEX file go through this tree and not the plain BST.
"""

from meridasearch.dynamic_array import DynamicArray


class _Node:
    __slots__ = ("key", "ids", "left", "right", "height")

    def __init__(self, key, record_id):
        self.key = key
        self.ids = DynamicArray()
        self.ids.append(record_id)
        self.left = None
        self.right = None
        self.height = 1


def _height(node):
    return 0 if node is None else node.height


def _refresh(node):
    node.height = 1 + max(_height(node.left), _height(node.right))


def _balance(node):
    return _height(node.left) - _height(node.right)


def _rotate_right(pivot):
    new_root = pivot.left
    pivot.left = new_root.right
    new_root.right = pivot
    _refresh(pivot)
    _refresh(new_root)
    return new_root


def _rotate_left(pivot):
    new_root = pivot.right
    pivot.right = new_root.left
    new_root.left = pivot
    _refresh(pivot)
    _refresh(new_root)
    return new_root


def _rebalance(node):
    _refresh(node)
    balance = _balance(node)
    if balance > 1:
        if _balance(node.left) < 0:
            node.left = _rotate_left(node.left)
        return _rotate_right(node)
    if balance < -1:
        if _balance(node.right) > 0:
            node.right = _rotate_right(node.right)
        return _rotate_left(node)
    return node


class AVL:
    def __init__(self):
        self.root = None
        self.nodes = 0
        self.entries = 0

    def insert(self, key, record_id):
        self.entries += 1
        self.root = self._insert(self.root, key, record_id)

    def _insert(self, node, key, record_id):
        if node is None:
            self.nodes += 1
            return _Node(key, record_id)
        if key == node.key:
            node.ids.append(record_id)
            return node
        if key < node.key:
            node.left = self._insert(node.left, key, record_id)
        else:
            node.right = self._insert(node.right, key, record_id)
        return _rebalance(node)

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
        return _height(self.root)

    def max_abs_balance(self):
        """0 if every node is balanced. Used by the tests."""
        worst = 0
        stack = [self.root]
        while stack:
            node = stack.pop()
            if node is None:
                continue
            gap = _balance(node)
            if gap < 0:
                gap = -gap
            if gap > worst:
                worst = gap
            stack.append(node.left)
            stack.append(node.right)
        return worst
