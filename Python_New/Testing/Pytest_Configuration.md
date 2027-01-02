---
title: "Pytest Configuration"
aliases:
  - "Pytest Imports"
  - "Pytest Hooks"
tags:
  - python
  - testing
  - pytest
---

# Pytest Configuration

Put project-wide discovery and marker rules in a single configuration file. If a test is missing, check the selected file and collected node IDs before changing import paths.

## A pyproject.toml example

```toml
[tool.pytest.ini_options]
minversion = "8.0"
testpaths = ["tests"]
python_files = ["test_*.py", "*_test.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
addopts = "-ra --strict-markers --strict-config"
markers = [
    "integration: exercises an external service",
    "slow: expensive case",
    "smoke: critical path",
]
xfail_strict = true
```

Run `python -m pytest --collect-only` from the project root. Inspect the reported `rootdir`, configuration and collected names. `minversion` checks the installed version. It does not install pytest. Avoid defining `__init__` on ordinary test classes.

## Diagnose a missing import

1. Use `python -m pytest -c pyproject.toml` to select a file explicitly. Pytest uses one configuration file. A nearby `pytest.ini` can otherwise take precedence.
2. For a packaged `src/` project, install it in the active environment with `python -m pip install -e .`. The root directory governs node IDs and caching. It does not itself add the package to `sys.path`.
3. Compare import modes. `prepend` inserts a directory at the front of `sys.path` and `append` at the end. Test filenames outside packages should be unique in these modes. `--import-mode=importlib` loads test modules without that path change. Put shared helpers in an importable package.

## Add one local command-line option

In the root `conftest.py`, define a hook and a fixture.

```python
import pytest

def pytest_addoption(parser):
    parser.addoption("--region", default="eu")

@pytest.fixture
def region(request):
    return request.config.getoption("--region")
```

A test requesting `region` receives `"eu"` by default or `"us"` with `python -m pytest --region=us`.

| Hook | Use |
|---|---|
| `pytest_generate_tests` | Build parameter sets dynamically |
| `pytest_collection_modifyitems` | Apply markers or filter collected cases |
| `pytest_runtest_makereport` | Inspect individual setup, call and teardown outcomes |
| `pytest_terminal_summary` | Add information to the summary |

Check loaded plugins with `--trace-config`. Use `-p no:NAME` to isolate one plugin or `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` to diagnose automatic third-party loading. See [[Pytest_Fixtures|fixture discovery]] and [[Pytest_CLI|command-line options]].

[[00_Pytest_Index|Pytest reference]]
