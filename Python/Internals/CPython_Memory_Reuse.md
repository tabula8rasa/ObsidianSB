---
title: "Why CPython Keeps Freed Memory"
aliases:
  - "Memory Fragmentation"
  - "Free Lists"
tags:
  - python
  - cpython
  - memory
---

# Why CPython Keeps Freed Memory

An object can die while the process keeps its storage for reuse. To investigate memory growth, compare **live allocations** with the operating system's measure of resident pages.

## Watch traced memory fall

```python
import tracemalloc

tracemalloc.start()
try:
    batch = [bytearray(128) for _ in range(20_000)]
    before, _ = tracemalloc.get_traced_memory()
    batch.clear()
    after, peak = tracemalloc.get_traced_memory()
    print(after < before, peak >= before)
finally:
    tracemalloc.stop()
```

```text
True True
```

The peak records an earlier high point. Current traced memory fell after the list dropped its references. The resident set size (RSS) also includes native allocations, shared libraries and other pages. It can stay high even after this check succeeds.

## Where storage can remain

![[Pasted image 20260811155029.png]]

- A freed block can join a pool's free list. A later allocation can reuse its address. Unused space beyond the last initialized block can supply fresh slots.
- A few surviving blocks can keep many pools occupied across arenas. Allocating pools from fuller arenas helps other arenas become empty. Existing objects do not move in this process.
- Some built-in types cache storage in type-specific free lists. Their limits vary across releases and builds.

This explains why two objects with disjoint lifetimes can have the same `id`. Identity is unique only among objects alive at the same time.

## Decide what to inspect next

Repeat the same workload. If current traced memory keeps rising, compare `tracemalloc` snapshots by line and check caches or other owners. If it plateaus, inspect [[CPython_Pymalloc|pool utilization]] and native libraries before assuming a leak. [[Python_GC_Module|gc.collect()]] cannot force all retained pages back to the operating system.

[Tracing allocations with tracemalloc](https://docs.python.org/3/library/tracemalloc.html)

[[00_Python_Index|Python index]]
