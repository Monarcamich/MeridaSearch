"""Three sorts, three families, one comparator.

`less(a, b)` is true when a must appear before b. When the two keys tie,
`less` is false both ways, so insertion sort and merge sort keep the
original order and heap sort does not.

- insertion_sort: quadratic, in-place shifts, stable. O(n^2).
- merge_sort: divide and conquer, stable. O(n log n) time, O(n) extra space.
- heap_sort: in-place max-heap, not stable. O(n log n) time, O(1) extra
  beyond the output copy.

The catalog sort key is state, then municipality, then neighborhood, then
postal code. State is part of the key because dozens of states have a
municipality with the same name.
"""


def insertion_sort(items, less):
    data = list(items)
    for index in range(1, len(data)):
        current = data[index]
        cursor = index - 1
        while cursor >= 0 and less(current, data[cursor]):
            data[cursor + 1] = data[cursor]
            cursor -= 1
        data[cursor + 1] = current
    return data


def merge_sort(items, less):
    data = list(items)
    if len(data) < 2:
        return data
    auxiliary = [None] * len(data)

    def sort(low, high):
        if high - low <= 1:
            return
        mid = (low + high) // 2
        sort(low, mid)
        sort(mid, high)
        _merge(data, auxiliary, low, mid, high, less)

    sort(0, len(data))
    return data


def _merge(data, auxiliary, low, mid, high, less):
    left, right, cursor = low, mid, low
    while left < mid and right < high:
        # Take the right value only when it is strictly earlier, so ties
        # keep the left half and the sort stays stable.
        if less(data[right], data[left]):
            auxiliary[cursor] = data[right]
            right += 1
        else:
            auxiliary[cursor] = data[left]
            left += 1
        cursor += 1
    while left < mid:
        auxiliary[cursor] = data[left]
        left += 1
        cursor += 1
    while right < high:
        auxiliary[cursor] = data[right]
        right += 1
        cursor += 1
    for index in range(low, high):
        data[index] = auxiliary[index]


def heap_sort(items, less):
    data = list(items)
    size = len(data)

    def later(left_index, right_index):
        return less(data[right_index], data[left_index])

    def sift(root, heap_size):
        while True:
            left = 2 * root + 1
            if left >= heap_size:
                return
            largest = left
            right = left + 1
            if right < heap_size and later(right, left):
                largest = right
            if later(largest, root):
                data[root], data[largest] = data[largest], data[root]
                root = largest
            else:
                return

    for root in range(size // 2 - 1, -1, -1):
        sift(root, size)
    for end in range(size - 1, 0, -1):
        data[0], data[end] = data[end], data[0]
        sift(0, end)
    return data


def location_key(record):
    """Tuple used as the multi-key order. Compared lexicographically."""
    return (record.muni_key, record.name_key, record.codigo_int)


def less_by_location(records):
    """Comparator over record indexes."""

    def less(left_index, right_index):
        return location_key(records[left_index]) < location_key(records[right_index])

    return less


SORT_NAMES = ("insertion", "merge", "heap")


def get_sort(name):
    """Return our sort function for a name. Unknown names raise ValueError."""
    if name == "insertion":
        return insertion_sort
    if name == "merge":
        return merge_sort
    if name == "heap":
        return heap_sort
    raise ValueError(f"unknown algorithm: {name}")
