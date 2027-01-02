---
title: "Python Class Annotations"
aliases:
  - "ClassVar and Self"
  - "Instance and Class Attributes"
tags:
  - python
  - typing
  - oop
---

# Python Class Annotations

Annotate instance data on the object and use `ClassVar` for values maintained on the class. A type checker can then flag accidental assignments through an instance.

```python
from typing import ClassVar

class ExampleClass:
    a: int
    b: ClassVar[int] = 123

    def __init__(self, value: int):
        self.a = value

example = ExampleClass(1)
ExampleClass.b = 789
print(example.a, example.b)
```

```text
1 789
```

The line `a: int` declares a type. Only `self.a = value` gives this instance a value.

## Why a class variable can appear to stop updating

The following deliberate mistake triggers a static error. In this ordinary class Python still creates an instance attribute that shadows the class value.

```python
example.b = 456
print(example.b, ExampleClass.b)
```

```text
456 789
```

Use `ExampleClass.b` for shared updates. In a [[Python_Dataclass_Initialization|dataclass]], `ClassVar` also excludes the name from generated fields.

## Type a class object or a fluent return value

In Python 3.11+, `Self` preserves the concrete subclass across chained calls. `type[Builder]` accepts the class itself or a subclass.

```python
from typing import Self

class Builder:
    def set_name(self, name: str) -> Self:
        self.name = name
        return self

class Report(Builder):
    pass

def build(cls: type[Builder]) -> Builder:
    return cls().set_name("Daily")

print(type(build(Report)).__name__)
```

```text
Report
```

`Report().set_name("Daily")` has the inferred type `Report`. The explicit return type of `build` only promises `Builder`. A [[Python_Generics|bounded type parameter]] can preserve the subclass in that factory too.

[[00_Python_Typing_Index|Python typing index and course sources]]
