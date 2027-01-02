---
title: "Python Literal Types"
aliases:
  - "Literal Values"
  - "String Literal Unions"
tags:
  - python
  - typing
---

# Python Literal Types

Use `Literal` when only a short list of values is valid. It lets the checker catch a misspelled order status even though every status is a string.

```python
from typing import Literal

OrderStatus = Literal["pending", "confirmed", "shipped"]
PaymentMethod = Literal["card", "cash", "crypto", "bank_transfer"]

def can_ship(status: OrderStatus) -> bool:
    return status == "confirmed"

print(can_ship("confirmed"))
print(can_ship("pending"))
```

```text
True
False
```

A checker rejects `can_ship("confirmd")`. The runtime expression would quietly evaluate to `False`. Check values arriving from a form or file explicitly.

## Convert untrusted strings at the boundary

```python
def parse_status(raw: str) -> OrderStatus:
    if raw == "pending":
        return "pending"
    if raw == "confirmed":
        return "confirmed"
    if raw == "shipped":
        return "shipped"
    raise ValueError(f"Unknown status {raw!r}")

print(can_ship(parse_status("confirmed")))
```

```text
True
```

Use an enum when the application needs named members with runtime identity. Use [[Python_Type_Aliases_And_NewType|NewType]] when values come from an open set of identifiers. A [[Python_Protocol|payment processor]] can use `PaymentMethod` directly in its signature.

[[00_Python_Typing_Index|Python typing index and course sources]]
