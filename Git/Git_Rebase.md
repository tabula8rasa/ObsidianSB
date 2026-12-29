---
title: "Git Rebase"
aliases:
  - "Rebasing a Branch"
  - "Interactive Rebase"
tags:
  - git
  - branches
  - history
  - conflicts
---

# Git Rebase

**`git rebase main`** takes the changes unique to the current branch and replays them on top of `main`. Use it to bring a private feature branch up to date while keeping a linear sequence of commits.

## What moves?

```text
Before
A──B──C──D──E   main
       ╲
        X──Y    feature (HEAD)

After
A──B──C──D──E──X′──Y′   feature (HEAD)
            ↑
           main
```

Start with a clean checkout. The backup branch below keeps the original commits reachable while you review the rewrite.

```bash
git switch feature
git status --short
git branch feature-before-rebase
git rebase main
git range-diff main..feature-before-rebase main..feature
```

In this graph, Git reapplies the change from C to X onto E, then the change from X to Y onto X′. The first new commit has a different parent, so its [[Git_Objects|object ID]] changes. That also changes the parent of Y′. `main` stays at E.

`git range-diff` compares the two patch series. Review any differences introduced while resolving conflicts. Git may omit equivalent patches already upstream or commits that become empty. Ordinary rebase also flattens merge history unless asked to preserve it with `--rebase-merges`.

## If replay stops

Git keeps progress in `rebase-merge/` or `rebase-apply/` under its administrative directory. Inspect the current patch with `git rebase --show-current-patch` and the conflicting paths with `git status`.

During replay, **ours** means the new base plus completed picks. **Theirs** means the commit currently being replayed. This matters when reading [[Git_Index|index stages]].

```bash
# After editing note.txt to resolve the conflict
git add note.txt
git rebase --continue
```

Repeat for later conflicts. `git rebase --abort` returns to the original branch state. `git rebase --skip` drops the entire current patch, so use it only when that change is unnecessary.

## Move only part of a branch

Suppose `feature` started on `topic`, but now only X and Y should move onto `main`.

```text
A──B──C──D──E   main
       ╲
        T──U    topic
            ╲
             X──Y   feature
```

```bash
git rebase --onto main topic feature
```

The arguments mean **new base**, **excluded upstream**, and **branch to move**. The result is `E──X′──Y′` on `feature`. T and U stay on `topic`. Check whether X or Y depended on their changes.

## Edit a sequence interactively

`git rebase -i main` opens the feature commits in replay order, oldest first. Change the action beside each commit.

| Action | Effect |
| --- | --- |
| `pick` | Replay the change |
| `reword` | Edit the message |
| `edit` | Pause to amend or split a commit |
| `squash` | Fold into the preceding commit and edit the combined message |
| `fixup` | Fold into the preceding commit and discard the follow-up message by default |
| `drop` | Omit the change |

See [[Git_Squash|squash and fixup]] for a complete example.

## Rebase or merge?

Choose [[Git_Merge|merge]] to preserve existing commit IDs and branch ancestry. Rebase is easiest before anyone else depends on your commits. For a coordinated rewrite of a published branch, inspect the remote and use a [[Git_Push|push with a lease]].

After a completed rebase, the [[Git_Reflog|branch reflog]] can help recover the old tip. A backup branch is more durable. `ORIG_HEAD` can change during the operation.

[[Git_Internals|Repository map]] · [git-rebase](https://git-scm.com/docs/git-rebase) · [git-range-diff](https://git-scm.com/docs/git-range-diff)
