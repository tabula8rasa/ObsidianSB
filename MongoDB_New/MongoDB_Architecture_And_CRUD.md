---
title: "MongoDB Architecture and CRUD"
aliases:
  - "MongoDB Architecture, Documents, CRUD, and Indexes"
  - "MongoDB CRUD Operations"
tags:
  - mongodb
  - nosql
  - databases
  - backend
---

# MongoDB Architecture and CRUD

**MongoDB** is a document-oriented NoSQL database. Applications create, read, update, and delete (CRUD) documents in collections, while MongoDB handles storage, replication, and query routing.

## How MongoDB represents a user

A document can hold Alice’s contact details and an array of orders. MongoDB stores documents as Binary JSON (BSON), which supports types such as `ObjectId`, `Date`, and `Decimal128`. This example uses MongoDB shell syntax and abbreviates the `ObjectId` for display.

```js
{
  "_id": ObjectId("651f2a..."),
  "name": "Alice",
  "email": "alice@example.com",
  "orders": [
    { "sku": "A100", "qty": 2, "price": 19.99 }
  ],
  "createdAt": ISODate("2026-01-15T10:00:00Z")
}
```

A collection has a flexible schema by default. Alice can have an `orders` array even if Bob has no `orders` field.

| MongoDB term | Relational counterpart | Role |
| --- | --- | --- |
| Database | Database | Groups collections. |
| Collection | Table | Groups documents that can have different fields. |
| Document | Row | Holds a set of typed fields in BSON. |
| Field | Column | Associates a key with a value in one document. |
| `_id` | Primary key | Identifies a document. Standard collections automatically index this required field, which typically holds an `ObjectId`. |
| Index | Index | Helps MongoDB find matching documents quickly. |
| Cursor | Result cursor | Retrieves a query result in batches. |
| Embedded document | — | Stores related data inside a document, often for one-to-one or one-to-few relationships. |
| Reference | Foreign key by convention | Stores another document’s `_id`. A `$lookup` stage can join the collections. |

### Should orders live inside the user document?

**Embed** data if you usually read it together and the embedded list stays small. In the example, one read retrieves Alice and her orders. A BSON document can grow to 16 MiB, and embedding shared data in many documents can duplicate it across a many-to-many relationship.

**Reference** data if it grows independently, changes frequently, or participates in a many-to-many relationship. A separate `orders` collection can hold a `customerId` that points to `users._id`. Reading the customer and orders together then takes another query or a join. The aggregation example below uses this design.

## CRUD in the MongoDB shell

Use `mongosh` with an empty practice database. The following examples start with three simple user documents so you can see which fields each operation changes.

### 1. Create three users

```js
db.users.insertOne({ name: "Alice", age: 30 })

db.users.insertMany([
  { name: "Bob", age: 25 },
  { name: "Carol", age: 40 }
])
```

MongoDB assigns each user an `_id` of type [[MongoDB_ObjectId|ObjectId]]. Alice and Carol are older than 25. Bob is exactly 25, which makes him a useful boundary case.

### 2. Read matching documents and select fields

```js
// All users
db.users.find()

// Users older than 25
db.users.find({ age: { $gt: 25 } })

// One matching document
db.users.findOne({ name: "Alice" })

// Project only the name
db.users.find({ age: { $gt: 25 } }, { name: 1, _id: 0 })

// Sort by descending age and return the second page
db.users.find().sort({ age: -1 }).skip(10).limit(10)

// Comparison operators: $eq $ne $gt $gte $lt $lte $in $nin
// Logical operators: $and $or $not $nor
// Array operators: $all $elemMatch $size
db.orders.find({ "items": { $elemMatch: { sku: "A100", qty: { $gte: 2 } } } })
```

The projection `{ name: 1, _id: 0 }` returns just the two names. Without a sort, their order is unspecified.

```text
{ name: 'Alice' }
{ name: 'Carol' }
```

The pagination example skips ten documents, so the three-user collection yields an empty page. In the separate `orders` example, `$elemMatch` requires **one item** to have both the SKU `A100` and a quantity of at least two. See [[MongoDB_BSON_And_Find|BSON types and find queries]] for more examples.

### 3. Update fields or replace a document

> [!warning] Replacement removes omitted fields
> The final `replaceOne` removes the `tags` array added by `$push`. Use `$set` to keep other fields intact.

```js
db.users.updateOne(
  { name: "Alice" },
  { $set: { age: 31 } }
)

db.users.updateMany(
  { age: { $lt: 18 } },
  { $set: { status: "minor" } }
)

// Insert a document if the email does not match an existing user
db.users.updateOne(
  { email: "new@example.com" },
  { $set: { name: "New" } },
  { upsert: true }
)

// Update operators
// $set $unset $inc $mul $rename $min $max $currentDate
// Array updates: $push $pull $addToSet $pop
db.users.updateOne({ name: "Alice" }, { $push: { tags: "vip" } })

db.users.replaceOne({ name: "Alice" }, { name: "Alice", age: 32 }) // Replace the entire document except for _id
```

The first update changes Alice’s age to 31. No sample user is under 18, so `updateMany` matches nobody. The upsert creates a user with the specified email. After replacement, Alice has her original `_id`, her name, and `age: 32`.

If two clients edit Alice’s record after reading it, the second write can overwrite the first. Use [[MongoDB_Optimistic_Locking|optimistic locking]] to check the version in the update filter.

### 4. Delete matching users

> [!warning] Check the filter before deleting
> `deleteOne` removes one match. `deleteMany` removes every match, so preview its filter with `find` first.

```js
db.users.deleteOne({ name: "Bob" })
db.users.deleteMany({ status: "inactive" })
```

These commands remove Bob and leave the other sample users in place because none has `status: "inactive"`.

## Rank customers by paid orders

An **aggregation pipeline** passes the output of each stage to the next. This query assumes a separate `orders` collection with `status`, `customerId`, and `amount` fields. Each `customerId` should match a user’s `_id`.

```js
db.orders.aggregate([
  { $match: { status: "paid" } },
  { $group: { _id: "$customerId", total: { $sum: "$amount" }, count: { $sum: 1 } } },
  { $sort: { total: -1 } },
  { $limit: 10 },
  { $lookup: {
      from: "users",
      localField: "_id",
      foreignField: "_id",
      as: "user"
  }},
  { $unwind: "$user" },
  { $project: { "user.name": 1, total: 1, count: 1 } }
])
```

1. `$match` selects paid orders. `$group` makes each customer ID the group’s `_id`, sums the amounts, and counts orders.
2. `$sort` puts the highest totals first. `$limit` keeps up to ten customers.
3. `$lookup` joins each group to `users` and returns an array. `$unwind` emits one document per array element. A missing user yields an empty array, so that group drops out after the limit.
4. `$project` keeps the customer ID, name, total, and count.

Use `$facet` to run multiple subpipelines on the same input. To save results in a collection, use `$merge` or `$out`.

## Choose and check an index

### Match the index to the query

Treat these commands as independent examples. The two `email` indexes are alternatives. A unique single-field index can fail to build if several users lack an email address, as in the practice data.

> [!warning] Expired sessions are deleted automatically
> The time-to-live index makes session documents eligible for deletion one hour after their `createdAt` date.

```js
// Single field
db.users.createIndex({ email: 1 })          // 1 for ascending, -1 for descending

// Compound index with customerId first, then createdAt
db.orders.createIndex({ customerId: 1, createdAt: -1 })

// Unique values
db.users.createIndex({ email: 1 }, { unique: true })

// Partial index covering only pending orders
db.orders.createIndex({ status: 1 }, { partialFilterExpression: { status: "pending" } })

// Time to live (TTL) of one hour
db.sessions.createIndex({ createdAt: 1 }, { expireAfterSeconds: 3600 })

// Text search
db.articles.createIndex({ title: "text", body: "text" })

// Geospatial queries
db.places.createIndex({ location: "2dsphere" })

// MongoDB automatically makes this index multikey when tags contains an array
db.products.createIndex({ tags: 1 })

// Hashed index for distributing shard key values
db.users.createIndex({ userId: "hashed" })
```

For a compound index, start with **Equality → Sort → Range (ESR)**. Put fields tested for equality first, then sort fields, then range fields. The `orders` index above supports looking up one `customerId` and reading that customer’s orders from newest to oldest.

### Inspect the execution plan

```js
db.users.find({ age: { $gt: 25 } }).explain("executionStats")
```

| Plan detail | What to check |
| --- | --- |
| `COLLSCAN` or `IXSCAN` | A collection scan examines the collection. An index scan traverses index keys. A small collection can be cheap to scan. |
| `nReturned` and `totalDocsExamined` | If the query examines far more documents than it returns, check whether an index could narrow the search. |
| `executionTimeMillis` | Compare execution time across similar runs. |

Use `db.collection.getIndexes()` to list indexes and `db.collection.stats()` to inspect collection size, index sizes, document count, and average document size. To profile slow operations on a test server, use `db.setProfilingLevel(1, { slowms: 100 })` for a 100 ms threshold.

Each index adds work to writes and consumes disk space and memory. Keep indexes that improve the queries your application actually runs.

## How a request reaches the data

In a sharded deployment, the driver sends the request to a `mongos` router. The router uses cluster metadata to identify the relevant shards and forwards the request.

```mermaid
graph TD
    Client[Client / Driver] --> Mongos[mongos - Router]
    Mongos --> ConfigRS[Config Server Replica Set]
    Mongos --> Shard1[Shard 1: Replica Set]
    Mongos --> Shard2[Shard 2: Replica Set]
    Mongos --> Shard3[Shard 3: Replica Set]

    Shard1 --> S1P[Primary]
    Shard1 --> S1S1[Secondary]
    Shard1 --> S1S2[Secondary]
```

- **`mongos`** routes queries without storing application data. A query that lacks a usable shard key may need to reach every shard.
- **Config servers** form a replica set that stores cluster configuration and the map of chunks to shards.
- **`mongod`** stores data and serves operations. Each shard in the diagram is a replica set of `mongod` processes.

### Sharding distributes documents

A **shard key** consists of one or more fields. MongoDB partitions the key space into ranges called **chunks**. The background **balancer** migrates ranges between shards to even out data distribution.

| Strategy | How MongoDB groups values | Trade-off |
| --- | --- | --- |
| Ranged sharding | By the original shard key values | Nearby values stay together for range queries. An increasing key such as a sequential `_id` can direct new writes to a single hot shard. |
| Hashed sharding | By ranges of hashed values | Hashing can spread writes more evenly, but queries on an original value range may need several shards. |

### Replication keeps copies available

A **replica set** maintains copies of the same data on multiple servers. Each data-bearing member can be at a slightly different point in the operation history.

- The **primary** accepts writes and serves reads by default.
- A **secondary** applies changes from the operation log (**oplog**), a capped collection named `local.oplog.rs`.
- An optional **arbiter** votes in elections and stores no application data.

If the primary fails, eligible secondaries can stand for election. MongoDB uses a Raft-like election protocol that accounts for data freshness. A candidate needs a majority of votes to become primary.

| Setting | What it controls | Examples |
| --- | --- | --- |
| `writeConcern` | Which acknowledgments a write needs | `w: 1`, `w: "majority"` |
| `readConcern` | What visibility and consistency guarantees a read requires | `local`, `majority`, `linearizable` |
| `readPreference` | Which members can serve reads | `primary`, `primaryPreferred`, `secondary`, `secondaryPreferred`, `nearest` |

### WiredTiger stores each copy

**WiredTiger** is MongoDB’s default storage engine. Multi-version concurrency control (MVCC) lets readers see a consistent snapshot while writers modify data. Document-level concurrency lets writers work on different documents in the same collection.

WiredTiger compresses data and indexes. Data compression options include Snappy, zlib, and Zstandard (zstd). A journal uses write-ahead logging to recover changes after a crash.

To observe routing, elections, and recovery in practice, follow the [[MongoDB_Cluster_And_Failure_Lab|MongoDB cluster and failure lab]].
