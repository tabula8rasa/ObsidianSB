---
title: "Pytest Async Testing"
aliases:
  - "pytest-asyncio"
  - "Pytest Event Loop Scope"
tags:
  - python
  - testing
  - pytest
  - asyncio
---

# Pytest Async Testing

Use **pytest-asyncio** to run coroutine tests inside an event loop. Match the loop used to create a loop-bound client to the loop that uses and closes it.

## Test an asynchronous fixture

Install `pytest-asyncio` in the project environment. Save `test_queue.py` and run `python -m pytest -q test_queue.py`.

```python
import asyncio
import pytest
import pytest_asyncio

@pytest_asyncio.fixture
async def inbox():
    queue = asyncio.Queue()
    await queue.put("ready")
    yield queue
    assert queue.empty()

@pytest.mark.asyncio
async def test_receive(inbox):
    assert await asyncio.wait_for(inbox.get(), timeout=1) == "ready"
```

Expect one passing test. Remove the read and the teardown assertion reports an unconsumed message. Real clients can use `async with` around `yield` for cleanup.

## Separate cache lifetime from loop lifetime

- **Fixture scope** controls how long pytest reuses a fixture value.
- **Loop scope** controls which event loop executes async setup, use and teardown. A fixture's loop must live at least as long as its cache scope.
- For a module-wide client, plugin versions supporting `loop_scope` allow `@pytest_asyncio.fixture(scope="module", loop_scope="module")` and `@pytest.mark.asyncio(loop_scope="module")` on tests that use it.

An error about a different or closed loop is a cue to inspect both scopes. A session-wide connection pool shared across function-level loops is a typical cause.

## Choose collection rules

Under `[tool.pytest.ini_options]`, `asyncio_mode = "strict"` uses explicit asyncio markers and decorators. This helps projects running several async frameworks. In `"auto"` mode the plugin can take ownership of async tests and fixtures automatically. For the example, a function-level fixture loop is sufficient.

In pytest-asyncio versions supporting `asyncio_default_fixture_loop_scope`, setting it explicitly to `"function"` makes this example independent of changing defaults. Choose a wider explicit scope for longer-lived clients.

Async test functions still run sequentially by default. To exercise a race, coordinate concurrent tasks inside one case and await their completion.

See [pytest-asyncio documentation](https://pytest-asyncio.readthedocs.io/en/stable/) and [[Pytest_Fixtures|fixture lifetimes]].

[[00_Pytest_Index|Pytest reference]]
