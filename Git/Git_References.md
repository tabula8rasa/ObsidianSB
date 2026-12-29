---
title: "Git References"
aliases:
  - "Git HEAD"
  - "Branches and Tags"
  - "Detached HEAD"
tags:
  - git
  - internals
  - branches
  - tags
---

# Git References

A **reference** gives a name to an object ID. A branch is a movable reference to a commit. Creating a branch reuses the existing [[Git_Objects|snapshot and history]].

## Where HEAD points

With `main` checked out, `HEAD` usually contains `ref: refs/heads/main`. An ordinary commit changes the tip of `main` while the symbolic value of `HEAD` stays the same.

```text
Before   HEAD → refs/heads/main → C
After    HEAD → refs/heads/main → D → parent C
```

Create a branch at the current commit and switch to it.

```bash
git switch -c feature
git symbolic-ref HEAD
git rev-parse main feature
```

The symbolic reference now reads `refs/heads/feature`. Both names initially resolve to the same ID. Committing on `feature` advances only that branch. Switching back updates the [[Git_Index|index and working tree]] to the selected snapshot when local changes allow it.

## Detached HEAD

With a clean checkout and at least two commits, `git switch --detach HEAD~1` checks out the first parent directly. `HEAD` now identifies a commit without going through a branch. You can still commit.

To keep experiments, run `git switch -c experiment` **before switching away**. If you already left, use the [[Git_Reflog|HEAD reflog]] to locate the commit.

## Namespaces

| Reference | Meaning |
| --- | --- |
| `refs/heads/main` | Local branch tip |
| `refs/remotes/origin/main` | Local record of the last known remote tip, refreshed by [[Git_Fetch_And_Pull\|fetch]] |
| `refs/tags/v1.0.0` | Release name, usually intended to stay fixed |
| `refs/stash` | Latest [[Git_Stash\|stash entry]] |

The remote's own branch is called `refs/heads/main` **on the remote**. Your local `origin/main` can lag behind it.

## Two ways to tag the same commit

```bash
git tag checkpoint
git tag -a v1.0.0 -m "First stable release"
git cat-file -t checkpoint
git cat-file -t v1.0.0
git cat-file -p v1.0.0
git rev-parse 'v1.0.0^{commit}'
```

Assuming both names were free, `checkpoint` points directly to a commit. `v1.0.0` points to a tag object. The final command follows the tag to the commit. Both tags remain local until you [[Git_Push|publish them]].

## Inspecting references on disk

In a traditional file-based checkout, `cat .git/HEAD` shows the current symbolic reference or detached ID. A loose branch file such as `.git/refs/heads/main` holds its tip. Git can combine many references into `packed-refs`, and some repositories use a different reference backend.

Use Git's own commands to see the effective values across storage formats.

```bash
git rev-parse HEAD
git show-ref --heads
git show-ref
git for-each-ref --format='%(refname) %(objectname:short)'
```

[[Git_Internals|Repository map]] · [gitrevisions](https://git-scm.com/docs/gitrevisions) · [git-switch](https://git-scm.com/docs/git-switch) · [git-tag](https://git-scm.com/docs/git-tag)
