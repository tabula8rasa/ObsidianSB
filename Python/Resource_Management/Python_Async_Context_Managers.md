---
title: "Asynchronous Context Managers in Python"
aliases:
  - "async with"
  - "asynccontextmanager"
tags:
  - python
  - context-managers
  - asyncio
---

# Asynchronous Context Managers in Python

Use **async with** when entering or leaving a scope may require waiting, such as acquiring a connection from a pool. A synchronous manager can still be used inside an async function if its operations are suitable for the event loop.

## Observe a release after an error

```python
import asyncio
from contextlib import asynccontextmanager

@asynccontextmanager
async def connection(pool):
    conn = await pool.get()
    try:
        yield conn
    finally:
        await pool.put(conn)

async def main():
    pool = asyncio.Queue()
    await pool.put("db-1")
    try:
        async with connection(pool) as conn:
            print(conn, pool.empty())
            raise ValueError("invalid query")
    except ValueError:
        print(await pool.get())

asyncio.run(main())
```

```text
db-1 True
db-1
```

The queue stands in for a pool. Taking the only connection empties it. The second line shows that cleanup returned the connection before the caller handled the error. In a live pool use its release API so it can reset a failed connection.

## How the protocol differs

Python awaits `__aenter__()` and binds its result. Once entry succeeds, it awaits `__aexit__(exc_type, exc, traceback)` on exit. As with [[Python_Context_Managers|synchronous managers]], a truthy result can suppress an exception.

Cancellation also triggers exit during unwinding. An additional cancellation or cleanup failure can interrupt an awaited release. Use `finally` and allow cancellation to propagate. A manual rewrite using only `except Exception` misses `asyncio.CancelledError`.

| Resource | Scope |
|---|---|
| `asyncio.Lock` | `async with lock:` protects shared state |
| `aiohttp` | A session can span several shorter response scopes |
| `asyncpg` | Acquire from a pool, then nest a transaction inside that scope |
| `aiofiles` | `async with aiofiles.open(...) as f:` allows `await f.read()` |

Multiple managers exit in reverse order. For a dynamic list use [[Python_Contextlib|AsyncExitStack]]. See the [async with protocol](https://docs.python.org/3/reference/compound_stmts.html#the-async-with-statement).

[[00_Python_Index|Python index]]
