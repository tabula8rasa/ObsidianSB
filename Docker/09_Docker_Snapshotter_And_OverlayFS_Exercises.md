---
title: "09. Inspect a Docker Container’s Root Filesystem"
aliases:
  - "Docker rootfs and OverlayFS Snapshots"
  - "Tracing OverlayFS Mounts with findmnt"
tags:
  - docker
  - containerd
  - overlayfs
---

# 09. Inspect a Docker Container’s Root Filesystem

Find the mount that provides a running container's `/`, identify its backing snapshots and predict where a new file will appear. The worked example follows a Linux Docker Engine host with the containerd image store and the OverlayFS snapshotter.

Use a local Linux host with Docker access, `findmnt` and permission to inspect Docker and containerd directories. The tree listings use `eza`. Use `sudo` for host inspection if needed. Paths and snapshot IDs belong to this host and can differ on yours.

> [!warning] Keep the storage directories read-only during inspection
> Make test changes from inside a disposable container. Editing files directly under Docker or containerd storage can damage managed state.

## 1. Find the running container

List containers and choose a running one. The first command includes stopped containers and usually shortens IDs. The second prints full IDs for running containers.

```bash
docker ps -a
```

```bash
docker ps --no-trunc
```

The example uses the second container in this directory listing.

```text
/var/lib/docker/rootfs/overlayfs/
├── 06d2c5a7d2e616f8fb43e6b3b3f76194421ec93841852540c5088c4b3614cee8/
└── ce5cdcd23cfd6fa39b96477a90411cce722e590e441a355fe565b9ee133480d3/
```

Use your container's full ID in place of the sample.

```bash
ID=ce5cdcd23cfd6fa39b96477a90411cce722e590e441a355fe565b9ee133480d3
```

List the root directory and expand two levels if you want to inspect individual paths.

```bash
ls /var/lib/docker/rootfs/overlayfs/$ID
```

```bash
eza --tree --level 2 /var/lib/docker/rootfs/overlayfs/$ID
```

The sample tree looks like a complete Linux installation.

```text
/var/lib/docker/rootfs/overlayfs/<container-id>/
├── bin -> usr/bin
├── boot
├── dev
├── docker-entrypoint.d
├── docker-entrypoint.sh
├── etc
├── home
├── lib -> usr/lib
├── lib64 -> usr/lib64
├── media
├── mnt
├── opt
├── proc
├── root
├── run
├── sbin -> usr/sbin
├── srv
├── sys
├── tmp
├── usr
└── var
```

**Question.** Does this listing prove Docker copied all the files into that directory? A directory listing tells you which paths are visible. Inspect the mount to find their sources.

## 2. Identify the mount and its options

```bash
findmnt -T /var/lib/docker/rootfs/overlayfs/$ID
```

Check that `TARGET` matches the container's root path and `FSTYPE` is `overlay`. The `-T` option also finds a containing filesystem when a directory has no mount of its own. If you see only the host filesystem, check whether the container is running and whether your host uses this storage layout. You can also inspect the process's `mountinfo` as in the theory lesson.

The default display can truncate the long `OPTIONS` field. Use `-u` for untruncated output.

```bash
findmnt -u -T /var/lib/docker/rootfs/overlayfs/$ID
```

Select just the options and omit the heading.

```bash
findmnt -u -n -o OPTIONS -T /var/lib/docker/rootfs/overlayfs/$ID
```

The original host returned this line.

```text
rw,relatime,lowerdir=/var/lib/containerd/io.containerd.snapshotter.v1.overlayfs/snapshots/51/fs:/var/lib/containerd/io.containerd.snapshotter.v1.overlayfs/snapshots/48/fs:/var/lib/containerd/io.containerd.snapshotter.v1.overlayfs/snapshots/47/fs:/var/lib/containerd/io.containerd.snapshotter.v1.overlayfs/snapshots/46/fs:/var/lib/containerd/io.containerd.snapshotter.v1.overlayfs/snapshots/45/fs:/var/lib/containerd/io.containerd.snapshotter.v1.overlayfs/snapshots/44/fs:/var/lib/containerd/io.containerd.snapshotter.v1.overlayfs/snapshots/43/fs:/var/lib/containerd/io.containerd.snapshotter.v1.overlayfs/snapshots/42/fs,upperdir=/var/lib/containerd/io.containerd.snapshotter.v1.overlayfs/snapshots/52/fs,workdir=/var/lib/containerd/io.containerd.snapshotter.v1.overlayfs/snapshots/52/work,index=off
```

Before reading on, count the lower directories and identify the snapshot that accepts changes.

### Read the three paths

| Mount option | Snapshot paths under `snapshots/` | Meaning |
| --- | --- | --- |
| `lowerdir` | `51/fs:48/fs:47/fs:46/fs:45/fs:44/fs:43/fs:42/fs` | Eight read-only sources in lookup order |
| `upperdir` | `52/fs` | Private writes to this container's overlay |
| `workdir` | `52/work` | Kernel workspace for that writable directory |

The IDs skip 49 and 50. Containerd assigns these numbers internally and may create other snapshots between two members of a chain. Read the order from `lowerdir`. The list alone cannot tell you which entries came from the image and which might be container-specific intermediate snapshots.

## 3. Match the mount to files on disk

Inspect the directories named in the options.

```bash
eza --tree --level 2 \
/var/lib/containerd/io.containerd.snapshotter.v1.overlayfs/snapshots/
```

```text
/var/lib/containerd/
└── io.containerd.snapshotter.v1.overlayfs/
    └── snapshots/
        ├── 42/
        │   ├── fs/
        │   └── work/
        ├── 43/
        │   └── fs/
        ├── 44/
        │   └── fs/
        ├── ...
        ├── 51/
        │   └── fs/
        └── 52/
            ├── fs/
            └── work/
```

For example, the last lower directory is here.

```text
/var/lib/containerd/io.containerd.snapshotter.v1.overlayfs/snapshots/42/fs
```

The directory `42/work` in the listing does not determine the role of snapshot 42 in this mount. The options explicitly name `42/fs` as a lower directory and `52/work` as the active workspace.

```text
snapshot 51/fs ─────┐
snapshot 48/fs ─────┤
snapshot 47/fs ─────┤
snapshot 46/fs ─────┤
snapshot 45/fs ─────┤
snapshot 44/fs ─────┤
snapshot 43/fs ─────┤
snapshot 42/fs ─────┤
                    │
snapshot 52/fs ─────┼── OverlayFS
   upperdir         │
                    │
snapshot 52/work ───┘
   workdir
                    │
                    ▼
/var/lib/docker/rootfs/overlayfs/<container-id>
                    │
                    ▼
                    /
          ┌─────────┼─────────┐
          ▼         ▼         ▼
         etc       usr       var
```

Containerd stores the backing files in `/var/lib/containerd`. Docker exposes the merged tree at a mount point under `/var/lib/docker`. Both paths lead to the same underlying data through different views.

### Distinguish the two Docker directories

Look up the same ID under `/var/lib/docker/containers`. The example host stores container and host configuration, logs, hostname, the hosts file, Domain Name System (DNS) settings, mount information and checkpoints here.

```text
/var/lib/docker/containers/<container-id>/
├── <container-id>-json.log
├── checkpoints/
├── config.v2.json
├── hostconfig.json
├── hostname
├── hosts
├── mounts/
├── resolv.conf
└── resolv.conf.hash
```

Under `/var/lib/docker/rootfs/overlayfs/<container-id>`, you see the container's merged filesystem instead.

```text
/
├── bin
├── etc
├── usr
├── var
└── ...
```

## 4. Trace a new file

Choose a disposable container with a writable root, a user allowed to write to `/` and no existing `/opadpa.txt`. Inside it, run the following command.

```bash
touch /opadpa.txt
```

From the host, check both the merged path and the upper directory. Set `UPPER` to the exact `upperdir` value from your own mount options.

```bash
UPPER=/var/lib/containerd/io.containerd.snapshotter.v1.overlayfs/snapshots/52/fs
sudo ls -l "/var/lib/docker/rootfs/overlayfs/$ID/opadpa.txt"
sudo ls -l "$UPPER/opadpa.txt"
```

**Expected result.** The process sees `/opadpa.txt`. The first host path shows that file through the merged mount. The second locates its backing file in snapshot 52. Writes to separately mounted volumes or bind mounts follow those mounts instead.

Reading an existing lower file such as `/usr/bin/bash` requires no copy. A first data write to a lower file such as `/etc/nginx/nginx.conf` triggers copy-up into the same relative path in the upper directory. Only the upper version changes.

## 5. Compare three containers

Predict the mount options if you run the same nginx image three times. Each command below starts a container in the foreground, so use separate terminals for simultaneous runs.

```bash
docker run nginx
docker run nginx
docker run nginx
```

Repeat steps 1 and 2 for each container. Compare the sets of lower directories and record each upper directory.

```text
                    shared lowerdirs
                   snapshots 42...51
                          │
           ┌──────────────┼──────────────┐
           │              │              │
           ▼              ▼              ▼
     container A    container B    container C
           │              │              │
      upperdir 52     upperdir 53     upperdir 54
```

The diagram uses illustrative IDs. A, B and C can share image data on disk while each has a private `fs` and `work` pair. If A changes a shared image file, B and C still read the original. Some lower entries may also be private to a container.

**Check your result.** Find a common lower path, then identify a different upper path for each writable container. The shared lower files and copy-up on writes explain why three complete directory listings can occupy much less space than three full filesystem copies.

## Reference for a wider host inspection

To compare persistent Docker and containerd data with runtime state, run this optional survey. It clears the terminal and prints four trees, each up to five levels deep.

```bash
clear
eza --tree --level 5 /var/lib/docker/
echo "--------------------------------------------------------"
eza --tree --level 5 /var/lib/containerd/
echo "--------------------------------------------------------"
eza --tree --level 5 /run/docker/
echo "--------------------------------------------------------"
eza --tree --level 5 /run/containerd/
```

---

[[00_Docker_Index|Course index]] · [[09_Docker_Snapshotter_And_OverlayFS_Theory|← 09. The containerd Snapshotter and OverlayFS]] · [[10_Docker_Runtime_Shim|10. The containerd Runtime Shim →]]
