---
title: "Checking a Package Before Publication"
aliases: []
tags:
  - python
  - packaging
  - pypi
  - build
---

# Checking a Package Before Publication

Validate a single release locally before choosing an upload target. Use a package name you control, inspect the files for private content and confirm that the intended version is new.

## 1. Check a clean build

Use an environment with `build` and Twine installed.

```bash
out="$(mktemp -d)"
python -m build --outdir "$out"
python -m twine check "$out"/*
ls -l "$out"
```

A passing metadata check does not exercise the code. First complete the [[Python_Wheel_And_Sdist|clean installation test]].

## 2. Optional rehearsal

> [!warning]
> Uploading to TestPyPI makes the supplied files public. Use a dedicated TestPyPI account and credentials. Skip this step for private code.

```bash
python -m twine upload --repository testpypi "$out"/*
```

In a separate test environment, preinstall trusted dependencies, then install the exact release with `--no-deps` from the TestPyPI index. Verify the import and command.

## 3. Optional release

> [!warning]
> The following command publishes publicly to PyPI. A used filename cannot simply be replaced. Confirm ownership, license, contents and intended version before proceeding.

```bash
python -m twine upload --repository pypi "$out"/*
```

Verify the release page and test the exact version from a clean environment. The course ends before either upload.

Practice in [[06_Python_Build_And_Publish|Building and Checking Distributions]].

[[00_Python_Index|Python index]]
