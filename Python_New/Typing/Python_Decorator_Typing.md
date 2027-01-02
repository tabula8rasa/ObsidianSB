---
title: "Typing Python Decorators"
aliases:
  - "ParamSpec"
  - "Concatenate"
tags:
  - python
  - typing
  - decorators
---

# Typing Python Decorators

Use **ParamSpec** to capture a callable’s parameters and a type variable to preserve its result. This keeps the wrapped function’s argument checks intact.

```python
from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeVar

P = ParamSpec("P")
T = TypeVar("T")

def add_logging(f: Callable[P, T]) -> Callable[P, T]:
    @wraps(f)
    def inner(*args: P.args, **kwargs: P.kwargs) -> T:
        print("Calling", f.__name__)
        return f(*args, **kwargs)
    return inner

@add_logging
def add_two(x: float, y: float) -> float:
    return x + y

print(add_two(1.0, 2.0))
print(add_two(x=2.5, y=1.0))
```

```text
Calling add_two
3.0
Calling add_two
3.5
```

`P.args` and `P.kwargs` forward the positional and keyword parts of the same signature. A checker still catches `add_two(1.0)`. With `Callable[..., T]` the arguments would go unchecked.

The example works from Python 3.10. From 3.12 you can replace the two variable declarations with an inline signature, `def add_logging[**P, T](f: Callable[P, T]) -> Callable[P, T]`.

## Supply a leading argument

`Concatenate` describes a wrapper that provides an extra positional argument to the original function. This example reuses `P` and `T` above.

```python
from typing import Concatenate

def with_prefix(f: Callable[Concatenate[str, P], T]) -> Callable[P, T]:
    def inner(*args: P.args, **kwargs: P.kwargs) -> T:
        return f("INFO", *args, **kwargs)
    return inner

@with_prefix
def label(prefix: str, message: str) -> str:
    return f"{prefix} {message}"

print(label("Saved"))
```

```text
INFO Saved
```

The caller supplies only `message`. The wrapper passes the prefix as the first positional argument. For the runtime mechanics of `wraps`, see [[Python_Decorators|function decorators]].

[[00_Python_Typing_Index|Python typing index and course sources]]
