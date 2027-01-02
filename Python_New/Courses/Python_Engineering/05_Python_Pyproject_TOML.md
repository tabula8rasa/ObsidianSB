---
title: "05 — Project Metadata in pyproject.toml"
aliases:
  - "pyproject.toml"
  - "Python project metadata"
tags:
  - python
  - python-engineering
  - pyproject
  - packaging
  - toml
---

# 05 — Project Metadata in pyproject.toml

Install a project whose distribution, import package and terminal command have different names. The installer reads the metadata and creates a launcher for a function in the package.

## 1. Create the domain encoder

```bash
mkdir -p "$LAB/05/src/domain_tool" "$LAB/05/tests"
cd "$LAB/05"
echo 'Convert a domain name into an ASCII label.' > README.md
python3 -m venv "$LAB/env05"
```

Save each code block under the indicated path. The `src` layout keeps the package outside the directory Python searches by default when running from the project root.

### `src/domain_tool/__init__.py`

```python
import idna

def encode_domain(value: str) -> str:
    return idna.encode(value).decode("ascii")
```

### `src/domain_tool/cli.py`

```python
import argparse
from domain_tool import encode_domain

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("domain")
    parser.add_argument("--color", action="store_true")
    args = parser.parse_args()

    result = encode_domain(args.domain)

    if args.color:
        try:
            from colorama import Fore, Style
        except ImportError:
            parser.error("Install the pretty extra to use --color")

        result = Fore.GREEN + result + Style.RESET_ALL

    print(result)
    return 0
```

### `tests/test_domain.py`

```python
from domain_tool import encode_domain

def test_encode_domain():
    assert encode_domain("пример.рф") == "xn--e1afmkfd.xn--p1ai"
```

### `pyproject.toml`

```toml
[build-system]
requires = ["setuptools>=77.0.3"]
build-backend = "setuptools.build_meta"

[project]
name = "course-domain-tool"
version = "0.1.0"
description = "A small course project for encoding domain names"
readme = "README.md"
requires-python = ">=3.11"
authors = [{ name = "Course example" }]
keywords = ["idna", "domain"]
classifiers = ["Programming Language :: Python :: 3"]
dependencies = ["idna>=3.10,<4"]

[project.optional-dependencies]
pretty = ["colorama>=0.4.6,<1"]

[project.scripts]
domain-encode = "domain_tool.cli:main"

[dependency-groups]
test = ["pytest>=8,<9"]
lint = ["ruff>=0.8,<1"]
dev = [{ include-group = "test" }, { include-group = "lint" }]

[tool.setuptools.packages.find]
where = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q"

[tool.ruff]
line-length = 88
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F"]
```

## 2. Trace the metadata

The build frontend installs setuptools in a temporary build environment. Setuptools discovers `domain_tool` under `src` and records the entry point. pip installs `idna` as a runtime dependency. The `pretty` extra adds Colorama only when selected.

```bash
"$LAB/env05/bin/python" -m pip install .
"$LAB/env05/bin/domain-encode" пример.рф
"$LAB/env05/bin/python" - <<'PY'
from importlib.metadata import distribution
import domain_tool

dist = distribution("course-domain-tool")
print(domain_tool.__file__, dist.version)
print(dist.requires)
print(dist.read_text("entry_points.txt"))
PY
```

Expect `xn--e1afmkfd.xn--p1ai`, version `0.1.0` and an entry mapping `domain-encode` to `domain_tool.cli:main`. The `dev` group stays local to the project.

## Practice

Run the command with `--color` before and after installing the extra.

```bash
"$LAB/env05/bin/domain-encode" пример.рф --color
"$LAB/env05/bin/python" -m pip install '.[pretty]'
"$LAB/env05/bin/domain-encode" пример.рф --color
```

In the clean environment the first call asks for the extra. The second succeeds. Find the declaration responsible for this difference using the [[Python_Pyproject_TOML|section guide]].

[[00_Python_Engineering_Index|Course index]] · [[04_Python_Dependency_Resolution_And_Locks|Previous · Dependency Resolution and Locks]] · [[06_Python_Build_And_Publish|Next · Building and Checking Distributions]]

> [!note]- Sources and further reading
> - [Writing your pyproject.toml — Python Packaging User Guide](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)
> - [pyproject.toml specification](https://packaging.python.org/en/latest/specifications/pyproject-toml/)
> - [PEP 517 — Build backend interface](https://peps.python.org/pep-0517/)
> - [PEP 518 — Build system requirements](https://peps.python.org/pep-0518/)
> - [PEP 621 — Project metadata](https://peps.python.org/pep-0621/)
> - [Dependency Groups — PEP 735](https://packaging.python.org/en/latest/specifications/dependency-groups/)
> - [Setuptools configuration using pyproject.toml](https://setuptools.pypa.io/en/latest/userguide/pyproject_config.html)
> - [Core Metadata](https://packaging.python.org/en/latest/specifications/core-metadata/)
> - [Entry points specification](https://packaging.python.org/en/latest/specifications/entry-points/)
> - [pip — Dependency Groups](https://pip.pypa.io/en/stable/user_guide/#dependency-groups)
> - [tomllib](https://docs.python.org/3.12/library/tomllib.html)
