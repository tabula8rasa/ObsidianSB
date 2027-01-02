---
title: "Pytest Mocking"
aliases:
  - "Pytest Monkeypatch"
  - "Mock and Spy"
tags:
  - python
  - testing
  - pytest
---

# Pytest Mocking

Replace an external dependency **where the code looks it up**. Keep the behavior under test real and check the visible outcome first.

## Simulate a timeout and a retry

This example uses the standard library. Save it as `test_retry.py`.

```python
from unittest.mock import Mock, call

def fetch_order(client, order_id):
    try:
        return client.get(order_id)
    except TimeoutError:
        return client.get(order_id)

def test_retry():
    client = Mock(spec=["get"])
    client.get.side_effect = [TimeoutError(), {"id": 7}]
    assert fetch_order(client, 7) == {"id": 7}
    assert client.get.call_args_list == [call(7), call(7)]
```

The first call raises. The second returns the order. The call history matters because the retry count is part of the contract.

## Patch the right name

If `orders.py` executes `from gateway import send`, patch `orders.send`. If it executes `import gateway` and calls `gateway.send`, patch that attribute on the referenced module. With pytest-mock, `mocker.patch("orders.send", autospec=True)` checks the signature and restores the original after the test.

| Tool | When to use it |
|---|---|
| `monkeypatch.setenv("REGION", "eu")` | Change an environment variable for one test |
| `monkeypatch.setattr(module, "now", clock)` | Supply deterministic time |
| `Mock(return_value=42)` | Supply a stub answer |
| `mocker.spy(service, "save")` | Record calls while keeping real behavior |
| `AsyncMock` with `assert_awaited_once_with(...)` | Verify an awaited dependency |
| In-memory fake | Exercise state across several operations |

## Check just the interaction that matters

| Assertion | What it proves |
|---|---|
| `send.assert_not_called()` | No attempt reached this dependency |
| `send.assert_called_with(7)` | The last call used order 7 |
| `send.assert_called_once_with(7)` | Exactly one call occurred, with order 7 |
| `send.assert_any_call(7)` | At least one call used 7 |
| `send.assert_has_calls([call(7), call(8)], any_order=True)` | Both calls occurred, possibly alongside other calls |
| `send.call_args_list == [call(7), call(8)]` | As an assertion, checks the entire ordered history |

Use `spec_set` to reject reads and writes of unknown attributes. `reset_mock()` clears recorded calls while retaining configured answers and side effects by default.

A dummy only fills an unused argument. A fake implements a small working model. For example, [[FastAPI_Dependency_Overrides|a task repository fake]] can show whether validation prevented an insert. Use a real database for isolation and constraints.

[unittest.mock](https://docs.python.org/3/library/unittest.mock.html) · [pytest-mock](https://pytest-mock.readthedocs.io/en/latest/)

[[00_Pytest_Index|Pytest reference]]
