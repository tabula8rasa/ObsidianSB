---
title: "Lesson 12. The Architecture of Git and Mercurial"
aliases:
  - "Git Architecture"
  - "Git and Mercurial Internals"
tags:
  - software-architecture
  - git
  - version-control
---

# Lesson 12. The Architecture of Git and Mercurial

Learn how Git represents a project snapshot and how its branches differ from named branches in Mercurial. Start with two files, `docs/intro.txt` and `examples/intro.txt`, that contain identical text. How can Git store the text once and still remember both paths?

## Lecture notes

### From deltas to distributed repositories

By 1975, version control systems (VCSs) were using **delta compression** to save disk space by storing differences between revisions. Modern distributed systems such as Git and Mercurial let developers keep project history locally.

### Git objects

Linus Torvalds created Git in 2005 for Linux kernel development. Its **content-addressable storage** works like a large hash table. In a traditional SHA-1 repository, the key is the SHA-1 hash of the object header and contents.

Git typically stores its object database in `.git/objects`. Three object types explain how it represents a snapshot and its history.

| Object | What it records | Example |
| --- | --- | --- |
| Blob | File contents without a filename | The text shared by both copies of `intro.txt` |
| Tree | Entry names, modes, and references to blobs or other trees | The root tree has entries for `docs` and `examples` |
| Commit | A root tree, author, committer, message, and references to any parent commits | A commit that adds both files links the snapshot to earlier history |

### Preparing, naming, and transferring snapshots

The **index** is the staging area where you prepare the next snapshot. When you commit, Git records a snapshot from the index and normally advances the current branch to the new commit.

Branches and tags are **references** (refs). A branch points to a commit. A lightweight tag can point directly to a commit, while an annotated tag points to a tag object. In Git's file-based storage, a loose branch ref is a text file containing a commit ID. Git can also pack refs together.

**Packfiles** compress and group objects for storage and network transfer. A **reference log** (reflog) records local updates to a ref when logging is enabled. Its entries can help you recover an earlier branch position.

### Mercurial

Mercurial (`hg`) emerged around the same time as Git. It is written primarily in Python.

- A **revlog** uses fixed-size index entries to locate revision data, which can use delta compression.
- The **changelog** records changesets. Each changeset identifies a **manifest** that maps file paths to file revisions. Together they describe the files in a particular release.
- A **named branch** is recorded in the metadata of each changeset on that branch. In Git, moving a branch updates a reference and leaves existing commits intact.
- Python extensions and in-process hooks can run in Mercurial's own address space.

## Additional commentary

### Why two files can share a blob

The trees for `docs` and `examples` can each have an entry named `intro.txt` pointing to the same blob. The root tree supplies the distinct directory names. If the two directories have identical entries and modes, they can even share a tree object.

Editing only `docs/intro.txt` and committing the change gives the edited content a different blob ID. The previous commit still reaches the original blob, as does `examples/intro.txt` in the new snapshot. Immutable objects make this reuse possible.

### What a commit preserves

A commit ties a snapshot to an author, a message, and its parents. Git can derive a list of changes by comparing snapshots. This distinction helps a team reproduce an earlier project state, collaborate on changes, experiment on separate branches, and audit the decisions recorded in commit messages.

### Recovering a branch position

Suppose `main` accidentally moves from commit `B` back to its parent `A`. If the local reflog still records the move, `git reflog show main` can reveal the ID of `B`. You can inspect that commit and give it a new branch name while the object is still available.

## Practice

Starting with the identical files, rename only `docs/intro.txt` to `docs/start.txt` and commit the rename. Predict which objects Git can reuse and which entries must change.

> [!question]- Check your answer
> Both paths still use the original blob. The tree for `docs` changes because it holds the filename. The root tree changes because it points to the updated tree for `docs`. The tree for `examples` stays the same. The new commit records the new root tree and links to its parent.

---

[[11_Software_Architecture_Domain_Driven_Design|Previous lesson]] · [[00_Software_Architecture_Index|Course index]] · [[13_Software_Architecture_Distributed_Applications|Next lesson]]
