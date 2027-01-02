---
title: "Python TypedDict"
aliases:
  - "Typed Dictionaries"
  - "NotRequired Keys"
tags:
  - python
  - typing
---

# Python TypedDict

A **TypedDict** specifies the type of each known dictionary key. Decide separately whether a key can be missing and whether its value can be `None`.

The example uses Python 3.11+. On Python 3.10, import both `TypedDict` and `NotRequired` from `typing_extensions`.

```python
from typing import NotRequired, TypedDict

class CustomerInfo(TypedDict):
    customer_id: str
    email: str
    phone: str | None
    shipping_address: NotRequired[str]

customer: CustomerInfo = {
    "customer_id": "A1",
    "email": "sam@example.com",
    "phone": None,
}
print("phone" in customer, customer["phone"])
print("shipping_address" in customer)
print(customer.get("shipping_address", "Pickup"))
```

```text
True None
False
Pickup
```

## Choose the key contract

| Declaration | May omit key? | May store `None`? |
| --- | --- | --- |
| `email: str` | No | No |
| `phone: str \| None` | No | Yes |
| `shipping_address: NotRequired[str]` | Yes | No |
| `phone: NotRequired[str \| None]` | Yes | Yes |

Use `"phone" in customer` when omission and a null value have different meanings. Calling `get` without a fallback returns `None` in both cases.

`class Patch(TypedDict, total=False)` makes fields declared in that class optional by default. Use `Required` for an exception.

At runtime the instance is an ordinary dictionary. Validate incoming payloads separately. Choose [[Python_Dataclasses|dataclasses]] when a record also needs methods or initialization logic.

[[00_Python_Typing_Index|Python typing index and course sources]]
