---
title: "Python Dataclass Fields"
aliases:
  - "dataclasses.field"
  - "Dataclass Default Factories"
tags:
  - python
  - dataclass
  - oop
---

# Python Dataclass Fields

Use `field(default_factory=...)` when each instance needs a fresh value. The generated initializer calls the zero-argument factory when the caller omits that field.

```python
from dataclasses import dataclass, field

@dataclass
class Basket:
    items: list[str] = field(default_factory=list)

first = Basket()
second = Basket()
first.items.append("tea")
print(first.items, second.items)
```

```text
['tea'] []
```

Pass `list` as the factory. Calling `list()` in the declaration would create a shared default, which dataclasses reject for lists. Passing the same existing list to both constructors deliberately shares it.

## Configure individual fields

This session records its creation time internally. A request counter can change without affecting equality.

```python
from dataclasses import dataclass, field
from time import time

@dataclass
class Session:
    user_id: int
    token: str = field(repr=False)
    created_at: float = field(default_factory=time, init=False,
                              compare=False, repr=False)
    request_count: int = field(default=0, compare=False)

session = Session(1, "demo")
session.request_count += 1
print(session)
print(session == Session(1, "demo"))
```

```text
Session(user_id=1, request_count=1)
True
```

| Requirement | Declaration |
| --- | --- |
| Reuse a fixed value | `port: int = 5432` |
| Generate a fresh value | `field(default_factory=list)` |
| Compute a field after construction | `field(init=False)` and assign it in `__post_init__` |
| Hide a field in the generated representation | `field(repr=False)` |
| Exclude a field from equality and ordering | `field(compare=False)` |
| Require a named argument in Python 3.10+ | `field(kw_only=True)` |
| Attach information for another library | `field(metadata={"unit": "seconds"})` |

Choose either `default` or `default_factory` for a field. An `init=False` field with a factory still gets a new value during generated initialization. The `KW_ONLY` marker in [[Python_Dataclass_Initialization|dataclass initialization]] makes all following fields in the class keyword-only.

[[00_Python_Index|Python index]]
