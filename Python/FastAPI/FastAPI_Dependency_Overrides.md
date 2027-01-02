---
title: "FastAPI Dependency Overrides"
aliases:
  - "FastAPI Test Dependencies"
  - "dependency_overrides"
tags:
  - python
  - fastapi
  - testing
  - pytest
---

# FastAPI Dependency Overrides

Use `app.dependency_overrides[original] = replacement` to change what a route receives during a test. The key must be the same callable passed to `Depends`.

## Start with the rule

Use `tasks.py`, `storage.py` and `api.py` from [[FastAPI_Onion_Architecture|the task creation example]]. Install pytest, pytest-asyncio and the FastAPI test client dependencies. Put both blocks in `test_tasks.py`.

```python
import pytest
from tasks import TaskService

class FakeTasks:
    def __init__(self):
        self.names = []

    async def add_one(self, name):
        self.names.append(name)
        return len(self.names)

@pytest.mark.asyncio
async def test_trim():
    repo = FakeTasks()
    task_id = await TaskService(repo).add_task("  Ship  ")
    assert task_id == 1
    assert repo.names == ["Ship"]
```

The service test has no HTTP request. It verifies normalization by checking what actually reached the repository.

## Test the route and restore the override

```python
from contextlib import asynccontextmanager
from unittest.mock import patch
from fastapi.testclient import TestClient
from api import app, get_task_service

def test_create_task():
    repo = FakeTasks()

    @asynccontextmanager
    async def open_fake():
        yield TaskService(repo)

    with patch.dict(app.dependency_overrides, {get_task_service: lambda: open_fake}):
        with TestClient(app) as client:
            ok = client.post("/tasks", json={"name": "Ship"})
            assert ok.status_code == 201
            assert ok.json() == {"id": 1}
            bad = client.post("/tasks", json={"name": " x "})
            assert bad.status_code == 422
            assert bad.json()["detail"] == "Task name is too short"
            assert repo.names == ["Ship"]
```

```bash
python -m pytest -q test_tasks.py
```

Expect two passing tests. The replacement returns an async context manager factory because that is what the original provider returns. `patch.dict` restores existing overrides even on failure. Avoid concurrent tests mutating the same application dictionary.

The fake cannot verify constraints, commits or driver behavior. Add a separate [[Pytest_Database_Testing|database integration test]] for those.

[FastAPI testing dependencies](https://fastapi.tiangolo.com/advanced/testing-dependencies/)

[[00_Python_Index|Python index]]
