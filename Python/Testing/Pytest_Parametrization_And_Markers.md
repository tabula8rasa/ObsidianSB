---
title: "Pytest Parametrization and Markers"
aliases:
  - "Pytest Parametrize"
  - "Pytest Markers"
tags:
  - python
  - testing
  - pytest
---

# Pytest Parametrization and Markers

Use `parametrize` to turn one rule into separately reported cases. Use a marker to select cases or declare how pytest should handle them.

## Name each boundary

Save this in `test_limit.py`.

```python
import pytest

@pytest.mark.parametrize(
    "amount, allowed",
    [
        pytest.param(0, False, id="zero"),
        pytest.param(100, True, id="exact"),
        pytest.param(101, False, id="above"),
    ],
)
def test_limit(amount, allowed):
    assert (0 < amount <= 100) is allowed
```

```bash
python -m pytest -q test_limit.py
python -m pytest -q "test_limit.py::test_limit[exact]"
```

Expect three passes and then one pass. Stacking two decorators produces every combination. Use rows instead when the inputs are paired. Mutable parameter objects are passed directly, so avoid reusing a list that a test modifies.

## Choose a marker

| Situation | Mechanism |
|---|---|
| Select database cases | Register `integration` in [[Pytest_Configuration\|configuration]], use `@pytest.mark.integration` and `-m integration` |
| Platform lacks a feature | `@pytest.mark.skipif(condition, reason="requires Linux")` |
| Optional package is unavailable | `pytest.importorskip("pandas")` |
| Known bug still reproduces | `@pytest.mark.xfail(strict=True, raises=ValueError, reason="issue 42")` |
| Setup depends on the input | `@pytest.mark.parametrize("db", ["small"], indirect=True)` with a `db` fixture reading `request.param` |

A skip leaves the test body unexecuted. An expected failure normally runs it. With `strict=True`, an unexpected pass fails the suite so the marker gets reviewed. Restricting `raises` exposes unrelated failures.

See [pytest parametrization](https://docs.pytest.org/en/stable/how-to/parametrize.html) and [[Pytest_Fixtures|fixture scope]].

[[00_Pytest_Index|Pytest reference]]
