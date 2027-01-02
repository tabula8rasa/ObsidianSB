---
title: "Weak References in Python"
aliases:
  - "weakref"
  - "Weak References"
tags:
  - python
  - memory
  - weakref
---

# Weak References in Python

A **weak reference** lets an observer look up an object without extending its lifetime. Calling the reference returns the live object or `None`.

## A child can outlive its parent

```python
import gc
import weakref

class Parent:
    def __init__(self, name):
        self.name = name
        self.child = Child(self)

class Child:
    def __init__(self, parent):
        self.parent = weakref.ref(parent)

parent = Parent("P1")
child = parent.child
print(child.parent().name)
del parent
gc.collect()
print(child.parent())
```

```text
P1
None
```

The parent owns the child. The child only observes the parent. With `self.parent = parent`, the surviving child would keep its parent reachable even after collection.

## Use a single lookup

```python
owner = child.parent()
if owner is not None:
    print(owner.name)
```

The local binding keeps the owner alive during use. Two separate calls to the weak reference could yield different answers.

| Need | Tool |
|---|---|
| Observe one object | `weakref.ref` |
| Cache values only while callers own them | `weakref.WeakValueDictionary` |
| Track live subscribers | `weakref.WeakSet` |
| Retain a bound method weakly | `weakref.WeakMethod` |

Plain `list`, `dict` and `int` instances do not directly support weak references. A slotted class generally needs `"__weakref__"` in `__slots__` unless it inherits support. For slotted dataclasses, Python 3.11+ provides `weakref_slot=True`.

Use weak references when disappearance is acceptable. Ordinary unreachable cycles are already handled by [[CPython_Cyclic_Garbage_Collector|cyclic collection]]. [weakref reference](https://docs.python.org/3/library/weakref.html)

[[00_Python_Index|Python index]]
