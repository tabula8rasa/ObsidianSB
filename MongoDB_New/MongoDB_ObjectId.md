---
title: "ObjectId in MongoDB"
aliases:
  - "MongoDB ObjectId"
  - "BSON ObjectId"
tags:
  - mongodb
  - database
  - nosql
---

# ObjectId in MongoDB

**ObjectId** is the 12-byte Binary JSON (BSON) type MongoDB uses by default for a document’s `_id`. Its 24 hexadecimal digits encode the time the identifier was generated, a process-specific value, and a counter.

## Find a document by its identifier

Suppose a document has `_id: ObjectId("507f1f77bcf86cd799439011")`. In the MongoDB Shell (`mongosh`), convert the hexadecimal string to an `ObjectId` before querying.

```js
db.collection.find({ _id: ObjectId("507f1f77bcf86cd799439011") })
```

The following query misses that document because it looks for a BSON string. It would match a document whose `_id` was stored as that exact string.

```js
db.collection.find({ _id: "507f1f77bcf86cd799439011" })
```

See [[MongoDB_BSON_And_Find|BSON types and queries with find()]] for more examples of how field types affect matching.

### Validate input from an API

An invalid string can cause the constructor to throw an exception. In Node.js, check the value before converting it.

```js
const { ObjectId } = require('mongodb');

if (ObjectId.isValid(someString)) {
  const id = new ObjectId(someString);
}
```

Some older driver versions also accept 12-character strings that encode 12 bytes, even when the characters are outside the hexadecimal alphabet. If your API requires exactly 24 hexadecimal digits, check the input string against this pattern.

```js
/^[0-9a-fA-F]{24}$/.test(someString)
```

## Who assigns the identifier?

In `mongosh`, you can let the client generate an identifier, create one explicitly, or reconstruct an existing one from its hexadecimal representation.

```js
db.collection.insertOne({ name: "test" }) // The client supplies _id.
new ObjectId()                           // Generate a fresh identifier.
new ObjectId("507f1f77bcf86cd799439011") // Parse an existing identifier.
```

| Operation | Who supplies `_id`? | Where to read it in PyMongo |
| --- | --- | --- |
| Insert without `_id` | A client such as PyMongo or `mongosh` generates an `ObjectId` before sending the document. | `result.inserted_id` after `insert_one()` |
| `updateOne(..., { upsert: true })` inserts a document | If neither the filter nor the update supplies `_id`, the server generates it. | `result.upserted_id` after `update_one()` |
| Insert with an explicit `_id` | MongoDB keeps the supplied value, which can also be a string or a number. | `result.inserted_id` |

Client-side generation lets distributed writers assign identifiers independently. They need no shared sequence such as SQL `SERIAL` or `AUTO_INCREMENT`, and no extra query to retrieve the identifier.

MongoDB automatically creates a unique index on `_id` in a standard collection. Keep identifiers unique across the collection. If a sharded collection uses a different shard key, the application must ensure uniqueness across shards.

## Decode the 12 bytes

Each pair of hexadecimal digits represents one byte. Read the example from left to right.

```text
507f1f77bcf86cd799439011
└──────┘└────────┘└────┘
 time     random   count
 4 bytes  5 bytes  3 bytes
```

| Byte offsets | Example | Meaning |
| --- | --- | --- |
| 0–3 | `507f1f77` | Unix timestamp in whole seconds |
| 4–8 | `bcf86cd799` | Random value generated once per process on a machine |
| 9–11 | `439011` | Counter that starts at a random value and increments for each identifier |

Older generators used a three-byte machine identifier and a two-byte process identifier in the middle. The [BSON ObjectId specification](https://specifications.readthedocs.io/en/latest/bson-objectid/objectid/) combined them into a single five-byte field in July 2018. The generator determines the layout, so the server version alone cannot tell you how to interpret those bytes.

> [!warning] Keep identifiers separate from secrets
> ObjectId generation does not require cryptographically secure randomness. Never use an ObjectId as an access token or secret.

### Extract the timestamp

In `mongosh`, call `getTimestamp()` to decode the first four bytes.

```js
ObjectId("507f1f77bcf86cd799439011").getTimestamp()
```

The timestamp in Coordinated Universal Time (UTC) is

```text
ISODate("2012-10-17T21:13:27Z")
```

The original example’s comment, `// ISODate("2012-10-17T20:46:23Z")`, gives a different time. The hexadecimal prefix `507f1f77` decodes to `1350508407` Unix seconds, which gives the time shown above.

In Node.js, the driver exposes the same method.

```js
const { ObjectId } = require('mongodb');
const id = new ObjectId("507f1f77bcf86cd799439011");
console.log(id.getTimestamp());
```

In Python, read PyMongo’s `generation_time` property.

```python
from bson import ObjectId
oid = ObjectId("507f1f77bcf86cd799439011")
print(oid.generation_time)
```

### Sort by approximate creation time

When all documents use generated ObjectIds and there is no `createdAt` field, this query puts newer identifiers first.

```js
db.collection.find().sort({ _id: -1 })
```

The timestamp records **when the identifier was generated**. A client can generate an identifier well before insertion, and clients can have different clock settings. Within a single second, the process value and counter determine the order. They cannot establish millisecond ordering across processes.

Store an explicit date such as `createdAt` when the application needs the event time. A custom string or numeric `_id` also lacks ObjectId’s built-in timestamp.

## Driver types

| Language | Class or type |
| --- | --- |
| Node.js | `ObjectId` from `mongodb` or `mongoose.Types.ObjectId` |
| Python | `bson.ObjectId` from PyMongo |
| Java | `org.bson.types.ObjectId` |
| C# | `MongoDB.Bson.ObjectId` |
| Go driver v1 | `go.mongodb.org/mongo-driver/bson/primitive.ObjectID` |

## Choose between ObjectId and UUID

A universally unique identifier (UUID) is useful when several systems must share an identifier format.

| Property | ObjectId | UUID version 4 |
| --- | --- | --- |
| Binary size | 12 bytes | 16 bytes |
| Timestamp | Whole seconds | None |
| Ordering by generation time | Approximate | None |
| Format | Native BSON type | Cross-platform standard |
| Typical generator | Client driver | Client library |

Choose ObjectId for compact MongoDB identifiers. Choose UUID version 4 for a portable random identifier. UUID versions 1 and 7 also carry timestamps, and version 7 supports time-based sorting.

## Sources

- [MongoDB Shell ObjectId reference](https://www.mongodb.com/docs/manual/reference/method/ObjectId/)
- [BSON specification](https://bsonspec.org/spec.html)
