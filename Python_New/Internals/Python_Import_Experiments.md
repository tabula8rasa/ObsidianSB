---
title: "Python Import Experiments"
aliases:
  - "Import Lab"
  - "Loader Experiment"
tags:
  - python
  - cpython
  - imports
---

# Python Import Experiments

Separate discovery, creation, execution and name binding by loading one temporary source file in stages. Run each experiment in a fresh Python process.

## 1. Predict when the function appears

```python
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as root:
    path = Path(root) / "helper.py"
    path.write_text("def apply(x): return x + 1\n", encoding="utf-8")
    name = "_lab_helper_42"
    assert name not in sys.modules
    spec = spec_from_file_location(name, path)
    module = module_from_spec(spec)
    print(hasattr(module, "apply"), name in sys.modules)
    sys.modules[name] = module
    try:
        spec.loader.exec_module(module)
        print(hasattr(module, "apply"), "apply" in globals())
        from _lab_helper_42 import apply
        print(apply(41), apply is module.apply)
    finally:
        del sys.modules[name]
```

```text
False False
True False
42 True
```

The explicit path supplies the source. Creation gives the module metadata. Execution defines the function in its own dictionary. Only the final import binds `apply` here. The cleanup removes the experimental cache entry, but local names still refer to the objects.

## 2. Put two files under the same name

```python
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

with TemporaryDirectory() as a, TemporaryDirectory() as b:
    for root, value in [(a, "first"), (b, "second")]:
        Path(root, "_lab_choice.py").write_text(
            f"value = {value!r}\n", encoding="utf-8"
        )
    assert "_lab_choice" not in sys.modules
    sys.path[:0] = [a, b]
    try:
        import _lab_choice as one
        sys.path[:2] = [b, a]
        import _lab_choice as two
        print(one.value, two.value, one is two)
    finally:
        del sys.path[:2]
        sys.modules.pop("_lab_choice", None)
```

```text
first first True
```

Try starting with `[b, a]` in a new process. Both values become `second`. The first lookup follows path order, and the second hits [[Python_Import_System|the module cache]].

These are controlled experiments. Manual cache edits can produce multiple live module objects under one logical name. For ordinary application code use normal imports. See [[Python_Module_Object|a module without a file]] and the [importlib recipe](https://docs.python.org/3/library/importlib.html#importing-a-source-file-directly).

[[00_Python_Index|Python index]]
