---
title: Apache Parquet from Bytes to the Lakehouse
aliases:
  - Parquet
  - Apache Parquet internals
tags:
  - data-engineering
  - storage
  - parquet
  - spark
  - lakehouse
  - file-formats
---

# Apache Parquet from Bytes to the Lakehouse

**Apache Parquet** is a binary columnar file format for tabular and nested data. A query engine can use metadata at the end of the file to locate the columns it needs and skip ranges of rows that cannot match a filter.

## What a query needs to read

Consider four rows in `orders`. A row-oriented layout keeps each order’s fields together. A column-oriented layout groups values from the same field within a batch of rows.

```text
Rows
[1, EU, 10] [2, EU, 20] [3, US, 100] [4, US, 130]

Columns
id      [1,  2,  3,   4]
region  [EU, EU, US,  US]
amount  [10, 20, 100, 130]
```

```sql
SELECT SUM(amount)
FROM orders;
```

The result is `260`. A Parquet reader can compute it from the `amount` column alone. Skipping unused columns is called **column pruning**.

```sql
SELECT region, SUM(amount)
FROM orders
WHERE id > 2
GROUP BY region;
```

The result is one group, `US`, with a total of `230`. The query uses all three columns. Even though `id` is absent from the output, the reader needs it to evaluate the filter wherever metadata alone cannot settle the condition.

## How rows map to bytes

![[Pasted image 20261230183305.png|1000]]

| Unit | Contents | How the reader uses it |
| --- | --- | --- |
| File | Schema, row groups and file metadata | Find the data for a query |
| Row group | A consecutive range of logical rows | Schedule work or skip a range |
| Column chunk | One physical leaf field in one row group | Read a selected column |
| Page | A header and a body containing dictionary entries or levels and encoded values | Decode a portion of a chunk |
| Value | A physical value when the leaf is present | Reconstruct a field using its levels |

In a larger example, eight orders form two row groups. The symbol `∅` marks a missing amount.

```text
              Row group 0       Row group 1
Row ordinal   0  1  2  3        4   5   6   7
id            1  2  3  4        5   6   7   8
region        EU EU EU EU       US  US  US  US
amount        10 20 ∅  40       100 110 ∅   130
```

Each group has three chunks. The chunks cover the same rows, but their page boundaries can differ. A reader must align columns by row position. Parquet supplies no shared row ID across files.

Row groups belong to the file layout. Table partitions, Spark partitions and Hadoop Distributed File System (HDFS) blocks have separate boundaries.

## Finding the footer

An ordinary unencrypted file starts and ends with `PAR1` (hexadecimal `50 41 52 31`). A reader can start at the end and fetch the metadata before reading any data pages.

```text
Offset 0    PAR1                                      4 bytes
            Row groups → column chunks → pages
            Optional page indexes and Bloom filters
S − 8 − M   FileMetaData                              M bytes
S − 8       Metadata length M, unsigned little-endian  4 bytes
S − 4       PAR1                                      4 bytes
S           End of file
```

Optional structures can occupy other positions. Their recorded offsets determine where to read them.

1. Read the final eight bytes of a file of size `S`. Check the trailing magic bytes and decode the preceding four bytes as `M`.
2. Read the half-open interval `[S - 8 - M, S - 8)`. The length excludes both the length field and the final magic bytes.
3. Decode `FileMetaData` and follow the offsets for the selected chunks. Validate lengths and offsets against the file size before using them.

For a 1,000-byte file with 120 bytes of metadata, the reader fetches bytes 872 through 991 inclusive. Files with an encrypted footer use `PARE` and require the encrypted layout.

### Reading the metadata

The [Parquet Thrift schema](https://github.com/apache/parquet-format/blob/master/src/main/thrift/parquet.thrift) defines two kinds of [metadata](https://parquet.apache.org/docs/file-format/metadata/). **FileMetaData** describes the file as a whole. A **PageHeader** immediately precedes each page body. Both use Apache Thrift’s `TCompactProtocol`.

| Structure | Fields to inspect |
| --- | --- |
| `FileMetaData` | `version`, a flat depth-first `schema`, total `num_rows` and `row_groups`. Optional fields include `created_by`, `key_value_metadata` and `column_orders`. |
| `RowGroup` | Group `num_rows`, `columns`, `total_byte_size` and optional compressed size and sorting columns. |
| `ColumnChunk` | Optional file path, page index offsets and lengths, and the chunk’s `meta_data`. |
| `ColumnMetaData` | Physical `type`, `path_in_schema`, `num_values`, `codec`, `encodings`, page offsets, sizes and optional statistics and Bloom filter location. |

To start reading a chunk, use `dictionary_page_offset` when present, otherwise `data_page_offset`. The latter points to the first data page. The historical meaning of `ColumnChunk.file_offset` varies across writers.

Both `total_compressed_size` and `total_uncompressed_size` include page headers. The uncompressed size measures **encoded** pages before compression. Decoding those pages into an in-memory table can require a different amount of memory.

### Decoding six bytes of a page header

The first six bytes of a sample data page header are `15 00 15 4c 15 42`. Each `0x15` advances the field ID by one and specifies compact type 5, a signed 32-bit integer.

| Bytes | Field | Decoded value |
| --- | --- | --- |
| `15 00` | 1 · `type` | 0 (`DATA_PAGE`) |
| `15 4c` | 2 · `uncompressed_page_size` | 38 bytes |
| `15 42` | 3 · `compressed_page_size` | 33 bytes |

Thrift encodes signed 16-, 32- and 64-bit integers with ZigZag followed by a variable-length integer. Each byte carries seven payload bits. A set high bit means another byte follows. For nonnegative integers, ZigZag doubles the value, so `0x4c` represents $76 / 2 = 38$.

```python
def zigzag_decode(x: int) -> int:
    return (x >> 1) ^ -(x & 1)
```

Strings and binary fields carry a length followed by bytes. Lists encode their size and element type. A structure ends with `STOP` (zero). The sample continues with a nested page-specific header, so a reader must parse the fields to find the body.

## Interpreting the schema

A **physical type** determines how a value is represented. A **logical type** tells the reader what that value means. For example, an `INT32` annotated as `DATE` counts days since 1970-01-01.

| Physical type | Representation with `PLAIN` encoding |
| --- | --- |
| `BOOLEAN` | Packed bits |
| `INT32`, `INT64` | 4 or 8 bytes, little-endian |
| `INT96` | 12 bytes, historically used for timestamps |
| `FLOAT`, `DOUBLE` | 4 or 8 bytes, IEEE 754 |
| `BYTE_ARRAY` | 4-byte little-endian length followed by bytes |
| `FIXED_LEN_BYTE_ARRAY` | Exactly `type_length` bytes |

| Logical annotation | Storage and interpretation |
| --- | --- |
| `STRING`, `JSON` | UTF-8 text in a `BYTE_ARRAY` |
| `DATE` | `INT32` day count |
| `TIME` | `INT32` for milliseconds, `INT64` for microseconds or nanoseconds |
| `TIMESTAMP` | `INT64` with a time unit and `isAdjustedToUTC` flag |
| `DECIMAL(p, s)` | Unscaled integer in `INT32`, `INT64` or either byte-array type, subject to precision limits. Scale `s` places the decimal point. |
| `INTEGER(bitWidth, isSigned)` | `INT32` or `INT64` with width and signedness |
| `UUID` | 16-byte `FIXED_LEN_BYTE_ARRAY` |
| `LIST`, `MAP` | Annotated groups with separately typed leaves |

A `required` field must exist whenever its parent exists. An `optional` field may be absent. A `repeated` field can occur zero or more times. Only leaf fields have column chunks.

## Reconstructing nested data with Dremel levels

### Definition levels distinguish missing fields

The **definition level (DL)** records how much of a leaf’s path exists. Each optional or repeated node contributes one to the maximum DL. The reader consumes a physical value only at the maximum.

For `optional int64 amount`, three rows produce two physical values.

```text
Logical amounts    [10, NULL, 40]
Definition levels  [1,  0,    1]
Physical values    [10, 40]
```

A flat required field has a maximum DL of zero and needs no definition stream. With nested fields, the level also identifies which parent is missing.

```text
optional group address {
  optional binary city (STRING);
}
```

| Logical row | DL for `address.city` | Physical value |
| --- | ---: | --- |
| `address = NULL` | 0 | — |
| `address = {city: NULL}` | 1 | — |
| `address = {city: "Tbilisi"}` | 2 | `Tbilisi` |

### Repetition levels mark row and list boundaries

The **repetition level (RL)** identifies which repeated part of a path continues. Zero starts a new root row. Each repeated node adds one to the maximum RL. A path without repeated nodes needs no repetition stream.

```text
optional group items (LIST) {
  repeated group list {
    optional int32 element;
  }
}
```

This schema has a maximum DL of 3 and a maximum RL of 1. The levels distinguish a missing list, an empty list and a list containing a null element.

| Row | `items` | RL | DL | Physical value |
| ---: | --- | ---: | ---: | ---: |
| 0 | `NULL` | 0 | 0 | — |
| 1 | `[]` | 0 | 1 | — |
| 2 | `[NULL]` | 0 | 2 | — |
| 3 | `[10, 20]` | 0 | 3 | 10 |
| 3 | Same list | 1 | 3 | 20 |
| 4 | `[30]` | 0 | 3 | 30 |

The reader uses RL to place `20` in the same list as `10`. With deeper nesting, RL identifies the repeated level, independent of the element’s position. The reader combines the reconstructed leaves according to the schema to build structures, lists and maps.

**Five rows produce six level entries and three physical values.** Here `RowGroup.num_rows` is 5 and `ColumnMetaData.num_values` is 6, including entries without a physical value.

## Decoding a column chunk

A [column chunk](https://parquet.apache.org/docs/file-format/data-pages/columnchunks/) can begin with one dictionary page. Dictionary-encoded data pages store references to its entries. A writer can switch to another encoding partway through the chunk.

The chunk metadata names the compression codec. Each page header identifies the page type, body sizes, optional checksum and type-specific fields, including the encoding for data values. **Page body sizes exclude the header**, which the page codec leaves uncompressed.

| [Data page](https://parquet.apache.org/docs/file-format/data-pages/) feature | V1 · `DATA_PAGE` | V2 · `DATA_PAGE_V2` |
| --- | --- | --- |
| Body order | RL, DL, encoded values | RL, DL, encoded values |
| Levels | Header selects encodings, commonly hybrid run-length encoding (RLE) and bit packing | RLE/bit-packing hybrid with separate byte lengths in the header |
| Compression | Covers the entire body when enabled | Levels stay uncompressed. The `is_compressed` flag controls the values. |
| Counts | `num_values` | `num_values`, `num_nulls`, `num_rows` |
| Row boundaries | A repeated row can span pages without an offset index | Each page starts at a row boundary |

V1 and V2 describe the page layout. Read the page type directly instead of inferring it from `FileMetaData.version` or logical types.

When present, the cyclic redundancy check (CRC) covers the stored page body before decoding. It detects accidental corruption and provides no cryptographic authentication. Valid `PAR1` markers alone say nothing about the integrity of the metadata or page bodies.

## Skipping data safely

A reader can skip data only when it can **rule out a match**. In the eight-order example, the maximum `id` in the first row group is 4. A filter on `id > 4` can therefore skip the entire group.

### Statistics and page indexes

Chunk statistics may include `min_value`, `max_value`, legacy `min` and `max`, `null_count` and `distinct_count`. Bounds can be conservative, and exactness flags may be available. Compare bounds using the correct logical type and column order. If statistics are missing or unreliable, keep the candidate data.

Reading statistics from individual page headers requires visiting those headers. The optional [page index](https://github.com/apache/parquet-format/blob/master/PageIndex.md) lets a reader plan reads separately.

1. **ColumnIndex** records page bounds, null information and boundary order (ascending, descending or unordered). For sorted `id` pages covering 1–100, 101–200 and 201–300, only the middle page can contain `157`.
2. **OffsetIndex** records each page’s byte offset, compressed size and first row index. The reader converts candidate pages into row ranges.
3. The reader uses the other columns’ offset indexes to find pages overlapping those ranges. Page numbers can differ across columns. It still checks whether `157` actually occurs.

### Dictionaries and Bloom filters

If a dictionary lacks `EU`, the reader can exclude pages that use that dictionary. To skip the whole chunk, it must also rule out any pages written with another encoding. Dictionary entries do not identify row locations.

```sql
SELECT * FROM events WHERE user_id = 761204;
```

Random IDs can span a wide range in every chunk. A [split-block Bloom filter](https://parquet.apache.org/docs/file-format/bloomfilter/) uses the XXH64 hash to test membership for equality or `IN` predicates.

- **Definitely absent** lets the reader skip the chunk, assuming a correctly built, intact filter and matching hash semantics.
- **Possibly present** requires checking the data. For a fixed filter size, more distinct values generally increase the false-positive rate.

Bloom filters can reveal membership information about sensitive columns. Reader support varies, and range predicates still benefit from ordered bounds.

## Where Parquet fits in a lakehouse

A lakehouse table format tracks which files belong to a table snapshot. The query engine selects files, reads Parquet metadata and evaluates the remaining rows. Different engines can combine these steps in different orders.

| Decision | Information used | Work avoided |
| --- | --- | --- |
| Partition pruning | Catalog, directory values or table metadata | Entire partitions |
| File pruning | Iceberg manifests or Delta transaction log statistics | Whole files |
| Row group pruning | Chunk statistics in the Parquet footer | Ranges of rows |
| Column pruning | Query plan, schema and chunk offsets | Unused fields |
| Page pruning | Column and offset indexes | Irrelevant pages |
| Membership checks | Dictionaries and Bloom filters | Pages or chunks with no possible match |
| Row filtering | Decoded execution batches | Further processing of nonmatching rows |

Parquet helps a reader eliminate work. It offers no guaranteed logarithmic lookup for an arbitrary column. For a slow query, check which files, row groups, columns and pages the engine actually read.

[Apache Parquet project](https://parquet.apache.org)
