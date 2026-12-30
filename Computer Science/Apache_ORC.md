---
title: "Apache ORC from Bytes to the Lakehouse"
aliases:
  - "ORC"
  - "Optimized Row Columnar"
  - "Apache ORC internals"
tags:
  - data-engineering
  - storage
  - orc
  - spark
  - lakehouse
  - file-formats
---

# Apache ORC from Bytes to the Lakehouse

**Apache ORC (Optimized Row Columnar)** is a binary columnar file format for tabular and nested data. It groups rows into **stripes**. Within each stripe, a reader can select individual column streams and use indexes to skip rows that cannot match a query.

## What a query needs to read

Suppose `orders` contains five orders. Each order can have a list of item IDs.

| id | region | amount | items |
| ---: | --- | ---: | --- |
| 1 | EU | 10 | `NULL` |
| 2 | EU | 20 | `[]` |
| 3 | US | 100 | `[NULL]` |
| 4 | US | 130 | `[10, 20]` |
| 5 | US | `NULL` | `[30]` |

```sql
SELECT region, SUM(amount) AS total
FROM orders
WHERE id >= 4
GROUP BY region;
```

The result is one row, `US | 130`. Orders 4 and 5 qualify, and `SUM` ignores the missing amount. The reader needs `id` for filtering, `region` for grouping and `amount` for aggregation. It can skip every stream belonging to `items`.

## How rows map to bytes
![[Pasted image 20261230213051.png]]
The [ORC v1 specification](https://orc.apache.org/specification/ORCv1/) defines the file layout. The offsets below come from PyORC 0.12.0 with ORC C++ 2.3.1. Writer versions and settings can change the bytes while preserving the same rows.

| Unit | What it contains | How the reader uses it |
| --- | --- | --- |
| Stripe | Complete rows, their column streams and a local footer | Read a range of rows independently once the file schema is known |
| Row group | A range of rows within a stripe, defined by the index stride | Test a predicate and seek to a starting row |
| Stream | One component of a column, such as lengths or values | Decode just the components a query needs |
| Compression block | An independently compressed or verbatim portion of a stream when compression is enabled | Resume decompression near a target position |

A **row group** is a logical range across streams. Its values can share an encoding run or compression block with another group. In the sample, 361 bytes of indexes describe just 36 bytes of data. Such a small stride is useful for inspection and expensive for storage.

## Finding the file and stripe footers
![[Pasted image 20261230213301.png]]

Start with the last byte. It gives the length of the uncompressed `PostScript`, which contains the lengths and compression settings needed to read the rest of the tail. ORC serializes these metadata structures with Protocol Buffers.

```text
08 d2 01 10 00 18 80 80 04 22 02 00 0c 28 54 30 06 82 f4 03 03 4f 52 43 | 18
└──────────────────────────── PostScript ────────────────────────────────┘   length
```

| Bytes | Interpretation |
| --- | --- |
| Final `18` | Hexadecimal `0x18` gives 24 bytes of `PostScript`. |
| `08 d2 01` | Field 1 stores `footerLength`. The variable-length integer contributes 82 from the first byte and 128 from the second, giving 210. |
| `10 00` | Field 2 selects compression kind `NONE`. |
| `28 54` | Field 5 gives `metadataLength` of 84 bytes. |
| `4f 52 43` | The final three bytes of this `PostScript` spell `ORC`. |

For this unencrypted file, work backward from the file size.

```text
PostScript start = 880 − 1 − 24  = 855
Footer start     = 855 − 210     = 645
Metadata start   = 645 − 84      = 561
```

The **file footer** gives the type tree, row count, file statistics, index stride and a `StripeInformation` entry for each stripe. The separate `Metadata` section holds statistics for individual stripes.

For stripe 0, the file footer gives an offset of 3, an index length of 361 and a data length of 36. The **stripe footer** therefore starts at byte `3 + 361 + 36 = 400`. It lists the streams in physical order, their column IDs and lengths, and the encoding for each column. Summing the preceding stream lengths locates a particular stream.

## Reading the schema and streams

ORC numbers nodes in the schema tree in preorder. Both containers and primitive fields receive IDs. These IDs connect types in the file footer to streams in each stripe.

```text
0  STRUCT
├── 1  id       LONG
├── 2  region   STRING
├── 3  amount   INT
└── 4  items    LIST
    └── 5  element  INT
```

A column can use several streams. A `PRESENT` bit of one means the value exists. Writers can omit this stream when every value is present. Only present values consume entries in the remaining streams.

| Type | How the reader reconstructs a value |
| --- | --- |
| Boolean and integer types | Unpack bits for booleans, decode byte runs for bytes or integer runs for larger integers. |
| `FLOAT`, `DOUBLE` | Read 4 or 8 little-endian IEEE 754 bytes from `DATA`. |
| `STRING`, `CHAR`, `VARCHAR` | Decode UTF-8 bytes using lengths or look up dictionary entries. |
| `BINARY` | Use `LENGTH` to split `DATA` into byte sequences. |
| `DECIMAL` | Combine the unscaled integer in `DATA` with the scale in `SECONDARY`. |
| `DATE` | Interpret the integer as days since 1970-01-01. |
| `TIMESTAMP`, `TIMESTAMP_INSTANT` | Combine seconds and fractional seconds. The type distinguishes a local date and time from an instant on the UTC timeline. |
| `STRUCT`, `LIST`, `MAP`, `UNION` | Follow child columns using parent presence, collection lengths or union tags. |

### Decoding a missing amount

The stripe footer places the two streams for column 3 at bytes 380–387. The first two bytes, `ff f0`, encode `PRESENT`.

1. In byte run-length encoding, `ff` represents a signed count of −1. Read one literal byte.
2. Expand `f0` as `11110000`, most significant bit first. Only the first five bits correspond to orders.
3. Consume a value for each set bit. The fifth order consumes no value.

```text
PRESENT     1   1   1    1    0
DATA       10  20  100  130
Result     10  20  100  130  NULL
```

### Reconstructing nested collections

The list and its elements have independent nullability. The decoded streams for `items` are small enough to follow by hand.

```text
Column 4  LIST  PRESENT   [0, 1, 1, 1, 1]
                LENGTH    [0, 1, 2, 1]
Column 5  INT   PRESENT   [0, 1, 1, 1]
                DATA      [10, 20, 30]
```

| Order | What the reader consumes | Result |
| ---: | --- | --- |
| 1 | The list is absent. Consume no length. | `NULL` |
| 2 | Length 0. Consume no elements. | `[]` |
| 3 | Length 1. The first element is absent. | `[NULL]` |
| 4 | Length 2. Both elements are present. | `[10, 20]` |
| 5 | Length 1. Consume the last value. | `[30]` |

**Five orders yield four lengths, four element positions and three integers.** Counting child values alone loses the boundaries between orders.

A map uses its length to consume matching numbers of keys and values. A present struct contributes one position to each child. A union tag selects the child that contributes the next value.

## Decoding values and compression blocks

### Integer runs

Run-length encoding (RLE) groups values that can share a compact representation. ORC’s second integer encoding, RLEv2, lets the writer choose a mode for each run.

| Mode | Suitable input | What the writer stores |
| --- | --- | --- |
| Short repeat | A short run of identical values | One value and a repeat count |
| Direct | Values with similar bit widths | Values packed at a shared width |
| Patched base | A tight range with a few outliers | A base, packed differences and patches for exceptions |
| Delta | A sequence with a fixed step or a consistent direction | A starting value, initial difference and any remaining step magnitudes |

The entire `id` stream at offset 364 is `c0 04 02 02`. The first two bytes select fixed-delta mode and encode a run length of $4 + 1 = 5$. The last two bytes each decode from ZigZag `02` to signed `1`. Starting at 1 and adding 1 produces `[1, 2, 3, 4, 5]`.

### Direct and dictionary strings

For `region`, this writer used direct encoding. The decoded lengths are `[2, 2, 2, 2, 2]`, and the ten bytes of `DATA` spell `EUEUUSUSUS`.

A writer could also encode this column with a stripe-local dictionary. In that case, `LENGTH` describes dictionary entries, `DICTIONARY_DATA` contains their bytes and `DATA` holds one ID per present string.

```text
Dictionary entries   [EU, US]
Dictionary IDs       [0, 0, 1, 1, 1]
```

A query that reads even one group of a dictionary-encoded column may need the entire stripe dictionary.

### Compression framing

After encoding, a writer can compress streams in blocks using a codec such as Zlib, Snappy or Zstandard. With compression enabled, each block begins with a three-byte little-endian header. Its low bit marks a verbatim block. The remaining bits give the stored payload length.

```python
header = int.from_bytes(bytes.fromhex("0b 00 00"), "little")
is_original = bool(header & 1)
payload_length = header >> 1
```

This header describes five verbatim bytes. The sample file uses `NONE`, so its streams have no compression headers. The integer and presence encodings still apply.

## Skipping data safely

**Predicate pushdown** lets the reader use a query condition before decoding all values. The reader can discard a range only when the available information rules out a match.

### Statistics and row indexes

The file footer, stripe statistics and row index entries summarize data at progressively smaller scales. Depending on the type, statistics can include a non-null count, a `hasNull` flag, bounds and a sum. Missing or unusable bounds leave the range eligible for reading.

For `id >= 4`, the stripe spans IDs 1–5, so it remains a candidate. Its `ROW_INDEX` stream gives a more precise answer.

| Row group | ID bounds | Decision |
| --- | --- | --- |
| 0 | 1–2 | Skip both rows. |
| 1 | 3–4 | Check the IDs and retain order 4. |
| 2 | 5–5 | Retain order 5. Its missing amount contributes nothing to the sum. |

Each index entry also records positions for resuming the column’s streams. A compressed integer stream may require a block offset, a byte position after decompression and a count of values to consume within a run. A bit stream can also require a bit position.

In this file, all five IDs share one four-byte run. Skipping two logical rows may save decoding work elsewhere while saving no physical read of the ID stream.

### Bloom filters

For an equality predicate such as `user_id = 761204`, a group’s minimum and maximum might bracket the requested ID even when it never occurs. An optional Bloom filter for that column and row group can rule it out.

- **Definitely absent** allows the reader to skip the group when the filter is valid and compatible.
- **Possibly present** requires checking the values. False positives are possible.

Bloom filters are useful for equality and `IN` predicates. For range queries, clustering rows by the filter column often makes group bounds more selective.

## Where ORC fits in a lakehouse

An [Apache Iceberg snapshot](https://iceberg.apache.org/spec/) identifies a table state. Its manifest list and manifests help the engine select candidate data files. Once the engine opens an ORC file, the file’s own metadata guides the scan.

| Scope | What the engine consults | What it can skip |
| --- | --- | --- |
| Table snapshot | Partition summaries and file metrics | Manifests and files |
| ORC file | Stripe statistics and stripe locations | Entire stripes |
| Stripe | Schema, projected fields and stream descriptors | Unused column streams |
| Row group | Index statistics, positions and optional Bloom filters | Groups that cannot match |
| Decoded batch | The actual predicate | Individual rows |

When a selective query still reads most of a table, check where pruning stopped. Broad file or stripe bounds can point to scattered values. Narrow bounds with high read volume call for checking whether the engine pushed down the predicate and which streams and compression blocks it fetched.

## Source
[Apache ORC project](https://orc.apache.org/specification/ORCv1/)
