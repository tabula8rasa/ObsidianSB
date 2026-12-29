---
title: "Git Reset, Restore, and Revert"
aliases:
  - "Undoing Changes in Git"
  - "Git Reset Modes"
tags:
  - git
  - recovery
  - history
---

# Git Reset, Restore, and Revert

Choose an undo operation by deciding **what should change**. A file, the branch tip, and the public record of a mistake need different treatment.

| Goal | Command | Effect |
| --- | --- | --- |
| Unstage a path | `git restore --staged -- note.txt` | Copy the version from `HEAD` to the index and keep local edits |
| Discard unstaged edits | `git restore -- note.txt` | Replace working content with the staged version |
| Move a private branch tip | `git reset --soft HEAD~1` | Keep the previous snapshot staged |
| Undo a published change | `git revert <commit>` | Record a new commit that reverses the change |

## Reset a branch

Suppose `main` is checked out at `C` in `A──B──C`. A tracked file contains `three` in C and `two` in B. You staged `four` and then edited it to `five`. Each row starts from this same state.

> [!warning] Protect local work first
> A rescue branch saves commits only. Use [[Git_Stash|stash]] or a separate backup for uncommitted files. A hard reset discards tracked edits and can overwrite untracked paths that obstruct the checkout.

| Alternative command | Branch tip | Index | Working file |
| --- | --- | --- | --- |
| `git reset --soft HEAD~1` | B | four | five |
| `git reset --mixed HEAD~1` | B | two | five |
| `git reset --hard HEAD~1` | B | two | two |

`--mixed` is the default. A path-specific reset works differently. `git reset HEAD -- note.txt` updates the [[Git_Index|index]] for that file and leaves the branch tip alone.

After a local merge or pull, inspect `git show -s ORIG_HEAD` before starting another operation. If it still identifies the desired pre-merge tip, `git branch before-merge ORIG_HEAD` gives that snapshot a stable name. Use `git reset --hard ORIG_HEAD` only on an unpublished branch when you have verified the target and can discard the current tracked changes.

## Restore a file

Inspect `git diff -- note.txt` and `git diff --staged -- note.txt` first. Restoring a destination overwrites its previous contents.

- `git restore -- note.txt` discards only the unstaged edit. In the example, the file returns to `four`.
- `git restore --source=HEAD~1 -- note.txt` copies `two` into the working tree while the index keeps `four`.
- `git restore --source=HEAD --staged --worktree -- note.txt` replaces both copies with `three`.

## Reverse a shared commit

If C is already published and you have a clean checkout, `git revert HEAD` creates a new commit R. Teammates can pull R without rewriting their history.

```text
A──B──C──R   main
```

For an older commit, inspect it with `git show <commit>`. Reverting it applies the inverse change on top of today's files, so later edits can conflict. Resolve, stage, and run `git revert --continue` or abandon the attempt with `git revert --abort`.

For a [[Git_Merge|merge commit]], inspect parent order first. `git revert -m 1 <merge>` reverses the merge relative to parent 1. The original merge remains in the graph, which affects what a later merge considers new.

If a reset moved the wrong branch, find the old tip in the [[Git_Reflog|reflog]] and create a rescue branch before making another change.

[[Git_Internals|Repository map]] · [git-reset](https://git-scm.com/docs/git-reset) · [git-restore](https://git-scm.com/docs/git-restore) · [git-revert](https://git-scm.com/docs/git-revert)
