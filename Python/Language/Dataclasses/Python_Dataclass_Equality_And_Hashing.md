---
title: "Python Dataclass Equality and Hashing"
aliases:
  - "Frozen Dataclasses"
  - "Dataclass Hash Rules"
tags:
  - python
  - dataclass
  - oop
---

# Python Dataclass Equality and Hashing

For a value used as a dictionary key, keep the fields that determine equality stable and hashable. A frozen dataclass with default equality can generate a suitable hash.

```python
from dataclasses import dataclass
from decimal import Decimal

@dataclass(frozen=True)
class Money:
    amount: Decimal
    currency: str

    def __post_init__(self) -> None:
        if self.amount < 0 or len(self.currency) != 3:
            raise ValueError("Invalid amount or currency length")

    def __add__(self, other: "Money") -> "Money":
        if self.currency != other.currency:
            raise ValueError("Currency mismatch")
        return Money(self.amount + other.amount, self.currency)

wallet = Money(Decimal("100.00"), "USD")
income = Money(Decimal("50.00"), "USD")
labels = {wallet: "Opening balance"}
print(wallet + income)
print(labels[Money(Decimal("100"), "USD")])
```

```text
Money(amount=Decimal('150.00'), currency='USD')
Opening balance
```

The lookup succeeds because both keys compare equal and have equal hashes. Adding money creates a new value. The original key stays stable. The length check alone cannot establish that a currency code exists.

## Predict the generated methods

With `unsafe_hash=False` and no explicit hash method, dataclasses use these rules.

| `eq` | `frozen` | Hash behavior |
| --- | --- | --- |
| True | True | Generate a hash from included fields |
| True | False | Set `__hash__` to `None`, making instances unhashable |
| False | Either | Inherit the base class behavior |

`frozen=True` blocks normal attribute assignment. A list stored inside can still change, and hashing a key containing that list raises `TypeError`. Prefer a tuple of immutable elements for data that belongs to a key.

`unsafe_hash=True` forces generation in cases where mutation can break lookups. It cannot make a list hashable. A [[Python_Dataclass_Fields|field with compare=False]] is also omitted from hashing by default.

## Decide whether ordering makes sense

`order=True` requires `eq=True` and generates comparisons in declaration order between instances of the same class. That works for sortable records. For `Money`, it would compare amounts before currencies. Convert to a common currency or group by currency before sorting.

[[00_Python_Index|Python index]]
