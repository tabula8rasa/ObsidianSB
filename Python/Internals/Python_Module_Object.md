---
title: "Python Modules and Namespaces"
aliases:
  - "ModuleType"
  - "Module Globals"
tags:
  - python
  - cpython
  - imports
---

# Python Modules and Namespaces

A **module** is an object with a namespace. A file is one way to supply its contents. A module can also be built entirely in memory.

```python
import sys
from types import ModuleType

helper = ModuleType("demo_helper")
helper.offset = 10
exec("def apply(x): return x + offset", vars(helper))
apply = helper.apply
print(vars(helper) is helper.__dict__)
print(apply.__globals__ is vars(helper))
print("demo_helper" in sys.modules)
helper.offset = 20
print(apply(2))
```

```text
True
True
False
22
```

Only execute trusted code. The fixed string defines `apply` in the module dictionary. The function retains that dictionary even after another namespace binds the same function to `apply`. The later lookup of `offset` sees 20.

## Distinguish three dictionaries

| Expression | What it describes |
|---|---|
| `vars(helper)` | Names stored on this module |
| `globals()` | Global namespace of the executing code |
| `sys.modules` | Registry mapping import names to loaded modules in this interpreter |

For a normal module, `__name__` identifies it and `__spec__` records import metadata. `__file__` can be absent. A package additionally exposes `__path__` for child imports. A manually created module can have `__spec__ = None`.

At module level `locals()` and `globals()` refer to the same mapping. In optimized function scopes on Python 3.13+, `locals()` gives a snapshot. Mutating that snapshot does not assign local variables.

See [[Python_Import_System|what an import binds]], [[Python_Call_Stack_And_Frames|function frames]], [ModuleType](https://docs.python.org/3/library/types.html#types.ModuleType) and [PEP 667](https://peps.python.org/pep-0667/).

[[00_Python_Index|Python index]]
