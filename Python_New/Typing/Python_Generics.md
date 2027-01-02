---
title: "Python Generics"
aliases:
  - "Type Variables"
  - "Generic Functions and Classes"
tags:
  - python
  - typing
---

# Python Generics

A **type parameter** connects several positions in a signature. A checker can infer the result of `first` from the element type of its input.

## Preserve the element type

These examples use Python 3.12+ syntax.

```python
from collections.abc import Sequence

def first[T](collection: Sequence[T]) -> T:
    return collection[0]

print(first([7, 9]))
print(first(("tea", "coffee")).upper())
```

```text
7
TEA
```

`Sequence[T]` allows both lists and tuples because the function only needs indexing. An empty collection still raises `IndexError`. A type parameter alone says nothing about length.

## Keep a container consistent

```python
class Stack[T]:
    def __init__(self) -> None:
        self.items: list[T] = []

    def push(self, item: T) -> None:
        self.items.append(item)

    def peek(self) -> T | None:
        return self.items[-1] if self.items else None

    def pop(self) -> T | None:
        return self.items.pop() if self.items else None

stack = Stack[int]()
stack.push(7)
print(stack.peek(), stack.pop(), stack.pop())
```

```text
7 7 None
```

A checker rejects `stack.push("tea")`. For a stack that can itself contain `None`, consider raising on an empty pop to distinguish that outcome.

## Choose a restriction

```python
def concat[T: (str, bytes)](a: T, b: T) -> T:
    return a + b

def keep[T: str](value: T) -> T:
    return value

print(concat(b"a", b"b"))
print(keep("tea"))
```

```text
b'ab'
tea
```

The constraints on `concat` select one allowed type for both arguments. Mixing text and bytes fails. A second independent parameter would lose the guarantee that addition works. The bound on `keep` permits subclasses of `str` and preserves the inferred subtype.

## Read older code

Python 3.10–3.11 spells the same relationship with `TypeVar`. A generic class uses `class Stack(Generic[T])` with `Generic` imported from `typing`.

```python
from collections.abc import Sequence
from typing import TypeVar

T = TypeVar("T")

def first_item(collection: Sequence[T]) -> T:
    return collection[0]

print(first_item([7]))
```

```text
7
```

For unrelated input and output shapes, see [[Python_Overload|overload signatures]].

[[00_Python_Typing_Index|Python typing index and course sources]]
