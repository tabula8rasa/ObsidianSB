---
title: "Static Type Checking with mypy"
aliases:
  - "mypy"
  - "Python Static Type Checking"
tags:
  - python
  - typing
  - mypy
---

# Static Type Checking with mypy

Run **mypy** against a file or package to catch calls that conflict with annotations. Use a project virtual environment with the dependencies your code imports.

## 1. Reproduce an error

Save this deliberately incorrect call in `users.py` in a practice directory.

```python
def labels(tags: list[str]) -> str:
    return ", ".join(tags)

print(labels("admin"))
```

```bash
python -m pip install mypy
python -m mypy users.py
```

Look for a diagnostic like the following. Exact formatting varies by version.

```text
users.py:4: error: Argument 1 to "labels" has incompatible type "str"; expected "list[str]"  [arg-type]
```

The function promises a list of strings. Passing a single string would join its characters. Change the last line to `print(labels(["admin"]))` and rerun the check.

```text
Success: no issues found in 1 source file
```

## 2. Check a larger project

Add the following settings to the existing `[tool.mypy]` section of `pyproject.toml` or create the section if missing. Set `python_version` to the minimum Python version the project supports.

```toml
[tool.mypy]
python_version = "3.12"
check_untyped_defs = true
warn_unused_ignores = true
```

Run `python -m mypy src` for a project with a `src` directory, or `python -m mypy -p orders` for an importable package named `orders`. Use the same command and checker version in continuous integration.

## 3. Tighten checks gradually

- `check_untyped_defs` checks function bodies even when their arguments lack annotations. Untyped parameters still behave as `Any`.
- Add `disallow_untyped_defs = true` once the checked modules have annotations. Use `--strict` to explore additional checks.
- For missing third-party types, look for type stubs or typed package releases before ignoring diagnostics. Review [[MonkeyType|inferred annotations]] against intended behavior.

Passing this check cannot establish correct runtime behavior. Keep tests for calculations and input validation.

## Sources

[mypy documentation](https://mypy.readthedocs.io/), [configuration](https://mypy.readthedocs.io/en/stable/config_file.html), [command line](https://mypy.readthedocs.io/en/latest/command_line.html) and [frequently asked questions](https://mypy.readthedocs.io/en/latest/faq.html).

[[00_Python_Typing_Index|Python typing index and course sources]]
