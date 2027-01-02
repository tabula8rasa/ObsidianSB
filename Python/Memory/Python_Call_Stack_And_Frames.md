---
title: "Python Call Stack and Frames"
aliases:
  - "Stack Frames"
  - "Call Stack"
tags:
  - python
  - memory
  - cpython
---

# Python Call Stack and Frames

A **frame** records one execution of a function or other code block. Two calls to the same function can share code while keeping different arguments, local variables and positions in that code.

```python
import sys

def descend(n):
    if n:
        return descend(n - 1)
    frame = sys._getframe()
    try:
        print(frame.f_locals["n"], frame.f_back.f_locals["n"])
        print(frame.f_code is frame.f_back.f_code)
    finally:
        del frame

descend(1)
```

```text
0 1
True
```

The inner call paused the outer one. Both use the same code object. `f_back` leads to the caller, and `f_globals` points at the defining module's namespace. `sys._getframe` is a CPython inspection facility and may be absent elsewhere.

## What survives a return?

```python
def make_cart():
    items = ["tea"]
    return items

cart = make_cart()
print(cart)
```

The call finished, yet `cart` still refers to the list. A suspended generator also preserves execution state between yields. A stored traceback can retain entire frames and their locals.

Holding a frame from its own local variable creates a cycle, which is why the inspection example deletes it. Avoid saving frames when a function name or line number will do.

The Python call stack is a logical chain. Its layout need not mirror the native stack. See [[Python_Object_Lifetime|object lifetime]] and [frame attributes](https://docs.python.org/3/reference/datamodel.html#frame-objects).

[[00_Python_Index|Python index]]
