"""Binary heap stored in an array.

Index i has its parent at (i - 1) // 2 and its children at 2i + 1 and 2i + 2.
The list is only the array. Heap order is restored by sift-up and sift-down,
not by a library heap.

`less(a, b)` means a has higher priority than b (a is closer to the root).
The default is a min-heap on values that already support `<`, which is what
Dijkstra and top-k use when they push tuples.
"""


class BinaryHeap:
    def __init__(self, less=None):
        self._less = less if less is not None else (lambda a, b: a < b)
        self._data = []

    def __len__(self):
        return len(self._data)

    def peek(self):
        if not self._data:
            raise IndexError("peek from empty heap")
        return self._data[0]

    def push(self, item):
        self._data.append(item)
        self._sift_up(len(self._data) - 1)

    def pop(self):
        if not self._data:
            raise IndexError("pop from empty heap")
        last = len(self._data) - 1
        self._data[0], self._data[last] = self._data[last], self._data[0]
        item = self._data.pop()
        if self._data:
            self._sift_down(0)
        return item

    def _sift_up(self, index):
        while index > 0:
            parent = (index - 1) // 2
            if self._less(self._data[index], self._data[parent]):
                self._data[index], self._data[parent] = self._data[parent], self._data[index]
                index = parent
            else:
                break

    def _sift_down(self, index):
        size = len(self._data)
        while True:
            left = 2 * index + 1
            right = left + 1
            best = index
            if left < size and self._less(self._data[left], self._data[best]):
                best = left
            if right < size and self._less(self._data[right], self._data[best]):
                best = right
            if best == index:
                return
            self._data[index], self._data[best] = self._data[best], self._data[index]
            index = best


def top_k(pairs, k, worse):
    """Keep the k best items.

    `worse(a, b)` is true when a should lose to b. The heap root is the
    worst item still inside the top k, so a better candidate replaces it.
    Time is O(n log k). Returns best-first.
    """
    if k <= 0:
        return []
    heap = BinaryHeap(less=worse)
    for item in pairs:
        if len(heap) < k:
            heap.push(item)
        elif worse(heap.peek(), item):
            heap.pop()
            heap.push(item)
    ordered = []
    while len(heap):
        ordered.append(heap.pop())
    ordered.reverse()
    return ordered
