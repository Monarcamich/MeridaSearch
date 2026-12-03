"""Character trie for neighborhood autocomplete.

Each node holds a fixed array of 37 children: space, then A-Z, then 0-9.
Space comes first so a multi-word name is offered before a longer single word.
The index of a character is arithmetic, not a hash lookup, so walking a
prefix is O(length). Matching rows hang off the node where the name ends.
A prefix walk then collects that node and everything below it.

Names are stored already normalized (uppercase, no accents). "San Ángel"
and "SAN ANGEL" are the same path.
"""

from meridasearch.dynamic_array import DynamicArray

# Space sits before letters, so "SAN ANGEL" is offered before "SANTA".
# That matches dictionary order: a word break comes before the next letter.
ALPHABET_SIZE = 37


def _position(char):
    if char == " ":
        return 0
    if "A" <= char <= "Z":
        return 1 + ord(char) - ord("A")
    if "0" <= char <= "9":
        return 27 + ord(char) - ord("0")
    return -1


class _Node:
    __slots__ = ("children", "ids")

    def __init__(self):
        self.children = [None] * ALPHABET_SIZE
        self.ids = None


class Trie:
    def __init__(self):
        self.root = _Node()
        self.words = 0

    def insert(self, word, record_id):
        node = self.root
        for char in word:
            position = _position(char)
            if position < 0:
                continue
            child = node.children[position]
            if child is None:
                child = _Node()
                node.children[position] = child
            node = child
        if node.ids is None:
            node.ids = DynamicArray()
        node.ids.append(record_id)
        self.words += 1

    def collect(self, prefix, limit=None):
        """Record ids whose name starts with prefix. Alphabetical by the walk."""
        node = self.root
        for char in prefix:
            position = _position(char)
            if position < 0 or node.children[position] is None:
                return []
            node = node.children[position]
        found = []
        stack = [node]
        while stack:
            current = stack.pop()
            if current.ids is not None:
                for record_id in current.ids:
                    found.append(record_id)
                    if limit is not None and len(found) >= limit:
                        return found
            # Push Z..A so the next pop is the earlier letter.
            for position in range(ALPHABET_SIZE - 1, -1, -1):
                child = current.children[position]
                if child is not None:
                    stack.append(child)
        return found
