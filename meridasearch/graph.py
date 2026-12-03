"""Postal graph.

Nodes are of two kinds:

- ``M:<estado>|<municipio>`` a municipality
- ``Z:970`` a routing zone, the first three digits of a postal code

Edges:

- A municipality is linked to every zone where it has at least one
  settlement. Weight 1. That is one handoff into a zone the local office
  already serves.
- Zones are stations on the national numbering line. Each zone is linked
  to the next zone that actually appears in the catalog. The weight is the
  gap between their prefixes (1 when the codes are consecutive, larger when
  a band of numbers is unused).

BFS ignores weights and answers "who can a courier reach in N handoffs?".
From a municipality, 1 hop is its zones and 2 hops are the other
municipalities that share those zones. Dijkstra uses the weights, so a
numbering gap costs more than a single hop and the shortest path is a
postal distance, not a hop count.

Weights are positive integers, which is the condition Dijkstra needs.
"""

from meridasearch.dynamic_array import DynamicArray
from meridasearch.hash_table import HashTable
from meridasearch.heap import BinaryHeap
from meridasearch.history import Queue
from meridasearch.textutil import municipality_key


class MuniInfo:
    __slots__ = ("key", "municipio", "estado", "count", "zones")

    def __init__(self, key, municipio, estado):
        self.key = key
        self.municipio = municipio
        self.estado = estado
        self.count = 0
        self.zones = HashTable()


class Graph:
    def __init__(self):
        self._adj = HashTable()

    def add_node(self, node):
        if not self._adj.contains(node):
            self._adj.put(node, DynamicArray())

    def add_undirected(self, left, right, weight):
        self.add_node(left)
        self.add_node(right)
        self._adj.get(left).append((right, weight))
        self._adj.get(right).append((left, weight))

    def has_node(self, node):
        return self._adj.contains(node)

    def neighbors(self, node):
        found = self._adj.get(node)
        if found is None:
            return DynamicArray()
        return found

    def node_count(self):
        return len(self._adj)

    def edge_count(self):
        total = 0
        for _node, neighbors in self._adj.items():
            total += len(neighbors)
        return total // 2

    def nodes(self):
        return [key for key, _value in self._adj.items()]


def build_postal_graph(records):
    munis = HashTable(capacity=4096)
    for record in records:
        info = munis.get(record.muni_key)
        if info is None:
            info = MuniInfo(record.muni_key, record.municipio, record.estado)
            munis.put(record.muni_key, info)
        info.count += 1
        prefix = record.codigo[:3]
        info.zones.put(prefix, info.zones.get(prefix, 0) + 1)

    graph = Graph()
    present = [False] * 1000
    for _key, info in munis.items():
        muni_node = "M:" + info.key
        graph.add_node(muni_node)
        for prefix, _count in info.zones.items():
            present[int(prefix)] = True
            graph.add_undirected(muni_node, "Z:" + prefix, 1)

    ordered = [prefix for prefix in range(1000) if present[prefix]]
    for index in range(len(ordered) - 1):
        left = ordered[index]
        right = ordered[index + 1]
        graph.add_undirected(f"Z:{left:03d}", f"Z:{right:03d}", right - left)
    return graph, munis


def bfs_within(graph, start, max_hops):
    """Every node within max_hops edges of start, with its hop count."""
    if max_hops < 0 or not graph.has_node(start):
        return []
    visited = HashTable()
    queue = Queue()
    queue.enqueue((start, 0))
    visited.put(start, 0)
    found = []
    while not queue.is_empty():
        node, hops = queue.dequeue()
        found.append((node, hops))
        if hops == max_hops:
            continue
        neighbors = graph.neighbors(node)
        for index in range(len(neighbors)):
            nxt, _weight = neighbors[index]
            if not visited.contains(nxt):
                visited.put(nxt, hops + 1)
                queue.enqueue((nxt, hops + 1))
    return found


def shortest_path(graph, start, goal):
    """Dijkstra. Returns (path, total_weight) or None when there is no path.

    The heap may hold several distances for one node. The first time a node
    is popped, that distance is final, because every weight is positive.
    Later copies are ignored.
    """
    if not graph.has_node(start) or not graph.has_node(goal):
        return None
    dist = HashTable()
    previous = HashTable()
    settled = HashTable()
    dist.put(start, 0)
    heap = BinaryHeap()
    heap.push((0, start))
    while len(heap):
        distance, node = heap.pop()
        if settled.contains(node):
            continue
        settled.put(node, True)
        if node == goal:
            break
        neighbors = graph.neighbors(node)
        for index in range(len(neighbors)):
            nxt, weight = neighbors[index]
            if settled.contains(nxt):
                continue
            candidate = distance + weight
            old = dist.get(nxt)
            if old is None or candidate < old:
                dist.put(nxt, candidate)
                previous.put(nxt, node)
                heap.push((candidate, nxt))
    total = dist.get(goal)
    if total is None:
        return None
    path = []
    cursor = goal
    while cursor is not None:
        path.append(cursor)
        if cursor == start:
            break
        cursor = previous.get(cursor)
    path.reverse()
    if path[0] != start:
        return None
    return path, total
