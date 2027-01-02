---
title: "Python Type Aliases and NewType"
aliases:
  - "Nominal IDs in Python"
  - "TypeAlias"
tags:
  - python
  - typing
---

# Python Type Aliases and NewType

A **type alias** gives an existing type a readable name. Use `NewType` when a checker should reject an order ID passed where a customer ID is expected.

```python
from typing import NewType, TypeAlias

Price: TypeAlias = int
OrderId = NewType("OrderId", str)
CustomerId = NewType("CustomerId", str)

def receipt(order: OrderId, price: Price) -> str:
    return f"{order} costs {price} cents"

raw = "A1"
order_id = OrderId(raw)
print(receipt(order_id, 500))
print(order_id is raw)
```

```text
A1 costs 500 cents
True
```

A plain integer satisfies `Price`. The call `receipt(CustomerId("A1"), 500)` fails a static check even though both IDs use strings. A function expecting `str` can still accept `OrderId`.

`OrderId(raw)` returns the same object. Validate formatting before constructing an ID. Use a real class when runtime behavior or `isinstance` checks matter.

## Choose a spelling

- Python 3.10–3.11 can use `Price: TypeAlias = int` to mark the alias explicitly.
- Python 3.12+ adds `type Price = int`. This creates an alias object at runtime. Use the underlying type for runtime checks.
- For a fixed set of allowed strings, use [[Python_Literal|Literal]].

[[00_Python_Typing_Index|Python typing index and course sources]]
