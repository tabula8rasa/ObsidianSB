---
title: "Python Type Annotations"
aliases:
  - "Python Type Hints"
  - "Basic Python Types"
tags:
  - python
  - typing
---

# Python Type Annotations

**Type annotations** tell readers and tools what a function expects and returns. A checker can catch a string passed in place of a list before the program runs.

```python
from typing import Any

def process(
    user_id: int | str,
    name: str,
    is_active: bool,
    tags: list[str],
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "id": user_id, "name": name, "active": is_active,
        "labels": ", ".join(tags), "metadata": metadata,
    }

print(process(1, "Sam", True, ["admin", "editor"])["labels"])
```

```text
admin, editor
```

Imagine passing `"admin"` as the fourth argument. Python would join its characters into `"a, d, m, i, n"`. [[Mypy|mypy]] flags the call because the annotation requires `list[str]`. Validate external data when it enters your application.

## Read common annotations

| Annotation | Meaning |
| --- | --- |
| `name: str` | A string variable |
| `list[int]` or `set[int]` | A list or set of integers |
| `tuple[str, int]` | Exactly two elements with these types in order |
| `tuple[str, ...]` | Any number of strings |
| `dict[str, int]` | String keys and integer values |
| `Optional[str]` | A string or `None` |
| `Union[int, str]` | An integer or a string |
| `-> None` | The function returns no useful value |

Built-in collection annotations work from Python 3.9. From 3.10, write `str | None` and `int | str` for the optional string and the integer-or-string union. `Optional` and `Union` come from `typing`.

## Check the boundaries

- `x: str | None` still requires an argument. A default such as `= None` allows omission. Use a [[Python_Sentinel|sentinel]] when those cases differ.
- `Any` permits unchecked operations. With `object`, a checker requires you to narrow the value before calling a type-specific method. For known dictionary keys, prefer [[Python_TypedDict|TypedDict]].
- `from typing import Final` lets you declare `LIMIT: Final = 100`. A checker rejects reassignment. A final reference to a list still allows appending.

[[00_Python_Typing_Index|Python typing index and course sources]]
