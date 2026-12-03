# MéridaSearch

A search engine for the Correos de México postal catalog. Every index, sort, heap, graph walk, stack, queue, and cache in this repository is our own code. Python's `dict`, `heapq`, and `sorted` appear only in `benchmark/run_benchmark.py`, as the baseline the brief allows.

**Equipo 11:** Raúl Antonio Arellano González, Steven Izquierdo Mendoza y Yanek Cardenas Celis.

## Run it

From this folder, with Python 3.11 or newer. No packages to install.

```bash
python3 -m unittest discover -s tests -t .
python3 demo.py                 # shell
python3 demo.py pitch           # the live demo, then the shell
python3 demo.py lookup 97000
python3 benchmark/run_benchmark.py
python3 surprise.py path/to/mystery.txt
```

The first load of the full catalog takes about 4 seconds. `demo.py pitch` is the three-minute demo: postal code 97000, the Mérida range, autocomplete on "francisco", the top municipalities, who is two hops from Mérida, and the postal path from Mérida to Umán.

## Where things live

| Path | What it is |
| --- | --- |
| `meridasearch/dynamic_array.py` | The catalog's array. It doubles when it fills. |
| `meridasearch/hash_table.py` | Postal-code index. Separate chaining, our own hash. |
| `meridasearch/bst.py` | Plain BST. Iterative, because sorted input becomes a list. |
| `meridasearch/avl.py` | The range index. Rotations keep the height logarithmic. |
| `meridasearch/trie.py` | Neighborhood autocomplete. |
| `meridasearch/sorting.py` | Insertion, merge, and heap sort. One comparator. |
| `meridasearch/heap.py` | Binary heap and top-k. |
| `meridasearch/graph.py` | Municipalities and routing zones. BFS and Dijkstra. |
| `meridasearch/history.py` | Undo/redo stack and the batch queue. |
| `meridasearch/lru.py` | Cache in front of repeated prefix queries. |
| `meridasearch/loader.py` | SEPOMEX reader. `DEFAULT_COLUMNS` is the surprise-round switch. |
| `benchmark/results.json` | The numbers in the report. |
| `benchmark/charts/` | SVG charts. |
| `report/TECHNICAL_REPORT.html` | The report. Open it and print to PDF. |
| `pitch/index.html` | Eight slides. Arrow keys move, N shows notes. |
| `DEFENSE_GUIDE.md` | What to say if the panel points at a module. |
| `AI_LOG.md` | Where an AI tool was used. |

## What an edge means

A municipality is tied to every 3-digit routing zone where it has settlements (weight 1). Zones are stations on the national numbering line, and the weight between two neighboring zones is the gap in their prefixes. BFS counts handoffs. Dijkstra adds the gaps, so a hole in the numbering costs more than one hop.

## Surprise round

Run `surprise.py` on the file they hand you. Read the first kept row. If the municipality is sitting in the neighborhood column, change the indexes in `DEFAULT_COLUMNS` and run it again. Zip and Excel files are refused on purpose: export them to text first. The indexes do not need to be rewritten.

## Tests

32 tests, standard-library `unittest`, no network. They cover chaining and resize, both AVL rotations, a degenerate BST, trie order, stable merge versus heap sort, Dijkstra against a heavy edge, hop-limited BFS, LRU eviction, undo/redo, and the ten-row fixture (Mérida to Umán costs 3 on that fixture, because those ten rows do not share a zone).
