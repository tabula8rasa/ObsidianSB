---
title: "Python Context Managers"
aliases:
  - "The with Statement"
tags:
  - python
  - context-managers
---

# Python Context Managers

A **context manager** defines what happens on entry to a block and on exit. Once entry succeeds, Python calls the exit method even when the body raises or returns early.

```python
from io import StringIO

stream = StringIO("42\n")
with stream as source:
    print(source.readline().strip())
print(source.closed)
```

```text
42
True
```

The name `source` still exists. The stream has closed, so reading from it now raises `ValueError`.

## What the manager owns

For a stream, the manual equivalent of the cleanup above is simple.

```python
stream = StringIO("42\n")
try:
    print(stream.readline().strip())
finally:
    stream.close()
```

A general manager can do more than close a resource. It also receives information about failures.

1. Python evaluates the manager expression and looks up the entry and exit methods.
2. `__enter__()` returns the value bound by `as`. It can return a different object.
3. On normal exit, including `return`, `break` and `continue`, Python calls `__exit__(None, None, None)`.
4. On an exception, it passes the exception type, instance and traceback. A truthy return suppresses that exception. `False` or `None` lets it propagate.

If entry fails, the manager must release anything it already acquired. If exit raises, that new exception propagates and the original may appear as its context.

## Choose the right scope

| Manager | What changes during the block | On exit |
|---|---|---|
| [[Python_Open\|open]] | A file is available | Close it |
| `threading.Lock()` | The caller holds the lock | Release it |
| `tempfile.TemporaryDirectory()` | A scratch directory exists | Attempt to remove it |
| `decimal.localcontext()` | Decimal settings can change locally | Restore the previous context |

`with a as x, b as y:` nests `b` inside `a`. If entry into `b` fails, Python still exits `a`. For a variable number of resources use [[Python_Contextlib|ExitStack]].

See [[Python_Custom_Context_Managers|writing a manager]], [[Python_Async_Context_Managers|asynchronous entry and exit]] and the [language reference](https://docs.python.org/3/reference/compound_stmts.html#the-with-statement).

[[00_Python_Index|Python index]]
