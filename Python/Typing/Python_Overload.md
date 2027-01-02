---
title: "Python Function Overloads"
aliases:
  - "typing.overload"
  - "Overload Signatures"
tags:
  - python
  - typing
---

# Python Function Overloads

Use `@overload` when the input type determines which result the caller receives. A single union return type would leave the caller to narrow the result after every call.

```python
from typing import overload

@overload
def process(response: None) -> None: ...

@overload
def process(response: int) -> tuple[int, str]: ...

@overload
def process(response: bytes) -> str: ...

def process(response: None | int | bytes) -> None | tuple[int, str] | str:
    if response is None:
        return None
    if isinstance(response, int):
        return response, str(response)
    if isinstance(response, bytes):
        return response.decode()
    raise TypeError("Unsupported type")

result = process(1)
print(result[0])
print(process(b"hello").capitalize())
print(process(None))
```

```text
1
Hello
None
```

The checker uses the signatures to infer a tuple for `process(1)` and a string for `process(b"hello")`. At runtime the final implementation handles every case. The overload declarations provide no runtime dispatch.

## Design the signatures

1. Put specific cases before broader overlapping ones. Check that their return types are compatible wherever inputs overlap.
2. Make the implementation accept every declared input and return the promised result in each branch.
3. Test each branch. Static checks alone can miss a swapped result when both possibilities satisfy the implementation’s union.

Use a union parameter when all branches have the same result type. Use [[Python_Generics|generics]] when one type variable describes the relationship.

[[00_Python_Typing_Index|Python typing index and course sources]]
