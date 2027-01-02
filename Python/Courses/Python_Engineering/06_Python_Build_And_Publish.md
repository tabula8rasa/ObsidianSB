---
title: "06 — Building and Checking Distributions"
aliases:
  - "Build and publish"
  - "Python packaging and distribution"
tags:
  - python
  - python-engineering
  - packaging
  - build
  - wheel
  - sdist
  - pypi
---

# 06 — Building and Checking Distributions

Build the domain encoder and verify that the installed wheel includes its data file. Start with the completed lesson 05 source tree.

## 1. Add a runtime resource

```bash
mkdir "$LAB/06"
cd "$LAB/06"
cp -r "$LAB/05/src" "$LAB/05/tests" "$LAB/05/README.md" "$LAB/05/pyproject.toml" .
mkdir -p src/domain_tool/data
echo '{"format":"ascii","label":"original"}' > src/domain_tool/data/defaults.json
```

Change `version` to `"0.2.0"` in `pyproject.toml` and append this table.

```toml
[tool.setuptools.package-data]
domain_tool = ["data/*.json"]
```

Save the reader as `src/domain_tool/config.py`. Resource lookup starts from the installed package even when the working directory changes.

```python
from importlib.resources import files
import json

def defaults() -> dict:
    data = files("domain_tool").joinpath(
        "data",
        "defaults.json",
    )
    return json.loads(data.read_text(encoding="utf-8"))
```

## 2. Build and inspect both archives

```bash
python3 -m venv "$LAB/build-tools"
"$LAB/build-tools/bin/python" -m pip install build twine
"$LAB/build-tools/bin/python" -m build
"$LAB/build-tools/bin/python" -m twine check dist/*
tar -tzf dist/*.tar.gz | grep defaults.json
python3 -m zipfile -l dist/*.whl | grep defaults.json
```

By default `build` creates a source distribution (sdist), then builds a wheel from the extracted sdist. A file omitted from the first archive cannot make it into this wheel unless the build regenerates it.

## 3. Test outside the project

```bash
python3 -m venv "$LAB/check06"
"$LAB/check06/bin/python" -m pip install dist/*.whl
cd "$LAB"
check06/bin/domain-encode пример.рф
check06/bin/python -c 'from domain_tool.config import defaults; print(defaults())'
```

Expect the ASCII domain and a dictionary containing `'label': 'original'`.

## Practice

Edit the source JSON label and rerun the check without rebuilding. The installed wheel still reads `original`. Compare with `pip install -e .` in another disposable environment inside the source project. An editable installation usually sees source changes immediately.

The original lab stopped at local validation. Publication was not performed. See [[Python_Wheel_And_Sdist|archive checks]] and the optional [[Python_Package_Publishing|publishing procedure]].

[[00_Python_Engineering_Index|Course index]] · [[05_Python_Pyproject_TOML|Previous · Project Metadata in pyproject.toml]] · [[07_Python_Project_Managers|Next · Comparing uv and Poetry]]

> [!note]- Sources and further reading
> - [PEP 517 — Build backend interface](https://peps.python.org/pep-0517/)
> - [PEP 660 — Editable installs](https://peps.python.org/pep-0660/)
> - [build — How it works](https://build.pypa.io/en/stable/explanation/how-it-works.html)
> - [build — CLI](https://build.pypa.io/en/stable/reference/cli.html)
> - [Source distribution format](https://packaging.python.org/en/latest/specifications/source-distribution-format/)
> - [Wheel distribution format](https://packaging.python.org/en/latest/specifications/binary-distribution-format/)
> - [Setuptools — Data Files Support](https://setuptools.pypa.io/en/latest/userguide/datafiles.html)
> - [Hatch — Build configuration](https://hatch.pypa.io/latest/build/)
> - [pip — Local project installs](https://pip.pypa.io/en/stable/topics/local-project-installs/)
> - [Twine documentation](https://twine.readthedocs.io/en/stable/)
> - [Packaging Python Projects](https://packaging.python.org/en/latest/tutorials/packaging-projects/)
> - [Using TestPyPI](https://packaging.python.org/en/latest/guides/using-testpypi/)
> - [PyPI — Publishing troubleshooting](https://docs.pypi.org/publishing/troubleshooting/)
> - [PyPI — Trusted Publishing](https://docs.pypi.org/trusted-publishers/)
