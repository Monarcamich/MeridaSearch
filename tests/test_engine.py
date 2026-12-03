"""Engine queries against the small fixture, including a dirty file."""

import unittest
from pathlib import Path

from meridasearch.engine import Engine
from meridasearch.loader import CatalogFormatError, load_records

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def signature(ids):
    return (len(ids), sum(ids))


class EngineTest(unittest.TestCase):
    def setUp(self):
        self.engine = Engine(cache_capacity=8)
        self.engine.load(FIXTURES / "mini_sepomex.txt")

    def test_indexes_match_the_scan(self):
        engine = self.engine
        self.assertEqual(len(engine.records), 10)
        self.assertEqual(
            signature(engine.lookup_ids("97000")),
            signature(engine.brute_lookup_ids("97000")),
        )
        self.assertEqual(len(engine.lookup_ids("97000")), 2)
        self.assertEqual(
            signature(engine.range_ids("97200", "97000")),
            signature(engine.brute_range_ids("97000", "97200")),
        )
        self.assertEqual(len(engine.range_ids(97000, 97200)), 4)
        self.assertEqual(
            signature(engine.autocomplete_ids("san")),
            signature(engine.brute_autocomplete_ids("san")),
        )
        names = [record.asentamiento for record in engine.autocomplete("san an", limit=10)]
        self.assertEqual(names, ["San Ángel", "San Ángel Inn"])

    def test_top_k_sort_and_postal_graph(self):
        engine = self.engine
        top = engine.top_municipalities(1)
        self.assertEqual(top[0], (4, "Mérida, Yucatán"))
        ordered = engine.sort_ids("merge", engine.municipality_ids("Mérida", "Yucatán"))
        names = [engine.records[index].asentamiento for index in ordered]
        self.assertEqual(names, ["Caucel", "Centro", "Francisco de Montejo", "Santa Ana"])
        for algorithm in ("insertion", "heap"):
            self.assertEqual(
                engine.sort_ids(algorithm, engine.municipality_ids("Mérida", "Yucatán")),
                ordered,
            )

        route = engine.route("Merida", "Yucatan", "Uman", "Yucatan")
        self.assertIsNotNone(route)
        steps, cost = route
        self.assertEqual(cost, 3)
        self.assertEqual(steps[0], "Mérida, Yucatán")
        self.assertEqual(steps[-1], "Umán, Yucatán")
        self.assertIn("zona 972", steps)
        self.assertIn("zona 973", steps)

        near = engine.reachable("Mérida", "Yucatán", 2)
        self.assertEqual([(row[1], row[2]) for row in near], [("Mérida", "Yucatán")])
        further = engine.reachable("Mérida", "Yucatán", 3)
        self.assertIn(("Umán", "Yucatán"), [(row[1], row[2]) for row in further])

    def test_history_cache_and_batch(self):
        engine = self.engine
        engine.lookup("97000")
        engine.lookup("01000")
        self.assertEqual(engine.cache.hits, 0)
        self.assertGreaterEqual(engine.cache.misses, 2)
        current, rows = engine.undo()
        self.assertEqual(current.args[0], "97000")
        self.assertEqual(len(rows), 2)
        self.assertIsNone(engine.undo()[0])
        restored, rows = engine.redo()
        self.assertEqual(restored.args[0], "97000")
        self.assertEqual(len(rows), 2)

        engine.enqueue("lookup", ("01000",))
        engine.enqueue("auto", ("caucel", 5))
        results = engine.run_batch()
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0][2][0].asentamiento, "San Ángel")
        self.assertEqual(results[1][2][0].asentamiento, "Caucel")
        self.assertEqual(engine.batch.pending(), 0)

    def test_dirty_file_is_counted_not_guessed(self):
        records, report = load_records(FIXTURES / "dirty.txt")
        self.assertEqual(report.kept, 2)
        self.assertEqual(report.duplicates, 1)
        reasons = dict(report.reason_items())
        self.assertGreaterEqual(reasons["bad_code"], 2)
        self.assertEqual(reasons["duplicate"], 1)
        self.assertEqual(reasons["too_few_columns"], 1)
        codes = [record.codigo for record in records]
        self.assertEqual(codes, ["97000", "97002"])

    def test_archive_is_refused(self):
        blob = FIXTURES / "fake.xlsx"
        blob.write_bytes(b"PK\x03\x04not really an xlsx")
        try:
            with self.assertRaises(CatalogFormatError):
                load_records(blob)
        finally:
            blob.unlink()


if __name__ == "__main__":
    unittest.main()
