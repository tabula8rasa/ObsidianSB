---
title: "How CPython Collects Reference Cycles"
aliases:
  - "Cyclic GC"
  - "Python Garbage Collector"
tags:
  - python
  - memory
  - gc
---

# How CPython Collects Reference Cycles

The **cyclic garbage collector** finds groups of tracked objects that refer to each other but have no remaining path from live code. Each member can still have a positive reference count.

## Observe one unreachable cycle

Run this in a fresh interpreter. The temporary pause in automatic collection makes the intermediate state easier to see.

```python
import gc
import weakref

class Node:
    pass

enabled = gc.isenabled()
gc.disable()
try:
    parent, child = Node(), Node()
    parent.child = child
    child.parent = parent
    probe = weakref.ref(parent)
    del parent, child
    print(probe() is None)
    gc.collect()
    print(probe() is None)
finally:
    if enabled:
        gc.enable()
```

```text
False
True
```

Disabling automatic collection still permits an explicit collection. The probe avoids keeping a third strong reference.

## How the collector decides

For a simplified model of CPython's cycle detection, imagine a temporary count for each candidate.

1. Start from the reference counts of the tracked candidates.
2. Subtract references between members of the candidate set from the temporary counts.
3. A positive remainder indicates support from outside the set. Follow references from these objects to mark other reachable candidates.
4. The unmarked group is unreachable. Finalization and possible resurrection must be handled before cycles can be cleared.

Keep `child` alive and repeat the experiment after deleting only `parent`. The child leads back to its parent, so even a full collection cannot free either object. A strong reference in a global registry has the same effect.

Use [[Python_Weak_References|weak references]] for genuinely non-owning links. Use [[Python_GC_Module|gc diagnostics]] to inspect tracking and collection behavior.

[[00_Python_Index|Python index]]
