---
title: "Pytest Basics"
aliases:
  - "Pytest Assertions"
  - "Pytest Discovery"
tags:
  - python
  - testing
  - pytest
---

# Pytest Basics

A pytest test is a function whose assertions describe an observable result. Save the following example in `tests/test_prices.py` and run it from the project root.

```python
import pytest

def unit_price(total, count):
    if count <= 0:
        raise ValueError("count must be positive")
    return total / count

def test_price():
    total, count = 10, 3
    result = unit_price(total, count)
    assert result == pytest.approx(3.3333333)

def test_empty_order():
    with pytest.raises(ValueError, match="count must be positive"):
        unit_price(10, 0)
```

```bash
python -m pip install pytest
python -m pytest -q tests/test_prices.py
```

Expect two passing tests. The first arranges inputs, acts once, then asserts the result. The second limits the exception check to the exact operation that should fail.

## Read a failure

- Change `count <= 0` to `count < 0`. The second test now encounters `ZeroDivisionError`. Catching a broad `Exception` would hide the regression.
- Prefer plain `assert actual == expected` so pytest can show differing fields or elements. Use `pytest.approx` with a tolerance chosen for the problem when rounding matters.
- Use `with pytest.warns(DeprecationWarning, match="old")` around a call expected to issue a warning.

## Choose the boundary

| Test | Observable outcome |
|---|---|
| Unit | One rule handles a boundary condition |
| Integration | Two components work together, such as a mapping and its database |
| Contract | Requests and responses match an agreed schema |
| End-to-end | A user can complete an entire workflow |

A smoke check gives fast feedback on a critical path. A regression test reproduces a previously fixed defect. Either can operate at several levels.

If an intermittent test depends on time, random input, ordering or a remote service, control that dependency. Wait for an observable event instead of guessing a sleep duration.

See [[Pytest_CLI|running one case]] and [[Pytest_Parametrization_And_Markers|running a table of cases]].

[[00_Pytest_Index|Pytest reference]]
