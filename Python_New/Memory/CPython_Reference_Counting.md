---
title: "Reference Counting in CPython"
aliases:
  - "Reference Counting in Python"
  - "Refcount"
tags:
  - python
  - memory
  - cpython
---

# Reference Counting in CPython

In a conventional CPython build with the global interpreter lock (GIL), dropping the last strong reference to an ordinary acyclic object usually triggers immediate deallocation. `del name` removes one binding.

```python
import sys
import weakref

class Item:
    pass

item = Item()
probe = weakref.ref(item)
before = sys.getrefcount(item)
basket = [item]
print(sys.getrefcount(item) - before)
del item
print(probe() is basket[0])
basket.clear()
print(probe() is None)
```

Typical output for this script in GIL-enabled CPython follows.

```text
1
True
True
```

The list acquired a strong reference. The [[Python_Weak_References|probe]] observed the object without owning it. Removing the list element let the object die.

## Why compare counts instead of memorizing one?

`sys.getrefcount` itself temporarily holds its argument. Debuggers, interactive history, frames and caches may retain additional references. Some CPython objects are immortal and their reported counts do not describe ordinary ownership. Free-threaded builds can defer counting work.

A positive count can come entirely from an unreachable cycle. The [[CPython_Cyclic_Garbage_Collector|cyclic collector]] handles that case. Closing a file or committing a transaction should follow an explicit scope rather than depend on deallocation timing.

[sys.getrefcount](https://docs.python.org/3/library/sys.html#sys.getrefcount)

[[00_Python_Index|Python index]]
