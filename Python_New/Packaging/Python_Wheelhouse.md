---
title: "Installing Python Wheels Offline"
aliases: []
tags:
  - python
  - packaging
  - wheel
  - pip
  - deployment
---

# Installing Python Wheels Offline

A wheelhouse is a directory of compatible wheels for an application and its dependencies. Prepare it on a networked machine that matches the target Python, operating system and architecture.

## 1. Collect the runtime packages

Start at the root of the delivery demo with a current `uv.lock` and exactly one application wheel in `dist`. Use Python 3.12 with pip. The following recipe assumes index dependencies and a simple project with no editable local dependencies.

```bash
mkdir wheelhouse
uv export --locked --no-dev --no-emit-project --format requirements-txt -o runtime.txt
python3.12 -m pip download --only-binary=:all: --require-hashes \
  --dest wheelhouse -r runtime.txt
cp dist/*.whl wheelhouse/
```

For the API, include `--extra server` in the export. If no compatible wheel exists, build and verify one for that target and update the artifact inventory and hashes before delivery.

## 2. Rehearse a disconnected installation

Transfer `wheelhouse/` and `runtime.txt` together. Run in a fresh directory containing those two items.

```bash
python3.12 -m venv recipient
recipient/bin/python -m pip install --no-index --find-links=wheelhouse \
  --require-hashes -r runtime.txt
recipient/bin/python -m pip install --no-index --no-deps wheelhouse/delivery_demo-*.whl
recipient/bin/python -m pip check
recipient/bin/delivery-quote 3 1250
```

The result should include `3750` and `minor-units`. The requirements hashes cover exported dependencies. Verify the application wheel separately against the release manifest. For the capstone, replace the application glob and command with `python_engineering_sales_report-*.whl` and `sales-report --example`.

Practice in [[09_Python_Deployment_And_Distribution|Deploying a Python Application]].

[[00_Python_Index|Python index]]
