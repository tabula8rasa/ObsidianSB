---
title: "Pytest Command Line"
aliases:
  - "Pytest CLI"
  - "Pytest Test Selection"
tags:
  - python
  - testing
  - pytest
---

# Pytest Command Line

Use a **node ID** to rerun one exact collected case. Use `-k` for names and `-m` for markers. Start with the example in [[Pytest_Basics|Pytest Basics]].

```bash
python -m pytest --collect-only -q
python -m pytest tests/test_prices.py::test_empty_order -vv
python -m pytest -k "price and not empty"
python -m pytest -m "integration and not slow"
```

The second command runs one function. The marker expression selects only cases registered and marked as integration tests that lack the slow marker.

## Diagnose a run

| Add these options | Result |
|---|---|
| `-x` or `--maxfail=3` | Stop after one or three failures |
| `--lf` or `--ff` | Rerun previous failures only or run them first |
| `-ra --tb=short` | Show extra outcomes with shorter tracebacks |
| `-s` or `--capture=tee-sys` | Disable capture or mirror Python output while capturing |
| `--log-cli-level=INFO` | Show logs as tests execute |
| `--fixtures -q` or `--setup-show` | List available fixtures or trace setup and teardown |
| `--durations=10` | Find slow tests and setup phases |
| `--pdb` | Enter the debugger on failure |
| `--fixtures-per-test` | Identify the dependencies of each case |
| `--markers` | List registered marker names and descriptions |
| `--showlocals` | Inspect local values in tracebacks, which may include sensitive data |
| `--doctest-modules` | Collect executable examples from Python docstrings |
| `--junitxml=report.xml` | Produce a machine-readable report |

An exit status of `1` means tests failed. Status `5` means no cases were collected. Inspect the selection and [[Pytest_Configuration|discovery rules]] first.

## Measure branch coverage

Replace `myapp` with the importable package under test.

```bash
python -m pip install pytest-cov
python -m pytest --cov=myapp --cov-branch --cov-report=term-missing
python -m pytest --cov=myapp --cov-report=html --cov-fail-under=80
```

The first report identifies uncovered lines and branches. The second applies an example project threshold. A covered line can still contain a defect if no assertion checks its effect.

## Run independent cases in parallel

```bash
python -m pip install pytest-xdist
python -m pytest -n auto
python -m pytest -n 4 --dist loadscope
```

Each worker process collects the same ordered cases and owns its own session fixtures. Use `worker_id` for separate test schemas or files. `loadscope` groups functions by module and methods by class. `loadfile` keeps whole files together. Compare against `-n 0` to diagnose shared state.

[pytest-cov options](https://pytest-cov.readthedocs.io/en/latest/) · [pytest-xdist distribution](https://pytest-xdist.readthedocs.io/en/stable/)

[[00_Pytest_Index|Pytest reference]]
