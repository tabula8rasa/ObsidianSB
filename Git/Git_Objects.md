---
title: "Git Objects"
aliases:
  - "Git Object Model"
  - "Blobs, Trees, Commits, and Tags"
tags:
  - git
  - internals
  - objects
---

# Git Objects

Git identifies each **object** by a hash of its type, size, and contents. Four object types describe a project snapshot and its place in history.

```mermaid
flowchart TD
    H[HEAD] --> R[refs/heads/main]
    R --> C[Commit B]
    C -->|parent| P[Commit A]
    C -->|tree| T[Root tree]
    T -->|note.txt| B[Blob]
    T -->|src| S[Subtree]
    S -->|main.py| F[Another blob]
    V[refs/tags/v1.0.0] --> A[Annotated tag]
    A --> C
```

## Blob and tree

A **blob** holds file bytes. Names, paths, authors, extensions, and modification dates live outside it. Two files with identical stored bytes can share a blob.

A **tree** lists one directory. Each entry associates a name with a mode and an object ID. `git ls-tree HEAD` displays the object type as well.

```text
100644 blob ce0136…    note.txt
100755 blob a81c02…    script.sh
040000 tree f5e244…    src
```

| Mode | Entry |
| --- | --- |
| `100644` / `100755` | Regular file / executable file |
| `040000` | Directory backed by another tree |
| `120000` | Symbolic link whose blob stores the link target |
| `160000` | Gitlink recording a submodule commit ID |

Change `main.py` and stage it. Git can reuse the old `note.txt` blob while a new snapshot refers to a different `main.py` blob and new trees along its path.

```text
Commit A → root A ┬─ note.txt → blob X
                  └─ src A → main.py → blob Y
Commit B → root B ┬─ note.txt → blob X
                  └─ src B → main.py → blob Z
```

## Commit

A **commit** identifies a snapshot through its root tree. Git computes a [[Git_Diff|diff]] by comparing snapshots. Physical [[Git_Object_Storage|packfile deltas]] are a storage optimization.

```text
tree 936d21…
parent 1a12e8…
author Ilya <ilya@example.com> 1784790000 +0400
committer Ilya <ilya@example.com> 1784790060 +0400

feat(config): add application settings
```

A root commit has no parents, an ordinary commit has one, and a [[Git_Merge|merge commit]] has two or more. A different parent produces a different commit ID even if the snapshot is identical.

The **author** originated the change. The **committer** created this particular commit. Their names and dates can differ after `git am`, [[Git_Cherry_Pick|cherry-pick]], or [[Git_Rebase|rebase]]. Inspect both with `git show -s --format=fuller HEAD`.

## Tag

An **annotated tag** is an object containing a target ID and type, a tag name, a tagger and date, a message, and optionally a signature. The [[Git_References|tag reference]] points to this object. A lightweight tag points straight to the target, usually a commit.

## Follow HEAD to a file

In a repository with a committed `note.txt`, follow the same path as the diagram. Each command is read-only.

```bash
git symbolic-ref -q HEAD       # Current branch, if attached
git rev-parse HEAD             # Commit ID
git cat-file -p HEAD           # Read the tree and parent lines
git ls-tree HEAD               # List the root tree
git ls-tree -r HEAD            # Include nested files
git rev-parse HEAD:note.txt    # Blob ID at this path
git cat-file -t HEAD:note.txt  # Type
git cat-file -s HEAD:note.txt  # Size in bytes
git cat-file -p HEAD:note.txt  # Stored contents
```

`HEAD:note.txt` reads the committed version. An edit in your working tree or [[Git_Index|index]] does not change that object.

[[Git_Internals|Repository map]] · [git-cat-file](https://git-scm.com/docs/git-cat-file) · [git-ls-tree](https://git-scm.com/docs/git-ls-tree) · [git-show](https://git-scm.com/docs/git-show)
