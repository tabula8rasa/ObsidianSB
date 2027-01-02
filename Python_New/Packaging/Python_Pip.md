---
title: "Installing Packages with pip"
aliases:
  - "pip Installation"
tags:
  - python
  - packaging
  - pip
  - pypi
---

# Installing Packages with pip

Run `python -m pip` through the interpreter that will import the package. The interpreter selects the installation environment.

## Check an installation

Use a disposable [[Python_Virtual_Environments|virtual environment]].

```bash
python -m pip --version
python -m pip install 'idna==3.10'
python -m pip show -f idna
python -c 'import idna; print(idna.__version__, idna.__file__)'
python -m pip check
```

Expect version `3.10` and a module path under the same environment as pip. If `pip show` finds the distribution while the import resolves to your project, check for a local `idna.py` shadowing it.

| Goal | Command |
| --- | --- |
| Preview a resolution | `python -m pip install --dry-run --report plan.json idna` |
| Save a wheel without installing | `python -m pip download --only-binary=:all: -d wheels idna` |
| Install a local project for editing | `python -m pip install -e .` |
| Install from a release | `python -m pip install dist/example-1.0-py3-none-any.whl` |

An externally managed system Python may reject installation. Create a venv for project packages or use an [[Python_CLI_Tools|isolated tool environment]] for commands.

Practice in [[02_Python_Package_Installation|From PyPI to an Import]].

[[00_Python_Index|Python index]]
