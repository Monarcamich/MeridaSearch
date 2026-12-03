"""The product facade.

Query methods that an analyst would call go through the LRU cache and are
pushed onto the undo stack. The ``*_ids`` methods skip both. The benchmark
uses those, so a timed loop measures the index and not the cache.
"""

from meridasearch.avl import AVL
from meridasearch.dynamic_array import DynamicArray
from meridasearch.graph import bfs_within, build_postal_graph, shortest_path
from meridasearch.hash_table import HashTable
from meridasearch.heap import top_k
from meridasearch.history import Batch, History, QueryRecord
from meridasearch.loader import load_records
from meridasearch.lru import LRUCache
from meridasearch.sorting import get_sort, less_by_location, merge_sort
from meridasearch.textutil import municipality_key, normalize
from meridasearch.trie import Trie


def clean_code(value):
    if value is None:
        return None
    text = str(value).strip().replace(" ", "")
    if not text.isdigit() or not (1 <= len(text) <= 5):
        return None
    return text.zfill(5)


class Engine:
    def __init__(self, cache_capacity=128):
        self.records = DynamicArray()
        self.report = None
        self.source = None
        self.by_cp = HashTable()
        self.avl = AVL()
        self.trie = Trie()
        self.graph = None
        self.munis = HashTable()
        self.history = History()
        self.batch = Batch()
        self.cache = LRUCache(cache_capacity)

    def load(self, path, limit=None, columns=None):
        records, report = load_records(path, limit=limit, columns=columns)
        self.records = records
        self.report = report
        self.source = str(path)
        capacity = self.cache.capacity
        self.history = History()
        self.batch = Batch()
        self.cache = LRUCache(capacity)
        self._build_indexes()
        return report

    def _build_indexes(self):
        self.by_cp = HashTable(capacity=max(16, len(self.records) * 2))
        self.avl = AVL()
        self.trie = Trie()
        for record in self.records:
            bucket = self.by_cp.get(record.codigo)
            if bucket is None:
                bucket = DynamicArray()
                self.by_cp.put(record.codigo, bucket)
            bucket.append(record.idx)
            self.avl.insert(record.codigo_int, record.idx)
            if record.name_key:
                self.trie.insert(record.name_key, record.idx)
        self.graph, self.munis = build_postal_graph(self.records)

    def lookup_ids(self, codigo):
        code = clean_code(codigo)
        if code is None:
            return []
        bucket = self.by_cp.get(code)
        if bucket is None:
            return []
        return bucket.to_list()

    def brute_lookup_ids(self, codigo):
        code = clean_code(codigo)
        if code is None:
            return []
        return [record.idx for record in self.records if record.codigo == code]

    def range_ids(self, low, high):
        bounds = self._bounds(low, high)
        if bounds is None:
            return []
        return self.avl.range_ids(bounds[0], bounds[1])

    def brute_range_ids(self, low, high):
        bounds = self._bounds(low, high)
        if bounds is None:
            return []
        low_i, high_i = bounds
        return [
            record.idx
            for record in self.records
            if low_i <= record.codigo_int <= high_i
        ]

    def autocomplete_ids(self, prefix, limit=None):
        key = normalize(prefix)
        if not key:
            return []
        return self.trie.collect(key, limit=limit)

    def brute_autocomplete_ids(self, prefix, limit=None):
        key = normalize(prefix)
        if not key:
            return []
        found = []
        for record in self.records:
            if record.name_key.startswith(key):
                found.append(record.idx)
                if limit is not None and len(found) >= limit:
                    break
        return found

    def lookup(self, codigo):
        code = clean_code(codigo)
        ids = () if code is None else self._cached("L|" + code, lambda: tuple(self.lookup_ids(code)))
        label = code if code is not None else str(codigo)
        return self._remember("lookup", (label,), f"CP {label}: {len(ids)} settlements", ids)

    def range_query(self, low, high):
        bounds = self._bounds(low, high)
        if bounds is None:
            ids = tuple()
        else:
            ids = self._cached(
                f"R|{bounds[0]}|{bounds[1]}",
                lambda: tuple(self.avl.range_ids(bounds[0], bounds[1])),
            )
        summary = f"range {low}-{high}: {len(ids)} settlements"
        return self._remember("range", (str(low), str(high)), summary, ids)

    def autocomplete(self, prefix, limit=15):
        limit = int(limit)
        key = normalize(prefix)
        if not key:
            ids = tuple()
        else:
            ids = self._cached(
                f"A|{key}|{limit}",
                lambda: tuple(self.trie.collect(key, limit=limit)),
            )
        summary = f"autocomplete '{prefix}': {len(ids)} suggestions"
        return self._remember("auto", (prefix, int(limit)), summary, ids)

    def top_municipalities(self, k):
        pairs = []
        for _key, info in self.munis.items():
            label = f"{info.municipio}, {info.estado}"
            pairs.append((info.count, label))

        def worse(left, right):
            if left[0] != right[0]:
                return left[0] < right[0]
            return left[1] > right[1]

        best = top_k(pairs, int(k), worse)
        summary = f"top {k} municipalities"
        self.history.record(QueryRecord("top", (int(k),), summary))
        return best

    def reachable(self, municipio, estado, hops):
        start = self._muni_node(municipio, estado)
        if start is None:
            self.history.record(QueryRecord(
                "near", (municipio, estado, int(hops)), f"no municipality {municipio}, {estado}"
            ))
            return None
        found = []
        for node, distance in bfs_within(self.graph, start, int(hops)):
            if not node.startswith("M:"):
                continue
            info = self.munis.get(node[2:])
            found.append((distance, info.municipio, info.estado, info.count))
        # Our merge sort, not list.sort(): the brief keeps the library out of the engine.
        found = merge_sort(found, lambda left, right: left < right)
        summary = f"within {hops} hops of {municipio}, {estado}: {len(found)} municipalities"
        self.history.record(QueryRecord("near", (municipio, estado, int(hops)), summary))
        return found

    def route(self, municipio_a, estado_a, municipio_b, estado_b):
        start = self._muni_node(municipio_a, estado_a)
        goal = self._muni_node(municipio_b, estado_b)
        if start is None or goal is None:
            self.history.record(QueryRecord(
                "route",
                (municipio_a, estado_a, municipio_b, estado_b),
                "municipality not found",
            ))
            return None
        found = shortest_path(self.graph, start, goal)
        if found is None:
            self.history.record(QueryRecord(
                "route",
                (municipio_a, estado_a, municipio_b, estado_b),
                "no path",
            ))
            return None
        path, cost = found
        steps = [self._node_label(node) for node in path]
        self.history.record(QueryRecord(
            "route",
            (municipio_a, estado_a, municipio_b, estado_b),
            f"route cost {cost}, {len(steps)} nodes",
        ))
        return steps, cost

    def sort_ids(self, algorithm, indexes=None):
        sort = get_sort(algorithm)
        if indexes is None:
            indexes = list(range(len(self.records)))
        ordered = sort(indexes, less_by_location(self.records))
        summary = f"sort {algorithm}: {len(ordered)} rows"
        self.history.record(QueryRecord("sort", (algorithm,), summary))
        return ordered

    def municipality_ids(self, municipio, estado):
        key = municipality_key(estado, municipio)
        return [record.idx for record in self.records if record.muni_key == key]

    def undo(self):
        query = self.history.undo()
        if query is None:
            return None, []
        return query, self._rerun(query)

    def redo(self):
        query = self.history.redo()
        if query is None:
            return None, []
        return query, self._rerun(query)

    def enqueue(self, kind, args):
        self.batch.add(kind, args)

    def run_batch(self):
        results = []
        for kind, args in self.batch.drain():
            results.append((kind, args, self._run(kind, args, remember=True)))
        return results

    def stats(self):
        hash_stats = self.by_cp.stats()
        report = self.report
        return {
            "rows": len(self.records),
            "unique_cp": len(self.by_cp),
            "avl_nodes": self.avl.nodes,
            "avl_height": self.avl.height(),
            "trie_words": self.trie.words,
            "municipalities": len(self.munis),
            "graph_nodes": 0 if self.graph is None else self.graph.node_count(),
            "graph_edges": 0 if self.graph is None else self.graph.edge_count(),
            "longest_chain": hash_stats["longest_chain"],
            "hash_capacity": hash_stats["capacity"],
            "cache_hit_rate": self.cache.hit_rate(),
            "skipped": 0 if report is None else report.skipped,
            "duplicates": 0 if report is None else report.duplicates,
        }

    def probe_autocomplete(self, prefix, limit=20):
        """Cached prefix query that does not touch the undo stack.

        The benchmark uses this to measure the LRU without also measuring
        history bookkeeping.
        """
        key = normalize(prefix)
        if not key:
            return ()
        limit = int(limit)
        return self._cached(
            f"P|{key}|{limit}",
            lambda: tuple(self.trie.collect(key, limit=limit)),
        )

    def suggest_municipalities(self, text, limit=8):
        key = normalize(text)
        found = []
        if not key:
            return found
        for _muni, info in self.munis.items():
            if key in info.key or key in normalize(info.municipio):
                found.append(info)
                if len(found) >= limit:
                    break
        return found

    def _run(self, kind, args, remember):
        if kind == "lookup":
            return self.lookup(args[0]) if remember else self._rows(self.lookup_ids(args[0]))
        if kind == "range":
            return self.range_query(args[0], args[1]) if remember else self._rows(self.range_ids(args[0], args[1]))
        if kind == "auto":
            limit = args[1] if len(args) > 1 else 15
            if remember:
                return self.autocomplete(args[0], limit)
            return self._rows(self.autocomplete_ids(args[0], limit=limit))
        raise ValueError(f"the queue does not run '{kind}'")

    def _rerun(self, query):
        if query.kind == "lookup":
            return self._rows(self.lookup_ids(query.args[0]))
        if query.kind == "range":
            return self._rows(self.range_ids(query.args[0], query.args[1]))
        if query.kind == "auto":
            return self._rows(self.autocomplete_ids(query.args[0], limit=query.args[1]))
        if query.kind == "top":
            # Re-running top would push another history entry. Replay from the summary only.
            return []
        return []

    def _remember(self, kind, args, summary, ids):
        self.history.record(QueryRecord(kind, args, summary))
        return self._rows(ids)

    def _rows(self, ids):
        return [self.records[index] for index in ids]

    def _cached(self, key, produce):
        hit = self.cache.get(key)
        if hit is not None:
            return hit
        value = produce()
        self.cache.put(key, value)
        return value

    def _bounds(self, low, high):
        left = clean_code(low)
        right = clean_code(high)
        if left is None or right is None:
            return None
        left_i = int(left)
        right_i = int(right)
        if left_i > right_i:
            left_i, right_i = right_i, left_i
        return left_i, right_i

    def _muni_node(self, municipio, estado):
        node = "M:" + municipality_key(estado, municipio)
        if self.graph.has_node(node):
            return node
        return None

    def _node_label(self, node):
        if node.startswith("Z:"):
            return "zona " + node[2:]
        info = self.munis.get(node[2:])
        return f"{info.municipio}, {info.estado}"
