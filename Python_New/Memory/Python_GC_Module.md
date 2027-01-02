---
title: "Inspecting Python Garbage Collection"
aliases:
  - "gc Module"
  - "gc.collect"
tags:
  - python
  - memory
  - gc
---

# Inspecting Python Garbage Collection

Use **gc** to inspect tracked objects and collection activity. It cannot show every allocation or free an object that your program still reaches.

```python
import gc
import sys

print(sys.version.split()[0])
print(gc.is_tracked(42), gc.is_tracked([]))
print(gc.get_threshold())
print(gc.get_count())
for generation, stats in enumerate(gc.get_stats()):
    print(generation, stats["collections"], stats["collected"])
```

The first three lines on the CPython build used for this check were as follows.

```text
3.14.10
False True
(2000, 10, 10)
```

The remaining counters depend on previous allocations. A container can be tracked even when it currently holds no cycle. Some containers of simple values can be untracked as an optimization.

## Read the measurements

| Call | What it tells you |
|---|---|
| `gc.get_threshold()` | Current settings for scheduling collection |
| `gc.get_count()` | Counters used by the scheduler |
| `gc.get_stats()` | Cumulative collections, objects collected and uncollectable objects per generation |
| `gc.collect()` | Run a full collection and return the number found unreachable, including uncollectable objects |
| `gc.get_referrers(obj)` | Potential incoming references from GC-aware containers, including inspection artifacts |

In a three-generation collector, survivors can move into older generations that are scanned less often. A generation 0 collection examines young candidates. A full collection includes older ones. Older examples often show `(700, 10, 10)`. Always inspect the running build. Python 3.14 initially ignored the third threshold and 3.14.5 restored its earlier role. Free-threaded builds also consider memory growth.

## Diagnose before tuning

1. Run a repeatable workload in an isolated process and compare statistics before and after it.
2. Use a [[Python_Weak_References|weak probe]] to test whether a specific object survives a full collection.
3. If it survives, inspect long-lived containers and callbacks. If it dies while process memory stays high, investigate [[CPython_Memory_Reuse|memory reuse]].

Avoid a full collection on every request. Measure pauses and memory use before experimenting with `gc.set_threshold`, and preserve the original settings for restoration.

[Python garbage collector interface](https://docs.python.org/3/library/gc.html)

[[00_Python_Index|Python index]]
