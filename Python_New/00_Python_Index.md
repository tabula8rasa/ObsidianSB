---
title: "Python Index"
aliases:
  - "Python Knowledge Base"
  - "Python Reference"
tags:
  - python
  - index
---

# Python Index

For a guided project, start with [[00_Python_Engineering_Index|Python Engineering]]. For a specific question, choose a task below. Each link opens an explanation or a worked example.

## Language and types

- [[Python_Decorators|How does a decorator wrap a function?]] · [[Python_Decorator_Typing|Preserve its signature]]
- [[Python_Sentinel|Distinguish an omitted argument from None]]
- [[Python_Mixins|Share behavior between classes and follow super()]]
- [[Python_Dataclasses|Build a dataclass]] · [[Python_Dataclass_Fields|Choose defaults]] · [[Python_Dataclass_Initialization|Validate inputs]] · [[Python_Dataclass_Equality_And_Hashing|Use instances as keys]] · [[Python_Dataclass_Utilities|Copy or export a record]]
- [[00_Python_Typing_Index|Type annotations by task]] · [[Python_Protocol|Define an interface]] · [[Python_Generics|Preserve element types]] · [[Mypy|Check a project]]

## Files and resource lifetimes

- [[Python_Open|Choose a file mode and encoding]] · [[Python_IO_Streams|Understand buffering]] · [[Python_Atomic_File_Writes|Replace a file safely]]
- [[Python_Context_Managers|What does with guarantee?]] · [[Python_Async_Context_Managers|When is async with necessary?]]
- [[Python_Custom_Context_Managers|Write a context manager]] · [[Python_Contextlib|Manage a variable number of resources]]

## Memory and object lifetime

- [[Python_Object_Lifetime|What keeps an object alive?]] · [[Python_Call_Stack_And_Frames|Inspect a call frame]]
- [[CPython_Reference_Counting|Follow a reference count]] · [[CPython_Cyclic_Garbage_Collector|Trace a cycle]] · [[Python_Weak_References|Observe an object without owning it]]
- [[Python_GC_Module|Inspect garbage collection]] · [[CPython_Memory_Reuse|Why is memory usage still high?]] · [[CPython_Pymalloc|Inspect arenas, pools and blocks]]

## Execution and imports

- [[Python_Package_Imports|Fix a relative import]] · [[Python_Import_System|Find out which module was imported]]
- [[Python_Module_Object|Inspect a namespace]] · [[Python_Finders_And_Loaders|Locate a loader]] · [[Python_Import_Experiments|Separate finding, creating and executing a module]]
- Follow a Linux launch through [[CPython_Process_Startup|process creation]], [[CPython_ELF_And_Virtual_Memory|memory mappings]], [[CPython_Interpreter_Initialization|interpreter initialization]] and [[CPython_Bytecode|bytecode execution]].

## Environments and delivery

- [[Python_Version_Management|Choose an interpreter]] · [[Python_Virtual_Environments|Diagnose an environment]] · [[Python_Pip|Check where pip installed a package]]
- [[Python_Dependency_Resolution|Resolve a dependency conflict]] · [[Python_Lock_Files|Reproduce an environment]]
- [[Python_Pyproject_TOML|Configure a project]] · [[Uv|Use uv]] · [[Poetry|Use Poetry]] · [[Python_CLI_Tools|Run an isolated command]]
- [[Python_Wheel_And_Sdist|Inspect a build]] · [[Python_Package_Publishing|Publish a package]] · [[Python_Wheelhouse|Install offline]]
- Deliver an application as a [[Python_Linux_Service|Linux service]], [[Python_Docker_Deployment|container]] or [[PyInstaller|standalone executable]].

## Databases and applications

- [[SQLAlchemy_Result|Choose a result method]] · [[SQLAlchemy_Session_Lifecycle|Track ORM objects]] · [[SQLAlchemy_Transactions|Decide when to flush or commit]]
- [[Alembic_Configuration|Connect Alembic to the models]] · [[Alembic_Migrations|Review a schema change]] · [[Alembic_Commands|Look up a command]]
- [[FastAPI_Onion_Architecture|Trace a request through application layers]] · [[Python_Unit_Of_Work|Share a transaction across repositories]]

## Testing

- [[00_Pytest_Index|Pytest practical reference]] · [[Pytest_CLI|Select and diagnose tests]] · [[Pytest_Fixtures|Control setup and teardown]]
- [[FastAPI_Dependency_Overrides|Replace a FastAPI dependency]] · [[Pytest_Database_Testing|Isolate database changes]] · [[Pytest_Data_Pipelines|Check data transformations]]
