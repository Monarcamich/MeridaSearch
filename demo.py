"""MéridaSearch command line.

From the project root:

    python3 demo.py              interactive shell
    python3 demo.py pitch        scripted live demo
    python3 demo.py lookup 97000 one-shot query

The shell is what we run during the three-minute demo.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from meridasearch.engine import Engine
from meridasearch.loader import CatalogFormatError, data_file
from meridasearch.record import format_record


def main(argv):
    try:
        path = data_file()
    except FileNotFoundError as error:
        print(error)
        return 1
    engine = Engine(cache_capacity=128)
    print("MéridaSearch")
    print(f"Loading {path.name} ...")
    try:
        report = engine.load(path)
    except CatalogFormatError as error:
        print(error)
        return 1
    _print_banner(engine, report)
    if len(argv) == 0:
        return _shell(engine)
    if argv[0] == "pitch":
        return _pitch(engine)
    _dispatch(engine, argv)
    return 0


def _print_banner(engine, report):
    stats = engine.stats()
    print(
        f"{stats['rows']:,} settlements  ·  "
        f"{stats['unique_cp']:,} postal codes  ·  "
        f"{stats['municipalities']:,} municipalities"
    )
    print(
        f"AVL height {stats['avl_height']}  ·  "
        f"longest hash chain {stats['longest_chain']}  ·  "
        f"graph {stats['graph_nodes']:,} nodes / {stats['graph_edges']:,} edges"
    )
    if report.skipped or report.duplicates:
        print(f"Skipped {report.skipped:,} lines  ·  duplicates {report.duplicates:,}")
        for reason, count in report.reason_items():
            print(f"  {reason}: {count:,}")
    print("Type help for the commands.\n")


def _shell(engine):
    while True:
        try:
            line = input("merida> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not line:
            continue
        if line in ("quit", "exit", "salir"):
            return 0
        _dispatch(engine, line.split())


def _pitch(engine):
    script = [
        ["lookup", "97000"],
        ["range", "97000", "97299"],
        ["auto", "francisco"],
        ["top", "5"],
        ["near", "Mérida", "Yucatán", "2"],
        ["route", "Mérida", "Yucatán", "Umán", "Yucatán"],
        ["sort", "Mérida", "Yucatán", "merge"],
        ["undo"],
        ["redo"],
    ]
    for command in script:
        print("\n" + "─" * 64)
        print("merida>", " ".join(command))
        _dispatch(engine, command)
    print("\n" + "─" * 64)
    print("Ready for questions. The shell stays open.\n")
    return _shell(engine)


def _dispatch(engine, args):
    command = args[0].lower()
    try:
        if command == "help":
            _help()
        elif command == "lookup":
            _show_rows(engine.lookup(args[1]))
        elif command == "range":
            _show_rows(engine.range_query(args[1], args[2]), limit=12)
        elif command in ("auto", "autocomplete"):
            limit = int(args[2]) if len(args) > 2 else 12
            _show_rows(engine.autocomplete(args[1], limit))
        elif command == "top":
            k = int(args[1]) if len(args) > 1 else 8
            for rank, (count, label) in enumerate(engine.top_municipalities(k), start=1):
                print(f"{rank:>2}. {label}  —  {count:,} settlements")
        elif command == "near":
            hops = int(args[3]) if len(args) > 3 else 2
            found = engine.reachable(args[1], args[2], hops)
            if found is None:
                _missing(engine, args[1])
                return
            municipalities = [row for row in found if row[0] > 0]
            print(f"{len(municipalities)} municipalities within {hops} hops (origin not listed):")
            for distance, municipio, estado, count in municipalities[:20]:
                print(f"  {distance} hops  {municipio}, {estado}  ({count} settlements)")
            if len(municipalities) > 20:
                print(f"  ... {len(municipalities) - 20} more")
        elif command == "route":
            found = engine.route(args[1], args[2], args[3], args[4])
            if found is None:
                print("No path, or that municipality is not in the catalog.")
                _missing(engine, args[1])
                _missing(engine, args[3])
                return
            steps, cost = found
            print(f"Postal cost {cost}")
            print("  " + "  →  ".join(steps))
        elif command == "sort":
            algorithm = args[3] if len(args) > 3 else "merge"
            indexes = engine.municipality_ids(args[1], args[2])
            if not indexes:
                _missing(engine, args[1])
                return
            ordered = engine.sort_ids(algorithm, indexes)
            print(f"{algorithm}: {len(ordered)} settlements in {args[1]}, {args[2]}")
            _show_rows([engine.records[index] for index in ordered], limit=12)
        elif command == "undo":
            query, rows = engine.undo()
            if query is None:
                print("Nothing to undo.")
                return
            print("Now showing:", query.summary)
            _show_rows(rows, limit=8)
        elif command == "redo":
            query, rows = engine.redo()
            if query is None:
                print("Nothing to redo.")
                return
            print("Redone:", query.summary)
            _show_rows(rows, limit=8)
        elif command == "batch":
            _batch(engine, args[1:])
        elif command == "stats":
            for key, value in engine.stats().items():
                print(f"  {key}: {value}")
        else:
            print("Unknown command. Type help.")
    except IndexError:
        print("Missing arguments. Type help.")
    except ValueError as error:
        print(error)


def _batch(engine, args):
    if not args:
        print("batch add lookup 97000")
        print("batch add auto francisco")
        print("batch run")
        print(f"Pending: {engine.batch.pending()}")
        return
    if args[0] == "add":
        kind = args[1]
        if kind == "lookup":
            engine.enqueue("lookup", (args[2],))
        elif kind == "range":
            engine.enqueue("range", (args[2], args[3]))
        elif kind in ("auto", "autocomplete"):
            engine.enqueue("auto", (args[2], 10))
        else:
            print("The queue accepts lookup, range, and auto.")
            return
        print(f"Queued. Pending: {engine.batch.pending()}")
        return
    if args[0] == "run":
        for kind, job_args, rows in engine.run_batch():
            print(f"\n[{kind} {' '.join(str(part) for part in job_args)}]")
            _show_rows(rows, limit=5)
        return
    print("Use batch add ... or batch run.")


def _show_rows(rows, limit=10):
    if not rows:
        print("(no results)")
        return
    shown = rows[:limit]
    for record in shown:
        print(" ", format_record(record))
    if len(rows) > limit:
        print(f"  ... {len(rows) - limit} more, {len(rows)} total")
    else:
        print(f"  {len(rows)} result(s)")


def _missing(engine, text):
    suggestions = engine.suggest_municipalities(text)
    if not suggestions:
        return
    print(f"Did you mean, for '{text}':")
    for info in suggestions[:6]:
        print(f"  {info.municipio}, {info.estado}")


def _help():
    print(
        """
lookup 97000                         exact postal code (hash table)
range 97000 97299                    inclusive range (AVL)
auto francisco [12]                  neighborhood autocomplete (trie)
top 5                                municipalities with the most settlements (heap)
near Mérida Yucatán 2                municipalities within N hops (BFS)
route Mérida Yucatán Umán Yucatán    cheapest postal path (Dijkstra)
sort Mérida Yucatán [merge|heap|insertion]
undo / redo                          query stack
batch add lookup 97000
batch run                            pending-query queue
stats
quit
""".strip()
    )

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
