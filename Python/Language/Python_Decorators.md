---
title: "Python Decorators"
aliases:
  - "Function Wrappers"
  - "Decorator Factories"
tags:
  - python
  - decorators
---

# Python Decorators

A **decorator** receives a function and returns the object that will be bound to its name. A wrapper can add work before or after a call while preserving the result.

```python
from functools import wraps

def trace(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        print("Calling", func.__name__)
        return func(*args, **kwargs)
    return wrapper

@trace
def double(x):
    return x * 2

print(double(3))
print(double.__name__)
```

```text
Calling double
6
double
```

Writing `@trace` above the definition has the effect of `double = trace(double)`. Python runs `trace` at definition time. It runs `wrapper` each time the caller invokes `double`. `wraps` copies metadata such as the original name and docstring and sets `__wrapped__` for introspection.

## Pass options to the decorator

A factory adds one more call. Here `repeat(3)` builds a decorator and its wrapper remembers the count.

```python
from functools import wraps

def repeat(count):
    def decorate(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            return [func(*args, **kwargs) for _ in range(count)]
        return wrapper
    return decorate

@repeat(3)
def greet(name):
    return f"Hello, {name}"

print(greet("Sam"))
```

```text
['Hello, Sam', 'Hello, Sam', 'Hello, Sam']
```

The expanded form is `greet = repeat(3)(greet)`. This wrapper changes the return type and repeats side effects. Stacked decorators apply from the bottom up, so `@trace` above `@repeat(3)` logs once per batch.

## Trace an async function

Wrap the callable and await the coroutine it creates. An ordinary wrapper that returns the coroutine immediately would print "Finished" before its work ran.

```python
import asyncio
from functools import wraps

def trace_async(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        finally:
            print("Finished")
    return wrapper

@trace_async
async def fetch():
    await asyncio.sleep(0)
    return 1

print(asyncio.run(fetch()))
```

```text
Finished
1
```

Run this as a script. Inside an existing event loop use `await fetch()`. The `finally` block also runs if the awaited call raises.

## Related patterns

- Cache repeated calls with hashable arguments using `functools.lru_cache`.
- Turn a generator into a [[Python_Custom_Context_Managers|context manager]] with `@contextmanager`.
- [[Python_Decorator_Typing|Preserve the call signature with ParamSpec]] for static checks.

[[00_Python_Index|Python index]]
