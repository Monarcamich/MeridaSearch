"""Query history.

The catalog is read-only, so undo does not roll back a mutation. It walks
a stack of the queries the analyst already ran, the same way a browser
walks pages. Redo is the second stack. A new query clears redo, because
the branch that was undone is no longer the future.

The batch queue is separate: work the panel can line up and run in order.
Both structures are linked, so enqueue, dequeue, push, and pop are O(1)
without borrowing collections.deque.
"""


class _Link:
    __slots__ = ("value", "nxt")

    def __init__(self, value, nxt=None):
        self.value = value
        self.nxt = nxt


class Stack:
    def __init__(self):
        self._top = None
        self._size = 0

    def push(self, value):
        self._top = _Link(value, self._top)
        self._size += 1

    def pop(self):
        if self._top is None:
            raise IndexError("pop from empty stack")
        value = self._top.value
        self._top = self._top.nxt
        self._size -= 1
        return value

    def peek(self):
        if self._top is None:
            return None
        return self._top.value

    def is_empty(self):
        return self._top is None

    def __len__(self):
        return self._size


class Queue:
    def __init__(self):
        self._head = None
        self._tail = None
        self._size = 0

    def enqueue(self, value):
        link = _Link(value)
        if self._tail is None:
            self._head = self._tail = link
        else:
            self._tail.nxt = link
            self._tail = link
        self._size += 1

    def dequeue(self):
        if self._head is None:
            raise IndexError("dequeue from empty queue")
        value = self._head.value
        self._head = self._head.nxt
        if self._head is None:
            self._tail = None
        self._size -= 1
        return value

    def is_empty(self):
        return self._head is None

    def __len__(self):
        return self._size


class QueryRecord:
    __slots__ = ("kind", "args", "summary")

    def __init__(self, kind, args, summary):
        self.kind = kind
        self.args = tuple(args)
        self.summary = summary

    def __repr__(self):
        return f"Query({self.kind}, {self.summary})"


class History:
    def __init__(self):
        self.undo_stack = Stack()
        self.redo_stack = Stack()

    def record(self, query):
        self.undo_stack.push(query)
        self.redo_stack = Stack()

    def undo(self):
        """Step back. Returns the query that is current after the step, or None."""
        if self.undo_stack.is_empty():
            return None
        self.redo_stack.push(self.undo_stack.pop())
        return self.undo_stack.peek()

    def redo(self):
        if self.redo_stack.is_empty():
            return None
        query = self.redo_stack.pop()
        self.undo_stack.push(query)
        return query

    def current(self):
        return self.undo_stack.peek()


class Batch:
    def __init__(self):
        self.queue = Queue()

    def add(self, kind, args):
        self.queue.enqueue((kind, tuple(args)))

    def pending(self):
        return len(self.queue)

    def drain(self):
        jobs = []
        while not self.queue.is_empty():
            jobs.append(self.queue.dequeue())
        return jobs
