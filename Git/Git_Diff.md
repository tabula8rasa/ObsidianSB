---
title: "Git Diff"
aliases:
  - "Comparing Changes in Git"
  - "Git Patches"
tags:
  - git
  - staging
  - history
---

# Git Diff

**`git diff`** compares two states. Read the command from left to right as “what edits would turn the first state into the second?”

## Which edits will I commit?

Suppose `note.txt` contains `one` in the current commit, `two` in the [[Git_Index|index]], and `three` on disk.

| Command | Comparison | Text change |
| --- | --- | --- |
| `git diff` | Index → working tree | two → three |
| `git diff --staged` | HEAD → index | one → two |
| `git diff HEAD` | HEAD → working tree | one → three |

Use `git status --short` as well. Ordinary diffs omit untracked files. Append `-- note.txt` to limit any comparison to that path.

## Reviewing a branch

```text
A──B──C──D──E   main
       ╲
        X──Y    feature
```

- `git diff main feature` and `git diff main..feature` both compare E to Y. This includes differences caused by D and E.
- `git diff main...feature` compares the [[Git_Merge|merge base]] C to Y. Use it to review the feature's contribution since divergence.
- `git log main..feature` lists commits X and Y. Range syntax in `git log` selects commits, while `git diff` compares endpoints.

Reversing the three-dot comparison selects the other side. `git diff feature...main` shows C → E.

## Reading a patch

```diff
diff --git a/note.txt b/note.txt
--- a/note.txt
+++ b/note.txt
@@ -1,2 +1,2 @@
 Heading
-one
+two
```

The hunk header gives the starting line and line count on each side. A space marks context, `-` removes a line, and `+` inserts one. Here the edit changes line two.

Useful views include `--stat` for size, `--name-status` for affected paths, `--word-diff` for prose, and `--check` for whitespace errors and introduced conflict markers.

Git normally uses Myers to match lines. Try `--patience` or `--histogram` when repeated lines obscure a moved block. The algorithm changes how the patch is presented. The two snapshots stay the same.

## Save and check a patch

Choose an unused output path. The following command exports staged edits including binary changes. It excludes the remaining edits on disk.

```bash
git diff --staged --binary > ../review.patch
```

In another clean [[Git_Worktrees|worktree]] at the same starting commit, run `git apply --check ../review.patch`, adjusting the path if needed. A successful check leaves the files untouched. `git apply ../review.patch` applies the edits without creating a commit. Use [[Git_Cherry_Pick|cherry-pick]] when the change is already committed and its authorship should travel with it.

[[Git_Internals|Repository map]] · [git-diff](https://git-scm.com/docs/git-diff) · [git-apply](https://git-scm.com/docs/git-apply)
