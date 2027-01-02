---
title: "Python Engineering Index"
aliases: []
tags:
  - python
  - python-engineering
  - roadmap
---

# Python Engineering Index

Follow a Python program from its first import to a fresh installation on another machine. Each lab produces something you can inspect, such as a module path, a dependency plan or an installed command.

## Lab setup

Use Bash on Linux with CPython 3.12 or 3.13, `venv` and pip. Use a current pip with `--dry-run` and `--report` support. Labs that install libraries or download interpreters require network access. Later labs introduce uv and Poetry.

Create a new workspace and keep its path for the entire course. If you start a new shell, set `LAB` to the printed path again.

```bash
export LAB="$(mktemp -d)"
echo "$LAB"
```

Run each setup once in a fresh directory. Predict the result before executing each command, then check the files and process state. Lessons 05–07 share the same small project. The capstone has its own setup.

## Follow the labs

1. [[01_Python_Files_And_Modules|Running Python files and modules]] — explain why a relative import succeeds with `-m`.
2. [[02_Python_Package_Installation|From PyPI to an import]] — locate a wheel, installed files and metadata.
3. [[03_Python_Virtual_Environments|Virtual environments]] — run two versions of one package side by side.
4. [[04_Python_Dependency_Resolution_And_Locks|Dependency resolution and locks]] — reproduce a conflict offline.
5. [[05_Python_Pyproject_TOML|Project metadata]] — create the `domain-encode` command.
6. [[06_Python_Build_And_Publish|Building distributions]] — verify the installed command and its data files.
7. [[07_Python_Project_Managers|Project managers]] — compare uv and Poetry using two copies of the same code.
8. [[08_Python_Versions_And_Isolated_Tools|Versions and tools]] — find the interpreter behind a command.
9. [[09_Python_Deployment_And_Distribution|Application delivery]] — choose an artifact and test the recipient's environment.
10. [[10_Python_Capstone_Project|Sales Report CLI]] — build and release a CSV report generator. Use the [[10_Python_Capstone_Project_Exercises|exercise checklist]] before opening the [[10_Python_Capstone_Project_Answers|worked solution]].

## Find a command

- Wrong interpreter or installation → [[Python_Virtual_Environments|inspect the environment]] and [[Python_Pip|check pip]].
- Dependency drift → [[Python_Lock_Files|choose a lock workflow]].
- Missing package data → [[Python_Wheel_And_Sdist|inspect the archives]].
- Offline installation → [[Python_Wheelhouse|prepare a wheelhouse]].

[[00_Python_Index|Python index]]
