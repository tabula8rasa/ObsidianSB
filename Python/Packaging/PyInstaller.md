---
title: "Bundling a Python CLI with PyInstaller"
aliases: []
tags:
  - python
  - packaging
  - pyinstaller
  - deployment
---

# Bundling a Python CLI with PyInstaller

Use PyInstaller when the recipient needs a standalone executable without a separate Python installation. Build and test on each target operating system and architecture.

## 1. Inspect a directory bundle

Start in the delivery demo from lesson 09 with a fresh output directory. Its `freeze.py` imports the Click entry point, and the package needs a JSON resource.

```bash
uv run --locked --group build-exe pyinstaller --onedir \
  --name delivery-quote --collect-data delivery_demo freeze.py
dist/delivery-quote/delivery-quote 3 1250
```

Check for `3750` and `minor-units`. If the unit is missing, inspect the bundle for `metadata.json`. Dynamic plugin imports may also require an explicit `--hidden-import` or a hook.

## 2. Compare one-file mode

```bash
uv run --locked --group build-exe pyinstaller --onefile \
  --name delivery-single --collect-data delivery_demo freeze.py
dist/delivery-single 3 1250
```

One-file mode extracts support files at startup. Check permissions on the temporary directory and compare startup time on the target. For directory mode deliver the entire directory.

Run the selected bundle from an unrelated directory on a clean target. The output should match the original CLI. Keep executables separate from the wheel and sdist files used for package publication.

Practice in [[09_Python_Deployment_And_Distribution|Deploying a Python Application]].

[[00_Python_Index|Python index]]
