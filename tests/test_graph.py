"""Graph primitives that do not need the catalog."""

import unittest

from meridasearch.graph import Graph, bfs_within, shortest_path


class GraphTest(unittest.TestCase):
    def setUp(self):
        self.graph = Graph()
        self.graph.add_undirected("A", "B", 1)
        self.graph.add_undirected("B", "C", 1)
        self.graph.add_undirected("A", "C", 5)
        self.graph.add_undirected("C", "D", 1)
        self.graph.add_node("Z")

    def test_dijkstra_prefers_the_light_path(self):
        path, cost = shortest_path(self.graph, "A", "C")
        self.assertEqual(path, ["A", "B", "C"])
        self.assertEqual(cost, 2)
        path, cost = shortest_path(self.graph, "A", "D")
        self.assertEqual(cost, 3)
        self.assertEqual(path[0], "A")
        self.assertEqual(path[-1], "D")

    def test_bfs_is_hop_limited(self):
        near = {node for node, _hops in bfs_within(self.graph, "A", 1)}
        far = {node for node, _hops in bfs_within(self.graph, "A", 2)}
        self.assertIn("C", near)
        self.assertNotIn("D", near)
        self.assertIn("D", far)

    def test_unreachable(self):
        self.assertIsNone(shortest_path(self.graph, "A", "Z"))
        self.assertEqual(bfs_within(self.graph, "missing", 3), [])

    def test_edge_count_is_undirected(self):
        self.assertEqual(self.graph.edge_count(), 4)


if __name__ == "__main__":
    unittest.main()
