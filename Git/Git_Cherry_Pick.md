---
title: "Git Cherry-Pick"
aliases:
  - "Picking Individual Commits"
tags:
  - git
  - history
  - branches
---

# Git Cherry-Pick

**`git cherry-pick`** applies the change introduced by a selected commit to your current branch. It normally creates a new commit. Use it to backport a fix without bringing an entire feature into a release.

## Backport one fix

Suppose X introduces a feature and Y independently fixes a parser bug. The release needs only Y.

```text
A──B──C──D          release
       ╲
        X──Y        feature
```

Start with a clean checkout. Inspect Y and its dependencies before applying it.

```bash
git switch release
git status --short
git show feature
git cherry-pick -x feature
```

Here `feature` names Y. Git applies the difference between X and Y to D.

```text
A──B──C──D──Y′      release
       ╲
        X──Y        feature
```

Y′ preserves the original author by default. Its parent is D and you are the committer. The new [[Git_Objects|commit]] has its own ID. For a clean pick, `-x` adds the source ID to the commit message, useful for tracking a backport.

Run the release tests even if Git reports no conflicts. Y might call a function that exists only in X.

## Selecting more than one change

| Command | Effect |
| --- | --- |
| `git cherry-pick <first> <second>` | Apply two selected commits in the given order |
| `git cherry-pick A..B` | Select commits reachable from B but absent from A's history. A itself is excluded. |
| `git cherry-pick --no-commit <commit>` | Leave changes in the working tree and [[Git_Index\|index]] for review before committing |

For a merge commit you must choose a mainline parent. Inspect `git show -s --format=%P <merge>` first. `git cherry-pick -m 1 <merge>` applies the merge's difference from its first parent.

## If a pick stops

`CHERRY_PICK_HEAD` identifies the commit that failed to apply. Use `git status` to find affected paths and `git show CHERRY_PICK_HEAD` to inspect the intended change.

After resolving conflicts, stage the files and run `git cherry-pick --continue`. Use `--abort` to return to the pre-sequence state. Use `--skip` only if you want to omit the current change.

Choose [[Git_Merge|merge]] to integrate branch ancestry, [[Git_Rebase|rebase]] to relocate a series, and cherry-pick to copy a selected change while keeping the original branch intact.

[[Git_Internals|Repository map]] · [git-cherry-pick](https://git-scm.com/docs/git-cherry-pick)
