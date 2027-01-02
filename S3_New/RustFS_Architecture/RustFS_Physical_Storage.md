---
title: "RustFS Physical Storage"
aliases:
  - "RustFS Object Placement and Disk Layout"
  - "S3: урок 24"
tags:
  - s3
  - rustfs
  - disks
  - erasure-set
  - metadata
  - course
---

# RustFS Physical Storage

RustFS maps an S3 object to a storage pool, an erasure set and drives. Follow `report.pdf` from a client request to the physical media, then inspect a Docker volume through a read-only mount.

## The S3 address and the storage path

```text
Bucket: s3-course-lesson1
Key:    lesson24/report.pdf

S3 URI: s3://s3-course-lesson1/lesson24/report.pdf
```

The bucket is a logical container. The key identifies an object inside it. Neither tells the client which device holds the bytes. A version ID can select a particular version of the key.

```mermaid
flowchart TB
    A["Client: PUT bucket/key"] --> B["RustFS: S3 API"]
    B --> C["Storage layer chooses placement"]
    C --> D["RustFS files and metadata"]
    D --> E["Filesystem and device"]
```

The S3 layer checks access and handles the requested operation. The storage layer chooses devices, encodes bytes, persists metadata and retrieves the chosen version. Even if a key like `photos/cat.jpg` resembles a path, opening `/data/photos/cat.jpg` on the host is no substitute for GET. RustFS can represent that key with version directories, fragments and metadata.

## From physical media to a RustFS process

### Device and filesystem

A hard disk drive (HDD) or solid-state drive (SSD) is a physical device. Linux might expose an NVMe SSD as `/dev/nvme0n1`. A filesystem such as ext4 or XFS organizes files and directories on a block device.

```text
Physical SSD
  └── partition / filesystem
       ├── /home/...
       └── /var/lib/docker/...
```

A directory such as `/srv/rustfs/data` identifies a location in that namespace. Hundreds of directories can share the same physical device. A **failure domain** groups components that can fail together. All directories on one SSD share its failure domain. RustFS supplies the concepts of bucket, version and erasure set above this filesystem.

### Docker mount

| Mount | Example | Who selects the backing location? |
| --- | --- | --- |
| Bind mount | `/srv/rustfs:/data` | An operator chooses a host path |
| Named volume | `rustfs-data:/data` | Docker manages a named volume |

This Compose excerpt connects Docker storage and RustFS configuration.

```yaml
services:
  rustfs:
    environment:
      RUSTFS_VOLUMES: /data
    volumes:
      - rustfs-data:/data

volumes:
  rustfs-data:
```

Docker creates or reuses the volume and mounts it at `/data` inside the container. RustFS reads `RUSTFS_VOLUMES` and writes its own structures there. Removing the container while retaining the named volume preserves these files.

### Storage endpoint, drive and node

A **storage endpoint** addresses a local or remote storage path. Examples include

```text
/data
/data/disk1
/data/disk2
http://node1:9000/data/disk1
```

A **drive** is the storage unit represented by such an endpoint in the topology. Map separate drives to independent devices when planning fault tolerance. Four directories on one device still share one physical failure.

A **node** is a running RustFS server. It serves S3 requests and owns one or more storage endpoints. Several nodes can participate in the same [[RustFS_Cluster_Architecture|distributed topology]].

```mermaid
flowchart TB
    C["AWS CLI / browser"] -->|"S3 HTTP :9000"| R["One RustFS node"]
    R --> V["Storage endpoint: /data"]
    V --> M["Docker mount: rustfs-data"]
    M --> F["Host filesystem"]
    F --> P["Physical SSD / HDD"]
```

Single-node, single-disk (SNSD) storage has one endpoint and no spare device from which to reconstruct lost bytes.

## Pools and erasure sets

Suppose a system has twelve drives. To tolerate device failures it must place data on a known group of devices and be able to find that group again.

A **pool** groups storage endpoints and contains one or more erasure sets. Its health and available space can affect new placements. A separate pool can supply additional [[RustFS_Capacity_And_Scaling|capacity]]. Docker volumes and disk arrays operate at other layers.

An **erasure set** is a fixed group of drives within the pool. RustFS encodes and reconstructs an object's data inside the selected set.

```mermaid
flowchart TB
    K["Cluster RustFS"] --> P["Pool A"]
    P --> S1["Erasure set 1"]
    P --> S2["Erasure set 2"]
    S1 --> D1["Drive 1"]
    S1 --> D2["Drive 2"]
    S1 --> D3["Drive 3 ... 6"]
    S2 --> D4["Drive 7"]
    S2 --> D5["Drive 8"]
    S2 --> D6["Drive 9 ... 12"]
```

This diagram illustrates two sets of six. The initialized topology determines actual widths and persists them. Twelve drives alone do not imply this split.

- Suppose `report.pdf` is in the first set on drives 1–6.
- Suppose `video.mp4` is in the second on drives 7–12.
- Losing drive 2 removes one fragment of the report. The video retains all its fragments.

## What one drive holds

A **shard** is one encoded fragment. Data shards carry portions of the payload. Parity shards carry computed redundancy. With $K$ data and $M$ parity shards, the set has $N=K+M$ positions. In the Reed–Solomon model any $K$ valid fragments of a stripe suffice for reconstruction.

```text
One object → EC 4+2

Drive 1  →  Data shard 1
Drive 2  →  Data shard 2
Drive 3  →  Data shard 3
Drive 4  →  Data shard 4
Drive 5  →  Parity shard 1
Drive 6  →  Parity shard 2
```

For a 40 MiB example, four data shards contribute about 10 MiB each. Two parity shards add another 20 MiB, giving 60 MiB in total. Three complete replicas would consume 120 MiB. Two missing shards still leave four, while three losses exceed this layout's recovery limit.

Block sizes, metadata, checksums and versions make actual filesystem usage different. See [[RustFS_Erasure_Coding|erasure coding]] for the cost comparison.

> [!important] The example deliberately selects 4+2
> The referenced RustFS configuration describes automatic parity of three on six drives, giving 3+3. Verify the recorded coding geometry before estimating actual tolerance.

## How RustFS chooses drives

```text
PUT /s3-course-lesson1/lesson24/report.pdf
```

1. **Select a pool.** For a new write RustFS considers eligible pools, their availability and free capacity.
2. **Select a set.** The stored distribution algorithm maps the key to a set. A hash maps an input string to a number. The exact algorithm depends on the format.
3. **Distribute shards.** Assign shard positions to drives inside the chosen set. Two keys in that same set can have different shard orders.
4. **Commit data and metadata.** Each participating drive receives its own encoded contents and associated metadata. Acknowledgment depends on [[RustFS_Consistency_And_Quorum|write quorum]].

A toy example with zero-based numbering illustrates the second step. Here `mod` takes the remainder. Use the implementation's placement data for real lookups.

```text
Two candidate sets numbered 0 and 1
Illustrative hash value for report.pdf = 137
137 mod 2 = 1 → set 1
```

The next example illustrates the third step.

```text
Object A, set 1:   drive 1 → shard 1, drive 2 → shard 2, ...
Object B, set 1:   drive 1 → shard 4, drive 2 → shard 5, ...
```

The storage metadata records the actual distribution and shard index. **Placement selects the group. Distribution assigns positions inside that group.**

## Files inside the data directory

The **payload** is the content a client receives through GET. Public metadata includes `Content-Type`, `ETag` and user-defined `x-amz-meta-*` values. RustFS also needs internal metadata to track version history, coding geometry and physical layout.

### `xl.meta` and inline data

The binary `xl.meta` file can describe multiple versions of one key. Participating drives hold the metadata needed for consistent reads and repair. A JSON response from HeadObject lacks the internal representation and cannot replace this file.

For a small object such as a 20-byte `note.txt`, the payload may live **inline** in `xl.meta`. The inline threshold depends on the build and configuration. One example cannot establish the threshold.

### Data files and service structures

Larger payloads may have files such as `part.1` or `part.2` under an internal data identifier. On each drive these can contain encoded fragments.

| Term | Meaning |
| --- | --- |
| Multipart upload | A client uses [[S3_Multipart_Upload\|UploadPart]] requests to send one object |
| `part.N` | An internal storage file, possible even after one PUT |
| Shard | An encoded fragment associated with a drive |

The `.rustfs.sys` area holds internal configuration and service structures. The following tree illustrates possible relationships. Versioning, lifecycle, outstanding uploads and the software build can all change the observed tree.

```text
/data/                        ← storage endpoint inside the container
├── .rustfs.sys/              ← service area
└── s3-course-lesson1/        ← internal bucket area
    └── lesson24/
        ├── small.txt/
        │   └── xl.meta      ← may hold inline payload
        └── large.bin/
            ├── xl.meta      ← metadata and version records
            └── <data-id>/
                └── part.1   ← data or encoded fragment
```

The data ID is internal. To serve GET, RustFS must resolve the version, consult metadata, read sufficient fragments and verify the data.

## Compare deployment modes

### Single node, single disk (SNSD)

```text
RustFS node 1
    └── /data  →  one storage endpoint
```

One named volume can survive container recreation. If its only disk is destroyed after uploading `photo.jpg`, recovery requires a separate copy.

### Single node, multiple disks (SNMD)

```text
RustFS node 1
    ├── SSD 1
    ├── SSD 2
    ├── SSD 3
    ├── SSD 4
    ├── SSD 5
    └── SSD 6
```

With independent drives, the coding scheme may tolerate disk loss. In the illustrative 4+2 case two failures leave four fragments. A server outage still makes all six drives inaccessible together.

### Multiple nodes, multiple disks (MNMD)

```text
Node A → SSD 1, SSD 2
Node B → SSD 3, SSD 4
Node C → SSD 5, SSD 6
Node D → SSD 7, SSD 8
```

The storage engine contacts peers across the network. If both drives on node A belong to the same set, losing A removes two shards of each affected object. Check the actual per-set losses and read/write thresholds. Several Docker containers on one host simulate peer communication but share physical hardware.

## Follow `report.pdf` end to end

In this worked example a single pool contains one set of six independent drives configured for 4+2.

1. The client sends PUT for `lesson24/report.pdf`. RustFS checks the request and resolves the pool and set.
2. The encoder processes blocks, computes parity and assigns shard positions for this key.
3. Drives store their respective data and metadata. RustFS confirms the request when its write conditions hold.
4. A later GET selects the version and reads sufficient consistent shards. The client receives one document under one key.

```mermaid
flowchart TB
    A["PUT s3://bucket/lesson24/report.pdf"] --> B["RustFS: select a pool and set"]
    B --> C["EC: 4 data + 2 parity"]
    C --> D1["Drive 1: shard"]
    C --> D2["Drive 2: shard"]
    C --> D3["Drive 3: shard"]
    C --> D4["Drive 4: shard"]
    C --> D5["Drive 5: shard"]
    C --> D6["Drive 6: shard"]
    D1 --> G["GET: reconstruct one object"]
    D2 --> G
    D3 --> G
    D4 --> G
    D5 --> G
    D6 --> G
```

## Lab on a single Docker volume

Use Linux, `fish`, Docker, a running [[RustFS_Local_Deployment|single-node RustFS service]] named `rustfs` and [[S3_AWS_CLI_Setup|AWS CLI credentials]] for the local `s3-course-lesson1` bucket. The exercise writes two disposable test keys. Reserve `lesson24/` for this purpose.

### 1. Compare a small object and an 8 MiB object

```fish
cd ~/s3-course/lesson-01
set -gx AWS_PROFILE rustfs-lab
docker compose ps
```

```fish
printf 'Hello from lesson 24!\n' > lesson24-small.txt

dd if=/dev/urandom of=lesson24-large.bin bs=1M count=8 status=none
```

```fish
aws --endpoint-url http://127.0.0.1:9000 --region us-east-1 \
    s3api put-object \
    --bucket s3-course-lesson1 \
    --key lesson24/small.txt \
    --body lesson24-small.txt

aws --endpoint-url http://127.0.0.1:9000 --region us-east-1 \
    s3api put-object \
    --bucket s3-course-lesson1 \
    --key lesson24/large.bin \
    --body lesson24-large.bin
```

Check that both uploads succeed. Inspect the logical names and sizes through S3.

```fish
aws --endpoint-url http://127.0.0.1:9000 --region us-east-1 \
    s3api list-objects-v2 \
    --bucket s3-course-lesson1 \
    --prefix lesson24/ \
    --query 'Contents[].{Key:Key,Size:Size}' \
    --output table
```

Expect the two keys under the prefix. The slash is part of each key. The list need not contain a separate directory entry.

### 2. Locate the mount

```fish
set CID (docker compose ps -q rustfs)

docker inspect $CID \
    --format '{{range .Mounts}}{{println .Type .Name .Source .Destination}}{{end}}'

docker exec $CID printenv RUSTFS_VOLUMES
```

A named volume might produce this output.

```text
volume  s3course_rustfs-data  /var/lib/docker/volumes/.../_data  /data
/data
```

Read the first line as mount type, volume name, source in the Docker environment and destination inside the container. The second line tells you which path RustFS uses. Use `lsblk -f` and `findmnt` on the Docker host to identify the device behind that source.

### 3. Inspect files read-only

> [!warning] Preserve the internal layout
> Never edit, rename or delete `xl.meta`, `part.*`, `format.json` or `.rustfs.sys`. A live volume listing cannot serve as a consistent backup.

```fish
set VOL (docker inspect $CID \
    --format '{{range .Mounts}}{{if and (eq .Destination "/data") (eq .Type "volume")}}{{.Name}}{{end}}{{end}}')

echo $VOL
```

Continue only when `$VOL` holds the actual named volume mounted at `/data`. If the mount type is `bind`, inspect its source with read-only tools on the host. Skip the named-volume commands.

```fish
docker run --rm --network none \
    --mount "type=volume,source=$VOL,target=/read,readonly" \
    alpine:3.20 \
    sh -c 'find /read -type f | head -40'
```

Look separately for metadata and data files.

```fish
docker run --rm --network none \
    --mount "type=volume,source=$VOL,target=/read,readonly" \
    alpine:3.20 \
    sh -c 'find /read -type f -name xl.meta | head -30'
```

```fish
docker run --rm --network none \
    --mount "type=volume,source=$VOL,target=/read,readonly" \
    alpine:3.20 \
    sh -c 'find /read -type f -name "part.*" | head -30'
```

A small object may have only an `xl.meta` entry. The larger file may have separate parts. A missing `part.1` alone tells you very little about object availability. Use HEAD or GET to check.

### 4. Verify the logical payload

```fish
aws --endpoint-url http://127.0.0.1:9000 --region us-east-1 \
    s3api get-object \
    --bucket s3-course-lesson1 \
    --key lesson24/large.bin \
    lesson24-downloaded.bin

sha256sum lesson24-large.bin lesson24-downloaded.bin
cmp lesson24-large.bin lesson24-downloaded.bin
```

Matching SHA-256 digests and a silent `cmp` verify the round trip. This single-drive experiment cannot establish tolerance to disk failures.

## Exercises

### Identify each layer

```yaml
volumes:
  - rustfs-data:/data
environment:
  RUSTFS_VOLUMES: /data
```

Which setting belongs to Docker? Which does RustFS consume? Does `/data` prove physical independence? Why would editing `docs/a.txt` inside the volume bypass essential storage operations?

### Reason about a set

For a pool of two six-drive sets, place `report.pdf` in the first set with 4+2 coding. How many sets contain its shards? How many valid fragments are needed? Compare two lost drives in the first set with one in the second.

### Interpret the observed files

```text
.../small.txt/xl.meta
.../large.bin/xl.meta
.../large.bin/<data-id>/part.1
```

Explain how `small.txt` can still be readable, why HeadObject cannot replace `xl.meta` and why an internal part may differ from the original bytes.

### Count physical failure domains

Place `/srv/d1` through `/srv/d4` on one SSD. Count independent physical devices and predict what remains accessible after that SSD fails.

**Check your model.** Docker manages the mount, RustFS manages the internal layout and S3 presents the logical key. Only one set contains the example object's shards and four suffice for reconstruction. The second set contributes none. Four paths on one SSD give one shared physical failure domain.

## Sources

1. [RustFS — Erasure Coding: geometry, distribution, inline data and `xl.meta`](https://github.com/rustfs/rustfs/blob/main/docs/architecture/erasure-coding.md)
2. [RustFS — Placement and Repair Invariants](https://github.com/rustfs/rustfs/blob/main/docs/architecture/placement-repair-invariants.md)
3. [RustFS — ECStore Layout Boundary](https://github.com/rustfs/rustfs/blob/main/docs/architecture/ecstore-layout-boundary.md)
4. [RustFS — Cluster Lifecycle Operations](https://github.com/rustfs/rustfs/blob/main/docs/operations/cluster-lifecycle-operations.md)
5. [RustFS — installation modes SNSD/SNMD/MNMD](https://docs.rustfs.com/en/installation/linux)
6. [RustFS — Docker installation](https://docs.rustfs.com/en/installation/container)
7. [RustFS — CLI Reference and parameters `RUSTFS_VOLUMES`](https://docs.rustfs.com/en/reference/cli)

The original lab references were checked on 2026-10-28. Verify version-specific behavior against your deployed build.
