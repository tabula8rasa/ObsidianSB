---
title: "Hard and Symbolic Links in Linux"
aliases:
  - "Linux Hard Links and Soft Links"
  - "Linux ln Command"
tags:
  - linux
  - filesystems
---

# Hard and Symbolic Links in Linux

A **hard link** gives an existing file another name. A **symbolic link** (symlink or soft link) is a separate file that stores a path, much like a Windows shortcut.

## What happens when you rename a file?

Run these commands in an empty directory.

```bash
printf 'Hello\n' > report.txt
ln report.txt hard
ln -s report.txt soft
ls -li
mv report.txt summary.txt
cat hard
readlink soft
```

In the `ls -li` listing, `report.txt` and `hard` share the same inode number. The **inode** is the filesystem record that identifies the file. The symlink `soft` has its own inode.

The last two commands print the following lines.

```text
Hello
report.txt
```

The name `hard` still refers to the same inode. The symlink still stores `report.txt`, so opening `soft` now fails. If you create a new `report.txt`, the symlink will lead to that new file.

## Which link should you use?

| Question | Hard link | Symbolic link |
| --- | --- | --- |
| How do you create it? | `ln target name` | `ln -s target name` |
| Can it cross filesystems? | No | Yes |
| Can it point to a directory? | Linux prevents users from creating hard links to directories. The filesystem manages `.` and `..`. | Yes |
| What happens if you remove the original name? | The file remains accessible through every other hard link. | The link dangles until its target path resolves again. |

A file remains accessible by name as long as at least one hard link exists. After the last name is removed, processes with the file open can still use it. See [[Linux_Directory_Permissions|directory permissions]] for the rules governing removal of names.

**Use a symlink for a path that should follow an upgrade.** For example, applications can launch Java through `/opt/java/bin/java`. If `/opt/java` points to `/opt/jdk-17`, redirecting that one symlink to `/opt/jdk-21` switches subsequent launches to the new version. The application settings stay the same.
