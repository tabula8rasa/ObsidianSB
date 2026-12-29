---
title: "Git Reflog"
aliases:
  - "Git Reference Logs"
  - "Recovering Lost Commits"
tags:
  - git
  - internals
  - recovery
---

# Git Reflog

A **reflog** records where a reference pointed before it moved in this local repository. It can help you recover a commit that disappeared from the history of your current branch.

## History of commits and history of movements

`git log main` follows parents from today's tip of `main`. `git reflog show main` lists updates to that branch. The `HEAD` reflog also records checkouts, so switching branches can change `HEAD@{1}` without changing `main@{1}`.

```bash
git reflog
git reflog show main
git reflog show --date=iso HEAD
```

```text
31a82e0 HEAD@{0}: reset: moving to HEAD~1
8f8d9a1 HEAD@{1}: commit: feat(parser): parse quoted fields
31a82e0 HEAD@{2}: checkout: moving from feature to main
```

Here `HEAD@{1}` is the tip just before the reset. By contrast, `HEAD~1` follows the first parent of the **current** commit. The two expressions answer different questions.

## Recover a commit without moving your branch

Inspect the entry before using it. The number can change after another checkout or commit.

```bash
git show --stat 'HEAD@{1}'
git branch rescue-parser 'HEAD@{1}'
git log -1 --oneline rescue-parser
```

The new branch protects the commit and leaves the current files untouched. Compare it with `git diff HEAD rescue-parser`. You can later [[Git_Cherry_Pick|cherry-pick]] a particular change or [[Git_Merge|merge]] the branch.

| Situation | Where to look |
| --- | --- |
| Accidental [[Git_Reset_Restore_Revert\|reset]] | Entry before the reset, or `ORIG_HEAD` if still valid |
| Completed [[Git_Rebase\|rebase]] | Branch tip before the rebase finished |
| Deleted branch | `HEAD` history from when you had it checked out. Deleting the branch usually removes its own reflog. |
| Left a detached commit | `HEAD` entry immediately before switching away |

`ORIG_HEAD` holds a single previous tip and later operations can overwrite it. Inspect it with `git show -s ORIG_HEAD`.

## Recovery limits

File-based repositories normally keep these logs under `.git/logs/HEAD` and `.git/logs/refs/heads/`. Fetch and push exchange objects and refs without transferring your local reflog.

By default, ordinary entries expire after 90 days and entries unreachable from the current tip after 30 days. Configuration and maintenance affect retention. Expiration removes a recovery route. [[Git_Object_Storage|Garbage collection]] can later remove unprotected objects.

> [!warning] A reflog records reference movements. It cannot reliably recover working-tree edits that were never committed or stashed.

[[Git_Internals|Repository map]] · [git-reflog](https://git-scm.com/docs/git-reflog) · [gitrevisions](https://git-scm.com/docs/gitrevisions) · [git-gc](https://git-scm.com/docs/git-gc)
