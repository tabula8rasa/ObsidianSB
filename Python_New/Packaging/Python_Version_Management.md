---
title: "Choosing a Python Interpreter"
aliases: []
tags:
  - python
  - packaging
  - pyenv
  - uv
---

# Choosing a Python Interpreter

Choose the interpreter before creating a virtual environment. The active shell, a project pin and the package’s supported Python range answer different questions.

| Question | Check |
| --- | --- |
| Which command wins in Bash? | `type -a python3` |
| Which executable started this process? | `python3 -c 'import sys; print(sys.executable)'` |
| Which version does the project request locally? | `cat .python-version` |
| Which versions does the project support? | `requires-python` in `pyproject.toml` |

## Try two versions without changing the system default

```bash
uv python list --only-installed
uv run --no-project --python 3.12 python -V
uv run --no-project --python 3.13 python -V
```

uv may download missing interpreters. The reported minor versions should differ. To record a local choice, `uv python pin 3.12` writes `.python-version` in the project.

## If pyenv is already installed

Run `pyenv version` and `pyenv which python`. With shims enabled, the shell reaches a small dispatcher first. An explicit `PYENV_VERSION` takes precedence over the nearest local version file and the global default.

After switching interpreters, create a new [[Python_Virtual_Environments|virtual environment]] in a fresh directory. An existing environment retains its original interpreter association.

Practice in [[08_Python_Versions_And_Isolated_Tools|Python Versions and Isolated Tools]].

[[00_Python_Index|Python index]]
