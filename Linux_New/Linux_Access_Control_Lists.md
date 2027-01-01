---
title: "Linux Access Control Lists"
aliases:
  - "Linux ACLs"
  - "ACL - Access Control List"
tags:
  - linux
  - permissions
  - acl
---

# Linux Access Control Lists

An **access control list (ACL)** lets you grant permissions on a file or directory to individual users and groups. For example, you can let `ivan` edit `report.txt` while keeping the file's owning group read-only.

## Grant access to one user

Suppose `ls -l` shows these permissions for `report.txt`.

```text
-rw-r-----
```

The owner can read and write, the owning group can read, and everyone else has no access. Suppose `ivan` is neither the owner nor a member of that group.

As the file owner, use `setfacl -m` to modify the ACL and `getfacl` to inspect the result. These examples assume the named accounts exist and the filesystem supports ACLs.

```bash
setfacl -m u:ivan:rw report.txt
getfacl report.txt
```

The entries below the file information should look like this.

```text
user::rw-
user:ivan:rw-
group::r--
mask::rw-
other::---
```

| Entry | Meaning |
| --- | --- |
| `user::rw-` | The file owner can read and write. |
| `user:ivan:rw-` | The named user `ivan` can read and write under the current mask. |
| `group::r--` | The owning group retains read access. |
| `mask::rw-` | The maximum permissions for named users, the owning group, and named groups are read and write. |
| `other::---` | Users who match no owner, named user, or group entry have no access. |

To give the `dev` group read access as well, add a named group entry.

```bash
setfacl -m g:dev:r report.txt
getfacl report.txt
```

You can also combine entries. For example, a different project might give `ivan` and `dev` read and write access while allowing `oleg` only to read.

```bash
setfacl -m u:ivan:rw,u:oleg:r,g:dev:rw report.txt
```

## Check the mask when access is more limited than expected

With an extended access ACL, the group bits shown by `ls -l` reflect the **mask**. The owning group's own entry appears in `getfacl`. Changing the group bits with `chmod` changes the mask and can affect several entries at once.

For example, suppose someone has reduced the mask to `r--`.

```bash
ls -l report.txt
```

```text
-rw-r-----+ 1 user user ...
```

The trailing `+` signals additional access information. Run `getfacl report.txt` to check the entries. Even if `user:ivan:rw-` is still present, the intersection of `rw-` and `r--` leaves `ivan` with **read access only**. The mask leaves the owner and `other` entries unchanged.

## Share a directory and set inheritance

Grant `ivan` access to the project directory itself.

```bash
setfacl -m u:ivan:rwx project_dir
```

For [[Linux_Directory_Permissions|directory permissions]], `r` lists names, `x` allows traversal and lookup by name, and `w` together with `x` normally allows creating and removing entries. Without `x`, a user may see names yet be unable to open the files.

To have newly created files and subdirectories inherit an entry for `ivan`, set the directory's **default ACL**.

```bash
setfacl -d -m u:ivan:rwx project_dir
getfacl project_dir
```

Look for `default:user:ivan:rwx`. Existing children keep their permissions. The mode requested by the creating program limits the inherited permissions, so a regular file created with mode `0666` does not grant execute access through this entry.

Use `chmod` when owner, group, and other permissions cover the requirement. Use an ACL when you need exceptions for particular people or groups without changing ownership. For a single file, this command grants `ivan` read and write access.

```bash
setfacl -m u:ivan:rw file.txt
```
