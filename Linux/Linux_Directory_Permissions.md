---
title: "Linux Directory Permissions"
aliases:
  - "Read, Write, and Search Permissions on Directories"
  - "Directory rwx Permissions"
tags:
  - linux
  - permissions
  - filesystems
---

# Linux Directory Permissions

A **directory** maps names to inode numbers. Its permissions control who can list names, look up a name, or change an entry. Each file has separate permissions for its contents.

Suppose you run this command from the parent directory of `dir`.

```bash
ls dir
```

```text
file1  notes.txt  subdir
```

With only `r` on `dir`, you can see the name `notes.txt`. Opening it by that path also requires `x` on `dir`. Reading its contents requires `r` on the file itself.

## What each permission allows

| Bit | Regular file | Directory |
| --- | --- | --- |
| `r` (read) | Read the contents | List entry names |
| `w` (write) | Modify the contents | With `x`, create, remove, and rename entries, including subdirectories |
| `x` (execute or search) | Run an executable file | Enter the directory and look up names while traversing a path |

Think of a cabinet with labeled drawers. Read permission lets you see the labels. Search permission lets you reach a drawer by name. With both write and search permission, you can add, remove, or relabel drawers.

### Listing names and looking them up

Assume `dir` now contains a readable `file.txt`. Run each example independently from the parent directory.

```bash
cd dir
cat dir/file.txt
ls -l dir/file.txt
```

All three operations require search permission on `dir`. The last command looks up the file's metadata, so it can succeed even if you lack permission to read the file's contents. Likewise, `ls -l dir` needs both `r` to discover names and `x` to look up each entry's metadata.

With only `--x` on `dir`, `cat dir/known_file.txt` can succeed if you know the name and can read the file, even though `ls dir` fails.

## Common directory modes

Each row shows the permissions available to one user. Assume ordinary unprivileged access and a writable filesystem. [[Linux_Access_Control_Lists|Access control lists]] can affect which permissions apply.

| Mode | List names | Enter and look up names | Change entries |
| --- | --- | --- | --- |
| `r--` | Yes | No | No |
| `--x` | No | Yes | No |
| `r-x` | Yes | Yes | No |
| `-wx` | No | Yes | Yes, using specified names |
| `rwx` | Yes | Yes | Yes |

## Check permissions by operation

For each command, start in the parent of `docs`. You need search permission on every directory you traverse to reach it.

> [!warning] Use disposable files for these examples. The `rm` command removes an entry, and `mv` can overwrite an existing destination.

| Operation | Command | Required permissions |
| --- | --- | --- |
| List names | `ls docs` | `r` on `docs`, plus `x` for entry details |
| Enter the directory | `cd docs` | `x` on `docs` |
| Read a known file | `cat docs/report.txt` | `x` on `docs` and `r` on `report.txt` |
| Create a new file | `touch docs/new.txt` | `wx` on `docs` if `new.txt` does not exist |
| Remove a file | `rm docs/old.txt` | `wx` on `docs`, subject to the sticky bit |
| Rename a file | `mv docs/a.txt docs/b.txt` | `wx` on `docs`, subject to the sticky bit |

### Why a read-only file can be removed

Suppose `docs/old.txt` has this mode.

```text
-r--r--r--
```

Nobody has write permission through these mode bits. With `wx` on `docs`, you can ordinarily remove or rename the entry because **the name belongs to the directory**. If another [[Linux_Hard_And_Symbolic_Links|hard link]] points to the same inode, the file remains accessible under that name.

### How the sticky bit protects shared directories

Shared directories such as `/tmp` commonly give everyone `rwx` and set the **sticky bit**. Even with `wx`, a user can remove or rename an entry only if they own the file, own the directory, or have sufficient privileges, as root typically does.

When diagnosing a permission error, check each directory in the path for `x` first. Then check the file's permissions for content access, or the parent directory's `wx` and sticky bit for changes to a name.
