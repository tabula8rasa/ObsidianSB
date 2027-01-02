---
title: "Pytest Fixtures"
aliases:
  - "Pytest Fixture Scope"
  - "conftest.py"
tags:
  - python
  - testing
  - pytest
---

# Pytest Fixtures

A **fixture** supplies an object by parameter name. A fixture can request other fixtures, so pytest can prepare dependencies first and release them in reverse order.

## Check one temporary file

```python
import pytest

@pytest.fixture
def report(tmp_path):
    path = tmp_path / "report.csv"
    with path.open("w+", encoding="utf-8") as stream:
        yield stream

@pytest.fixture
def header(report):
    report.write("id,total\n")
    return "id,total"

def test_report(report, header):
    report.seek(0)
    assert report.readline().strip() == header
```

The test and `header` receive the same cached stream. The file closes when pytest resumes the suspended fixture after the test, including when the assertion fails.

## Choose the narrowest useful scope

| Scope | Typical use |
|---|---|
| `function` | Fresh mutable data or transaction per case, the default |
| `class` | State shared by methods of one test class |
| `module` | A read-only dataset used in one file |
| `package` | A service shared across a package |
| `session` | Expensive infrastructure in one pytest worker |

A longer-lived fixture cannot depend on a shorter-lived one. Use `tmp_path_factory` for a session fixture needing a shared directory. A parametrized fixture can be recreated within the same scope as parameters change.

To exercise both file formats throughout a group of tests, declare `@pytest.fixture(params=["csv", "json"], ids=["plain", "structured"])` above a fixture that reads `request.param`. Every dependent test gets one case per format. Use [[Pytest_Parametrization_And_Markers|test parametrization]] when the variation belongs to just one test.

## Locate and release resources

Place shared fixtures in `tests/conftest.py`. Tests below that directory can request them without importing the file. A nearer fixture can override an outer one. Reserve `autouse=True` for effects that should apply to every test in reach.

If setup fails before `yield`, teardown code following that yield cannot run. Wrap acquired resources in context managers or register `request.addfinalizer` immediately after acquisition. Prefer one independently reversible action per fixture.

| Built-in fixture | What to inspect or control |
|---|---|
| `capsys` / `capfd` | Python streams / operating system file descriptors via `readouterr()` |
| `caplog` | Log records and text |
| `monkeypatch` | Attributes, environment, dictionaries and working directory |
| `tmp_path` | A fresh directory represented by a `Path` |
| `request` | Current test metadata, configuration and fixture parameters |

Trace actual ordering with `python -m pytest --setup-show`. See [fixture reference](https://docs.pytest.org/en/stable/reference/fixtures.html) and [[Pytest_Database_Testing|database fixtures]].

[[00_Pytest_Index|Pytest reference]]
