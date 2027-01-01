---
title: "09. The containerd Snapshotter and OverlayFS"
aliases:
  - "OverlayFS"
  - "containerd Snapshots and OverlayFS"
tags:
  - docker
  - containerd
  - overlayfs
---

# 09. The containerd Snapshotter and OverlayFS

Trace a file from an image layer to the root filesystem (`rootfs`) a container sees as `/`. The **snapshotter** prepares the directories and mount options. Linux **OverlayFS** presents those directories as one tree, letting containers share unchanged files.

## How OverlayFS chooses a file

Suppose two directories contain these files.

```text
lower/
├── a.txt
├── b.txt
└── etc/
    └── config
```

```text
upper/
├── b.txt
└── c.txt
```

Mount them together and a process sees this tree.

```text
merged/
├── a.txt
├── b.txt
├── c.txt
└── etc/
    └── config
```

The process reads `a.txt` and `etc/config` from `lower` and `c.txt` from `upper`. Both directories contain `b.txt`. The upper file takes precedence, while `lower/b.txt` stays on disk.

| Name | Example | Role |
| --- | --- | --- |
| `lowerdir` | `/lower` | One or more directories that OverlayFS treats as read-only sources |
| `upperdir` | `/upper` | New and changed files for this writable mount |
| `workdir` | `/work` | Private workspace for the kernel during copy-up, renames and other atomic operations |
| Merged tree | `/merged` | Mount point where the process sees the combined result |

The following command illustrates the mount in a disposable Linux environment with mount privileges and four existing directories. Start with an empty `/merged` and an empty `/work`. Keep `workdir` on the same filesystem as `upperdir`, for example by placing `/container/upper` and `/container/work` together on `/dev/sda1`.

```bash
mount -t overlay overlay \
    -o lowerdir=/lower,upperdir=/upper,workdir=/work \
    /merged
```

Only `lowerdir` and `upperdir` contribute visible files. Leave the contents of `workdir` to the kernel. The name `merged` is a convention. Docker can use a container ID as the mount point name.

### Multiple lower directories

```text
lowerdir=/layer3:/layer2:/layer1
```

OverlayFS searches the lower directories from left to right, starting with `layer3`. If only `layer1/etc/config` and `layer2/etc/config` exist, a lookup of `etc/config` finds the version in `layer2`. An upper file at the same path would take priority over all three.

## What changes on the first write

Consider a lower directory with an nginx configuration file.

```text
/lower/
├── etc/
│   └── nginx.conf
├── usr/
└── var/
```

Reading the file through the merged tree leaves it in place. Suppose a process sees that tree as `/` and appends a line. This example changes the configuration and can make it invalid. Use a disposable copy.

```bash
echo "test" >> /etc/nginx.conf
```

OverlayFS first copies the lower file to the writable directory, an operation called **copy-up**.

```text
/lower/etc/nginx.conf
        │
        │ copy-up
        ▼
/upper/etc/nginx.conf
```

The process appends to the upper copy. Future lookups through this mount find the changed file. Other mounts with their own upper directories can still see the original. This is **copy-on-write**. A small write can require copying a whole file, while ordinary reads need no private copy.

## How containerd prepares a mount

The Linux host in this example reports these lines in `docker info`.

```text
Storage Driver: overlayfs
driver-type: io.containerd.snapshotter.v1
```

This setup uses the containerd image store and the containerd `overlayfs` snapshotter. Docker's older `overlay2` graph driver also uses Linux OverlayFS, but its storage layout differs.

The snapshotter is a containerd plugin. It tracks parent relationships between snapshots and keeps the unpacked filesystem objects under `snapshots/<N>/fs`.

```text
/var/lib/containerd/
└── io.containerd.snapshotter.v1.overlayfs/
    ├── metadata.db
    └── snapshots/
```

When containerd unpacks layer A from `A.tar.gz`, it creates the first filesystem state. To unpack layer B, it applies B's changes on top of A. The snapshotter records A as B's parent. The image uses **committed snapshots**, which are read-only. Creating a writable container adds an **active snapshot** above the chain.

For three committed snapshots A, B and C, with C on top, the mount options have this shape.

```text
lowerdir=C:B:A
upperdir=U
workdir=W
```

Here U holds the active snapshot's files and W is its workspace. A directory such as `snapshots/28/fs` can contain actual files and directories like these.

```text
snapshots/28/fs/
├── bin
├── etc
├── lib
├── usr
└── var
```

Even if `proc`, `sys` or `dev` directories exist in a snapshot, the live filesystems mounted there at runtime belong to the container's mount environment.

## Trace a read and a write

Suppose the image occupies snapshots 35 through 41. Snapshot 42 belongs to this container. The kernel combines the lower directories with the active snapshot at mount time.

```text
snapshot41/fs ───────┐
snapshot40/fs ───────┤
snapshot39/fs ───────┤
...                   ├─────┐
snapshot35/fs ───────┘     │
                           │
snapshot42/fs ─ upperdir ──┼── OverlayFS
                           │
snapshot42/work ─ workdir ─┘
                           │
                           ▼
                       merged rootfs
                           │
                           ▼
                           /
                  ┌────────┼────────┐
                  ▼        ▼        ▼
                 etc      usr      var
```

A process that reads the Bash executable can get its bytes directly from `snapshot35/fs/usr/bin/bash` if that is the only copy. This illustrative command sends binary data to standard output.

```bash
cat /usr/bin/bash
```

Now suppose the nginx configuration comes from snapshot 36.

> [!warning] The following append can make the nginx configuration invalid. Use only a disposable container.

```bash
echo "test" >> /etc/nginx/nginx.conf
```

```text
snapshot36/fs/etc/nginx/nginx.conf
                │
                │ copy-up
                ▼
snapshot42/fs/etc/nginx/nginx.conf
```

Only the copy in snapshot 42 changes. The mount gives the process a complete root directory without creating another full copy on disk.

## Practice with two root mounts

Set `ID` to the name or ID of each running container in turn and obtain its main process ID (`PID`) on the host. Read the line whose mount point is `/`.

```bash
PID=$(docker inspect --format '{{.State.Pid}}' "$ID")
```

```bash
sudo awk '$5 == "/"' /proc/"$PID"/mountinfo
```

Compare these excerpts from two containers. Which files can they share? Where would each write a new file under `/`?

```text
lowerdir=.../snapshots/31/fs:.../snapshots/28/fs,
upperdir=.../snapshots/32/fs,
workdir=.../snapshots/32/work
```

```text
lowerdir=.../snapshots/33/fs:.../snapshots/28/fs
upperdir=.../snapshots/34/fs
```

**Check your answer.** Both mounts reference snapshot 28. They can share its files even though the nearer lower directories differ. Container-specific intermediate snapshots can add entries such as 31 and 33. The two writable directories belong to snapshots 32 and 34. Use mount options to identify shared parents and private writes.

Related topics include [[06_Docker_Filesystem_Layers_And_Rootfs|filesystem layers and rootfs]] and [[14_Docker_Linux_Namespaces|Linux namespaces and unshare]].

---

[[00_Docker_Index|Course index]] · [[08_Docker_Content_Store_Exercises|← 08. Tracing a Docker Pull Through the Content Store]] · [[09_Docker_Snapshotter_And_OverlayFS_Exercises|09. Inspect a Docker Container’s Root Filesystem →]]
