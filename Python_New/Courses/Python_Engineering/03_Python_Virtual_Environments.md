---
title: "03 — Virtual Environments"
aliases:
  - "Virtual environments"
  - "Python venv"
tags:
  - python
  - python-engineering
  - venv
  - virtual-environments
---

# 03 — Virtual Environments

Run two versions of `idna` side by side. Each virtual environment gives its interpreter a separate installation prefix and package directory.

## 1. Inspect the interpreters

```bash
mkdir "$LAB/03"
cd "$LAB/03"
python3 -m venv a
python3 -m venv b
cat a/pyvenv.cfg
ls -l a/bin/python*
a/bin/python -c 'import sys; print(sys.executable, sys.prefix, sys.base_prefix)'
a/bin/python -m pip --version
```

A symlink may point to the same base binary in both environments. Inspect `sys.prefix` to identify the environment and `sys.base_prefix` to identify the base installation. A typical venv bootstraps pip through `ensurepip`.

## 2. Make the difference observable

```bash
a/bin/python -m pip install idna==3.10
b/bin/python -m pip install idna==3.11
for env in a b; do
    "$env/bin/python" -c 'import idna; print(idna.__version__, idna.__file__)'
done
```

Look for `3.10` under `a` and `3.11` under `b`.

## 3. Test activation

```bash
source a/bin/activate
command -v python
python -c 'import idna; print(idna.__version__)'
b/bin/python -c 'import idna; print(idna.__version__)'
deactivate
```

Activation changes how the shell finds commands. An explicit path still runs `b`, so the second command prints `3.11`.

## Practice

Compare `a/bin/python -S -c 'import sys; print(sys.prefix)'` with the normal run. On CPython 3.12 and 3.13, skipping `site` can hide the venv prefix. CPython 3.14 sets it during path initialization. For routine diagnosis, run without `-S` and use the [[Python_Virtual_Environments|environment checklist]].

[[00_Python_Engineering_Index|Course index]] · [[02_Python_Package_Installation|Previous · From PyPI to an Import]] · [[04_Python_Dependency_Resolution_And_Locks|Next · Dependency Resolution and Locks]]

> [!note]- Sources and further reading
> - [venv — Python 3.12](https://docs.python.org/3.12/library/venv.html)
> - [venv — Python 3.13](https://docs.python.org/3.13/library/venv.html)
> - [PEP 405 — Python Virtual Environments](https://peps.python.org/pep-0405/)
> - [ensurepip — bootstrap pip](https://docs.python.org/3.12/library/ensurepip.html)
> - [site](https://docs.python.org/3.14/library/site.html)
> - [sysconfig](https://docs.python.org/3/library/sysconfig.html)
> - [Python 3.14 path initialization](https://docs.python.org/3.14/library/sys_path_init.html)
