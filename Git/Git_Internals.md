---
title: "Git Internals"
aliases:
  - "Git Repository Layout"
  - "Устройство .git"
tags:
  - git
  - vcs
  - internals
  - development
---

# Git Internals

The **`.git` directory** holds a repository's history, references, staging area, and local settings. In an ordinary checkout, the files you edit sit alongside it in the **working tree**.

## What happens when you save a change?

Suppose you edit `note.txt`, run `git add note.txt`, and then edit it again. An ordinary `git commit` records the first edit. The second stays in the working tree.

```text
Working tree          Index                  Repository
current files  ──add──► staged snapshot ──commit──► new commit + updated branch
```

The [[Git_Index|index]] records the content selected for the next snapshot. Staging already writes file content to the object database. Committing builds the tree, writes a commit, and advances the current branch. Use [[Git_Diff|git diff]] to compare these states.

## Repository map

A typical repository using file-based references looks like this. Some entries appear only after particular operations.

```text
.git/
├── HEAD
├── config
├── index
├── objects/
│   ├── 6a/
│   ├── info/
│   └── pack/
├── refs/
│   ├── heads/
│   ├── remotes/
│   ├── tags/
│   └── stash
├── packed-refs
├── logs/
│   ├── HEAD
│   └── refs/
├── hooks/
└── info/
    └── exclude
```

- `HEAD`, `refs/` and `packed-refs` identify the current checkout, branches, tags, and other named points in history. See [[Git_References|references and detached HEAD]].
- `objects/` stores [[Git_Objects|blobs, trees, commits, and annotated tags]]. [[Git_Object_Storage|Loose files and packs]] are two physical representations of those objects.
- `logs/` records local reference movements. Use the [[Git_Reflog|reflog]] to find earlier tips. The history of `refs/stash` indexes [[Git_Stash|shelved changes]].
- `info/exclude` holds ignore patterns local to this repository.

In a [[Git_Worktrees|linked worktree]], `.git` is usually a file pointing to administration data. Ask Git for paths instead of assuming that everything lives under the current directory.

```bash
git rev-parse --show-toplevel
git rev-parse --git-dir
git rev-parse --git-common-dir
git rev-parse --git-path index
```

## Configuration and hooks

`.git/config` contains repository settings. A typical remote entry maps branches on `origin` to local remote-tracking references.

```ini
[core]
    repositoryformatversion = 0
    bare = false
[remote "origin"]
    url = git@github.com:user/project.git
    fetch = +refs/heads/*:refs/remotes/origin/*
```

Use `git config --local --list` for local settings or `git config --list --show-origin` to see which file supplied each value.

**Hooks** run scripts at specific events. `pre-commit`, `commit-msg`, and `pre-push` can reject an operation. `post-merge` and `post-checkout` run afterward. By default Git looks in `hooks/` unless `core.hooksPath` overrides it. A `.sample` file stays inactive. After reviewing a script and giving it the exact hook name, enable it on Unix with `chmod +x .git/hooks/pre-commit`.

## What operation is in progress?

| Entry | Meaning |
| --- | --- |
| `FETCH_HEAD` | Tips recorded by the latest fetch, normally overwritten by the next fetch |
| `ORIG_HEAD` | Earlier tip saved by operations such as merge or reset |
| `MERGE_HEAD`, `MERGE_MSG`, `MERGE_MODE` | Other parent(s), proposed message, and mode for a pending merge |
| `rebase-merge/` or `rebase-apply/` | State used to resume a rebase. The latter can also belong to `git am`. |
| `CHERRY_PICK_HEAD`, `REVERT_HEAD` | Commit being applied or reversed when the operation stops |
| `sequencer/` | Progress through a sequence of picks or reverts |

Start with `git status`. Use the operation's own continue or abort command rather than deleting state files.

## Choose an operation

- **Exchange history.** [[Git_Fetch_And_Pull|Fetch or pull]] remote changes. [[Git_Push|Push]] local commits to a remote branch.
- **Combine branches.** [[Git_Merge|Merge]] to retain ancestry, [[Git_Rebase|rebase]] to replay commits on a new base, or [[Git_Squash|squash]] several changes into one commit.
- **Move or undo changes.** [[Git_Cherry_Pick|Cherry-pick]] a specific change. Use [[Git_Reset_Restore_Revert|reset, restore, or revert]] depending on whether the target is a branch, a file, or published history.

[gitrepository-layout](https://git-scm.com/docs/gitrepository-layout) · [githooks](https://git-scm.com/docs/githooks) · [git-config](https://git-scm.com/docs/git-config)
