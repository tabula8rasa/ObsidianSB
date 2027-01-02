---
title: "Python Dataclass Initialization"
aliases:
  - "Dataclass Post Init"
  - "InitVar and KW ONLY"
tags:
  - python
  - dataclass
  - oop
---

# Python Dataclass Initialization

Use `__post_init__` to validate fields or compute a value after the generated initializer has assigned its arguments. `InitVar` passes a temporary input to this hook.

## Build a database configuration

In Python 3.10+, `KW_ONLY` makes the remaining inputs keyword-only. The configuration keeps a derived endpoint and consumes a temporary port override.

```python
from dataclasses import InitVar, KW_ONLY, dataclass, field
from typing import ClassVar

@dataclass(frozen=True)
class DatabaseConfig:
    host: str
    _: KW_ONLY
    database: str
    password: str = field(repr=False)
    override: InitVar[int | None] = None
    endpoint: str = field(init=False)
    default_port: ClassVar[int] = 5432

    def __post_init__(self, override: int | None) -> None:
        port = self.default_port if override is None else override
        if not 1 <= port <= 65535:
            raise ValueError("Invalid port")
        object.__setattr__(self, "endpoint", f"{self.host}:{port}")

config = DatabaseConfig("localhost", database="app", password="demo")
print(config.endpoint)
```

```text
localhost:5432
```

- `override` is an initialization input. The generated initializer passes it to the hook without saving an instance field.
- `default_port` is a [[Python_Class_Annotations|class variable]]. It stays out of the generated initializer and field list.
- `endpoint` is a stored field. A frozen instance needs `object.__setattr__` for this initialization step. For a mutable record whose inputs can change, use a property to recalculate the value on access.

## Inherit validation

```python
from dataclasses import dataclass, field

@dataclass
class Person:
    name: str
    active: bool = True

    def __post_init__(self):
        if not self.name.strip():
            raise ValueError("Empty name")

@dataclass
class Employee(Person):
    employee_id: int = field(kw_only=True)

    def __post_init__(self):
        super().__post_init__()
        if self.employee_id <= 0:
            raise ValueError("Invalid employee ID")

print(Employee("Sam", employee_id=7))
```

```text
Employee(name='Sam', active=True, employee_id=7)
```

The required `employee_id` would otherwise follow an inherited positional parameter with a default. Making it keyword-only fixes the ordering. Calling `super().__post_init__()` preserves the parent check.

A custom `__init__` must call the hook itself if needed. A generated initializer also skips a regular base class initializer, so call that explicitly when the base requires setup.

See [[Python_Dataclass_Fields|field options]] and [[Python_Dataclass_Utilities|how replace runs initialization again]].

[[00_Python_Index|Python index]]
