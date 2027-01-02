---
title: "Python Callable and Awaitable"
aliases:
  - "Callback Types"
  - "Async Function Annotations"
tags:
  - python
  - typing
  - asyncio
---

# Python Callable and Awaitable

Use `Callable` for something you can call and `Awaitable` for something you can await. Calling an async function produces an awaitable, and awaiting it yields the annotated result.

```python
from collections.abc import Callable

def apply_twice(fn: Callable[[int], int], value: int) -> int:
    return fn(fn(value))

def increment(n: int) -> int:
    return n + 1

print(apply_twice(increment, 3))
```

```text
5
```

The first call returns `4`. The second receives that value and returns `5`. A callable instance with a compatible `__call__` works too.

## Pass an async operation or a pending result

```python
import asyncio
from collections.abc import Awaitable, Callable

async def add(a: int, b: int) -> int:
    return a + b

async def call(pending: Awaitable[int]) -> int:
    return await pending

async def main() -> None:
    operation: Callable[[int, int], Awaitable[int]] = add
    pending = operation(2, 3)
    print(await call(pending))

asyncio.run(main())
```

```text
5
```

| Expression | Meaning |
| --- | --- |
| `add` | Function accepting two integers |
| `add(2, 3)` | Coroutine object satisfying `Awaitable[int]` |
| `await add(2, 3)` | Integer result |

Pass the function if a caller needs to start fresh work multiple times. A coroutine object from `async def` can be awaited only once.

`Callable[..., int]` leaves argument checking open. Use a [[Python_Protocol|callback protocol]] for keyword-only arguments or [[Python_Decorator_Typing|ParamSpec]] to preserve a wrapper’s parameters.

[[00_Python_Typing_Index|Python typing index and course sources]]
