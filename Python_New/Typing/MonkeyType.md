---
title: "Inferring Python Annotations with MonkeyType"
aliases:
  - "MonkeyType"
  - "Runtime Type Tracing"
tags:
  - python
  - typing
  - monkeytype
---

# Inferring Python Annotations with MonkeyType

**MonkeyType** records types seen during real calls and proposes annotations for existing code. Review the proposed signature against inputs the application must support.

## 1. Prepare a small example

Use a temporary directory with an activated virtual environment. Save the function in `orders.py` so the tracing script can import it by module name.

```python
def label(order_id):
    return f"Order {order_id}"
```

Save the caller in `demo.py` alongside `orders.py`.

```python
from orders import label

print(label(7))
```

## 2. Collect and inspect traces

`monkeytype run` executes the supplied script with its usual side effects. Use a controlled test workload.

```bash
python -m pip install MonkeyType mypy
monkeytype run demo.py
monkeytype stub orders
```

```text
Order 7
def label(order_id: int) -> str: ...
```

By default, `monkeytype.sqlite3` in the working directory stores the observations. The `stub` command takes an importable module name without the `.py` extension. If it produces nothing, use `monkeytype list-modules` and check whether the workload actually called the function.

## 3. Decide what belongs in the contract

Only an integer reached `label`. If order IDs can also be strings, add `print(label("A1"))` to the demo, run it again and inspect the new stub. An observed type can also reflect a caller bug. Decide which inputs are valid before applying the suggestion.

> [!warning]
> `monkeytype apply` edits the source file. Keep a clean copy or a version-controlled checkpoint so you can inspect and revert the edits.

```bash
monkeytype apply orders
python -m mypy orders.py demo.py
python demo.py
```

Inspect the diff, check that each intended input still works, and rerun the project tests. Use [[Mypy|mypy]] to check future callers. Tracing can miss branches that the workload never exercises.

## Sources

[MonkeyType documentation](https://monkeytype.readthedocs.io/) and [package information](https://pypi.org/project/MonkeyType/).

[[00_Python_Typing_Index|Python typing index and course sources]]
