---
title: "RustFS Erasure Coding"
aliases:
  - "Reed–Solomon and Replication"
  - "S3: урок 25"
tags:
  - s3
  - rustfs
  - replication
  - erasure-coding
  - fault-tolerance
  - course
---

# RustFS Erasure Coding

**Erasure coding (EC)** divides data into fragments called *shards*. In a 4+2 layout, any four intact shards can reconstruct the original bytes, even when two are parity shards.

## Three ways to keep data available

| Mechanism | Representation | Tolerated loss |
| --- | --- | --- |
| Three-way replication | Three complete copies | Two independent copies |
| Erasure coding | $K$ data and $M$ parity shards | Up to $M$ shards in one set |
| Bucket or site replication | Object versions on another deployment | A site, if the other copy arrived and survives independently |

Amazon S3 offers Same-Region Replication (SRR) and Cross-Region Replication (CRR). [[S3_Bucket_Replication|Bucket replication]] and [[RustFS_Site_Replication|site replication]] transfer objects. Each installation manages local redundancy separately.

## What 120 MiB costs

With three replicas, disks A, B and C each hold 120 MiB. The total is 360 MiB and a single surviving replica suffices. Three files on one solid-state drive (SSD) share a physical failure domain.

In a 4+2 example, the encoder splits the payload into four 30 MiB data shards and computes two 30 MiB parity shards. Neither parity disk holds a complete copy.

```mermaid
flowchart LR
    O[Object] --> E[Reed–Solomon encoder]
    E --> D1[Data 1]
    E --> D2[Data 2]
    E --> D3[Data 3]
    E --> D4[Data 4]
    E --> P1[Parity 1]
    E --> P2[Parity 2]
```

Reed–Solomon is a maximum distance separable code. For $N=K+M$, **any $K$ valid shards of the same stripe and version** suffice. For logical size $S$ and ideal efficiency $\eta$,

$$
\eta=\frac{K}{K+M},\qquad S_{\text{physical}}=S\frac{K+M}{K}.
$$

| Scheme | Tolerable losses | Useful share | Space for 120 MiB |
| --- | ---: | ---: | ---: |
| Three replicas | 2 copies | 33.33% | 360 MiB |
| 4+2 | 2 shards | 66.67% | 180 MiB |
| 8+4 | 4 shards | 66.67% | 180 MiB |

Both EC examples have $M/K=0.5$. Doubling the width doubles tolerable shard losses while keeping the same overhead. Actual [[RustFS_Physical_Storage|disk usage]] also depends on block rounding, small objects, metadata, checksums, versions and free-space reserves.

## Can a client read the object?

Reconstruction needs $K$ good shards. RustFS also needs a reachable entry point, working networking and agreement about version metadata. In this model the basic read threshold is $K$. The basic write threshold is $K$ when $K>M$ and $K+1$ when $K=M$. See [[RustFS_Consistency_And_Quorum|consistency and quorum]].

Count losses **within the selected erasure set**. A failed node holding three shards of one 4+2 set exceeds its tolerance. Two failed nodes holding one shard each might leave four intact.

## Simulate the boundary

Run this Python 3 example without a server. It checks the shard count alone and assumes correct surviving shards and available metadata.

```python
from itertools import combinations

for k, m in [(4, 2), (8, 4)]:
    n = k + m
    print(f"EC {k}+{m}: total {n} shards")
    for lost_count in [m, m + 1]:
        lost = next(combinations(range(n), lost_count))
        available = n - len(lost)
        can_restore = available >= k
        print(f"  lost {lost_count}: remaining {available}; "
              f"recoverable = {can_restore}")
```

For 4+2 expect `True` after two losses and `False` after three. For 8+4 the boundary falls between four and five losses. The script performs no decoding.

## Exercises

1. Calculate the ideal cost of 600 MiB in all three schemes.
2. Of twelve shards in 8+4, eight remain. What changes if one more fails?
3. Place six shards on two nodes, three per node. Can either node survive loss of the other alone?
4. Explain why a remote bucket might survive a disaster that destroys every local shard.

**Check your reasoning.** The costs are 1,800, 900 and 900 MiB. Seven of twelve and three of six both fall below the reconstruction threshold. A remote copy helps only if its failure domain is independent and the required version was delivered.

## Sources

1. [RustFS — Erasure Coding (algorithm, quorum and limits)](https://github.com/rustfs/rustfs/blob/main/docs/architecture/erasure-coding.md)
2. [RustFS — EC Configuration](https://docs.rustfs.com/en/installation/requirement/ec-configuration)
3. [RustFS — Cluster lifecycle operations](https://github.com/rustfs/rustfs/blob/main/docs/operations/cluster-lifecycle-operations.md)
4. [AWS S3 — Replicating objects within and across Regions](https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication.html)

The original lab references were checked on 2026-10-28. Verify version-specific behavior against your deployed build.
