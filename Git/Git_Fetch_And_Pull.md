---
title: "Git Fetch and Pull"
aliases:
  - "Git Fetch vs Pull"
  - "Remote-Tracking Branches"
tags:
  - git
  - remotes
  - branches
---

# Git Fetch and Pull

**`git fetch`** downloads objects and updates local knowledge of another repository. **`git pull`** fetches and then tries to integrate the selected history into the current branch.

## Three names for two repositories

Suppose someone pushed D and E to the server after you last synchronized.

```text
Server      A──B──C──D──E    refs/heads/main
Local       A──B──C          main, origin/main
```

`origin` names the remote. `main` is your local branch. `origin/main` is your local [[Git_References|remote-tracking reference]]. An **upstream** tells Git which remote branch to use by default for operations such as pull.

```bash
git remote -v
git branch -vv
git config --get-all remote.origin.fetch
git rev-parse --abbrev-ref --symbolic-full-name '@{upstream}'
```

The last command needs a configured upstream. With `main` checked out and `origin/main` available, `git branch --set-upstream-to=origin/main main` sets it explicitly.

## Fetch first, then inspect

```bash
git fetch origin
git status -sb
git log --oneline main..origin/main
git diff main origin/main
```

With the usual fetch mapping, `+refs/heads/*:refs/remotes/origin/*`, fetching moves `origin/main` from C to E. The leading `+` permits the tracking reference to follow a remote rewrite. Your local `main` still points at C. If it tracks `origin/main`, status reports it is two commits behind.

| Area | `git fetch origin` | After a successful fast-forward pull on main |
| --- | --- | --- |
| `objects/` | Receive missing objects, often as a [[Git_Object_Storage\|pack]] | Same download if needed |
| `FETCH_HEAD` | Record fetched tips | Written during the fetch phase |
| `refs/remotes/origin/main` | C → E, logged when reflogs are enabled | E |
| `refs/heads/main` | C | C → E |
| `HEAD` | Symbolic reference to `main` | Same symbolic reference, now resolving to E |
| Index and working tree | Unchanged | Updated to E in a clean checkout |

A fast-forward can add or remove paths, change executable bits, and update symbolic links. After fetching a single intended branch with `git fetch origin main`, `git merge --ff-only FETCH_HEAD` can integrate that fetched tip.

## When the histories diverge

Now suppose you also made X and Y locally.

```text
A──B──C──D──E   origin/main
       ╲
        X──Y    main
```

Choose **one** integration policy. The examples assume `main` tracks `origin/main`. Explicit options avoid relying on version-specific defaults or local configuration.

- `git pull --ff-only` refuses to move `main` across the divergence. The fetched objects and updated tracking reference remain.
- `git pull --no-rebase` uses [[Git_Merge|merge]]. With ordinary merge settings, the new commit M has parents Y and E. Neither side's commits change.
- `git pull --rebase` uses [[Git_Rebase|rebase]]. It replays the local changes after E, producing `A──B──C──D──E──X′──Y′`.
- `git pull --squash` prepares a [[Git_Squash|combined change]] for a separate commit.

A content conflict occurs during integration. `git status` identifies the active operation. Even if you abort a merge or rebase, the fetch already succeeded. To publish local commits in the other direction, use [[Git_Push|push]].

[[Git_Internals|Repository map]] · [git-fetch](https://git-scm.com/docs/git-fetch) · [git-pull](https://git-scm.com/docs/git-pull)
