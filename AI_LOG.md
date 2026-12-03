# AI log

This is the appendix the brief asks for. An AI tool was used. The defense still requires us to explain the code without it.

**Tool.** Cursor, with a language model in the editor, in one working session on 2 December 2026.

**What it did.**

- Laid out the repository from the assignment: the four modules, the benchmark sizes, the AVL comparison, and the LRU cache.
- Wrote the first version of the structures, the tests, the benchmark, the report, the slides, and this log.
- Downloaded the catalog. The official open-data URL did not respond, so the session used the pipe-separated SEPOMEX export mirrored by IcaliaLabs/sepomex. That choice is recorded in `data/SOURCE.txt`.
- Ran the unit tests and the benchmark on this machine and put those measurements into the report. The numbers in `benchmark/results.json` were produced by `benchmark/run_benchmark.py`, not invented by the model. A traced memory run inflated the build clock; the report quotes the untraced 4.1 seconds instead, and says so.

**What it did not decide for us, and what we have to be able to say.**

- Separate chaining, and why the hash is FNV-1a rather than `hash()`.
- Why the product range index is the AVL: the file is sorted, and a plain BST on it is a linked list. We measured height 8,000 against height 13 at n = 8,000.
- What a graph edge is: a municipality joined to its 3-digit zones (weight 1), and zones joined along the numbering line (weight = the gap). BFS counts hops. Dijkstra adds the gaps. It is not a road map.
- Undo stores queries, not edits, because the catalog is read-only.
- The cache is for repeated prefixes. It does not speed up a hash lookup that is already O(1).
- In the surprise round the only edit we expect to make is `DEFAULT_COLUMNS` in `meridasearch/loader.py`, after `surprise.py` shows us the first kept row.

**How to read this honestly in the Q&A.** If you cannot draw the rotation or the heap on the board, say which part you wrote and which part you studied from the generated code, and then draw the part you can defend. "The model wrote it and I never opened the file" is the failure the brief describes. `DEFENSE_GUIDE.md` is a study sheet for that, not a script to recite unread.
