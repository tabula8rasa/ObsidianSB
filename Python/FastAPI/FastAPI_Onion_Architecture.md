---
title: "Onion Architecture in FastAPI"
aliases:
  - "FastAPI Onion Architecture"
  - "FastAPI Service and Repository"
tags:
  - python
  - fastapi
  - architecture
  - sqlalchemy
---

# Onion Architecture in FastAPI

In **onion architecture**, the application defines the interface it needs. A FastAPI route calls the application, and an SQLAlchemy adapter implements its storage interface. The task creation rule can run without either framework.

## 1. Give the service one rule

A task name must contain at least three characters after trimming. Save this as `tasks.py`. The service needs only one repository operation.

```python
from typing import Protocol

class Tasks(Protocol):
    async def add_one(self, name: str) -> int: ...

class InvalidName(ValueError):
    pass

class TaskService:
    def __init__(self, repo: Tasks):
        self.repo = repo

    async def add_task(self, name: str) -> int:
        name = name.strip()
        if len(name) < 3:
            raise InvalidName("Task name is too short")
        return await self.repo.add_one(name)
```

## 2. Adapt storage to that interface

Use Python 3.10+, FastAPI, SQLAlchemy 2.0 and `aiosqlite`. Save the following as `storage.py`. The example uses a disposable local file. In an empty practice directory, run `python storage.py` once to create the table.

```python
import asyncio
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class Base(DeclarativeBase):
    pass

class Task(Base):
    __tablename__ = "tasks"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]

engine = create_async_engine("sqlite+aiosqlite:///tasks.db")
sessions = async_sessionmaker(engine)

class SQLTasks:
    def __init__(self, session):
        self.session = session

    async def add_one(self, name):
        task = Task(name=name)
        self.session.add(task)
        await self.session.flush()
        return task.id

async def setup():
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    await engine.dispose()

if __name__ == "__main__":
    asyncio.run(setup())
```

`flush()` makes the generated ID available. The caller decides when the entire operation is ready to commit.

## 3. Wire the request to the service

Save `api.py` beside the two modules. The provider supplies a factory for a transaction context. This keeps dependency overrides simple and completes the commit before returning a successful response.

```python
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel
from storage import SQLTasks, sessions
from tasks import InvalidName, TaskService

app = FastAPI()

class TaskInput(BaseModel):
    name: str

@asynccontextmanager
async def task_service():
    async with sessions.begin() as session:
        yield TaskService(SQLTasks(session))

def get_task_service():
    return task_service

@app.post("/tasks", status_code=201)
async def add_task(data: TaskInput, open_service=Depends(get_task_service)):
    try:
        async with open_service() as service:
            task_id = await service.add_task(data.name)
    except InvalidName as error:
        raise HTTPException(422, detail=str(error)) from error
    return {"id": task_id}
```

With an empty database, a `POST /tasks` body of `{"name": "  Ship  "}` yields `201` and `{"id": 1}`. Storage contains `Ship`. A missing field fails request validation. A supplied `" x "` fails the application rule even when called outside HTTP.

```text
Runtime call       route → TaskService → SQLTasks → database
Source dependency  route → TaskService → Tasks ← SQLTasks (structural match)
```

Keep simple reads direct when a service would merely forward arguments. Use a [[Python_Unit_Of_Work|Unit of Work]] for operations spanning several repositories. Test this example with [[FastAPI_Dependency_Overrides|dependency overrides]].

## Sources

The [original video](https://www.youtube.com/watch?v=8Im74b55vFc) inspired the task scenario. The transaction factory and tests here adapt it for a runnable example.

[Onion architecture](https://jeffreypalermo.com/2008/07/the-onion-architecture-part-1/) · [Repository pattern](https://www.cosmicpython.com/book/chapter_02_repository.html) · [FastAPI dependencies](https://fastapi.tiangolo.com/tutorial/dependencies/) · [Larger applications](https://fastapi.tiangolo.com/tutorial/bigger-applications/)

[[00_Python_Index|Python index]]
