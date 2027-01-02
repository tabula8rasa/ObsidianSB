---
title: "Python Dataclasses"
aliases:
  - "Data Classes"
  - "Python dataclass"
tags:
  - python
  - dataclass
  - oop
  - typing
  - backend
---

# Python Dataclasses

Use `@dataclass` when a class mainly stores named fields. Python derives an initializer, a printable representation and value equality from the field declarations.

```python
from dataclasses import dataclass

@dataclass
class User:
    name: str
    active: bool = True

user = User("Ivan")
print(user)
print(user == User("Ivan", True))
```

```text
User(name='Ivan', active=True)
True
```

The generated `__init__` accepts `name` followed by `active`. The default fills the omitted argument. The generated `__eq__` compares fields in order for instances of the same class. Python accepts `User(42)` at runtime because annotations alone do not validate input.

## Choose options for a data transfer object

When a data transfer object (DTO) carries several strings between layers, named arguments make it harder to swap them. This Python 3.10+ example also prevents ordinary reassignment after construction.

```python
from dataclasses import dataclass, field

@dataclass(frozen=True, kw_only=True, slots=True)
class CreateUserDTO:
    username: str
    email: str
    password: str = field(repr=False)

dto = CreateUserDTO(
    username="admin", email="admin@example.com", password="demo"
)
print(dto)
```

```text
CreateUserDTO(username='admin', email='admin@example.com')
```

`repr=False` only hides the password in the generated representation. It remains available as an attribute and appears in `asdict(dto)`.

## Pick the behavior you need

| Option | Effect |
| --- | --- |
| `init=False` or `repr=False` on the class | Skip the corresponding generated method |
| `kw_only=True` | Require field names in calls to the generated initializer |
| `slots=True` | Generate slots for fields, often reducing memory for many instances |
| `weakref_slot=True` | Add a [[Python_Weak_References\|weak reference]] slot with `slots=True` in Python 3.11+ |
| `match_args=False` | Skip generation of `__match_args__` for positional class patterns |

For slotted classes that need a non-owning reference, see [[Python_Weak_References|weak references]]. Keyword-only fields are excluded from generated positional pattern matching. A base class with an instance dictionary can still give a slotted subclass a dictionary.

## Related tasks

- [[Python_Dataclass_Fields|Give each instance a separate list and control field visibility]]
- [[Python_Dataclass_Initialization|Validate inputs and compute derived fields]]
- [[Python_Dataclass_Equality_And_Hashing|Choose equality, ordering and hash behavior]]
- [[Python_Dataclass_Utilities|Copy, inspect or export a record]]

Choose [[Python_TypedDict|TypedDict]] when the value must remain a dictionary. For untrusted data, validate it at the boundary before relying on field types.

[[00_Python_Index|Python index]]
