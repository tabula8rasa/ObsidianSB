---
title: "Git Merge"
aliases:
  - "Fast-Forward Merge"
  - "Three-Way Merge"
  - "Git Merge Conflicts"
tags:
  - git
  - branches
  - history
  - conflicts
---

# Git Merge

**`git merge feature`** brings the history of `feature` into the branch currently checked out. Start on `main` if `main` should receive the result. The source branch stays where it was.

## Can the branch simply move forward?

```text
Before    A──B──C──D──E    feature
                ↑
               main

After     A──B──C──D──E    main, feature
```

C is an ancestor of E. Git can advance `main` to E without creating a commit. This is a **fast-forward**. If the incoming tip is already an ancestor of the current tip, Git reports that the branch is up to date.

| Command | Policy |
| --- | --- |
| `git merge feature` | Normally fast-forward when possible, otherwise perform a merge |
| `git merge --ff-only feature` | Refuse divergence |
| `git merge --no-ff feature` | Create a merge commit even when a fast-forward would suffice |
| `git merge --squash feature` | Prepare the combined changes without recording merge ancestry. See [[Git_Squash\|squash]]. |

## Three-way merge

Suppose both branches have advanced from C. Start with a clean working tree. These commands inspect the base, then integrate `feature`.

```bash
git switch main
git status --short
git merge-base main feature
git log --oneline --graph --decorate main feature
git merge feature
```

```text
Before                         After
A──B──C──D──E   main           A──B──C──D──E──M   main
       ╲                              ╲      ╱
        X──Y    feature                X────Y    feature
```

The **merge base** C is the best common ancestor in this graph. Git considers both sets of changes relative to C. If E edits the title and Y adds a paragraph elsewhere, Git can usually keep both.

The resulting [[Git_Objects|commit]] M stores the combined tree. Its first parent is E, the previous tip of `main`. Its second parent is Y. Inspect them with `git show -s --format=%P HEAD`. Compare the result to the old main with `git diff HEAD^1 HEAD`.

## When both branches edit the same line

Suppose `note.txt` contains incompatible title edits. Git pauses before creating M. `HEAD` stays at E, `MERGE_HEAD` identifies Y, and `ORIG_HEAD` records the earlier tip. `MERGE_MSG` and `MERGE_MODE` hold the pending message and mode.

  ```text
  <<<<<<< HEAD
  Orders
  =======
  Recent purchases
  >>>>>>> feature
  ```

Inspect the [[Git_Index|index stages]] for this path before resolving it.

```bash
git status
git ls-files --unmerged -- note.txt
git show :1:note.txt    # Base C
git show :2:note.txt    # Ours E
git show :3:note.txt    # Theirs Y
```

Choose the final wording and remove the markers. Then stage the result, check the proposed merge, and finish.

```bash
git add note.txt
git diff --staged
git diff --cached --check
git merge --continue
```

To abandon a pending merge, use `git merge --abort`. It may be unable to reconstruct pre-existing local edits, which is why a clean start matters. For an already published merge, see [[Git_Reset_Restore_Revert|reverting a merge]].

Choose merge when both lines of development should remain visible. [[Git_Rebase|Rebase]] instead replays the feature changes on a new base.

[[Git_Internals|Repository map]] · [git-merge](https://git-scm.com/docs/git-merge) · [git-merge-base](https://git-scm.com/docs/git-merge-base)
