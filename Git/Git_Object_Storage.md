---
title: "Git Object Storage"
aliases:
  - "Loose Objects and Packfiles"
  - "Git Garbage Collection"
tags:
  - git
  - internals
  - storage
---

# Git Object Storage

The object database stores [[Git_Objects|Git objects]] by ID. An object can move from its own file into a pack without changing its ID or any commit that refers to it.

## From bytes to a loose object

In a SHA-1 repository, compute the ID of a ten-byte file without writing it to the database.

```bash
printf 'blablabla\n' | git hash-object --stdin
```

```text
6a4238fc8b6105bc809b68da0b94817fc932057e
```

Git hashes the following uncompressed representation. Here `\0` denotes one zero byte and `\n` one newline.

```text
<type> <size>\0<content>
blob 10\0blablabla\n
```

When Git writes a loose object, it compresses that representation with zlib. The first two hexadecimal digits select a directory and the remainder forms the filename.

```text
.git/objects/6a/4238fc8b6105bc809b68da0b94817fc932057e
```

Staging different bytes produces a different ID. A SHA-256 repository uses longer IDs but the same directory split.

## Looking up a packed object

A missing loose file can be perfectly normal. Git can also locate the object under `objects/pack/`.

- A `.pack` file contains many compressed objects. Some are stored as deltas that describe how to reconstruct one object from another similar object.
- A `.idx` file maps IDs to locations in the pack. Git can locate the entry, decompress it, and reconstruct any required delta chain.

The delta base is a storage choice. It need not correspond to the parent commit. The ID is a lookup key. If every copy of the object is gone, the ID alone cannot reproduce its contents.

```bash
git count-objects -vH
git cat-file -p HEAD
```

`count` describes loose objects and `in-pack` counts packed objects. To inspect an existing pack index in a standard checkout, use `git verify-pack -v .git/objects/pack/*.idx`. The output can be large.

## What survives garbage collection?

Start from a branch tip, follow its parents, and visit the trees and blobs of each snapshot. These objects are **reachable**. Tags, remote-tracking references, [[Git_Stash|stashes]], the index, and unexpired [[Git_Reflog|reflog entries]] can also protect objects.

Deleting a branch removes one route to a commit. Another branch may still reach it. Even a commit with no remaining branch can survive until maintenance expires its last protection and the applicable retention period passes.

`git gc` performs maintenance such as packing objects and expiring old entries. It may retain unreachable objects in a cruft pack.

> [!warning] Protect work before cleanup
> Direct pruning with `git prune` or aggressive expiration can remove the only remaining copy of an object. If a lost commit matters, give it a branch with `git branch rescue <commit>` before maintenance.

[[Git_Internals|Repository map]] · [git-hash-object](https://git-scm.com/docs/git-hash-object) · [gitformat-pack](https://git-scm.com/docs/gitformat-pack) · [git-gc](https://git-scm.com/docs/git-gc)
