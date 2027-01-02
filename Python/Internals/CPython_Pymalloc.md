---
title: "How CPython Allocates Small Blocks"
aliases:
  - "pymalloc"
  - "Arenas and Pools"
tags:
  - python
  - cpython
  - memory
---

# How CPython Allocates Small Blocks

**pymalloc** handles small allocation requests in standard GIL-enabled CPython builds. It groups blocks of similar sizes so each new object can often reuse memory already owned by the interpreter.

![[Pasted image 20260811154932.png]]

## Follow a 33-byte request

On the 64-bit CPython 3.14.10 build checked here, the small-block threshold was 512 bytes with 32 size classes. A 33-byte allocator request uses the 48-byte class. An object's payload size alone does not tell you its allocation size.

1. A **block** is one allocation slot. The 15 spare bytes in this example are internal fragmentation.
2. A **pool** serves one block size at a time. A matching pool with available blocks can satisfy the request.
3. An **arena** supplies pools. On this build an arena spans 1 MiB and a pool spans 16 KiB.

## Inspect your build

```bash
python3 -c 'import sys; sys._debugmallocstats()' 2>&1 | head -n 14
```

Read the class size, number of pools, blocks in use and available blocks together. Free slots in a 64-byte pool cannot immediately satisfy a 48-byte request while the pool still serves that class.

![[Pasted image 20260811155127.png]]

A full pool becomes available again when a block is freed. An empty pool can later serve another size class. An arena with a single occupied pool can remain mapped.

`sys._debugmallocstats` is private and its format varies. The allocator can be replaced, and free-threaded CPython uses a different allocation strategy. See [CPython allocators](https://docs.python.org/3/c-api/memory.html#the-pymalloc-allocator) and [[CPython_Memory_Reuse|why process memory stays high]].

[[00_Python_Index|Python index]]
