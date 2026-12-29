---
title: "Git Push"
aliases:
  - "Publishing Git Branches"
  - "Force With Lease"
tags:
  - git
  - remotes
  - branches
---

# Git Push

**`git push`** asks another repository to update references and sends the objects needed to reach their new tips. Your uncommitted files and local [[Git_Reflog|reflog]] stay local.

## Publish a branch

Suppose you have committed changes on `feature` and want to publish that branch to `origin`. Verify the destination and preview the update before sending it.

```bash
git remote -v
git branch -vv
git push --dry-run origin feature
```

When ready to publish, use `git push -u origin feature`. On success, `-u` sets the upstream for the local branch. Check it with `git branch -vv`. The upstream also supplies the default integration source for [[Git_Fetch_And_Pull|pull]].

## Read the refspec

An explicit push uses `<source>:<destination>`. The source resolves locally. The destination names a reference **in the remote repository**.

| Argument after `git push origin` | Requested update |
| --- | --- |
| `feature` | Publish the local feature branch under its own name |
| `HEAD:refs/heads/review` | Point the remote review branch at the current commit |
| `refs/tags/v1.0.0:refs/tags/v1.0.0` | Publish this one [[Git_References\|tag]] |

## Why a push is rejected

```text
Remote    A──B──C──D      feature
Local     A──B──C──X      feature
```

Moving the remote tip directly to X would remove D from that branch's ancestry. A normal push rejects this non-fast-forward update.

```bash
git fetch origin
git log --left-right --oneline origin/feature...feature
```

If D is somebody else's work, [[Git_Merge|merge]] it or [[Git_Rebase|rebase]] your private changes onto it, then push normally. Server permissions and protected branch rules can also reject updates.

## Publishing an intentional rewrite

> [!warning] A forced update can remove published commits from a branch.
> Coordinate with collaborators. A lease checks whether the remote moved since the tip you approved. It cannot tell whether the replacement includes everybody's work.

For an already published feature branch, fetch and review the remote tip **before** a planned rewrite. Save that exact ID in the same shell.

```bash
git fetch origin
expected=$(git rev-parse --verify refs/remotes/origin/feature)
git log -1 --oneline "$expected"
git log --oneline feature.."$expected"
```

Stop if the lookup fails or the last command reveals unfamiliar commits. After the agreed rewrite, review and test the new local `feature`. The following command publishes only if the remote still has the reviewed tip.

```bash
git push --force-with-lease="refs/heads/feature:$expected" origin feature:refs/heads/feature
```

An explicit ID stays fixed even if an editor runs a background fetch. If the lease fails, inspect the new remote commits before deciding how to proceed.

[[Git_Internals|Repository map]] · [git-push](https://git-scm.com/docs/git-push) · [git-branch](https://git-scm.com/docs/git-branch)
