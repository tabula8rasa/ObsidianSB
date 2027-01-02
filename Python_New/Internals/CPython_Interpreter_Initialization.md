---
title: "CPython Interpreter Initialization"
aliases:
  - "Python Startup"
  - "Import Bootstrap"
tags:
  - python
  - cpython
  - imports
---

# CPython Interpreter Initialization

Before a script runs, CPython prepares runtime state, initializes core objects and installs the machinery for finding modules. Early startup relies on compiled-in and frozen code so it can operate before ordinary file imports work.

## Compare two startup traces

Run these commands in Bash on a trusted installation. `-v` writes the import trace to standard error. `-S` skips automatic `site` initialization.

```bash
python3 -S -v -c 'print("script")' 2>&1 | head -n 35
python3 -v -c 'print("script")' 2>&1 | grep -E 'site|\.pth|distutils|cleanup' | head -n 24
```

The original Linux CPython 3.14.10 trace included `distutils-precedence.pth` and `_distutils_hack`. They came from installed packaging tools. A clean environment can omit both.

## Read the trace in phases

| Phase | What becomes available |
|---|---|
| Native entry | `Py_BytesMain` processes launch configuration on the original Linux build |
| Core initialization | Interpreter and thread state, built-in types, the module registry, `sys` and `builtins` |
| Import bootstrap | Frozen `_frozen_importlib` and low-level `_imp` cooperate to install import machinery |
| External imports | Path-based finders, loaders, encodings and configured search paths |
| Environment setup | Normally `site` handles site directories and eligible `.pth` files |
| User program | The entry point executes in the `__main__` namespace |

This is a dependency map. A successful import log entry can follow the entries for its dependencies because the module is registered before its body finishes. Shutdown lines such as `cleanup` and `destroy` describe reference removal and teardown. They do not identify files being deleted.

## Check the first modules

```python
import sys

for name in ("sys", "builtins", "_frozen_importlib"):
    print(name, sys.modules[name].__spec__.origin)
```

```text
sys built-in
builtins built-in
_frozen_importlib frozen
```

Continue to [[Python_Module_Object|module namespaces]] or [[Python_Finders_And_Loaders|finder selection]].

Sources for the original build include [pylifecycle.c](https://github.com/python/cpython/blob/v3.14.10/Python/pylifecycle.c), [import.c](https://github.com/python/cpython/blob/v3.14.10/Python/import.c), [frozen.c](https://github.com/python/cpython/blob/v3.14.10/Python/frozen.c) and [site](https://docs.python.org/3.14/library/site.html).

[[00_Python_Index|Python index]]
