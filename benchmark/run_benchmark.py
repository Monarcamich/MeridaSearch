"""Benchmark brute force against the indexes, and the three sorts.

Run from the project root:

    python3 benchmark/run_benchmark.py

Writes benchmark/results.json, benchmark/results.csv, and SVG charts.
The dict index and list.sort calls in this file are the standard-library
baselines. They are not used inside the engine.
"""

import csv
import json
import random
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from meridasearch.balance_study import compare_random_insert, compare_sorted_insert
from meridasearch.engine import Engine
from meridasearch.loader import data_file
from meridasearch.sorting import heap_sort, insertion_sort, location_key, merge_sort

CHARTS = ROOT / "benchmark" / "charts"
RESULTS_JSON = ROOT / "benchmark" / "results.json"
RESULTS_CSV = ROOT / "benchmark" / "results.csv"

QUERY_COUNT = 40
RANGE_WIDTH = 40
SEED = 7
INSERTION_SIZES = (1000, 4000, 8000)
NLOGN_SIZES = (1000, 10000, 50000, None)
BALANCE_SIZES = (1000, 4000, 8000)


def signature(ids):
    count = 0
    total = 0
    for value in ids:
        count += 1
        total += value
    return count, total


def time_queries(function, queries):
    started = time.perf_counter()
    signatures = [signature(function(query)) for query in queries]
    return time.perf_counter() - started, signatures


def check_same(kind, queries, left, right):
    if left != right:
        for query, a, b in zip(queries, left, right):
            if a != b:
                raise SystemExit(f"{kind} mismatch on {query!r}: index {a} vs scan {b}")


def sample_queries(engine, rng):
    count = min(QUERY_COUNT, len(engine.records))
    picks = rng.sample(range(len(engine.records)), count)
    codes = [engine.records[index].codigo for index in picks]
    ranges = []
    prefixes = []
    for index in picks:
        record = engine.records[index]
        high = min(99999, record.codigo_int + RANGE_WIDTH)
        ranges.append((record.codigo, f"{high:05d}"))
        key = record.name_key
        if len(key) >= 6:
            prefixes.append(key[:6])
        elif key:
            prefixes.append(key)
    return codes, ranges, prefixes


def build_stdlib_dict(engine):
    index = {}
    for record in engine.records:
        index.setdefault(record.codigo, []).append(record.idx)
    return index


def measure_load(path, limit):
    engine = Engine(cache_capacity=64)
    tracemalloc.start()
    started = time.perf_counter()
    engine.load(path, limit=limit)
    seconds = time.perf_counter() - started
    _current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return engine, seconds, peak


def measure_queries(engine):
    rng = random.Random(SEED)
    codes, ranges, prefixes = sample_queries(engine, rng)
    exact_index, exact_sig = time_queries(engine.lookup_ids, codes)
    exact_brute, brute_sig = time_queries(engine.brute_lookup_ids, codes)
    check_same("lookup", codes, exact_sig, brute_sig)

    stdlib = build_stdlib_dict(engine)
    started = time.perf_counter()
    stdlib_sig = [signature(stdlib.get(code, [])) for code in codes]
    exact_dict = time.perf_counter() - started
    check_same("dict", codes, exact_sig, stdlib_sig)

    def run_range(pair):
        return engine.range_ids(pair[0], pair[1])

    def run_brute_range(pair):
        return engine.brute_range_ids(pair[0], pair[1])

    range_index, range_sig = time_queries(run_range, ranges)
    range_brute, range_brute_sig = time_queries(run_brute_range, ranges)
    check_same("range", ranges, range_sig, range_brute_sig)

    prefix_index, prefix_sig = time_queries(engine.autocomplete_ids, prefixes)
    prefix_brute, prefix_brute_sig = time_queries(engine.brute_autocomplete_ids, prefixes)
    check_same("prefix", prefixes, prefix_sig, prefix_brute_sig)

    return {
        "queries": len(codes),
        "exact_hash_s": exact_index,
        "exact_brute_s": exact_brute,
        "exact_dict_s": exact_dict,
        "range_avl_s": range_index,
        "range_brute_s": range_brute,
        "prefix_trie_s": prefix_index,
        "prefix_brute_s": prefix_brute,
    }


def sort_one(algorithm, items, less):
    started = time.perf_counter()
    algorithm(items, less)
    return time.perf_counter() - started


def measure_sorts(engine, n):
    """Sort the first n rows by the multi-key, using precomputed key tuples.

    Precomputing the key makes the clock measure the algorithm rather than
    repeated string reads. list.sort on the same tuples is the library baseline.
    """
    count = len(engine.records) if n is None else min(n, len(engine.records))
    decorated = [(location_key(engine.records[index]), index) for index in range(count)]
    less = lambda left, right: left[0] < right[0]
    timing = {"n": count}
    if count in INSERTION_SIZES or count <= INSERTION_SIZES[-1]:
        timing["insertion_s"] = sort_one(insertion_sort, decorated, less)
    timing["merge_s"] = sort_one(merge_sort, decorated, less)
    timing["heap_s"] = sort_one(heap_sort, decorated, less)
    started = time.perf_counter()
    sorted(decorated, key=lambda item: item[0])
    timing["timsort_s"] = time.perf_counter() - started
    return timing


def _prefix_stream(engine, steps):
    """85 percent of the queries repeat 30 hot prefixes."""
    rng = random.Random(SEED)
    pool = []
    for index in rng.sample(range(len(engine.records)), 400):
        key = engine.records[index].name_key
        if len(key) >= 5:
            pool.append(key[:5])
    hot = pool[:30]
    sequence = []
    for step in range(steps):
        if rng.random() < 0.85:
            sequence.append(hot[step % len(hot)])
        else:
            sequence.append(pool[rng.randrange(len(pool))])
    return sequence


def measure_lru(engine):
    sequence = _prefix_stream(engine, 2000)
    engine.cache.reset_stats()
    started = time.perf_counter()
    for prefix in sequence:
        engine.probe_autocomplete(prefix, 20)
    cached = time.perf_counter() - started
    started = time.perf_counter()
    for prefix in sequence:
        engine.autocomplete_ids(prefix, limit=20)
    direct = time.perf_counter() - started
    return {
        "lookups": len(sequence),
        "capacity": engine.cache.capacity,
        "hits": engine.cache.hits,
        "misses": engine.cache.misses,
        "hit_rate": engine.cache.hit_rate(),
        "cached_path_s": cached,
        "trie_direct_s": direct,
    }


def label_for(limit, rows):
    return rows if limit is None else limit


def main():
    path = data_file()
    CHARTS.mkdir(parents=True, exist_ok=True)
    print(f"Catalog: {path}")
    report = {
        "catalog": str(path),
        "query_count": QUERY_COUNT,
        "loads": [],
        "sorts": [],
        "balance": [],
        "lru": None,
        "full_stats": None,
    }
    full_engine = None
    for limit in (1000, 10000, 50000, None):
        print(f"loading n={limit or 'full'} ...", flush=True)
        engine, seconds, peak = measure_load(path, limit)
        print(f"  built in {seconds:.2f}s, measuring queries", flush=True)
        queries = measure_queries(engine)
        row = {
            "n": len(engine.records),
            "build_s": seconds,
            "peak_bytes": peak,
            **queries,
            "avl_height": engine.avl.height(),
            "unique_cp": len(engine.by_cp),
            "longest_chain": engine.by_cp.stats()["longest_chain"],
            "municipalities": len(engine.munis),
        }
        report["loads"].append(row)
        print(
            f"  exact hash {queries['exact_hash_s']*1000:.1f} ms | "
            f"brute {queries['exact_brute_s']*1000:.1f} ms | "
            f"rows {row['n']}",
            flush=True,
        )
        if limit is None:
            full_engine = engine
        else:
            del engine

    print("sorting ...", flush=True)
    for limit in (1000, 4000, 8000, 10000, 50000, None):
        timing = measure_sorts(full_engine, limit)
        report["sorts"].append(timing)
        insertion = timing.get("insertion_s")
        extra = f" insertion {insertion:.3f}s" if insertion is not None else ""
        print(
            f"  n={timing['n']} merge {timing['merge_s']:.3f}s "
            f"heap {timing['heap_s']:.3f}s{extra}",
            flush=True,
        )

    print("bst vs avl ...", flush=True)
    for n in BALANCE_SIZES:
        row = compare_sorted_insert(n)
        report["balance"].append(row)
        print(
            f"  sorted n={n} bst height {row['bst_height']} in {row['bst_seconds']:.3f}s | "
            f"avl height {row['avl_height']} in {row['avl_seconds']:.3f}s",
            flush=True,
        )
    report["balance"].append(compare_random_insert(BALANCE_SIZES[-1]))

    print("lru ...", flush=True)
    report["lru"] = measure_lru(full_engine)
    report["full_stats"] = full_engine.stats()
    print(
        f"  hit rate {report['lru']['hit_rate']*100:.1f}% "
        f"({report['lru']['hits']} hits / {report['lru']['misses']} misses)",
        flush=True,
    )

    report["sorts"].sort(key=lambda row: row["n"])
    RESULTS_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_csv(report)
    write_charts(report)
    print(f"Wrote {RESULTS_JSON}")
    print(f"Charts in {CHARTS}")


def write_csv(report):
    with RESULTS_CSV.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["section", "n", "metric", "value"])
        for row in report["loads"]:
            for key, value in row.items():
                if key != "n":
                    writer.writerow(["query", row["n"], key, value])
        for row in report["sorts"]:
            for key, value in row.items():
                if key != "n":
                    writer.writerow(["sort", row["n"], key, value])
        for row in report["balance"]:
            writer.writerow(["balance", row["n"], row["order"] + "_bst_height", row["bst_height"]])
            writer.writerow(["balance", row["n"], row["order"] + "_avl_height", row["avl_height"]])
            writer.writerow(["balance", row["n"], row["order"] + "_bst_s", row["bst_seconds"]])
            writer.writerow(["balance", row["n"], row["order"] + "_avl_s", row["avl_seconds"]])


def write_charts(report):
    loads = report["loads"]
    categories = [str(row["n"]) for row in loads]
    grouped_bars(
        CHARTS / "exact_lookup.svg",
        "Exact postal-code lookup, 40 queries",
        categories,
        [
            ("Brute force", "#8A8175", [row["exact_brute_s"] * 1000 for row in loads]),
            ("Our hash table", "#C4653A", [row["exact_hash_s"] * 1000 for row in loads]),
            ("Python dict", "#2457A6", [row["exact_dict_s"] * 1000 for row in loads]),
        ],
        "milliseconds, log scale",
        log=True,
    )
    grouped_bars(
        CHARTS / "range_lookup.svg",
        "Postal-code range, 40 windows of width 40",
        categories,
        [
            ("Brute force", "#8A8175", [row["range_brute_s"] * 1000 for row in loads]),
            ("AVL tree", "#1F6B4A", [row["range_avl_s"] * 1000 for row in loads]),
        ],
        "milliseconds, log scale",
        log=True,
    )
    grouped_bars(
        CHARTS / "prefix_lookup.svg",
        "Neighborhood prefix, 40 prefixes",
        categories,
        [
            ("Brute force", "#8A8175", [row["prefix_brute_s"] * 1000 for row in loads]),
            ("Trie", "#E0A106", [row["prefix_trie_s"] * 1000 for row in loads]),
        ],
        "milliseconds, log scale",
        log=True,
    )
    sorts = report["sorts"]
    sort_categories = [str(row["n"]) for row in sorts]
    grouped_bars(
        CHARTS / "sorts.svg",
        "Sort by state, municipality, neighborhood, code",
        sort_categories,
        [
            ("Insertion", "#8A8175", [row.get("insertion_s", 0) * 1000 for row in sorts]),
            ("Merge", "#1F6B4A", [row["merge_s"] * 1000 for row in sorts]),
            ("Heap", "#C4653A", [row["heap_s"] * 1000 for row in sorts]),
            ("Timsort (stdlib)", "#2457A6", [row["timsort_s"] * 1000 for row in sorts]),
        ],
        "milliseconds, log scale",
        log=True,
    )
    balance = [row for row in report["balance"] if row["order"] == "sorted"]
    grouped_bars(
        CHARTS / "avl_vs_bst.svg",
        "Tree height after inserting 0..n-1 in order",
        [str(row["n"]) for row in balance],
        [
            ("Plain BST", "#8A8175", [row["bst_height"] for row in balance]),
            ("AVL", "#1F6B4A", [row["avl_height"] for row in balance]),
        ],
        "height in nodes",
        log=False,
    )


def grouped_bars(path, title, categories, series, y_label, log=False):
    width, height = 760, 440
    left, right, top, bottom = 86, 20, 54, 72
    plot_w = width - left - right
    plot_h = height - top - bottom
    flat = []
    for _name, _color, values in series:
        for value in values:
            flat.append(value if value > 0 else 0)
    if log:
        def project(value):
            import math
            return math.log10(max(value, 0.001))

        projected = [project(value) for value in flat] or [0]
        y_min = min(projected)
        y_max = max(projected)
        if y_max == y_min:
            y_max = y_min + 1
        else:
            pad = (y_max - y_min) * 0.12
            y_min -= pad
            y_max += pad * 0.4

        def y_of(value):
            return top + plot_h * (1 - (project(value) - y_min) / (y_max - y_min))
    else:
        y_max = max(flat) if flat else 1
        if y_max <= 0:
            y_max = 1
        y_max *= 1.08

        def y_of(value):
            return top + plot_h * (1 - value / y_max)

    group_w = plot_w / max(1, len(categories))
    bar_w = group_w / (len(series) + 1)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#FBF7F1"/>',
        f'<text x="{left}" y="32" font-family="Georgia, serif" font-size="18" fill="#1C1917">{_xml(title)}</text>',
        f'<line x1="{left}" y1="{top + plot_h}" x2="{left + plot_w}" y2="{top + plot_h}" stroke="#1C1917"/>',
        f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top + plot_h}" stroke="#1C1917"/>',
        f'<text x="16" y="{top + 12}" font-family="Georgia, serif" font-size="11" fill="#5C564E" '
        f'transform="rotate(-90 16 {top + 12})">{_xml(y_label)}</text>',
    ]
    import math
    if log:
        tick_values = [10 ** power for power in range(math.floor(y_min), math.ceil(y_max) + 1)]
    else:
        tick_values = [y_max * step / 4 for step in range(5)]
    for tick in tick_values:
        y = y_of(tick)
        if y < top - 2 or y > top + plot_h + 2:
            continue
        parts.append(
            f'<line x1="{left - 4}" y1="{y:.1f}" x2="{left}" y2="{y:.1f}" stroke="#5C564E"/>'
        )
        parts.append(
            f'<text x="{left - 8}" y="{y + 3:.1f}" text-anchor="end" '
            f'font-family="Georgia, serif" font-size="10" fill="#5C564E">{tick:.3g}</text>'
        )
    for group_index, category in enumerate(categories):
        for series_index, (_name, color, values) in enumerate(series):
            value = values[group_index]
            if value <= 0:
                continue
            x = left + group_index * group_w + (series_index + 0.5) * bar_w
            y = y_of(value)
            base = top + plot_h
            parts.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w * 0.86:.1f}" '
                f'height="{max(0, base - y):.1f}" fill="{color}"/>'
            )
        parts.append(
            f'<text x="{left + group_index * group_w + group_w / 2:.1f}" y="{height - 46}" '
            f'text-anchor="middle" font-family="Georgia, serif" font-size="11" fill="#1C1917">'
            f'{_xml(category)}</text>'
        )
    legend_x = left
    for name, color, _values in series:
        parts.append(f'<rect x="{legend_x}" y="{height - 28}" width="12" height="12" fill="{color}"/>')
        parts.append(
            f'<text x="{legend_x + 16}" y="{height - 18}" font-family="Georgia, serif" '
            f'font-size="12" fill="#1C1917">{_xml(name)}</text>'
        )
        legend_x += 18 + len(name) * 7
    parts.append("</svg>")
    path.write_text("\n".join(parts), encoding="utf-8")


def _xml(text):
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


if __name__ == "__main__":
    main()
