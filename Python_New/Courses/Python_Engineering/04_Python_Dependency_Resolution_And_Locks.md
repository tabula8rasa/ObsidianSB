---
title: "04 — Dependency Resolution and Locks"
aliases:
  - "Dependency resolution"
  - "Requirements and lock files"
tags:
  - python
  - python-engineering
  - dependencies
  - dependency-resolution
  - pip-tools
  - lock-files
---

# 04 — Dependency Resolution and Locks

Make pip choose an older candidate, then force an unsatisfiable requirement. The resolver must find versions that satisfy every active edge of the dependency graph.

## 1. Predict a valid set

| Candidate | Requires |
| --- | --- |
| `lab-left 2.0` | `lab-shared>=2,<3` |
| `lab-left 1.0` | `lab-shared>=1,<2` |
| `lab-right 1.0` | `lab-shared==1.5` |

Only `lab-left 1.0` can share `1.5` with `lab-right`. pip can backtrack from a newer candidate when downstream constraints rule it out.

## 2. Create the offline fixtures

```bash
mkdir "$LAB/04"
cd "$LAB/04"
python3 -m venv .venv
```

Save this as `make_lab_wheels.py`. It writes small teaching wheels with explicit `Requires-Dist` metadata. Use a build backend for real projects.

```python
import base64
import csv
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

out = Path("wheelhouse")
out.mkdir(exist_ok=True)

def make(name, version, requires=()):
    module = name.replace("-", "_")
    info = f"{module}-{version}.dist-info"

    metadata = [
        "Metadata-Version: 2.1",
        f"Name: {name}",
        f"Version: {version}",
        "Requires-Python: >=3.9",
        *[f"Requires-Dist: {r}" for r in requires],
        "",
        "",
    ]

    files = {
        f"{module}/__init__.py": (
            f'__version__ = "{version}"\n'.encode()
        ),
        f"{info}/METADATA": "\n".join(metadata).encode(),
        f"{info}/WHEEL": (
            "Wheel-Version: 1.0\n"
            "Generator: course-fixture\n"
            "Root-Is-Purelib: true\n"
            "Tag: py3-none-any\n"
        ).encode(),
    }

    rows = []

    for path, data in files.items():
        digest = base64.urlsafe_b64encode(
            hashlib.sha256(data).digest()
        ).decode().rstrip("=")

        rows.append((path, f"sha256={digest}", str(len(data))))

    record = f"{info}/RECORD"
    rows.append((record, "", ""))

    buffer = io.StringIO(newline="")
    csv.writer(buffer).writerows(rows)
    files[record] = buffer.getvalue().encode()

    wheel = out / f"{module}-{version}-py3-none-any.whl"

    with ZipFile(wheel, "w", ZIP_DEFLATED) as z:
        for path, data in files.items():
            z.writestr(path, data)

    print(wheel)

make("lab-shared", "1.5")
make("lab-shared", "2.5")
make("lab-left", "1.0", ["lab-shared>=1,<2"])
make("lab-left", "2.0", ["lab-shared>=2,<3"])
make("lab-right", "1.0", ["lab-shared==1.5"])
make("lab-unused", "1.0")
```

## 3. Inspect the plan

```bash
.venv/bin/python make_lab_wheels.py
.venv/bin/python -m pip install --dry-run --report plan.json \
  --no-index --find-links=wheelhouse lab-left lab-right
.venv/bin/python - <<'PY'
import json
from pathlib import Path

for item in json.loads(Path("plan.json").read_text())["install"]:
    print(item["metadata"]["name"], item["metadata"]["version"])
PY
```

Check for `lab-left 1.0`, `lab-right 1.0` and `lab-shared 1.5`. The unused package stays out of the plan.

## Practice

```bash
.venv/bin/python -m pip install --dry-run --no-index \
  --find-links=wheelhouse 'lab-left==2.0' lab-right
```

Expect `ResolutionImpossible`. Identify the two incompatible ranges before relaxing the pin. To repeat the successful installation, compare [[Python_Dependency_Resolution|constraints]] with [[Python_Lock_Files|locked requirements]].

[[00_Python_Engineering_Index|Course index]] · [[03_Python_Virtual_Environments|Previous · Virtual Environments]] · [[05_Python_Pyproject_TOML|Next · Project Metadata in pyproject.toml]]

> [!note]- Sources and further reading
> - [Version specifiers — PEP 440](https://packaging.python.org/en/latest/specifications/version-specifiers/)
> - [Dependency specifiers — PEP 508](https://packaging.python.org/en/latest/specifications/dependency-specifiers/)
> - [pip — dependency resolution](https://pip.pypa.io/en/stable/topics/dependency-resolution/)
> - [pip — requirements file format](https://pip.pypa.io/en/stable/reference/requirements-file-format/)
> - [pip — constraints files](https://pip.pypa.io/en/stable/user_guide/#constraints-files)
> - [pip — installation report](https://pip.pypa.io/en/stable/reference/installation-report/)
> - [pip freeze](https://pip.pypa.io/en/stable/cli/pip_freeze/)
> - [pip check](https://pip.pypa.io/en/stable/cli/pip_check/)
> - [pip-tools](https://pip-tools.readthedocs.io/en/stable/)
> - [pylock.toml specification — PEP 751](https://packaging.python.org/en/latest/specifications/pylock-toml/)
> - [pip lock](https://pip.pypa.io/en/stable/cli/pip_lock/)
