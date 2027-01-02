---
title: "Choosing a contextlib Utility"
aliases:
  - "ExitStack"
  - "contextlib"
tags:
  - python
  - context-managers
---

# Choosing a contextlib Utility

Use **ExitStack** when the number of active resources depends on input. It records each successful entry immediately and unwinds them in reverse order.

```python
from contextlib import ExitStack
from io import StringIO

with ExitStack() as stack:
    streams = [stack.enter_context(StringIO(s)) for s in ("a", "b")]
    print([stream.read() for stream in streams])
print(all(stream.closed for stream in streams))
```

```text
['a', 'b']
True
```

Replace `StringIO(s)` with `open(s, encoding="utf-8")` to read paths. If the second open fails, the first stream still closes. For many files processed one at a time, put a single `with` inside the loop to limit open descriptors.

## Match the helper to the job

| Need | Helper | Constraint |
|---|---|---|
| Release a resource with only a `close` method | `closing(resource)` | Calls `close()` on exit |
| Borrow a stream owned by the caller | `nullcontext(stream)` | Leaves the stream open |
| Ignore a specific, expected failure | `suppress(FileNotFoundError)` | Keep the protected block narrow |
| Capture printed output | `redirect_stdout(buffer)` | Changes process-wide state in the interpreter |
| Register a cleanup function | `stack.callback(cleanup, path)` | A callback cannot suppress a body exception |
| Mix sync and async cleanup | `AsyncExitStack` | Use `async with` and await async entry |

## Borrow or own a stream

```python
from contextlib import nullcontext
from io import StringIO

def first_line(path, stream=None):
    manager = open(path, encoding="utf-8") if stream is None else nullcontext(stream)
    with manager as source:
        return source.readline().strip()

borrowed = StringIO("Ada\n")
print(first_line(None, borrowed), borrowed.closed)
borrowed.close()
```

```text
Ada False
```

Use [[Python_Custom_Context_Managers|@contextmanager]] when no existing helper fits. See the [contextlib reference](https://docs.python.org/3/library/contextlib.html).

[[00_Python_Index|Python index]]
