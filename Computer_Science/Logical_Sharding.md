---
title: Logical Sharding in PostgreSQL
aliases:
  - Logical Shards
  - PostgreSQL Sharding
  - Shard Map
  - How to scale PostgreSQL via sharding
  - How Instagram Scaled PostgreSQL to Two Billion Users
tags:
  - postgresql
  - postgres
  - sharding
  - databases
  - distributed-systems
  - backend
  - system-design
  - scalability
  - mpp
---

# Logical Sharding in PostgreSQL

A **logical shard** is a group of rows with a stable ID. A routing function assigns each row to a shard, and a **shard map** tells the application which PostgreSQL cluster currently stores it.

![[Pasted image 20261230171613.png | 900]]

## How a request finds its data

Suppose the application routes users directly to clusters by computing `user_id % cluster_count`. Adding a third cluster changes the route for user `106` from A (`106 % 2 = 0`) to B (`106 % 3 = 1`), even though the data is still on A.

Instead, define eight logical shards and use `user_id` as the **shard key**. Each shard can have its own PostgreSQL schema containing that shard’s `users` and `photos` tables.

```python
shard_map = ["A", "A", "A", "A", "B", "B", "B", "B"]
user_id = 106
shard_id = user_id % 8
cluster = shard_map[shard_id]
```

To add cluster C, move selected shards and update their map entries.

| Cluster | Before | After |
| --- | --- | --- |
| A | S0, S1, S2, S3 | S0, S1 |
| B | S4, S5, S6, S7 | S4, S5, S7 |
| C | — | S2, S3, S6 |

**User 106 stays in S2** because `106 % 8 = 2`. The application now reads `s2.photos` on C. All routers must agree on the function and shard count. Changing either can redistribute rows across logical shards.

## Choosing a shard key

Choose a key that keeps frequent queries and transactions local. With `user_id`, one query can fetch all photos by user `106`. A feed spanning hundreds of authors may need many clusters, so the application can precompute and cache it.

Measure requests and data volume per shard. One popular author can overload S2 even if every shard has the same row count. Moving S2 relieves A, but all requests for the author still reach one cluster.

## Moving S2 safely

1. Prepare a compatible schema on C. Copy a consistent snapshot of S2 while A continues to serve writes.
2. Apply subsequent changes on C using logical replication or another change stream.
3. Block new writes to S2 on A, drain in-flight writes, and apply the last committed changes on C.
4. Publish a new map version pointing S2 to C and enable writes there. Verify the data and routing before removing the old copy.

**Fencing** prevents the old owner from accepting writes after the move. If a router still sends a write to A, A must reject it so the router can refresh its map. A cache timeout alone leaves a window in which both clusters could accept writes.

## What stays local

- **Transactions.** One PostgreSQL transaction can update a user and their photos in the same database. Independent commits on A and C can succeed or fail separately. Atomic commit across clusters requires coordination such as [[Протокол Two-Phase Commit - 2PC|two-phase commit]]. A [[Паттерн Saga|saga]] allows intermediate states and uses compensating actions.
- **Uniqueness.** Two shards can issue the same local photo ID. Use `(shard_id, local_id)` as the global identifier. The logical shard ID survives a move.
- **Failover.** Each cluster can have a primary and replicas. If a stable endpoint follows the new primary, failover leaves the shard map unchanged. Reads from replicas may lag behind writes.

## When to shard

Use connection pooling such as PgBouncer for excessive connections. Tune queries and indexes, then consider caching or replicas for read pressure. **Shard when storage or sustained write demand exceeds what one primary can handle and most operations fit within one shard.**

The [Instagram PostgreSQL scaling case study](https://www.youtube.com/watch?v=YLoYcwnqVzM) illustrates schema-based shards, precomputed feeds, and IDs that encode the logical shard.
