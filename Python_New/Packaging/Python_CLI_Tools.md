---
title: "Isolated Python Command Line Tools"
aliases:
  - "pipx and uvx"
tags:
  - python
  - packaging
  - pipx
  - uv
---

# Isolated Python Command Line Tools

Use an isolated tool environment for a standalone command. Keep a tool in the project’s dependency group when its exact version or plugins are part of the project workflow.

| Task | uv | pipx |
| --- | --- | --- |
| Run once | `uvx ruff --version` | `pipx run ruff --version` |
| Install a persistent command | `uv tool install ruff` | `pipx install ruff` |
| Inspect installations | `uv tool list` | `pipx list` |
| Find the executable directory | `uv tool dir --bin` | `pipx environment --value PIPX_BIN_DIR` |

## Check what runs

```bash
type -a ruff
uvx ruff --version
uv run --locked ruff --version
```

The last command assumes a project that declares Ruff. The versions may differ because `uvx` resolves an isolated tool independently of the project lock.

If the tool is installed but Bash cannot find it, compare the reported executable directory with `PATH`. A command’s name may also differ from its distribution name. Use `uvx --from course-probe probe-env` only with an available distribution, or supply its local wheel path as in the lab.

Practice in [[08_Python_Versions_And_Isolated_Tools|Python Versions and Isolated Tools]].

[[00_Python_Index|Python index]]
