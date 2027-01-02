---
title: "Resolving Python Dependency Conflicts"
aliases: []
tags:
  - python
  - packaging
  - dependencies
  - dependency-resolution
---

# Resolving Python Dependency Conflicts

A resolver selects compatible releases for direct and transitive requirements. Start a conflict investigation with the dependency that appears in both incompatible chains.

## Read the conflict

| Requirement | Allowed shared versions |
| --- | --- |
| `lab-left==2.0` | `>=2,<3` |
| `lab-right==1.0` | `==1.5` |

The intersection is empty. Allowing `lab-left==1.0` changes its interval to `>=1,<2` and permits `1.5`.

## Inspect a real project

```bash
python -m pip install --ignore-installed --dry-run --report plan.json -r requirements.txt
python -m pip check
```

The first command previews a fresh resolution and writes a plan on success. The second checks the current installation. A clean plan and a broken environment can coexist.

1. Read the conflicting `Requires-Dist` constraints in pip’s error.
2. Check the Python version, platform, extras and markers. A matching version can lack a compatible distribution.
3. Relax a direct pin only if the application supports the alternative. Rerun the plan and tests before refreshing the [[Python_Lock_Files|lock file]].

A constraints file can narrow a candidate range. It cannot make two disjoint ranges overlap.

Practice in [[04_Python_Dependency_Resolution_And_Locks|Dependency Resolution and Locks]].

[[00_Python_Index|Python index]]
