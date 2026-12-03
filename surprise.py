"""What to do when the panel hands you a mystery file.

    python3 surprise.py path/to/mystery.txt

The indexes do not change. If the columns moved, edit DEFAULT_COLUMNS in
meridasearch/loader.py and run this again.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from meridasearch.engine import Engine
from meridasearch.loader import DEFAULT_COLUMNS, CatalogFormatError
from meridasearch.record import format_record


def main(argv):
    if not argv:
        print("Usage: python3 surprise.py mystery.txt")
        return 1
    path = Path(argv[0])
    if not path.exists():
        print(f"No such file: {path}")
        return 1
    engine = Engine()
    print(f"File: {path}  ({path.stat().st_size:,} bytes)")
    print("Column map:", DEFAULT_COLUMNS)
    try:
        report = engine.load(path)
    except CatalogFormatError as error:
        print(error)
        return 1
    print(
        f"Kept: {report.kept:,}    "
        f"skipped: {report.skipped:,}    "
        f"duplicates: {report.duplicates:,}"
    )
    if report.skipped:
        print("Why rows were skipped:")
        for reason, count in report.reason_items():
            print(f"  {reason}: {count:,}")
    if report.kept == 0:
        print("Nothing survived. Check the delimiter and DEFAULT_COLUMNS.")
        return 1
    if report.skipped > report.kept:
        print("More than half the lines were rejected. The delimiter or the column order is wrong.")
    first = engine.records[0]
    print("First kept row. If the municipality landed in the name field, the columns moved:")
    print(" ", format_record(first))
    stats = engine.stats()
    print(
        f"Indexes: {stats['unique_cp']:,} codes, AVL height {stats['avl_height']}, "
        f"{stats['municipalities']:,} municipalities, "
        f"graph {stats['graph_nodes']:,} nodes."
    )
    print("\nProbe 1 — lookup of the first postal code")
    rows = engine.lookup(first.codigo)
    print(f"  {first.codigo}: {len(rows)} settlements. Example: {format_record(rows[0])}")
    high = min(99999, first.codigo_int + 50)
    print(f"\nProbe 2 — range {first.codigo} to {high:05d}")
    print(f"  {len(engine.range_query(first.codigo, f'{high:05d}'))} settlements")
    prefix = first.name_key[:4] if len(first.name_key) >= 4 else first.name_key
    print(f"\nProbe 3 — autocomplete '{prefix}'")
    for record in engine.autocomplete(prefix, 5):
        print(" ", format_record(record))
    print("\nProbe 4 — top 3 municipalities, and 2-hop reach from the first row")
    for count, label in engine.top_municipalities(3):
        print(f"  {label}: {count:,}")
    near = engine.reachable(first.municipio, first.estado, 2)
    if near is None:
        print("  The first row's municipality did not enter the graph.")
    else:
        others = [row for row in near if row[0] > 0]
        print(f"  {len(others)} municipalities within 2 hops of {first.municipio}, {first.estado}.")
    print("\nIf a probe looks absurd, the columns moved. Change DEFAULT_COLUMNS and run this again.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
