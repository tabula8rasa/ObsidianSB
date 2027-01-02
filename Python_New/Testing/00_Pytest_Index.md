---
title: "Pytest Practical Reference"
aliases:
  - "Pytest"
  - "Pytest Cheat Sheet"
  - "Pytest — Practical Reference"
tags:
  - python
  - testing
  - pytest
  - data-engineering
---

# Pytest Practical Reference

Choose a note by the behavior you need to verify. A pytest run collects individual cases, prepares their fixtures, calls each test, tears resources down and reports the results.

## Run and diagnose

1. [[Pytest_Basics|Write an assertion and check an exception]]
2. [[Pytest_CLI|Select cases, inspect failures and measure coverage]]
3. [[Pytest_Configuration|Fix discovery, imports and plugin configuration]]

## Build repeatable tests

- [[Pytest_Fixtures|Share setup and guarantee cleanup]]
- [[Pytest_Parametrization_And_Markers|Name input cases, select groups and track known failures]]
- [[Pytest_Mocking|Replace external dependencies and inspect calls]]
- [[Pytest_Async_Testing|Match async fixtures to their event loop]]

## Test integrations

- [[FastAPI_Dependency_Overrides|Exercise an HTTP route with a fake repository]]
- [[Pytest_Database_Testing|Isolate PostgreSQL writes across tests]]
- [[Pytest_Data_Pipelines|Verify dataset schema, duplicates and retries]]

## Choose an extension

| Need | Tool |
|---|---|
| Generate and minimize counterexamples | Hypothesis |
| Provide temporary services | Testcontainers |
| Replace HTTPX calls | pytest-httpx |
| Limit hangs or benchmark performance | pytest-timeout or pytest-benchmark |
| Observe code coverage or distribute independent tests | pytest-cov or pytest-xdist |
| Diagnose an intermittent failure | pytest-rerunfailures, followed by investigation of the underlying cause |

Use `python -m pytest --help` in the project's own environment to check plugin options. See the [pytest documentation](https://docs.pytest.org/en/stable/).

[[00_Python_Index|Python index]]
