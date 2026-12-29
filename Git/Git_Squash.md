---
title: "Git Squash"
aliases:
  - "Squash Merge"
  - "Squash and Fixup"
tags:
  - git
  - history
  - branches
---

# Git Squash

**Squashing** combines several changes into one commit. The key decision is which branch should receive that commit. Interactive rebase rewrites the feature branch. A squash merge prepares a single change on the target branch.

## One starting graph, two independent choices

Suppose X implements a parser and Y fixes a typo in X. Both branches started at C. Treat the following workflows as alternatives starting from this same graph.

```text
A──B──C──D──E   main
       ╲
        X──Y    feature
```

### Clean up feature before review

Start with a clean working tree. Save the current tip before rewriting it. In this example, the last two commits form the entire feature.

```bash
git switch feature
git branch feature-before-squash
git rebase -i HEAD~2
```

The editor lists commits from oldest to newest. Keep the actual IDs Git supplies. Change the second action to `fixup`.

```text
pick  81ca7b2 feat(parser): parse quoted fields
fixup 62b3471 fix(parser): correct field name
```

`fixup` keeps the first message. Use `squash` instead to edit a combined message. The first entry needs to stand on its own because there is no earlier entry to fold it into.

```text
A──B──C──D──E   main
       ╲
        S       feature
```

S has parent C and the final tree of Y. `git diff feature-before-squash feature` should be empty. The [[Git_Rebase|rebase]] changed history without incorporating D or E.

### Land one commit on main

Starting again from the original graph, check out a clean `main`. This workflow leaves X and Y on `feature`.

```bash
git switch main
git merge --squash feature
git diff --staged
git commit -m "feat(parser): parse quoted fields"
```

```text
A──B──C──D──E──S   main
       ╲
        X──Y       feature
```

`git merge --squash` prepares the working tree and [[Git_Index|index]] without moving `HEAD` or recording `MERGE_HEAD`. The separate commit S has **one parent, E**. Resolve any conflicts and stage the final files before committing.

## Why ancestry matters

An ordinary [[Git_Merge|merge commit]] would record both E and Y. After a squash merge, `git log main..feature` still lists X and Y. Their changes can be present in S even though the commits themselves are absent from the ancestry of `main`.

A pull request merged with a squash option typically produces this single target-branch commit. For follow-up work, branch from the updated target so the previous commits stay out of the next review.

Squash small corrections that belong to one logical change. Keep independently useful changes separate when you may want to [[Git_Reset_Restore_Revert|revert]] or [[Git_Cherry_Pick|cherry-pick]] just one of them.

[[Git_Internals|Repository map]] · [git-merge](https://git-scm.com/docs/git-merge) · [git-rebase](https://git-scm.com/docs/git-rebase)
