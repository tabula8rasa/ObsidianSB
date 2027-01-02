---
title: "How Python Imports a Module"
aliases:
  - "sys.modules"
  - "Import Cache"
tags:
  - python
  - cpython
  - imports
---

# How Python Imports a Module

An **import** locates or reuses a module and binds a name in the current scope. Repeating the import normally reuses the object cached under its full name in `sys.modules`.

```python
import sys
import pathlib as paths
from pathlib import Path
import pathlib

print(paths is sys.modules["pathlib"])
print(paths is pathlib)
print(Path is paths.Path)
```

```text
True
True
True
```

`as paths` creates a local alias. `from pathlib import Path` binds the class directly. A later rebinding of `pathlib.Path` would leave the earlier local binding intact.

## Follow a cache miss

1. Python checks `sys.modules`. An entry containing `None` blocks the import.
2. [[Python_Finders_And_Loaders|Finders]] try to supply a specification for the requested name.
3. Import machinery creates the module, initializes its metadata and normally caches it **before executing the body**.
4. The loader executes the module. On failure the failing entry is normally removed. Dependencies imported successfully can remain cached.
5. The import statement binds names according to its form.

Early registration explains why a circular import can encounter a partially initialized module. If `a` imports `b` before defining `answer`, then `from a import answer` in `b` can fail. Move shared definitions to a third module or defer the lookup until both have initialized.

## When the wrong file wins

```python
import sys
import pathlib

print(pathlib.__spec__.origin)
print(sys.path[:3])
```

Check the origin in the failing process. A local file can shadow an installed package. Reordering paths after a successful import usually leaves the cached object in place. Reproduce in a fresh interpreter before changing search paths.

See [[Python_Package_Imports|package paths and relative imports]], [[Python_Import_Experiments|the import lab]] and the [import reference](https://docs.python.org/3/reference/import.html).

[[00_Python_Index|Python index]]
