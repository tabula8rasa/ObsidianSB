---
title: "Git Stash"
aliases:
  - "Stashing Changes"
  - "Shelving Work in Git"
tags:
  - git
  - staging
  - internals
---

# Git Stash

**`git stash`** saves unfinished changes locally and normally returns tracked files and the index to `HEAD`. Use it when you need a clean checkout briefly and want to return to the same work later.

## Put unfinished work aside

Suppose you are on `feature` and need to update `main`. Check what will be saved, then include new untracked files with `-u`.

```bash
git status --short
git stash push -u -m "Unfinished sign-in form"
git stash list
git stash show -p -u 'stash@{0}'
```

```text
stash@{0}: On feature: Unfinished sign-in form
stash@{1}: On main: Parser cleanup
```

Check that the new entry exists before switching. With no changes to save, Git can leave an older entry at position zero.

```bash
git switch main
git pull --ff-only
git switch feature
git stash apply --index 'stash@{0}'
git status
```

This updates `main` only. To bring those commits into `feature`, use [[Git_Merge|merge]] or [[Git_Rebase|rebase]] separately. A [[Git_Worktrees|second worktree]] can avoid interrupting the first checkout altogether.

## What gets saved?

| Command | Scope |
| --- | --- |
| `git stash` | Staged and unstaged changes to tracked files |
| `git stash push -u` | Also untracked files, equivalent to `--include-untracked` |
| `git stash push -a` | Also ignored files. Check for large generated files and local secrets first. |
| `git stash push --keep-index` | Save tracked changes while leaving staged work in place |

`git stash show` summarizes the latest entry. `git stash show -p 'stash@{1}'` prints the tracked patch for the previous entry.

## Apply, pop, or drop

- `git stash apply` restores changes and keeps the entry. Add `--index` to attempt to restore the original staged/unstaged split.
- `git stash pop` applies the entry and drops it **only on success**. To choose an older entry, use `git stash pop 'stash@{1}'`.
- If application conflicts, the entry remains. Resolve the files, stage the resolutions, and verify the result. There is no `git stash --continue`.

> [!warning] Check the list again before deleting anything
> After verifying an applied entry, `git stash drop 'stash@{0}'` removes that entry and renumbers older ones. `git stash clear` removes the entire list. Recovery is uncertain.

## Why a stash has several parents

The newest stash is a commit addressed by `refs/stash`. Its tree captures the tracked working tree. Its parents preserve other snapshots.

```text
W  stash commit
├── W^1 → H  HEAD when the stash was created
├── W^2 → I  index snapshot, itself a child of H
└── W^3 → U  optional untracked or ignored files
```

```bash
git cat-file -p 'stash@{0}'
git diff 'stash@{0}^1' 'stash@{0}^2'
git diff 'stash@{0}^2' 'stash@{0}'
```

The first diff shows what was staged. The second shows the remaining tracked edits. The [[Git_Objects|commit and tree objects]] live in the object database. The [[Git_Reflog|reflog]] of `refs/stash` supplies the numbered list of older entries.

[[Git_Internals|Repository map]] · [git-stash](https://git-scm.com/docs/git-stash)
