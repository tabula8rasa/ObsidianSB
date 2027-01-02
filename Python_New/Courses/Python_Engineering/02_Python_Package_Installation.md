---
title: "02 — From PyPI to an Import"
aliases:
  - "pip and PyPI"
  - "Python distributions"
tags:
  - python
  - python-engineering
  - pip
  - packaging
  - pypi
---

# 02 — From PyPI to an Import

Trace `idna==3.10` from a wheel on the Python Package Index (PyPI) to an imported module. pip selects a distribution for an interpreter. The import machinery then searches that interpreter’s paths.

## 1. Download without installing

```bash
mkdir "$LAB/02"
cd "$LAB/02"
python3 -m venv .venv
.venv/bin/python -m pip download --only-binary=:all: --no-deps -d wheels idna==3.10
.venv/bin/python -m zipfile -l wheels/idna-*.whl
```

Look for `idna/__init__.py` and `idna-3.10.dist-info/METADATA`. A wheel contains the module files and a separate metadata directory. A distribution name can differ from its import name, as with `Pillow` and `PIL`.

## 2. Install from the local archive

```bash
.venv/bin/python -m pip install --no-index --find-links=wheels idna==3.10
.venv/bin/python - <<'PY'
import idna
from importlib.metadata import distribution

dist = distribution("idna")
print(idna.__file__)
print(dist.version)
print(dist.read_text("RECORD").splitlines()[0])
PY
```

Expect the package path under `.venv/lib/python3.x/site-packages` and version `3.10`. The installer records installed files in `RECORD`. Python resolves imports using `sys.path`, so a same-named module in your working directory can still shadow the installation.

## Practice

Install a second copy into a directory that is outside `sys.path`.

```bash
.venv/bin/python -m pip install --target=target --no-index --find-links=wheels idna==3.10
PYTHONPATH="$PWD/target" .venv/bin/python -c 'import idna; print(idna.__file__)'
```

Check that the path now points into `target`. Run the last command again without the temporary `PYTHONPATH` assignment and compare. See [[Python_Pip|pip diagnostics]] for further checks.

[[00_Python_Engineering_Index|Course index]] · [[01_Python_Files_And_Modules|Previous · Running Python Files and Modules]] · [[03_Python_Virtual_Environments|Next · Virtual Environments]]

> [!note]- Sources and further reading
> - [pip install](https://pip.pypa.io/en/stable/cli/pip_install/)
> - [Dependency Resolution](https://pip.pypa.io/en/stable/topics/dependency-resolution/)
> - [Build System Interface](https://pip.pypa.io/en/stable/reference/build-system/)
> - [Simple Repository API](https://packaging.python.org/en/latest/specifications/simple-repository-api/)
> - [Wheel distribution format](https://packaging.python.org/en/latest/specifications/binary-distribution-format/)
> - [Source distribution format](https://packaging.python.org/en/latest/specifications/source-distribution-format/)
> - [Recording installed projects](https://packaging.python.org/en/latest/specifications/recording-installed-packages/)
> - [Externally Managed Environments](https://packaging.python.org/en/latest/specifications/externally-managed-environments/)
> - [Python importlib.metadata](https://docs.python.org/3/library/importlib.metadata.html)
> - [Python sysconfig](https://docs.python.org/3/library/sysconfig.html)
