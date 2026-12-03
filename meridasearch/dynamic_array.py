"""A resizable array with explicit growth.

This is the catalog's linear storage. A Python list is only the contiguous
buffer: capacity, size, and doubling are handled here, so a scan really is
a walk from index 0 to n - 1.
"""


class DynamicArray:
    def __init__(self, capacity=8):
        self._cap = 8 if capacity < 8 else capacity
        self._buf = [None] * self._cap
        self._size = 0

    def append(self, value):
        if self._size == self._cap:
            self._grow()
        self._buf[self._size] = value
        self._size += 1

    def _grow(self):
        self._cap *= 2
        grown = [None] * self._cap
        for index in range(self._size):
            grown[index] = self._buf[index]
        self._buf = grown

    def pop(self):
        if self._size == 0:
            raise IndexError("pop from empty DynamicArray")
        self._size -= 1
        value = self._buf[self._size]
        self._buf[self._size] = None
        return value

    def __len__(self):
        return self._size

    def __getitem__(self, index):
        index = self._check(index)
        return self._buf[index]

    def __setitem__(self, index, value):
        index = self._check(index)
        self._buf[index] = value

    def __iter__(self):
        for index in range(self._size):
            yield self._buf[index]

    def _check(self, index):
        if index < 0:
            index += self._size
        if index < 0 or index >= self._size:
            raise IndexError(index)
        return index

    def to_list(self):
        return [self._buf[index] for index in range(self._size)]
