---
title: "Python Protocols"
aliases:
  - "Structural Typing"
  - "PaymentProcessor Protocol"
tags:
  - python
  - typing
  - oop
---

# Python Protocols

A **protocol** describes the methods a caller uses. A static checker can accept an implementation with compatible methods even when it never inherited from the protocol.

```python
from typing import Literal, Protocol

Price = int
PaymentMethod = Literal["card", "cash"]

class PaymentProcessor(Protocol):
    def process(self, amount: Price, method: PaymentMethod) -> bool:
        ...

class TestProcessor:
    def process(self, amount: Price, method: PaymentMethod) -> bool:
        return amount > 0 and method == "card"

def process_order(total: Price, processor: PaymentProcessor) -> bool:
    return processor.process(amount=total, method="card")

print(process_order(500, TestProcessor()))
print(process_order(0, TestProcessor()))
```

```text
True
False
```

The call passes `amount` and `method` by keyword. Renaming `amount` to `value` on the implementation would break that call even though both parameters are integers. The checker also verifies the return type.

## Pick a contract

- Use [[Python_Callable_And_Awaitable|Callable]] for one simple callback.
- Use `Protocol` for several operations, named keyword arguments or a callable object with additional attributes.
- Use a [[Python_Mixins|mixin]] to share actual behavior.

The optional `@runtime_checkable` decorator enables basic presence checks with `isinstance`. It cannot verify a method signature or whether a payment was processed correctly. Keep behavioral tests.

[[00_Python_Typing_Index|Python typing index and course sources]]
