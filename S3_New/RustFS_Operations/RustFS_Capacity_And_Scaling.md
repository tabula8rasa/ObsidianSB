---
title: "RustFS Capacity and Scaling"
aliases:
  - "RustFS Pool Expansion and Rebalancing"
  - "S3: урок 29"
tags:
  - s3
  - rustfs
  - capacity-planning
  - monitoring
  - performance
  - observability
  - course
---

# RustFS Capacity and Scaling

Estimate usable capacity from independent physical devices, then budget for parity, operating headroom and stored versions. Four independent 100 GiB drives with 2+2 coding give at most 200 GiB of logical capacity before overhead.

## Capacity budget

Let $C_{\text{raw}}$ be the sum of physical device capacities. A uniform [[RustFS_Erasure_Coding|erasure coding]] layout has $K$ data and $M$ parity shards. Its ideal logical capacity is

$$
C_{\text{logical}}=C_{\text{raw}}\frac{K}{K+M}.
$$

| Step | Example |
| --- | ---: |
| Raw capacity | $4\times100=400$ GiB |
| Useful fraction | $2/4=50\%$ |
| Ideal logical capacity | 200 GiB |
| Budget after reserving 20% | 160 GiB |

Measure additional costs from metadata, object versions, incomplete multipart uploads, fragmentation, small objects and uneven fill across sets. Check both free blocks and available inodes.

> [!warning] Shared storage
> The four volumes in the [[RustFS_Cluster_Deployment|Docker lab]] may all report space from the same filesystem. Summing these figures counts the same free blocks repeatedly.

```bash
df -h
df -i
lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINTS
```

## Choose the change that solves the problem

| Action | Effect | Constraint |
| --- | --- | --- |
| Add a pool | Adds storage endpoints for placement | Existing objects can stay where they are |
| Rebalance | Moves objects among active pools | Consumes temporary space, CPU, network and disk resources |
| Decommission a pool | Evacuates data before removing a pool | Keep original drives until migration is verified |
| Add client entry points | Distributes incoming requests | Leaves storage capacity and redundancy unchanged |

```mermaid
flowchart LR
    A[Pool A: existing objects] --> C[Add Pool B]
    B[New writes] --> C
    C --> D[New data can land in A or B]
    D --> E[Rebalance moves older objects]
```

RustFS persists endpoint count, set width, drive ordering and pool membership. Appending one drive to an initialized `RUSTFS_VOLUMES` expression can cause the layout check to reject startup. Add a **separate pool** consistently across nodes. Use [[RustFS_Site_Replication|the multi-pool lab]] to inspect placement and rebalance behavior.

## Plan an expansion

1. Verify an independent backup. Capture endpoint and pool lists, drive health, sample object checksums and free space.
2. Prepare a consistent topology for every node. Preserve existing pool expressions and follow the expansion procedure for your build.
3. Verify node readiness, pool membership and reads of previously recorded objects.
4. Decide whether redistribution is necessary. Monitor available space, transfer progress and [[RustFS_Performance_Benchmarking|client latency]] during any rebalance.
5. Read the samples again and compare checksums. Leave `format.json`, `.rustfs.sys`, `xl.meta` and shards untouched.

## Plan for loss of the shared disk

A **recovery point objective (RPO)** bounds the acceptable interval of lost changes. A **recovery time objective (RTO)** bounds the time to restore service. Measure [[S3_Bucket_Replication|asynchronous replication]] lag against the former and rehearse a restore against the latter.

An erroneous deletion can propagate to replicas. Keep an independent backup with its own retention rules and periodically restore sample data from it. If the shared lab disk fails, local parity disappears alongside the data.

## Exercises

1. Budget twelve independent 2 TiB drives with 8+4 coding and a 15% reserve.
2. Outline how you would confirm that an expansion retained existing objects.
3. Choose a recovery source for the loss of every lab volume and explain how to verify its freshness.

**Check.** The first case yields 24 TiB raw, 16 TiB ideal logical and 13.6 TiB after the reserve, before other overhead.

## Sources

1. [RustFS — Cluster Lifecycle Operations](https://docs.rustfs.com/en/operations/cluster-lifecycle)
2. [RustFS — Pool Expansion](https://docs.rustfs.com/en/operations/scaling/storage-pool-expansion)
3. [RustFS — Rebalancing](https://docs.rustfs.com/en/operations/scaling/data-rebalancing)
4. [RustFS — Observability / OTLP](https://docs.rustfs.com/en/operations/observability)
5. [RustFS — Status Check](https://docs.rustfs.com/en/operations/status-check)
6. [RustFS — Node Healing](https://docs.rustfs.com/en/operations/high-availability/node-healing)

The original lab references were checked on 2026-10-28. Verify version-specific behavior against your deployed build.
