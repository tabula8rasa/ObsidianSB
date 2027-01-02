---
title: "Python Wheels and Source Distributions"
aliases: []
tags:
  - python
  - packaging
  - wheel
  - sdist
  - build
---

# Python Wheels and Source Distributions

A wheel is an installable archive. A source distribution (sdist) contains the inputs needed to build one. Test the wheel from outside the checkout to catch missing files.

## Inspect a release

Start at the project root with `build` installed and a fresh output directory.

```bash
python -m build --outdir release
tar -tzf release/*.tar.gz
python -m zipfile -l release/*.whl
```

For `course_domain_tool-0.2.0-py3-none-any.whl`, `py3` describes the interpreter tag, `none` the binary interface tag and `any` the platform. A separate `Requires-Python` constraint may further restrict installation.

| Look for | What it confirms |
| --- | --- |
| Package modules and resources | Runtime code and data shipped |
| `METADATA` | Version and dependency declarations |
| `WHEEL` | Wheel format and compatibility tags |
| `entry_points.txt` | Console script mappings, if declared |
| `RECORD` | Inventory of wheel files |

## Verify a clean installation

```bash
check="$(mktemp -d)"
python -m venv "$check/env"
"$check/env/bin/python" -m pip install release/*.whl
(cd "$check" && env/bin/python -c 'import domain_tool; print(domain_tool.__file__)')
```

Replace `domain_tool` with your import package. The path should point into the new environment. If a resource is missing, compare both archives and review the backend’s package data settings before [[Python_Package_Publishing|publishing]].

Practice in [[06_Python_Build_And_Publish|Building and Checking Distributions]].

[[00_Python_Index|Python index]]
