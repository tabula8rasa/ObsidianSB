---
title: "Python Finders and Loaders"
aliases:
  - "ModuleSpec"
  - "sys.meta_path"
tags:
  - python
  - cpython
  - imports
---

# Python Finders and Loaders

A **finder** answers where a module can come from. Its `ModuleSpec` describes how the **loader** can create or populate the module. One object can implement both roles.

## Inspect available sources

```python
import sys
from importlib.util import find_spec

for finder in sys.meta_path:
    print(getattr(finder, "__name__", type(finder).__name__))

for name in ("sys", "os", "pathlib", "math"):
    spec = find_spec(name)
    if spec is not None:
        print(name, spec.origin, spec.loader)
```

On the original CPython 3.14.10 system, `sys` was built in and `os` was frozen. An extension such as `math` can originate in a shared library. A frozen module can still have a `__file__` pointing to available source.

## Why two searches can disagree

```python
import os
from importlib.machinery import PathFinder

print(os.__spec__.origin)
on_disk = PathFinder.find_spec("os")
print(on_disk.origin if on_disk else None)
```

A typical result on the original installation follows.

```text
frozen
/usr/lib/python3.14/os.py
```

The first value describes the loaded module. The second asks the path-based finder directly, bypassing earlier meta path finders. `importlib.util.find_spec` can reuse an existing specification, and looking up a dotted name can import its parent.

## Follow a filesystem lookup

1. `sys.meta_path` orders top-level finders. Typical CPython defaults include `BuiltinImporter`, `FrozenImporter` and `PathFinder`.
2. `PathFinder` examines `sys.path` for a top-level name or the parent package's `__path__` for a child.
3. `sys.path_hooks` can turn a path entry into a finder for a directory or ZIP archive. `sys.path_importer_cache` remembers this result.
4. A suitable loader executes the module. The module object itself lives in `sys.modules`.

When files appear during a running process, `importlib.invalidate_caches()` asks participating finders to refresh. It does not reload an existing module.

Try [[Python_Import_Experiments|separating discovery from execution]]. See [importlib](https://docs.python.org/3/library/importlib.html), [bootstrap](https://github.com/python/cpython/blob/v3.14.10/Lib/importlib/_bootstrap.py) and [external import machinery](https://github.com/python/cpython/blob/v3.14.10/Lib/importlib/_bootstrap_external.py).

[[00_Python_Index|Python index]]
