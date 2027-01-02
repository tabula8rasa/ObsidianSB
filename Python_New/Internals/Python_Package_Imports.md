---
title: "Python Package Imports"
aliases:
  - "Relative Imports"
  - "Namespace Packages"
tags:
  - python
  - cpython
  - imports
---

# Python Package Imports

A **package** is a module with a `__path__` used to search for children. Relative imports use the current module's package context. A file's position on disk alone cannot supply that context.

## Run a module inside its package

Use a disposable Bash directory with Python 3 available.

```bash
lab=$(mktemp -d)
cd "$lab" || exit 1
mkdir acme_demo
touch acme_demo/__init__.py
echo 'answer = 42' > acme_demo/helper.py
printf '%s\n' 'from .helper import answer' 'print(__name__, __package__, answer)' > acme_demo/main.py
python3 -m acme_demo.main
```

```text
__main__ acme_demo 42
```

Running `python3 acme_demo/main.py` directly usually fails at the relative import because the script lacks a known parent. With `-m`, Python finds `acme_demo` from the project root, then searches `acme_demo.__path__` for `main` and `helper`.

| Import inside `acme_demo.main` | Name bound locally |
|---|---|
| `import acme_demo.helper` | `acme_demo` |
| `import acme_demo.helper as helper` | `helper` |
| `from .helper import answer` | `answer` |

## Why a package can span directories

A regular package normally has an `__init__.py`. A namespace package can combine portions from multiple search locations without that file. Inspect `list(package.__path__)` when a child appears to come from an unexpected directory. A regular package found during the search can take precedence over accumulated namespace portions.

For launch diagnostics see [[01_Python_Files_And_Modules|the execution lab]]. For lookup order see [[Python_Finders_And_Loaders|path-based finders]] and [namespace packages](https://docs.python.org/3/reference/import.html#namespace-packages).

[[00_Python_Index|Python index]]
