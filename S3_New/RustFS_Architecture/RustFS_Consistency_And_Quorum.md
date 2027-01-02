---
title: "RustFS Consistency and Quorum"
aliases:
  - "Read and Write Quorums"
  - "S3: урок 28"
tags:
  - s3
  - rustfs
  - consistency
  - quorum
  - healing
  - fault-tolerance
  - course
---

# RustFS Consistency and Quorum

**Consistency** describes which completed changes a read can observe. **Quorum** describes how many compatible responses the storage engine needs to complete an operation. A client can encounter an unavailable endpoint even when enough shards survive.

## What does a second client see?

Client A uploads `invoice.pdf` and receives a successful response. Client B immediately reads that key through a different endpoint.

```mermaid
sequenceDiagram
    participant A as Client A
    participant S as S3 endpoint
    participant B as Client B
    A->>S: PUT key = version A
    S-->>A: 200 OK
    B->>S: GET key
    S-->>B: Version visible under the consistency model
```

Repeat the sequence with an overwrite. Record the returned bytes and compare the listing and version history. Amazon S3 documents strong read-after-write consistency for object reads and listings in general purpose buckets. Check your RustFS build and topology separately. A successful trial gives evidence for the tested sequence, not a proof for every possible timing.

Two overlapping writes raise another issue. A service can serialize writes while one author still overwrites another's work. [[S3_Versioning|Versioning]] preserves individual versions. [[S3_Concurrent_Writes|Conditional writes]] can reject an update based on stale state. Neither mechanism merges document edits.

## What does the storage engine need?

Assume a single [[RustFS_Erasure_Coding|erasure set]] with $K=2$ data and $M=2$ parity shards. Each node holds one drive.

| Operation | Basic threshold | Additional requirement |
| --- | ---: | --- |
| Reconstruct bytes | 2 | Correct shards of the same stripe |
| Read a version | 2 | Agreement on version metadata |
| Confirm a write | 3 | The symmetric layout uses $K+1$ acknowledgments |

Two disjoint pairs could each reach a threshold of two. Requiring three acknowledgments forces any two successful write groups to overlap. The full implementation also coordinates namespace locks, metadata and network calls.

```text
Drives available   Consequence in the 2+2 model
4                  Reads and writes meet the shard thresholds
3                  Reads and writes still meet the thresholds
2                  Reconstruction possible, write quorum unavailable
1                  Reconstruction impossible from this shard alone
```

A GET with two surviving shards can still fail when `xl.meta` records disagree, locks are unavailable or the entry node cannot reach peers.

## Interpreting symptoms

| Observation | Established fact | Open question |
| --- | --- | --- |
| HTTP endpoint unreachable | This route failed | Can another node serve the key? |
| Storage endpoint offline | Some shards are inaccessible | How many per set? |
| Write quorum unavailable | The write cannot be confirmed | Are older versions readable? |
| Readiness returns 503 | A readiness condition failed | Which operations still succeed? |
| Healing reconstructs shards | Local redundancy improves | Is an external backup available? |

`/health` probes process liveness. `/health/ready` checks dependencies such as storage, identity services and peers. Cluster read and write probes may additionally test quorum and locks. A single node may carry multiple shards of one set, so generalize by counting drives per set.

## Check your reasoning

1. Predict read and write thresholds for 4+2 and 8+4 with the basic RustFS model. Both use $K$ for reads and writes because $K>M$. That gives four and eight respectively.
2. Explain how three healthy nodes can coexist with an unreachable client endpoint.
3. Test a control object using [[RustFS_Cluster_Failures_And_Healing|one and two node failures]]. Compare the observed service response with the calculated thresholds.

## Sources

1. [RustFS — Cluster Lifecycle Operations: layout, quorum, healing](https://docs.rustfs.com/en/operations/cluster-lifecycle)
2. [RustFS — Node Healing](https://docs.rustfs.com/en/operations/high-availability/node-healing)
3. [RustFS — Status Check](https://docs.rustfs.com/en/operations/status-check)
4. [RustFS — Erasure Coding](https://github.com/rustfs/rustfs/blob/main/docs/architecture/erasure-coding.md)
5. [AWS S3 — Consistency model](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html#ConsistencyModel)

The original lab references were checked on 2026-10-28. Verify version-specific behavior against your deployed build.
