---
title: "MongoDB BSON Types and Queries with find()"
aliases:
  - "MongoDB Data Types and Nested Documents"
  - "MongoDB find() Reference"
tags:
  - mongodb
  - nosql
  - bson
  - datatypes
  - find
  - databases
---

# MongoDB BSON Types and Queries with find()

MongoDB stores documents in **Binary JSON (BSON)**. In `find(filter, projection)`, the filter decides which documents match, and the projection selects the fields or array elements to return.

Suppose a document in `db.demo` contains two tags, `backend` with ID `1` and `database` with ID `2`. Use dot notation to find the second tag and the positional `$` operator to return the first matching element along with a string field.

```js
db.demo.find(
  { "arrays.arrayOfDocuments.tagId": 2 },
  { "arrays.arrayOfDocuments.$": 1, "types.stringField": 1 }
)
```

The result includes `_id` by default. The array now contains one tag.

```js
{
  _id: ObjectId("64a1b2c3d4e5f6a7b8c9d0e1"),
  types: { stringField: "Строковое значение (UTF-8)" },
  arrays: { arrayOfDocuments: [{ tagId: 2, name: "database" }] }
}
```

The examples below use fields from the [[#Reference document|full sample document]]. The Russian string literals let you compare regular expressions and Russian collation against the same data.

## Choose a BSON type

Each row names a field under `types`. The query operator `$type` accepts either the string alias or the numeric code. These queries check for a Decimal128 price and a 64-bit integer respectively.

```js
db.demo.find({ "types.decimalField": { $type: "decimal" } })
db.demo.find({ "types.int64Field": { $type: 18 } })
```

### Numbers, text and missing values

| Field | BSON type | `$type` alias / code | When to use it |
| --- | --- | --- | --- |
| `stringField` | String | `"string"` / 2 | UTF-8 text |
| `int32Field` | Int32 | `"int"` / 16 | A signed 32-bit integer |
| `int64Field` | Int64 (`NumberLong`) | `"long"` / 18 | Large counters that need 64 bits |
| `doubleField` | Double | `"double"` / 1 | Approximate 64-bit floating-point values |
| `decimalField` | Decimal128 (`NumberDecimal`) | `"decimal"` / 19 | Decimal amounts such as `199.99` that need exact representation |
| `booleanField` | Boolean | `"bool"` / 8 | `true` or `false` |
| `nullField` | Null | `"null"` / 10 | An explicit empty value in an existing field |
| `regexField` | Regular expression | `"regex"` / 11 | A stored search pattern |

A filter such as `{ "types.nullField": null }` also matches documents missing the field. For the scalar fields here, the first query requires an existing field equal to `null`. The second checks whether the field named `undefinedField` is absent. A stored BSON Undefined value still counts as present.

```js
db.demo.find({ "types.nullField": { $exists: true, $eq: null } })
db.demo.find({ "types.undefinedField": { $exists: false } })
```

### Dates, identifiers and binary data

| Field | BSON type | `$type` alias / code | Meaning |
| --- | --- | --- | --- |
| `dateField` | Date (`ISODate`) | `"date"` / 9 | Milliseconds since the Unix epoch |
| `timestampField` | Timestamp | `"timestamp"` / 17 | Internal ordering for the operations log (oplog) and change streams |
| `binaryField` | BinData subtype 0 | `"binData"` / 5 | Arbitrary bytes |
| `uuidField` | BinData subtype 4 | `"binData"` / 5 | A universally unique identifier (UUID) in 16 bytes instead of a 36-character string |
| `objectIdField` | ObjectId | `"objectId"` / 7 | A 12-byte identifier containing a timestamp, a process-specific random value and a counter |

Use **Date** for application events. The shell helper `ISODate()` constructs a date. MongoDB uses **Timestamp** internally. See [[MongoDB_ObjectId|ObjectId in MongoDB]] for the identifier layout.

### Boundary values and legacy types

| Field | BSON type | `$type` alias / code | Meaning |
| --- | --- | --- | --- |
| `minKeyField` | MinKey | `"minKey"` / −1 | Sorts below every other BSON type |
| `maxKeyField` | MaxKey | `"maxKey"` / 127 | Sorts above every other BSON type |
| `codeField` | JavaScript | `"javascript"` / 13 | Stored code without a scope, rarely used today |
| `codeWithScopeField` | JavaScript with scope | `"javascriptWithScope"` / 15 | Code and captured variables, deprecated in MongoDB 4.4 |
| `symbolField` | Symbol | `"symbol"` / 14 | Legacy symbol used by some language drivers |
| `dbPointerField` | DBPointer | `"dbPointer"` / 12 | Legacy reference to a document in another collection |
| `undefinedField` | Undefined | `"undefined"` / 6 | Deprecated value |

Avoid the five code and legacy fields in new schemas. Store a referenced document's ID directly and use `null` for an explicitly empty value. Older data may still contain these types.

`MinKey` and `MaxKey` can mark range boundaries, including those in sharded collections. To find documents that store the lower sentinel, query its type.

```js
db.demo.find({ "types.minKeyField": { $type: "minKey" } })
```

## Match values inside documents

### Follow a path or compare two fields

An embedded document has BSON type Object (`"object"` / 3). BSON documents support up to 100 levels of nesting, with arrays and objects each counting as a level. A dotted path reaches the sample's deeply nested version number, `1.1`.

```js
db.demo.find({ "nesting.level1.level2.level3.metadata.version": { $gt: 1.0 } })
```

Use `$expr` to compare two fields of the same document. Here `$toInt` truncates `1.1` to `1`, so the comparison becomes `42 > 1`.

```js
db.demo.find({
  $expr: { $gt: ["$types.int32Field", { $toInt: "$nesting.level1.level2.level3.metadata.version" }] }
})
```

For divisibility, `$mod` takes a divisor and a required remainder. The sample matches because dividing `42` by `2` leaves zero.

```js
db.demo.find({ "types.int32Field": { $mod: [2, 0] } })
```

Two other ways to organize embedded data are useful when the keys or relationships vary.

- **Dynamic dictionary.** In `dynamicDictionary`, each locale is a key. Use `dynamicDictionary.ru` for a known key. For a search across values with unknown keys, `$objectToArray` converts the map to key-value pairs. The same pattern works for feature flags.
- **Parent reference.** In a tree of categories or comments, `selfReference.parentId` identifies a parent in the same collection.

### Match text by prefix or by locale

The case-insensitive regular expression matches the beginning of the sample string. It works independently of the stored `regexField`.

```js
db.demo.find({ "types.stringField": { $regex: /^строков/i } })
```

To compare the entire string while ignoring case, use Russian collation at strength `2`. The uppercase query matches the mixed-case value.

```js
db.demo.find({ "types.stringField": "СТРОКОВОЕ ЗНАЧЕНИЕ (UTF-8)" })
       .collation({ locale: "ru", strength: 2 })
```

## Filter and project arrays

Both the all-string `homogeneousArray` and the mixed-type `heterogeneousArray` have BSON type Array (`"array"` / 4). An array can also hold embedded documents, references or other arrays.

### Require one element to satisfy every condition

Embedding `arrays.arrayOfDocuments` models a one-to-many relationship within one document. Use **`$elemMatch`** to require both conditions on the same tag. The tag with ID `2` and name `database` qualifies.

```js
db.demo.find({
  "arrays.arrayOfDocuments": { $elemMatch: { tagId: { $gte: 1 }, name: "database" } }
})
```

In `polymorphicItems`, the discriminator `kind` determines which fields each element has. The image is 800 pixels wide, so it passes the width test.

```js
db.demo.find({
  "polymorphicItems": { $elemMatch: { kind: "image", width: { $gt: 500 } } }
})
```

Both filters return the whole matching document by default. In a **projection**, `$elemMatch` returns only the first matching element of the specified array. Here the empty filter selects every document, and the projection selects its first link if present.

```js
db.demo.find(
  {},
  { polymorphicItems: { $elemMatch: { kind: "link" } } }
)
```

### Check membership and length

`$all` requires both permissions in any order. `$size` requires exactly three elements. The sample satisfies both queries.

```js
db.demo.find({ "arrays.setLikeArray": { $all: ["read", "write"] } })

db.demo.find({ "arrays.homogeneousArray": { $size: 3 } })
```

For an array of references, `$in` accepts a match with any listed identifier. Use `$nin` to exclude those identifiers. It also matches documents missing the field.

```js
db.demo.find({
  "arrays.arrayOfObjectIds": { $in: [ObjectId("64a1b2c3d4e5f6a7b8c9d0e4")] }
})
```

### Return the last two groups

`arrays.nestedArrays` represents a matrix. In `arrays.mixedNestedArrayOfDocs`, each inner array groups related steps. A negative `$slice` selects groups from the end of the outer array. This example returns both groups, covering all three steps.

```js
db.demo.find({}, { "arrays.mixedNestedArrayOfDocs": { $slice: -2 } })
```

## Search by location

The GeoJSON point in `geo.location` uses longitude followed by latitude. The polygon in `geo.area` uses a closed ring. To test containment, supply a search polygon to `$geoWithin`. The point `[37.6176, 55.7558]` falls inside this rectangle.

```js
db.demo.find({
  "geo.location": {
    $geoWithin: { $geometry: { type: "Polygon", coordinates: [[[37.5,55.7],[37.7,55.7],[37.7,55.8],[37.5,55.8],[37.5,55.7]]] } }
  }
})
```

A `2dsphere` index on `geo.location` can speed up the containment query. **`$near` with GeoJSON requires that index.** The following query returns points within 5,000 meters in order of increasing distance.

```js
db.demo.find({
  "geo.location": { $near: { $geometry: { type: "Point", coordinates: [37.6176, 55.7558] }, $maxDistance: 5000 } }
})
```

## Control the cursor and index scan

### Page through results or stream them

Sort by date with the newest first, skip ten documents and return up to five. With only the sample document, this page is empty.

```js
db.demo.find({}).sort({ "types.dateField": -1 }).skip(10).limit(5)
```

For a larger result set, request batches of up to 50 and iterate without loading the whole result into memory with `toArray()`.

```js
const cursor = db.demo.find({}).batchSize(50)
while (cursor.hasNext()) {
  printjson(cursor.next())
}
```

### Select an index and bound its scan

Create the corresponding indexes with `createIndex()` before using these hints. The first query forces the ascending index on `types.objectIdField`.

```js
db.demo.find({ "types.objectIdField": ObjectId("64a1b2c3d4e5f6a7b8c9d0e2") }).hint({ "types.objectIdField": 1 })
```

For `min()` and `max()`, hint the same index that defines the bounds. The lower bound is inclusive and the upper bound exclusive. This scan stops at the start of December 31. To include that entire day, use `ISODate("2027-01-01")` as the upper bound.

```js
db.demo.find({}).min({ "types.dateField": ISODate("2026-01-01") })
              .max({ "types.dateField": ISODate("2026-12-31") })
              .hint({ "types.dateField": 1 })
```

### Trace a query and choose read consistency

Use `comment()` to identify the operation in the profiler. `maxTimeMS(2000)` sets a two-second server execution limit.

```js
db.demo.find({ "types.int32Field": { $gte: 0 } })
       .comment("dashboard: overview query")
       .maxTimeMS(2000)
```

Request a majority-committed view of the data with the `majority` read concern.

```js
db.demo.find({}).readConcern("majority")
```

## Summarize matches across the collection

`distinct()` returns the unique item kinds. With just the reference document, the values are `text`, `image` and `link`.

```js
db.demo.distinct("polymorphicItems.kind")
```

`countDocuments()` counts documents matching a filter and accepts `skip` and `limit` options. Here the count stops at 100 documents with a `backend` tag. Each document counts once, even if multiple tags match.

```js
db.demo.countDocuments({ "arrays.arrayOfDocuments.name": "backend" }, { limit: 100 })
```

## Reference document

> [!note] This example illustrates BSON representations across shell and driver versions.
> It mixes shell helpers, Extended JSON and legacy types. A modern shell may reject some constructors or serialize values such as `undefined` differently. Use the relevant fields for each query.

```js
{
  "_id": ObjectId("64a1b2c3d4e5f6a7b8c9d0e1"),

  "types": {
    "stringField": "Строковое значение (UTF-8)",
    "int32Field": 42,
    "int64Field": NumberLong("9223372036854775807"),
    "doubleField": 3.14159,
    "decimalField": NumberDecimal("199.99"),
    "booleanField": true,
    "nullField": null,
    "dateField": ISODate("2026-06-06T12:00:00.000Z"),
    "timestampField": Timestamp(1717675200, 1),
    "regexField": /^mongodb/i,
    "binaryField": BinData(0, "SGVsbG8gV29ybGQ="),
    "uuidField": BinData(4, "c7GJ8f3qQdWz2u6zvOwzdQ=="),
    "objectIdField": ObjectId("64a1b2c3d4e5f6a7b8c9d0e2"),
    "codeField": function() { return this.int32Field * 2; },
    "codeWithScopeField": {
      "$code": "function() { return multiplier * this.int32Field; }",
      "$scope": { "multiplier": 10 }
    },
    "symbolField": Symbol("legacySymbol"),
    "dbPointerField": DBPointer("otherCollection", ObjectId("64a1b2c3d4e5f6a7b8c9d0e3")),
    "minKeyField": MinKey(),
    "maxKeyField": MaxKey(),
    "undefinedField": undefined
  },

  "arrays": {
    "homogeneousArray": ["apple", "banana", "orange"],
    "heterogeneousArray": [42, "text", true, null, { "key": "value" }],
    "arrayOfDocuments": [
      { "tagId": 1, "name": "backend" },
      { "tagId": 2, "name": "database" }
    ],
    "nestedArrays": [
      [1, 2],
      [3, 4]
    ],
    "setLikeArray": ["read", "write", "delete"],
    "arrayOfObjectIds": [
      ObjectId("64a1b2c3d4e5f6a7b8c9d0e4"),
      ObjectId("64a1b2c3d4e5f6a7b8c9d0e5")
    ],
    "mixedNestedArrayOfDocs": [
      [ { "step": 1, "status": "done" } ],
      [ { "step": 2, "status": "pending" }, { "step": 3, "status": "blocked" } ]
    ]
  },

  "nesting": {
    "level1": {
      "name": "Первый уровень вложенности",
      "level2": {
        "name": "Второй уровень вложенности",
        "level3": {
          "name": "Глубокая вложенность (до 100 уровней)",
          "metadata": {
            "createdBy": "admin",
            "version": 1.1
          }
        }
      }
    }
  },

  "dynamicDictionary": {
    "en": "Hello",
    "ru": "Привет",
    "de": "Hallo"
  },

  "polymorphicItems": [
    { "kind": "text", "content": "Заметка" },
    { "kind": "image", "url": "https://example.com/a.png", "width": 800, "height": 600 },
    { "kind": "link", "url": "https://example.com", "title": "Пример" }
  ],

  "selfReference": {
    "parentId": ObjectId("64a1b2c3d4e5f6a7b8c9d0e6")
  },

  "geo": {
    "location": {
      "type": "Point",
      "coordinates": [37.6176, 55.7558]
    },
    "area": {
      "type": "Polygon",
      "coordinates": [[
        [37.60, 55.75], [37.63, 55.75], [37.63, 55.77], [37.60, 55.77], [37.60, 55.75]
      ]]
    }
  }
}
```

## Related notes

- [[MongoDB_Architecture_And_CRUD|MongoDB architecture and CRUD operations]]
- [[MongoDB_Cluster_And_Failure_Lab|MongoDB cluster and failure lab]]
