# Individual defense — about 3 minutes

The panel points at a module. You explain that module, not the whole product. Speak from the code, not from this page. Each script below is short enough to say once out loud tonight.

If they ask a question you did not prepare, answer with the cost and the failure mode. "It is O(log n) until the tree is a line" is a better sentence than a guess.

## A — Storage and the three indexes

The catalog sits in an array we resize by doubling. A scan is a walk from index 0 to the end, which is what the old engine does.

The hash table answers "what neighborhoods have code 97000?" Our hash is FNV-1a, so the bucket does not depend on Python's random seed. When two codes land in the same bucket, the new one is pushed onto a linked list. That is separate chaining. The table doubles past a load factor of 0.75 and every key is rehashed. One code stores a list of row ids, because a code is not a single neighborhood. On the full file: 31,856 codes, longest chain 3. Average lookup is constant. The worst case is one chain of length n, and we measured that this file does not do that.

The range index is an AVL tree on the numeric code. The file arrives sorted. A plain BST inserted in sorted order has height n: at 8,000 keys we measured height 8,000. The AVL restores balance with four rotations. Left-left and right-right are one rotation. Left-right and right-left are two. The balance factor is height(left) minus height(right), and after insert it is −1, 0, or 1. On the catalog the tree is height 15. A range throws away the left subtree when the node is below the window and the right subtree when it is above, so the cost is the height plus the number of hits.

The trie answers "neighborhoods starting with these letters." Each node has 37 slots: space, then A to Z, then digits. Space comes first so "San Ángel" is offered before "Santa." Names are uppercased and stripped of accents before insert. Walking the prefix depends on its length, then we collect the subtree.

They will ask why the plain BST is still in the project if the product does not use it. Answer: it is the proof that the AVL is necessary for this file, not a decoration.

## B — Sorting and top-k

Three algorithms, one comparator. The order is state, then municipality, then neighborhood, then postal code. State is in the key because many states have a municipality called Centro.

Insertion sort is quadratic and stable: each new element shifts backward while it is strictly smaller. Merge sort is divide-and-conquer and stable: a tie keeps the left half, so equal keys stay in their original order. Heap sort builds a max-heap in the array and pulls the largest element to the end. It is n log n and it is not stable. At 8,000 rows insertion took 1.00 seconds and merge took 0.010. Doubling the input multiplied insertion by about 3.5, and n² says 4. We did not run insertion on the full file; the ratio puts it near 400 seconds, against 0.27 seconds for merge.

Top-k does not sort the country. A heap of size k holds the best municipalities so far. The root is the worst of those k. A better candidate replaces it. With 2,478 municipalities and k = 5, that is n log k, not n log n. The score is the number of settlements, not the population. Hermosillo wins because the catalog lists more named places there.

They will ask why Timsort is faster. Answer: it is C, and it is the baseline the brief told us to keep outside our code. The result we own is quadratic versus n log n inside algorithms we can draw.

## C — The graph

Say what an edge is before you say BFS. A municipality is linked to every 3-digit zone where it has at least one settlement. That edge weighs 1: one handoff. Zones are linked along the numbering line, each to the next zone that exists, and the weight is how many prefix numbers you skip. Positive weights, so Dijkstra applies.

BFS ignores the weights. From Mérida, hop 1 is its zones, hop 2 is every other municipality in those zones. We measured 15 of them, including Kanasín, Conkal, and Hunucmá. Dijkstra adds the weights. Mérida to Umán is cost 2 through zone 973, because Mérida already has settlements in that zone. The heap may contain several distances for one node; the first time we pop a node, that distance is final, and later copies are ignored.

If they ask whether this is a map, say no. Numerically adjacent zones are often neighbors and sometimes are not. The weight is a model of the postal numbering, and the code does not change if we later swap in kilometers, as long as the new weight stays non-negative.

## D — Undo, redo, and the queue

The catalog is not edited, so undo cannot mean "put the row back." It means the analyst walks back through the questions they asked. One stack is the past. The second stack is the future. Undo pops the current query onto the redo stack and shows whatever is now on top. Redo does the reverse. A new query empties the redo stack, because that future is no longer the future. Both stacks are linked lists, push and pop at the head, O(1).

The queue is separate. Someone lines up lookup, then a range, then a prefix, and `batch run` executes them in that order. Enqueue at the tail, dequeue at the head.

The LRU is the natural thing to mention if they ask what else sits in front of a query. Hash table for "where is this query," doubly linked list for "which one is coldest," sentinels so the ends are not special cases. On a repeated prefix workload the hit rate was 88 percent and the cached run was about four times faster. We did not put it in front of exact lookup, because that is already a hash get.

## If they hand you the mystery file

Do not redesign the tree. Run `python3 surprise.py` on the file. Read how many rows were skipped and why. Look at the first kept row. If the municipality is sitting in the name field, change the numbers in `DEFAULT_COLUMNS` in `meridasearch/loader.py` and run it again. Bad codes are skipped and counted. They are not repaired in secret. A zip or an Excel file is refused until it is exported to text.
