---
title: "Writing Python Context Managers"
aliases:
  - "__enter__ and __exit__"
  - "contextmanager"
tags:
  - python
  - context-managers
---

# Writing Python Context Managers

Use `@contextmanager` for one setup step and a matching cleanup. A class is useful when the caller needs to inspect state after the block.

## Time a block, including failures

```python
from contextlib import contextmanager
from time import perf_counter

@contextmanager
def timer(label):
    start = perf_counter()
    try:
        yield
    finally:
        print(label, round(perf_counter() - start, 6))

try:
    with timer("parse"):
        int("oops")
except ValueError:
    print("invalid input")
```

The elapsed time appears before `invalid input`. The generator must yield exactly once. The body runs while the generator is suspended, and a body exception is raised back at `yield`. Catching it only to log it requires a bare `raise` to keep the failure visible.

## Keep the measurement

```python
from time import perf_counter

class Timer:
    def __enter__(self):
        self.start = perf_counter()
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.elapsed = perf_counter() - self.start
        return False

with Timer() as measurement:
    total = sum(range(1000))

print(total, measurement.elapsed >= 0)
```

```text
499500 True
```

Constructing `Timer()` only creates an object. Timing starts on entry. The same instance can time consecutive blocks, but nesting it overwrites `start`. A manager that supports nesting the same instance is **reentrant**. A generator manager such as `timer("parse")` is single-use. Call its factory again for the next block.

For cleanup after partial setup use [[Python_Contextlib|ExitStack]]. For a file that should change only after success see [[Python_Atomic_File_Writes|atomic file replacement]].

[[00_Python_Index|Python index]]
