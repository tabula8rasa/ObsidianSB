---
title: "Apache Arrow"
aliases:
  - "Arrow Columnar Format"
  - "Apache Arrow in Memory"
tags:
  - data-engineering
  - apache-arrow
  - python
---

# Apache Arrow
![[Pasted image 20270101202423.png|900]]
**Apache Arrow** defines a common way to lay out columns in memory. Libraries that understand the layout can work on the same data, even when one library is written in Python and another in C++.

## How much did customers spend?

Imagine four orders. The amount for order 3 has yet to arrive.

| id | region | amount |
| --- | --- | ---: |
| 1 | EU | 10 |
| 2 | EU | 20 |
| 3 | US | null |
| 4 | APAC | 130 |

The known amounts add up to **160**. To calculate that sum, a program needs only the amounts and a way to tell which ones are present. It can leave the order IDs and region names untouched.

Arrow stores each column separately. Values at the same position across columns belong to the same row. Keeping numbers next to each other lets the processor read them in sequence and often apply one instruction to several values at once.

## What a column looks like in memory

An Arrow **array** holds values of one type in one or more **buffers**, which are contiguous regions of memory. The type tells a reader how to interpret the bytes.

### Numbers and missing values

Suppose `amount` uses 64-bit integers (`int64`). Each value occupies eight bytes, so the fourth slot starts 24 bytes into the values buffer. A separate **validity bitmap** uses one bit per slot to mark whether the value is present.

```text
Slot                 0    1    2    3
Validity bit         1    1    0    1
Value               10   20    ?  130
```

The bits are shown in row order. The `?` stands for bytes the reader must ignore. Even if those bytes happen to encode zero, the validity bit says the amount is unknown.

The distinction changes the average. With three known amounts, the mean is about `53.33`. If order 3 were free, its amount would be a valid zero and the mean would be `40`.

### Strings of different lengths

For the standard Arrow `string` type, the region names share a buffer of UTF-8 bytes. Another buffer records where each string starts, plus one final offset for the end of the last string.

```text
Offsets     [0, 2, 4, 6, 10]
Data         E U E U U S A P A C
Byte index   0 1 2 3 4 5 6 7 8 9
```

To read the fourth region, take bytes from offset `6` up to, but excluding, `10`. That gives `APAC`. The reader can jump straight to those bytes without scanning the earlier names. Offsets count bytes, so a multi-byte character can advance the offset by more than one.

## Calculate the total with PyArrow

**PyArrow** is the Python library for Apache Arrow. Install it with `python -m pip install pyarrow` and run the next two examples in the same Python session.

A **record batch** groups arrays of equal length under a **schema** that names each field and specifies its type. Here the three arrays form one batch of four orders.

```python
import pyarrow as pa
import pyarrow.compute as pc

orders = pa.record_batch({
    "id": pa.array([1, 2, 3, 4]),
    "region": pa.array(["EU", "EU", "US", "APAC"]),
    "amount": pa.array([10, 20, None, 130], type=pa.int64()),
})

amount = orders.column("amount")
print(amount.null_count)
print(pc.sum(amount).as_py())
print(pc.sum(amount, skip_nulls=False).as_py())
```

```text
1
160
None
```

PyArrow converts Python's `None` to an Arrow null. By default, `sum` skips missing values and requires at least one valid value. Use `skip_nulls=False` when a missing amount makes the entire total unknown. The call to `as_py()` converts the result back to a Python value.

For a larger dataset, a reader can deliver one batch at a time. A PyArrow **Table** can also group batches with the same schema. Each column can retain its original arrays as chunks, so building the table need not copy them into one large buffer.

## Check whether a slice copies data

Suppose you need just the last two amounts. A **zero-copy slice** describes a range in the existing buffers. You can check this by comparing the memory addresses of the values buffers.

```python
last_two = amount.slice(2, 2)  # Start at index 2 and take two slots.
print(last_two.to_pylist())
print(last_two.offset)
print(last_two.buffers()[1].address == amount.buffers()[1].address)
```

```text
[None, 130]
2
True
```

For this integer array, `buffers()[0]` holds the validity bitmap and `buffers()[1]` holds the values. The slice shares the values buffer and starts two slots into it. Only the call to `to_pylist()` materializes the displayed values as a Python list.

> [!warning] A small slice can keep a large buffer alive
> If you retain two values from a million-row array, the original allocation can remain in memory for as long as the slice exists. When keeping a small result for a long time, copying those values into a new array can save memory.

## When a shared format matters

If a single Polars script reads [[Apache_Parquet|Parquet]] or [[Apache_ORC|ORC]], computes a report, and writes it back, you can usually leave the memory layout to Polars. Other columnar layouts also support fast scans. Arrow becomes particularly useful when the next step runs in a different library, process, or service.

Imagine connecting $N$ tools. Supporting every directed pair separately could require $N(N-1)$ conversions. With a common format, each tool needs only an importer and an exporter for the types it supports. For ten tools, that means 20 conversion paths instead of 90.

### One process can share pointers

A Python program can call PyArrow (C++) and Polars (Rust) in the same process. Both libraries can access the same memory. The Arrow C Data Interface describes the schema, buffer pointers, and how to release the data safely when the consumer finishes.

**Polars** is the DataFrame library used below. [Apache Polaris](https://polaris.apache.org/) is a separate project that provides a catalog for Apache Iceberg tables.

### Separate processes can share memory pages

A pointer from one process generally has no meaning in another. Instead, a writer can put Arrow data in shared memory or write an uncompressed Arrow interprocess communication (IPC) file. Several readers can map the same file into their own address spaces. The operating system can share the underlying pages even when the virtual addresses differ.

Each reader still parses the metadata. With compatible buffers, it can then read the values in place. An IPC file has a footer that locates individual record batches, so a reader can jump directly to a batch.

### Machines exchange batches over the network

Suppose a training job fetches ten million rows from a database. A row-oriented driver may create a Python object for every field. An Arrow-aware client can receive whole columns in batches and pass them to the next library without building those objects.

**Arrow Flight** is a network protocol for transferring streams of Arrow batches. **Arrow Database Connectivity (ADBC)** is a database API that exposes query results as Arrow data. An ADBC driver can use Flight SQL or another database protocol. If the database sends rows, the driver still has to turn them into columns.

The bytes still travel over the network. The saving comes from avoiding conversions such as formatting numbers as JSON text and parsing them back into numbers.

## Verify buffer sharing between PyArrow and Polars

Install both libraries with `python -m pip install pyarrow polars`. This example was tested with PyArrow 27.0.0 and Polars 2.2.0. It uses a separate table with one chunk per column and no missing values. It checks both a single Polars Series and the entire DataFrame exported back to Arrow.

```python
import pyarrow as pa
import polars as pl

table = pa.table({
    "id": pa.array([1, 2, 3], type=pa.int64()),
    "amount": pa.array([100.0, 250.0, 75.0], type=pa.float64()),
})

df = pl.from_arrow(table)
exported = df.to_arrow()

for name in table.column_names:
    original = table[name].chunk(0)
    series = df[name].to_arrow()
    returned = exported[name].chunk(0)
    addresses = [a.buffers()[1].address for a in (original, series, returned)]
    print(name, addresses[0] == addresses[1], addresses[0] == addresses[2])

print(df.filter(pl.col("amount") > 80).to_dict(as_series=False))
```

```text
id True True
amount True True
{'id': [1, 2], 'amount': [100.0, 250.0]}
```

The first `True` compares the original values buffer with the Series export. The second compares it with the DataFrame export. Both exports point to the original numeric values. To inspect the actual addresses, print `[hex(addr) for addr in addresses]` inside the loop. Addresses vary between runs.

**What does this test cover?**

- **Types.** The two numeric types survive the round trip unchanged. Strings and dictionary-encoded or categorical columns may need new buffers depending on the library versions and layouts. Check all relevant buffers and offsets for those types.
- **Chunks.** Combining separate chunks into one contiguous allocation generally copies values. In Polars 2.2.0, `pl.from_arrow(table, rechunk=False)` is the default. In a test with two integer chunks, the default preserved both and `rechunk=True` merged them into one. Check each chunk individually when comparing buffers.
- **Later operations.** Filtering can allocate new buffers, especially when selected rows are scattered. Here the matching rows form a contiguous prefix, and both filtered columns retained their original values buffer addresses in this test. The final `to_dict(as_series=False)` creates Python lists for display.

## Send a table as an Arrow IPC stream

An IPC stream starts with a schema and carries record batches in sequence. Metadata describes the lengths and offsets of the buffers. For ordinary uncompressed numeric columns, the sender can write the existing binary representation without encoding each value separately.

```python
import pyarrow as pa

table = pa.table({"id": [1, 2, 3]})

# Sender
sink = pa.BufferOutputStream()
with pa.ipc.new_stream(sink, table.schema) as writer:
    writer.write_table(table)
data = sink.getvalue()

# Receiver
received = pa.ipc.open_stream(data).read_all()
print(received.equals(table))
print(received["id"].to_pylist())
values = received["id"].chunk(0).buffers()[1]
start = values.address - data.address
print(0 <= start and start + values.size <= data.size)
```

```text
True
[1, 2, 3]
True
```

The first `True` confirms that the table survived the round trip. The last `True` shows that the entire received values buffer lies inside `data`. The sender allocated a new output buffer, but the receiver reads the integers directly from it. This address check works because the example runs both steps in one process with compression disabled.

You can send the stream through a socket, an HTTP response body, or a Kafka message within the broker's size limits. A reader in another language can consume it with a compatible Arrow implementation. For large streams, iterate over `pa.ipc.open_stream(data)` to process one batch at a time.

PyArrow writes uncompressed IPC streams by default. To enable compression, create `options = pa.ipc.IpcWriteOptions(compression="zstd")` and pass `options=options` to `new_stream`. LZ4 is available as `"lz4"`. Compression can help on a slow link, but the receiver must decompress compressed buffers into memory. Measure end-to-end time with representative batches before choosing a codec.

## Sources

- [Apache Arrow columnar format specification](https://arrow.apache.org/docs/format/Columnar.html)
- [PyArrow arrays, record batches, and tables](https://arrow.apache.org/docs/python/data.html)
- [PyArrow sum and null handling](https://arrow.apache.org/docs/python/generated/pyarrow.compute.sum.html)
- [Arrow C Data Interface](https://arrow.apache.org/docs/format/CDataInterface.html)
- [PyArrow IPC streams and files](https://arrow.apache.org/docs/python/ipc.html)
- [Polars conversion from Arrow](https://docs.pola.rs/api/python/stable/reference/api/polars.from_arrow.html)
- [Arrow IPC compression options](https://arrow.apache.org/docs/python/generated/pyarrow.ipc.IpcWriteOptions.html)
- [Arrow Flight protocol](https://arrow.apache.org/docs/format/Flight.html)
- [Arrow Database Connectivity](https://arrow.apache.org/adbc/)
