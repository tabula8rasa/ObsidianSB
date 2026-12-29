---
title: "Git Worktrees"
aliases:
  - "Linked Worktrees"
  - "Git Worktree"
tags:
  - git
  - branches
  - internals
---

# Git Worktrees

A **linked worktree** gives one repository another checkout with its own files, `HEAD`, and [[Git_Index|index]]. Use it when an urgent fix needs a clean directory while unfinished changes stay open in your editor.

## Create an independent checkout

Suppose you are working on `feature` and need a fix based on local `main`. Check that the base is current enough and that the new branch name and sibling directory are free.

```bash
git worktree list
git log -1 --oneline main
git worktree add -b hotfix ../project-hotfix main
git -C ../project-hotfix status --short --branch
```

The new checkout starts on `hotfix` at the tip of `main`. Your original checkout stays on `feature`, including its staged and unstaged edits. Run builds and tests in the intended directory. Generated files and local dependencies may need to be set up separately.

For a temporary inspection without a new branch, use `git worktree add --detach ../project-review main`. Create a branch before leaving if you want to keep new [[Git_References|detached commits]].

## Shared and private state

```text
project/.git/
├── objects/                  shared object database
├── refs/                     ordinary branches, tags, stash
├── HEAD and index            main checkout
└── worktrees/project-hotfix/
    ├── HEAD                  linked checkout
    └── index                 linked checkout

project-hotfix/.git           file pointing to the linked checkout metadata
```

The administrative name may differ. Inspect the actual paths from the linked checkout.

```bash
git -C ../project-hotfix rev-parse --git-dir
git -C ../project-hotfix rev-parse --git-common-dir
git -C ../project-hotfix rev-parse --git-path index
```

Ordinary branch refs, [[Git_Objects|commits]], tags, and the [[Git_Stash|stash list]] are shared. Each checkout has its own working files, `HEAD` history, and pending operations. Git normally prevents checking out the same branch twice because advancing the shared branch would leave the other checkout's files out of sync.

## Remove a checkout safely

> [!warning] Removing a worktree deletes its directory.
> Check for uncommitted work and ignored files you need to keep. Commit or copy them before removal.

```bash
git -C ../project-hotfix status --short --ignored
git worktree list
```

Once the directory is disposable, run `git worktree remove ../project-hotfix` from the original checkout. The `hotfix` branch and commits remain. If a directory was already deleted outside Git, preview stale administrative entries with `git worktree prune --dry-run --verbose`.

Choose a worktree when two tasks need separate files at the same time. Use a stash when you only need to put one change aside briefly.

[[Git_Internals|Repository map]] · [git-worktree](https://git-scm.com/docs/git-worktree) · [gitrepository-layout](https://git-scm.com/docs/gitrepository-layout)
