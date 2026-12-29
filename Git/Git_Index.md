---
title: "The Git Index"
aliases:
  - "Git Staging Area"
  - "Working Tree and Index"
tags:
  - git
  - internals
  - staging
---

# The Git Index

The **index** is the snapshot you are preparing for the next ordinary commit. It remembers the version of each file you staged, even if you edit that file again.

## Three versions of one file

Suppose `HEAD` contains `note.txt` with the text `one`. Change the text to `two` and run `git add note.txt`. Now change it to `three` without staging again.

| Location | Content | Read it |
| --- | --- | --- |
| Current commit | `one` | `git show HEAD:note.txt` |
| Index | `two` | `git show :note.txt` |
| Working tree | `three` | `cat note.txt` |

`git status --short` shows `MM note.txt`. The first column is the staged change. The second is the unstaged change. An ordinary `git commit` records `two` and leaves `three` on disk.

```bash
git diff --staged -- note.txt  # one → two
git diff -- note.txt           # two → three
git diff HEAD -- note.txt      # one → three
```

An untracked file has no index entry and normally appears as `??`. To stage only selected changes in a tracked file, use `git add -p -- note.txt` and review the [[Git_Diff|staged diff]]. To unstage the file while preserving local edits, use [[Git_Reset_Restore_Revert|git restore --staged]].

## Inside the index

The index is usually a binary file at `.git/index`. `git add` writes or reuses a [[Git_Objects|blob]] for the staged content and records the association between path and object ID.

```bash
git ls-files --stage
```

For a regular file containing `hello` and a newline in a SHA-1 repository, the entry looks like this.

```text
100644 ce013625030ba8dba906f756967f9e9ca394464a 0    note.txt
mode   object ID                                stage path
```

## Why a conflict can produce three entries

During an ordinary [[Git_Merge|merge]], Git may need several versions of the same path. Use `git ls-files --unmerged` to inspect them.

| Stage | Meaning |
| --- | --- |
| `0` | Resolved entry ready for the next snapshot |
| `1` | Common ancestor |
| `2` | Our side, the current branch during a merge |
| `3` | Their side, the incoming branch during a merge |

Some stages can be absent, for example when one side deleted the file. After editing the result, `git add note.txt` replaces the conflict entries with a single stage 0 entry. Use `git rm note.txt` if deletion is the intended resolution.

During a [[Git_Rebase|rebase]], stage 2 belongs to the new base plus any commits already replayed. Stage 3 belongs to the commit currently being replayed.

[[Git_Internals|Repository map]] · [git-add](https://git-scm.com/docs/git-add) · [git-ls-files](https://git-scm.com/docs/git-ls-files) · [gitformat-index](https://git-scm.com/docs/gitformat-index)
