---
title: "Reading pyproject.toml"
aliases: []
tags:
  - python
  - packaging
  - pyproject
  - toml
---

# Reading pyproject.toml

Read `pyproject.toml` by identifying the consumer of each section. Build requirements install into a build environment. Runtime requirements become distribution metadata.

```toml
[build-system]
requires = ["setuptools>=77.0.3"]
build-backend = "setuptools.build_meta"

[project]
name = "course-domain-tool"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["idna>=3.10,<4"]

[project.optional-dependencies]
pretty = ["colorama>=0.4.6,<1"]

[project.scripts]
domain-encode = "domain_tool.cli:main"

[dependency-groups]
test = ["pytest>=8,<9"]

[tool.setuptools.packages.find]
where = ["src"]
```

## Decide where a package belongs

- Needed to import or execute the base package → `dependencies` inside `[project]`.
- Needed only for an optional user feature → an extra, selected with `pip install '.[pretty]'`.
- Needed only to develop or test → a local dependency group.
- Needed by the build backend → `[build-system].requires`.

The installer creates `domain-encode` from the script mapping. The backend must include `domain_tool/cli.py` for the command to work.

## Inspect without installing

```python
import tomllib

with open("pyproject.toml", "rb") as source:
    project = tomllib.load(source)["project"]
print(project["dependencies"])
```

Python 3.11+ prints `['idna>=3.10,<4']`. Successful parsing checks TOML syntax. Build and install a [[Python_Wheel_And_Sdist|wheel]] to validate package discovery.

Practice in [[05_Python_Pyproject_TOML|Project Metadata in pyproject.toml]].

[[00_Python_Index|Python index]]
