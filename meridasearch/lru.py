"""LRU cache: a hash table plus a doubly linked list.

The hash table answers "where is this query?" in expected O(1). The list
keeps usage order: the head side is most recent, the tail side is the one
we evict. Sentinels mean the list is never empty of link pointers, so
insert and detach do not special-case the ends.

`get` moves a hit to the front. `put` of a new key evicts the tail when
the capacity is full. Hits and misses are counted so the benchmark can
report a hit rate instead of a feeling.
"""

from meridasearch.hash_table import HashTable


class _Node:
    __slots__ = ("key", "value", "prev", "next")

    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.prev = None
        self.next = None


class LRUCache:
    def __init__(self, capacity=128):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self.capacity = capacity
        self._map = HashTable(capacity=max(16, capacity * 2))
        self._head = _Node(None, None)
        self._tail = _Node(None, None)
        self._head.next = self._tail
        self._tail.prev = self._head
        self._size = 0
        self.hits = 0
        self.misses = 0

    def __len__(self):
        return self._size

    def get(self, key):
        node = self._map.get(key)
        if node is None:
            self.misses += 1
            return None
        self.hits += 1
        self._detach(node)
        self._attach_front(node)
        return node.value

    def put(self, key, value):
        node = self._map.get(key)
        if node is not None:
            node.value = value
            self._detach(node)
            self._attach_front(node)
            return
        node = _Node(key, value)
        self._attach_front(node)
        self._map.put(key, node)
        self._size += 1
        if self._size > self.capacity:
            evicted = self._tail.prev
            self._detach(evicted)
            self._map.remove(evicted.key)
            self._size -= 1

    def hit_rate(self):
        total = self.hits + self.misses
        if total == 0:
            return 0.0
        return self.hits / total

    def reset_stats(self):
        self.hits = 0
        self.misses = 0

    def _detach(self, node):
        node.prev.next = node.next
        node.next.prev = node.prev

    def _attach_front(self, node):
        node.prev = self._head
        node.next = self._head.next
        self._head.next.prev = node
        self._head.next = node
