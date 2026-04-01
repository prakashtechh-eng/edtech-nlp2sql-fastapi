# Task 2: Advanced Python Internals + DSA/Algorithms

## Section A: Advanced Python Internals

### Q1. Python memory management, reference counting, circular references
- CPython uses **reference counting** as the primary mechanism: every object has a refcount; when it hits 0, the object is deallocated immediately.
- **Circular references** (e.g., `a.ref = b` and `b.ref = a`) keep refcounts > 0, so they are not freed by refcounting alone.
- CPython includes a **cyclic garbage collector** (`gc` module) that periodically detects unreachable cycles by graph traversal and frees them.
- Some objects with finalizers (`__del__`) in cycles can be tricky; CPython may put them in `gc.garbage` unless it can safely collect them.

### Q2. GIL and mitigation
- The **GIL (Global Interpreter Lock)** ensures only one thread executes Python bytecode at a time in CPython, simplifying memory management.
- Impact: CPU-bound multi-threading often doesn’t scale with cores.
- Mitigation:
  - **Multiprocessing** for CPU-bound work (separate processes, separate GILs).
  - **asyncio** for high concurrency I/O-bound workloads.
  - Use native extensions / libraries that **release the GIL** (NumPy, some C/C++ code).
  - Offload heavy compute to external services (e.g., model server).

### Q3. `__new__` vs `__init__`, `@staticmethod` vs `@classmethod`
`__new__` creates the instance; `__init__` initializes it.

```python
class A:
    def __new__(cls, *args, **kwargs):
        inst = super().__new__(cls)
        return inst

    def __init__(self, x):
        self.x = x
```

`staticmethod` has no implicit first argument; `classmethod` receives the class (`cls`).

```python
class B:
    @staticmethod
    def add(a, b):
        return a + b

    @classmethod
    def make(cls, x):
        return cls(x)

    def __init__(self, x):
        self.x = x
```

### Q4. Custom context manager (`__enter__/__exit__`) and `contextlib`

```python
class Timer:
    def __enter__(self):
        import time
        self._t0 = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb):
        import time
        self.elapsed = time.perf_counter() - self._t0
        return False  # don't suppress exceptions
```

Using `contextlib`:

```python
from contextlib import contextmanager
import time

@contextmanager
def timer():
    t0 = time.perf_counter()
    try:
        yield lambda: time.perf_counter() - t0
    finally:
        pass
```

### Q5. Descriptors; validate positive integers

```python
class PositiveInt:
    def __set_name__(self, owner, name):
        self.private = f"_{name}"

    def __get__(self, obj, objtype=None):
        if obj is None:
            return self
        return getattr(obj, self.private)

    def __set__(self, obj, value):
        if not isinstance(value, int) or value <= 0:
            raise ValueError("Value must be a positive integer")
        setattr(obj, self.private, value)

class Order:
    qty = PositiveInt()
    def __init__(self, qty: int):
        self.qty = qty
```

### Q6. Decorators with arguments; retry decorator

```python
import time
from functools import wraps

def retry(*, attempts=3, delay=0.1, exceptions=(Exception,)):
    def deco(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            last = None
            for i in range(attempts):
                try:
                    return fn(*args, **kwargs)
                except exceptions as e:
                    last = e
                    if i < attempts - 1:
                        time.sleep(delay)
            raise last
        return wrapper
    return deco
```

### Q7. Generators vs iterators; memory implications
- **Iterator**: object implementing `__iter__` and `__next__`.
- **Generator**: a special iterator produced by a generator function (`yield`) with state saved automatically.
- Memory: generators are **lazy**; they compute items on demand, often far more memory efficient than building full lists.

## Section B: Data Structures & Design

### Q8. LRU Cache \(O(1)\)
Time: `get` and `put` are \(O(1)\) using dict + doubly-linked list.

```python
class _Node:
    __slots__ = ("k", "v", "prev", "next")
    def __init__(self, k=None, v=None):
        self.k, self.v = k, v
        self.prev = self.next = None

class LRUCache:
    def __init__(self, capacity: int):
        self.cap = capacity
        self.map = {}
        self.head = _Node()  # MRU side
        self.tail = _Node()  # LRU side
        self.head.next = self.tail
        self.tail.prev = self.head

    def _remove(self, node: _Node):
        p, n = node.prev, node.next
        p.next = n
        n.prev = p

    def _add_front(self, node: _Node):
        node.prev = self.head
        node.next = self.head.next
        self.head.next.prev = node
        self.head.next = node

    def get(self, key: int):
        if key not in self.map:
            return -1
        node = self.map[key]
        self._remove(node)
        self._add_front(node)
        return node.v

    def put(self, key: int, value: int):
        if key in self.map:
            node = self.map[key]
            node.v = value
            self._remove(node)
            self._add_front(node)
            return
        if len(self.map) == self.cap:
            lru = self.tail.prev
            self._remove(lru)
            self.map.pop(lru.k, None)
        node = _Node(key, value)
        self.map[key] = node
        self._add_front(node)
```

### Q9. Trie (Prefix Tree)

```python
class TrieNode:
    __slots__ = ("children", "end")
    def __init__(self):
        self.children = {}
        self.end = False

class Trie:
    def __init__(self):
        self.root = TrieNode()

    def insert(self, word: str) -> None:
        node = self.root
        for ch in word:
            node = node.children.setdefault(ch, TrieNode())
        node.end = True

    def search(self, word: str) -> bool:
        node = self.root
        for ch in word:
            if ch not in node.children:
                return False
            node = node.children[ch]
        return node.end

    def starts_with(self, prefix: str) -> bool:
        node = self.root
        for ch in prefix:
            if ch not in node.children:
                return False
            node = node.children[ch]
        return True
```

### Q10. Heap; implement min-heap

```python
class MinHeap:
    def __init__(self):
        self.a = []

    def _up(self, i):
        while i > 0:
            p = (i - 1) // 2
            if self.a[p] <= self.a[i]:
                break
            self.a[p], self.a[i] = self.a[i], self.a[p]
            i = p

    def _down(self, i):
        n = len(self.a)
        while True:
            l, r = 2*i + 1, 2*i + 2
            m = i
            if l < n and self.a[l] < self.a[m]:
                m = l
            if r < n and self.a[r] < self.a[m]:
                m = r
            if m == i:
                break
            self.a[i], self.a[m] = self.a[m], self.a[i]
            i = m

    def push(self, x):
        self.a.append(x)
        self._up(len(self.a) - 1)

    def pop(self):
        if not self.a:
            raise IndexError("pop from empty heap")
        top = self.a[0]
        last = self.a.pop()
        if self.a:
            self.a[0] = last
            self._down(0)
        return top
```

### Q11. Insert/Delete/GetRandom in \(O(1)\)
Use array + hashmap index.

```python
import random

class RandomizedSet:
    def __init__(self):
        self.a = []
        self.pos = {}

    def insert(self, val: int) -> bool:
        if val in self.pos:
            return False
        self.pos[val] = len(self.a)
        self.a.append(val)
        return True

    def remove(self, val: int) -> bool:
        if val not in self.pos:
            return False
        i = self.pos[val]
        last = self.a[-1]
        self.a[i] = last
        self.pos[last] = i
        self.a.pop()
        del self.pos[val]
        return True

    def getRandom(self) -> int:
        return random.choice(self.a)
```

### Q12. Immutability in concurrency
- Immutable objects can be shared safely across threads because their state cannot change, reducing need for locks.
- Enables safe caching, hashability (keys in dict), and fewer race conditions.

### Q13. Consistent hashing
- Maps keys to a hash ring; nodes added/removed only remap a small fraction of keys.
- Used in distributed caches (Memcached), sharding, load balancing.

## Section C: Algorithms

### Q14. Kth largest efficiently
Use heap of size \(k\): \(O(n \log k)\), or Quickselect average \(O(n)\).

### Q15. Quick Sort
Average \(O(n \log n)\), worst \(O(n^2)\) (bad pivots), in-place partitioning.

### Q16. Longest substring without repeating characters
Sliding window with last seen index map; \(O(n)\) time, \(O(\Sigma)\) space.

### Q17. Detect cycles in directed vs undirected graphs
- Directed: DFS with recursion stack (colors) or Kahn’s algorithm.
- Undirected: DFS with parent tracking or Union-Find.

### Q18. Topological sorting
- Kahn’s algorithm using indegrees; \(O(V+E)\).
- Use cases: build systems, dependency ordering, course prerequisites.

### Q19. Number of islands
Grid DFS/BFS/Union-Find. BFS/DFS: \(O(RC)\).

### Q20. Dynamic programming; coin change
DP with `dp[x] = min(dp[x - coin] + 1)`; time \(O(amount * ncoins)\).

## Section D: Performance & Concurrency

### Q21. Threading vs multiprocessing vs asyncio
- Threading: good for I/O-bound, limited by GIL for CPU-bound.
- Multiprocessing: true parallelism for CPU-bound, higher overhead.
- asyncio: cooperative concurrency for high I/O workloads, fewer threads.

### Q22. Example where asyncio beats threading
Many concurrent HTTP requests: asyncio can handle thousands of sockets efficiently without thousands of threads.

### Q23. Profiling/optimizing
- Profile first (`cProfile`, `py-spy`), find hotspots.
- Optimize algorithms, reduce allocations, use faster libraries, cache, batch I/O.

## Section E: System Design

### Q24. URL shortener (high level)
- API: `POST /shorten`, `GET /{code}`.
- Storage: mapping `code → long_url`, indexes, TTL optional.
- Code generation: base62, collision handling.
- Scale: cache (Redis), sharding by code hash, analytics pipeline.

### Q25. High-throughput log analytics (high level)
- Ingest: agents → Kafka/PubSub.
- Process: stream processing (Flink/Spark) for metrics + alerts.
- Store: hot (Elasticsearch/ClickHouse), cold (S3).
- Query: aggregated tables, retention, partitioning by time, backpressure controls.

