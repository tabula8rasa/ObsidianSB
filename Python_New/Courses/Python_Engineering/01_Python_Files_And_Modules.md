---
title: "01 — Running Python Files and Modules"
aliases:
  - "Python Execution"
  - "Python Imports"
tags:
  - python
  - cpython
  - imports
  - python-engineering
---

# 01 — Running Python Files and Modules

Run the same source file two ways and explain the different import results. In a normal CPython invocation, the launch mode affects both the first search path and the package context.

## 1. Create a package

Use the `LAB` directory from the course index.

```bash
mkdir -p "$LAB/01/acme_demo"
cd "$LAB/01"
touch acme_demo/__init__.py
echo 'answer = 42' > acme_demo/helper.py
cat > acme_demo/main.py <<'PY'
import sys

print(__name__, repr(__package__), sys.path[0])
from . import helper

if __name__ == "__main__":
    print(helper.answer)
PY
```

## 2. Compare the entry points

```bash
python3 acme_demo/main.py
```

Expect `ImportError: attempted relative import with no known parent package`. Direct execution puts the script directory first and leaves the file without a parent package.

```bash
python3 -m acme_demo.main
```

```text
__main__ 'acme_demo' /…/01
42
```

Python finds the package starting at the current directory. Both runs execute as `__main__`. The difference is `__package__`, which lets `.helper` resolve to `acme_demo.helper`.

## 3. Observe the module cache

```bash
python3 - <<'PY'
import acme_demo.helper as first
first.answer = 7
import acme_demo.helper as second
print(first is second, second.answer)
PY
python3 -c 'import acme_demo.main'
```

The first process prints `True 7`. The module object lives in `sys.modules` for that process. The second process executes the top-level diagnostic print and skips the guarded block. A cached `.pyc` file may save compilation work across runs, but it does not preserve the changed value.

## Practice

Predict the result of another `python3 -m acme_demo.main`. It prints `42` again because a new process executes the helper module from its original code.

For a closer look, [[Python_Import_Experiments|separate module creation from execution]].

[[00_Python_Engineering_Index|Course index]] · [[02_Python_Package_Installation|Next · From PyPI to an Import]]
