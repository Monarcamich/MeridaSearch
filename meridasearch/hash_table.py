"""Hash table with separate chaining.

Exact postal-code lookup. The hash is FNV-1a for text and a multiplicative
mix for integers, so collisions come from our function, not from Python's
hash randomization. When two keys land in the same bucket, the new one is
pushed onto that bucket's linked list.

Load factor stays under 0.75 by doubling the bucket array and rehashing.
Average lookup is O(1). Worst case, one long chain, is O(n).
"""


class _Chain:
    __slots__ = ("key", "value", "nxt")

    def __init__(self, key, value, nxt):
        self.key = key
        self.value = value
        self.nxt = nxt


class HashTable:
    def __init__(self, capacity=16):
        self._cap = 16 if capacity < 16 else _next_pow2(capacity)
        self._buckets = [None] * self._cap
        self._size = 0

    def __len__(self):
        return self._size

    def put(self, key, value):
        node = self._buckets[self._index(key)]
        while node is not None:
            if node.key == key:
                node.value = value
                return
            node = node.nxt
        self._place_new(key, value)
        if self._size * 4 > self._cap * 3:
            self._resize(self._cap * 2)

    def get(self, key, default=None):
        node = self._find(key)
        if node is None:
            return default
        return node.value

    def contains(self, key):
        return self._find(key) is not None

    def remove(self, key):
        index = self._index(key)
        previous = None
        node = self._buckets[index]
        while node is not None:
            if node.key == key:
                if previous is None:
                    self._buckets[index] = node.nxt
                else:
                    previous.nxt = node.nxt
                self._size -= 1
                return node.value
            previous = node
            node = node.nxt
        raise KeyError(key)

    def items(self):
        pairs = []
        for head in self._buckets:
            node = head
            while node is not None:
                pairs.append((node.key, node.value))
                node = node.nxt
        return pairs

    def stats(self):
        """Bucket occupancy, for the report. Longest chain is the worst lookup."""
        used = 0
        longest = 0
        extras = 0
        for head in self._buckets:
            if head is None:
                continue
            used += 1
            length = 0
            node = head
            while node is not None:
                length += 1
                node = node.nxt
            if length > longest:
                longest = length
            if length > 1:
                extras += length - 1
        return {
            "capacity": self._cap,
            "size": self._size,
            "used_buckets": used,
            "longest_chain": longest,
            "chained_extras": extras,
        }

    def _find(self, key):
        node = self._buckets[self._index(key)]
        while node is not None:
            if node.key == key:
                return node
            node = node.nxt
        return None

    def _place_new(self, key, value):
        index = self._index(key)
        self._buckets[index] = _Chain(key, value, self._buckets[index])
        self._size += 1

    def _resize(self, new_cap):
        pairs = self.items()
        self._cap = new_cap
        self._buckets = [None] * new_cap
        self._size = 0
        for key, value in pairs:
            self._place_new(key, value)

    def _index(self, key):
        return self._hash(key) % self._cap

    @staticmethod
    def _hash(key):
        if isinstance(key, int):
            mixed = key & 0xFFFFFFFF
            mixed ^= mixed >> 16
            mixed = (mixed * 0x7FEB352D) & 0xFFFFFFFF
            mixed ^= mixed >> 15
            return mixed
        # FNV-1a, 32-bit. Stable across processes, unlike the builtin hash().
        digest = 2166136261
        for char in str(key):
            digest ^= ord(char)
            digest = (digest * 16777619) & 0xFFFFFFFF
        return digest


def _next_pow2(value):
    power = 16
    while power < value:
        power *= 2
    return power
