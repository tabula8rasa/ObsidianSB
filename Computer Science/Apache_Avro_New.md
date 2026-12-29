---
tags:
  - avro
  - serialization
  - schema
  - kafka
  - data-engineering
aliases:
  - Avro serialization and schema evolution
---
# Apache Avro

**Apache Avro** is a system for serializing structured data using a schema. The schema describes how to turn a record into bytes and how to read those bytes when the application has changed.

Suppose a file contains a user with two fields, `id` and `name`. A year later, the application also expects `email`. How can it read the old file without rewriting it?

Avro gives the two schemas distinct roles.

- The **writer schema** describes what the application actually wrote. It tells the decoder how to interpret the bytes.
- The **reader schema** describes what the application wants today. If you omit it, Avro uses the writer schema for both roles.

**Schema resolution** is the process of matching the two. To see why both matter, start with the bytes in the old file.

## From a record to six bytes

An Avro schema is usually written in JSON and saved in an `.avsc` file. This is version 1 of `com.example.users.User`. The namespace and name together identify the record type.

```json
{
  "type": "record",
  "namespace": "com.example.users",
  "name": "User",
  "fields": [
    {"name": "id", "type": "long"},
    {"name": "name", "type": "string"}
  ]
}
```

For the record `{"id": 1, "name": "Ilya"}`, the entire binary payload is six bytes, shown here in hexadecimal.

```text
02   08   49 6c 79 61
│    │    └─ "Ilya" in UTF-8
│    └────── 4 bytes of text
└─────────── user ID 1
```

1. Avro writes fields in the order declared by the writer schema. The first field is a `long`. Avro maps signed integers to unsigned values using **zigzag encoding** (`0 → 0`, `-1 → 1`, `1 → 2`, `-2 → 3`) and then writes a variable-length integer. The value `1` fits in one byte, `02`.
2. A string starts with its UTF-8 byte length encoded as a `long`. The four bytes in `Ilya` give a length prefix of `08`.
3. The decoder consumes the next four bytes as text. It now knows where the record ends.

The payload contains neither field names nor separators. Even the first byte is ambiguous on its own. Under a schema that starts with a string, `02` would mean “read one byte of text.” Keeping the writer schema is what makes compact records readable later.

## Adding an email address

Version 2 keeps the same record name and appends one field to `fields`.

```json
{"name": "email", "type": ["null", "string"], "default": null}
```

The **union** lists the values a writer can supply. The **default** tells a reader what to supply when the writer schema has no such field. These rules apply at different times.

| Writer | Bytes after `Ilya` | What the v2 reader does |
| --- | --- | --- |
| v1, no `email` field | None | Takes `null` from the reader default |
| v2, `email` is `null` | `00` | Reads union branch 0. The null value takes zero additional bytes. |
| v2, `email` is `"ilya@example.com"` | `02 20` followed by 16 UTF-8 bytes | Reads branch 1, then the string length and contents |

The branch index uses the same integer encoding as the length. Branch 1 becomes `02`, and a length of 16 becomes `20` in hexadecimal.

> [!warning] A nullable field still needs a default to read older records that lack it.
> Remove `"default": null` from v2 and the reader can still decode an explicit null from v2. Reading a v1 record now fails because the reader has no instruction for filling in the missing field.

Both of the first two rows produce `None` in Python. If the application needs to distinguish “never collected” from “explicitly cleared,” keep the writer version or model that distinction in the data.

## Reading an old file in Python

Run this example in a new directory with an active Python virtual environment. Install the Apache Avro library.

```bash
python -m pip install avro==1.12.0
```

The script builds both schemas at runtime and uses ordinary Python dictionaries. It prints the raw bytes first, then writes a v1 file and reads it with v2. The `xb` mode protects an existing `users.avro` from being overwritten.

```python
import json
from io import BytesIO

import avro.schema
from avro.datafile import DataFileReader, DataFileWriter
from avro.io import BinaryEncoder, DatumReader, DatumWriter

user = {
    "type": "record",
    "namespace": "com.example.users",
    "name": "User",
    "fields": [
        {"name": "id", "type": "long"},
        {"name": "name", "type": "string"},
    ],
}
v1 = avro.schema.parse(json.dumps(user))
email = {"name": "email", "type": ["null", "string"], "default": None}
v2 = avro.schema.parse(json.dumps({**user, "fields": [*user["fields"], email]}))

record = {"id": 1, "name": "Ilya"}
buffer = BytesIO()
DatumWriter(v1).write(record, BinaryEncoder(buffer))
print(buffer.getvalue().hex(" "))

with DataFileWriter(open("users.avro", "xb"), DatumWriter(), v1) as writer:
    writer.append(record)
    writer.append({"id": 2, "name": "Alice"})

with DataFileReader(open("users.avro", "rb"), DatumReader(readers_schema=v2)) as reader:
    for row in reader:
        print(row)
```

Expected output

```text
02 08 49 6c 79 61
{'id': 1, 'name': 'Ilya', 'email': None}
{'id': 2, 'name': 'Alice', 'email': None}
```

Notice that the read step never passes `v1`. The file already contains it. `DataFileReader` retrieves the writer schema from the header, and `DatumReader` resolves each record against `v2`. The file itself still holds only two fields per user.

**Try it.** Run just the final `with` block again in the same session, replacing `DatumReader(readers_schema=v2)` with `DatumReader()`. The `email` key disappears from both dictionaries. Only the requested view changed.

## Where the writer schema lives

### Object Container Files
![[Pasted image 20261229130257.png|1400]]
An Avro **Object Container File** (`.avro`) stores the writer schema once in its header. All records in the file share that schema. The six bytes above represent one record inside a block.

```text
users.avro
├── Header
│   ├── Magic bytes 4f 62 6a 01
│   ├── Metadata including avro.schema and optional avro.codec
│   └── 16-byte sync marker
└── Data block (repeated)
    ├── Record count
    ├── Size of the encoded block data in bytes
    ├── Record data
    └── Same sync marker
```

Compression applies to a whole block. The default codec, `null`, leaves it uncompressed. With `deflate`, the stored size describes the compressed data. Readers can use sync markers to find block boundaries, which lets workers start at different points in a large file.

A container works well for batches of complete records. For an analytics job that reads only `id` from millions of wide records, the reader can skip unwanted fields, but it still has to traverse the row layout. A pipeline can keep the original Avro events and write a separate columnar dataset for those queries.

### Individual events in Kafka

A consumer replaying a [[Архитектура Kafka|Kafka]] topic may encounter v1 and v2 events in the same partition. The producer and consumer need an agreed way to identify the writer schema for **each event**.

Avro's **single-object encoding** prefixes one binary value with a marker and a schema fingerprint.

```text
[c3 01] [8-byte CRC-64-AVRO fingerprint, little-endian] [binary value]
```

The fingerprint lets the consumer look up a schema in a catalog or cache. The consumer still needs access to that schema. A separate schema registry can also assign IDs and provide its own message format. Check which format the serializer uses before interpreting the first bytes.

```text
Event → identify writer schema → fetch or reuse cached schema
      → decode with writer schema → resolve against reader schema
```

Keep old schemas available for as long as events can be replayed. A consumer that knows only the latest schema may read past the end of a v1 record while looking for the v2 union index.

### Remote procedure calls

Avro also defines a remote procedure call (RPC) protocol. A protocol declaration describes named types and messages. For example, a `getUser` message can accept a `long` ID and return a `User`. During the handshake, the client and server exchange protocol hashes and supply protocol definitions when the other side lacks a cached copy.

## Planning a schema change

**The writer determines field order. The reader matches fields by name.** A reader can request `name` before `id` because the decoder still consumes `id` first using the writer schema. It can also skip a writer field that the reader does not request.

Compatibility depends on which version writes and which reads.

| Compatibility | Direction to test | Result for the email change |
| --- | --- | --- |
| Backward | v1 writer → v2 reader | The new reader supplies the default. |
| Forward | v2 writer → v1 reader | The old reader skips `email`, even when it contains a string. |
| Full | Both directions | Both reads succeed. Only v2 readers expose `email`. |

A registry can enforce these checks when accepting a schema. If a consumer must replay years of history, test the new reader against every retained writer version. A check against the immediately preceding version covers only that pair.

### Changes that need extra care

- **Removing a field.** A new reader can skip the old field. An old reader still expecting that field needs a default in its own schema to read new records.
- **Renaming a field.** A reader field named `full_name` can declare `"aliases": ["name"]`. Alias support varies by implementation. Test the actual reader, and check the reverse direction separately. An old reader cannot infer a future name.
- **Changing a numeric type.** A writer's `int` can be read as a `long`. The reverse fails even when the current value is small. Promotions to floating-point types can lose precision.
- **Adding an enum symbol.** If a reader encounters an unfamiliar symbol, the Avro specification allows a fallback declared on the reader's enum. Without that fallback, resolution fails for that symbol.
- **Changing meaning.** If a timestamp changes from milliseconds to seconds while its storage type stays `long`, a type check alone can miss the error. Test the decoded date against a known instant.

## Schema type reference

The primitive types are `null`, `boolean`, `int`, `long`, `float`, `double`, `bytes`, and `string`. Avro defines six complex types.

| Type | Example | Binary representation |
| --- | --- | --- |
| `record` | `User` | Field values in writer order |
| `enum` | `ACTIVE`, `BLOCKED`, `DELETED` | Index in the writer's symbol list |
| `array` | A user's list of roles | Blocks of items ending with a zero count |
| `map` | Preferences keyed by name | Blocks of string keys and typed values ending with a zero count |
| `union` | `["null", "string"]` | Branch index followed by the selected value |
| `fixed` | A 16-byte identifier | Exactly the declared number of bytes |

A **logical type** gives an underlying type a domain meaning. For example, add this field to record the instant a user joined.

```json
{
  "name": "created_at",
  "type": {"type": "long", "logicalType": "timestamp-millis"}
}
```

The stored integer counts milliseconds since the Unix epoch. A library that understands the annotation can expose a date and time. A reader that ignores the annotation sees a `long`. Adding this field without a default would prevent the new reader from reading the original file, so decide how to represent an unknown creation time first.

## Key takeaways

- Keep the writer schema with the file or make it recoverable for every event.
- Use a union to allow null values. Supply a reader default when earlier writers omitted the field.
- Test old data with new readers and new data with old readers whenever both versions will coexist.

## Sources

- [Apache Avro 1.12.0 documentation](https://avro.apache.org/docs/1.12.0/)
- [Avro 1.12.0 specification](https://avro.apache.org/docs/1.12.0/specification/)
- [Apache Avro 1.12.0 Python API](https://avro.apache.org/docs/1.12.0/api-py/)
- [Getting started with Apache Avro in Python, 1.11.4](https://avro.apache.org/docs/1.11.4/getting-started-python/)
