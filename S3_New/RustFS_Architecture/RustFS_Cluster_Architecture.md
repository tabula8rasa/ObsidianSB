---
title: "RustFS Cluster Architecture"
aliases:
  - "Distributed RustFS"
  - "S3: урок 26"
tags:
  - s3
  - rustfs
  - cluster
  - docker-compose
  - erasure-coding
  - course
---

# RustFS Cluster Architecture

A **RustFS cluster** exposes one S3 namespace through multiple servers. A client can upload `lab/test.txt` through node 1 and read the same object through node 2.

## Components

- A **node** is a RustFS process that handles requests and participates in storage.
- A **drive** or storage endpoint is a storage path owned by a node. One node can provide multiple drives.
- A **pool** groups storage endpoints into **erasure sets**. A set holds the data and parity shards for an object.
- **Remote procedure calls (RPCs)** let a node coordinate operations and access peers' drives.
- A **load balancer** directs clients to reachable servers. It adds entry points without creating object replicas.

```mermaid
flowchart TB
    C[S3 client] --> LB[Load balancer or direct access]
    LB --> N1[Node 1]
    LB --> N2[Node 2]
    LB --> N3[Node 3]
    LB --> N4[Node 4]
    N1 <-->|RPC| N2
    N2 <-->|RPC| N3
    N3 <-->|RPC| N4
    N1 --> D1[(Drive 1)]
    N2 --> D2[(Drive 2)]
    N3 --> D3[(Drive 3)]
    N4 --> D4[(Drive 4)]
```

The diagram shows a few peer connections. Nodes can communicate beyond the adjacent pairs shown.

## Follow a request

1. An available node receives `PUT bucket/key` and checks the request.
2. The storage engine resolves a pool and set and contacts local and remote drives.
3. RustFS writes shards and version metadata under its [[RustFS_Erasure_Coding|coding]] and [[RustFS_Consistency_And_Quorum|quorum]] rules.
4. Another node can accept GET, locate the version and serve the reconstructed bytes.

The four-node example assigns every node the same storage and S3 responsibilities. An administrative task may elect a coordinator without requiring all client traffic to pass through it.

## Map endpoints to hardware

```text
node1 -> /data (volume node1_data) -> host SSD
node2 -> /data (volume node2_data) -> host SSD
node3 -> /data (volume node3_data) -> host SSD
node4 -> /data (volume node4_data) -> host SSD
```

All nodes share one list, `http://node{1...4}:9000/data`. Docker resolves names inside the network. The host reaches node 1 on port `9100` and node 2 on `9102`. The internal `/data` suffix denotes a storage path. Clients address the S3 API at the root of each published endpoint.

A common host and disk still represent a single physical failure domain. For a deployment with four drives per node, count how many shards of **each set** disappear together. Changing the endpoint list on an initialized pool can invalidate its persisted layout. See [[RustFS_Capacity_And_Scaling|pool expansion]].

## Check your model

Use the [[RustFS_Cluster_Deployment|four-node lab]] to compare a PUT through one endpoint with a GET through another. Then consider three changes.

- If node 1 stops, what happens to a client pinned to its port?
- If node 2 still serves the bytes, what does that establish?
- If the host disk fails, which volumes remain?

A client needs a reachable entry point even when the data survives. Matching bytes demonstrate a shared namespace in this setup. All four volumes depend on the same device.

## Sources

1. [RustFS — Multiple Node Multiple Disk Installation](https://docs.rustfs.com/en/installation/linux/multiple-node-multiple-disk)
2. [RustFS — Docker installation](https://docs.rustfs.com/en/installation/container/docker)
3. [RustFS — EC Configuration (automatic parity)](https://docs.rustfs.com/en/installation/requirement/ec-configuration)
4. [RustFS — Cluster lifecycle operations (immutable layout)](https://github.com/rustfs/rustfs/blob/main/docs/operations/cluster-lifecycle-operations.md)
5. [RustFS — Cluster Compose reference](https://github.com/rustfs/rustfs/blob/main/.docker/compose/docker-compose.cluster.yaml)

The original lab references were checked on 2026-10-28. Verify version-specific behavior against your deployed build.
