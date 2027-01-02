---
title: "08 — Python Versions and Isolated Tools"
aliases:
  - "Python version management"
  - "pyenv, uv python, pipx, uvx"
tags:
  - python
  - python-engineering
  - pyenv
  - uv
  - pipx
  - packaging
---

# 08 — Python Versions and Isolated Tools

Identify the interpreter behind an isolated command. A project interpreter, a tool interpreter and the shell’s default Python may all differ.

## 1. Inspect the shell

```bash
mkdir -p "$LAB/08/src/course_probe"
cd "$LAB/08"
type -a python3
python3 -c 'import sys; print(sys.executable)'
uv python find 3.12
```

If needed, install 3.12 with `uv python install 3.12`. A project pin guides tools such as uv. It does not rewrite the executable selected by an unrelated shell command.

## 2. Build a diagnostic command

Save the files below. The program reports both the package’s actual location and the interpreter’s prefix.

### `pyproject.toml`

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "course-probe"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = []

[project.scripts]
probe-env = "course_probe:main"

[tool.setuptools.packages.find]
where = ["src"]
```

### `src/course_probe/__init__.py`

```python
import sys
from pathlib import Path
from importlib.metadata import version

def main():
    print("version:", sys.version.split()[0])
    print("executable:", sys.executable)
    print("prefix:", sys.prefix)
    print("base_prefix:", sys.base_prefix)
    print("module:", Path(__file__).resolve())
    print("distribution:", version("course-probe"))
```

```bash
uv python pin 3.12
uv run probe-env
uv build --wheel
uvx --python 3.12 --from "$PWD"/dist/*.whl probe-env
```

The project run normally shows a `.venv` interpreter and the editable source. The tool run points into an isolated environment and its installed package. Both print distribution version `0.1.0`.

## Practice

Repeat the `uvx` command with `--python 3.13`. Verify the interpreter version changes and the project’s `.python-version` still requests 3.12. uv may download the missing interpreter. See [[Python_Version_Management|interpreter selection]] and [[Python_CLI_Tools|isolated tools]].

The original exercise inspected pyenv’s selection mechanism separately. Building CPython from source is optional here.

[[00_Python_Engineering_Index|Course index]] · [[07_Python_Project_Managers|Previous · Comparing uv and Poetry]] · [[09_Python_Deployment_And_Distribution|Next · Deploying a Python Application]]

> [!note]- Sources and further reading
> - [README](https://github.com/pyenv/pyenv)
> - [Suggested build environment](https://github.com/pyenv/pyenv/wiki#suggested-build-environment)
> - [python-build-standalone](https://github.com/astral-sh/python-build-standalone)
> - [CPython: venv](https://docs.python.org/3/library/venv.html)
> - [CPython: sys](https://docs.python.org/3/library/sys.html)
> - [CPython: sysconfig](https://docs.python.org/3/library/sysconfig.html)
> - [pyenv: README, How It Works](https://github.com/pyenv/pyenv#how-it-works)
> - [uv: Python versions](https://docs.astral.sh/uv/concepts/python-versions/)
> - [uv: Installing Python](https://docs.astral.sh/uv/guides/install-python/)
> - [uv: Storage](https://docs.astral.sh/uv/reference/storage/)
> - [uv: Tools](https://docs.astral.sh/uv/concepts/tools/)
> - [uv: Using tools](https://docs.astral.sh/uv/guides/tools/)
> - [uv: CLI reference](https://docs.astral.sh/uv/reference/cli/)
> - [pipx: How pipx works](https://pipx.pypa.io/stable/explanation/how-pipx-works.html)
> - [PyPA: Platform compatibility tags](https://packaging.python.org/en/latest/specifications/platform-compatibility-tags/)
> - [PyPA: Externally managed environments](https://packaging.python.org/en/latest/specifications/externally-managed-environments/)
> - [PyPA: Entry points](https://packaging.python.org/en/latest/specifications/entry-points/)
> - [pipx 1.8.0 release notes](https://github.com/pypa/pipx/releases/tag/1.8.0)
> - [pipx documentation](https://pipx.pypa.io/stable/)
